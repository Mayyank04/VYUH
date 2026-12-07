"""Hardened HTTPS Client for External Threat Intelligence Providers (VYUH Phase 9)."""

import asyncio
import ipaddress
import json
import logging
import socket
from typing import Any
from urllib.parse import urlparse

import httpx

from app.core.config import settings
from app.intelligence.base import ProviderLookupError

logger = logging.getLogger("vyuh.intelligence.http")

# Strictly allowlisted official provider hostnames (SSRF & arbitrary fetch prevention)
ALLOWED_PROVIDER_HOSTS: frozenset[str] = frozenset({
    "urlhaus-api.abuse.ch",
    "threatfox-api.abuse.ch",
    "api.abuseipdb.com",
})


class SecureIntelHttpClient:
    """HTTPS-only, allowlisted, size-bounded, no-redirect HTTP client for external providers."""

    @staticmethod
    def validate_target_url(url: str, provider_id: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme != "https":
            raise ProviderLookupError(
                code="insecure_scheme",
                message="External intelligence requests must use HTTPS.",
                provider_id=provider_id,
            )
        host = (parsed.hostname or "").lower()
        if host not in ALLOWED_PROVIDER_HOSTS:
            raise ProviderLookupError(
                code="host_not_allowlisted",
                message=f"Target host '{host}' is not on the approved provider allowlist.",
                provider_id=provider_id,
            )

    @staticmethod
    def validate_resolved_ip(host: str, provider_id: str) -> None:
        """Blocks DNS resolution to private, loopback, link-local, or reserved IP ranges."""
        try:
            addr_infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        except socket.gaierror:
            return
        for info in addr_infos:
            ip_str = info[4][0]
            ip_obj = ipaddress.ip_address(ip_str)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_reserved
                or ip_obj.is_multicast
                or ip_obj.is_unspecified
            ):
                raise ProviderLookupError(
                    code="ssrf_private_ip_blocked",
                    message="Resolved provider IP falls in a blocked private or reserved range.",
                    provider_id=provider_id,
                )

    @classmethod
    async def request_json(
        cls,
        *,
        provider_id: str,
        method: str,
        url: str,
        headers: dict[str, str] | None = None,
        params: dict[str, str] | None = None,
        data: dict[str, str] | None = None,
        json_body: dict[str, Any] | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> dict[str, Any]:
        """Executes a strictly bounded HTTPS request and returns validated JSON."""
        cls.validate_target_url(url, provider_id)

        timeout = httpx.Timeout(
            connect=min(5.0, settings.INTEL_HTTP_TIMEOUT_SECONDS),
            read=settings.INTEL_HTTP_TIMEOUT_SECONDS,
            write=5.0,
            pool=5.0,
        )

        # Never log headers (may contain API keys)
        req_headers = {
            "Accept": "application/json",
            "User-Agent": "VYUH-ThreatIntel/1.0 (local-first-research)",
        }
        if headers:
            req_headers.update(headers)

        max_attempts = 2
        last_exc: Exception | None = None

        for attempt in range(1, max_attempts + 1):
            try:
                if client is not None:
                    resp = await client.request(
                        method=method,
                        url=url,
                        headers=req_headers,
                        params=params,
                        data=data,
                        json=json_body,
                    )
                else:
                    host = (urlparse(url).hostname or "").lower()
                    cls.validate_resolved_ip(host, provider_id)
                    async with httpx.AsyncClient(
                        timeout=timeout,
                        follow_redirects=False,
                        verify=True,
                    ) as local_client:
                        resp = await local_client.request(
                            method=method,
                            url=url,
                            headers=req_headers,
                            params=params,
                            data=data,
                            json=json_body,
                        )

                if resp.is_redirect or (300 <= resp.status_code < 400):
                    raise ProviderLookupError(
                        code="redirect_blocked",
                        message="Provider attempted an HTTP redirect, which is blocked by security policy.",
                        provider_id=provider_id,
                    )

                if resp.status_code in (401, 403):
                    raise ProviderLookupError(
                        code="invalid_credentials",
                        message="Provider rejected API credentials.",
                        provider_id=provider_id,
                    )

                if resp.status_code == 429:
                    raise ProviderLookupError(
                        code="rate_limited",
                        message="Provider rate limit or daily quota reached.",
                        provider_id=provider_id,
                    )

                if resp.status_code >= 500:
                    if attempt < max_attempts:
                        await asyncio.sleep(0.5)
                        continue
                    raise ProviderLookupError(
                        code="temporarily_unavailable",
                        message=f"Provider returned server error ({resp.status_code}).",
                        provider_id=provider_id,
                        retryable=True,
                    )

                if resp.status_code >= 400:
                    raise ProviderLookupError(
                        code="provider_error",
                        message=f"Provider rejected request with status {resp.status_code}.",
                        provider_id=provider_id,
                    )

                if len(resp.content) > settings.INTEL_MAX_RESPONSE_BYTES:
                    raise ProviderLookupError(
                        code="response_too_large",
                        message="Provider response exceeded maximum allowed payload size (1 MB).",
                        provider_id=provider_id,
                    )

                content_type = resp.headers.get("content-type", "").lower()
                if "json" not in content_type:
                    raise ProviderLookupError(
                        code="invalid_content_type",
                        message="Provider returned non-JSON content.",
                        provider_id=provider_id,
                    )

                try:
                    parsed = resp.json()
                except (json.JSONDecodeError, ValueError) as exc:
                    raise ProviderLookupError(
                        code="malformed_response",
                        message="Provider returned malformed JSON.",
                        provider_id=provider_id,
                    ) from exc

                if not isinstance(parsed, dict):
                    raise ProviderLookupError(
                        code="unexpected_schema",
                        message="Provider JSON root must be an object.",
                        provider_id=provider_id,
                    )

                return parsed

            except ProviderLookupError:
                raise
            except (httpx.ConnectTimeout, httpx.ReadTimeout, httpx.TimeoutException) as exc:
                last_exc = exc
                if attempt < max_attempts:
                    await asyncio.sleep(0.4)
                    continue
                raise ProviderLookupError(
                    code="timeout",
                    message="Provider request timed out.",
                    provider_id=provider_id,
                    retryable=True,
                ) from exc
            except httpx.HTTPError as exc:
                logger.warning("External intel transport failure for provider=%s", provider_id)
                raise ProviderLookupError(
                    code="network_unavailable",
                    message="Unable to reach provider over HTTPS.",
                    provider_id=provider_id,
                    retryable=True,
                ) from exc

        raise ProviderLookupError(
            code="temporarily_unavailable",
            message=f"Provider lookup failed: {last_exc}",
            provider_id=provider_id,
        )
