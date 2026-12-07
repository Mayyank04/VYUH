import { ApiError } from "@/lib/errors/apiError";

function validateHttpUrl(raw: string, varName: string): string {
  const trimmed = raw.trim().replace(/\/+$/, "");
  let parsed: URL;
  try {
    parsed = new URL(trimmed);
  } catch {
    throw new Error(`${varName} must be a valid absolute HTTP/HTTPS URL.`);
  }
  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    throw new Error(`${varName} must use http:// or https://.`);
  }
  return trimmed;
}

export function getApiBase(): string {
  if (typeof window !== "undefined") {
    const publicUrl = process.env.NEXT_PUBLIC_API_URL;
    if (publicUrl && publicUrl.trim()) {
      return validateHttpUrl(publicUrl, "NEXT_PUBLIC_API_URL");
    }
    if (process.env.NODE_ENV === "production") {
      throw new Error(
        "NEXT_PUBLIC_API_URL is not configured for production. Set it to your FastAPI backend URL."
      );
    }
    return "";
  }
  const serverUrl = process.env.BACKEND_URL || process.env.NEXT_PUBLIC_API_URL;
  if (serverUrl && serverUrl.trim()) {
    return validateHttpUrl(serverUrl, "BACKEND_URL");
  }
  return "http://localhost:8000";
}

export function getCsrfTokenFromCookie(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(/(?:^|;\s*)vyuh_csrf=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const base = getApiBase();
  const url = base ? new URL(endpoint, base).toString() : endpoint;
  const headers = new Headers(options.headers || {});

  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  // Inject CSRF token on state-changing requests
  const method = (options.method || "GET").toUpperCase();
  if (["POST", "PUT", "DELETE", "PATCH"].includes(method)) {
    const csrfToken = getCsrfTokenFromCookie();
    if (csrfToken && !headers.has("X-CSRF-Token")) {
      headers.set("X-CSRF-Token", csrfToken);
    }
  }

  let response: Response;
  try {
    response = await fetch(url, {
      ...options,
      headers,
      credentials: "include",
    });
  } catch {
    throw new ApiError(
      "Unable to reach the VYUH API server. Check your connection and try again.",
      0,
      "NETWORK_ERROR"
    );
  }

  if (!response.ok) {
    let errorDetail = `Request failed with status ${response.status}`;
    let errorCode = `HTTP_${response.status}`;
    let requestId: string | undefined = response.headers.get("X-Request-ID") || undefined;

    try {
      const errorJson = await response.json();
      if (errorJson?.error?.message && typeof errorJson.error.message === "string") {
        errorDetail = errorJson.error.message;
        errorCode = errorJson.error.code || errorCode;
        requestId = errorJson.error.request_id || requestId;
      } else if (errorJson && typeof errorJson.detail === "string") {
        errorDetail = errorJson.detail;
      }
    } catch {
      // Preserve fallback message
    }
    throw new ApiError(errorDetail, response.status, errorCode, requestId);
  }

  return response.json() as Promise<T>;
}

export { ApiError };
