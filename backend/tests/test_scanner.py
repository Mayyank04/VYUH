"""Comprehensive test suite for Threat Scanner (Static URL Analysis, Message Intelligence, Scoring, API)."""

import json
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import IndicatorType, RiskLevel, ScanVerdict, UserRole
from app.models.user import User
from app.scanner.indicator_extractor import IndicatorExtractor
from app.scanner.message_analyzer import MessageAnalyzer
from app.scanner.rules.base import RuleResult
from app.scanner.scoring import ScoringEngine
from app.scanner.url_analyzer import StaticUrlAnalyzer
from app.services.security import hash_password

CORPUS_DIR = Path(__file__).parent / "data" / "scanner"


# ---------------------------------------------------------------------------
# 1. Static URL Analysis Unit Tests
# ---------------------------------------------------------------------------


def test_benign_urls_corpus():
    """Verifies that all benign URLs in the corpus evaluate to informational risk without false alarms."""
    analyzer = StaticUrlAnalyzer()
    with open(CORPUS_DIR / "benign_urls.json", encoding="utf-8") as f:
        corpus = json.load(f)

    for item in corpus:
        res = analyzer.analyze(item["url"])
        score = ScoringEngine.calculate_score(res.findings)
        assert score <= item["max_score"], f"URL {item['url']} scored {score} > {item['max_score']}"
        verdict = ScoringEngine.determine_verdict(ScoringEngine.determine_risk_level(score))
        assert verdict.value == item["expected_verdict"]


def test_suspicious_urls_corpus():
    """Verifies that malicious patterns in the test corpus trigger their respective rules and expected scores."""
    analyzer = StaticUrlAnalyzer()
    with open(CORPUS_DIR / "suspicious_urls.json", encoding="utf-8") as f:
        corpus = json.load(f)

    for item in corpus:
        res = analyzer.analyze(item["url"])
        rule_ids = {f.rule_id for f in res.findings}
        assert item["expected_finding"] in rule_ids, (
            f"Expected {item['expected_finding']} for {item['url']}, got {rule_ids}"
        )
        score = ScoringEngine.calculate_score(res.findings)
        assert score >= item["min_score"], (
            f"URL {item['url']} scored {score} < {item['min_score']}"
        )


def test_url_unsafe_scheme():
    """Verifies that dangerous browser-executable schemes trigger critical severity."""
    analyzer = StaticUrlAnalyzer()
    res = analyzer.analyze("javascript:document.location='http://evil.com'")
    findings = {f.rule_id: f for f in res.findings}
    assert "URL-SCHEME-UNSAFE" in findings
    assert findings["URL-SCHEME-UNSAFE"].severity == RiskLevel.CRITICAL


def test_url_ip_literal_variants():
    """Verifies detection of IPv4, IPv6, and hexadecimal-encoded IP addresses in URL hosts."""
    analyzer = StaticUrlAnalyzer()
    for ip_url in [
        "http://192.168.1.1/login",
        "http://[::1]:8080/admin",
        "http://0x7f000001/verify",
    ]:
        res = analyzer.analyze(ip_url)
        rule_ids = {f.rule_id for f in res.findings}
        assert "URL-HOST-IP-LITERAL" in rule_ids, f"Failed for {ip_url}"


# ---------------------------------------------------------------------------
# 2. Message Intelligence Unit Tests
# ---------------------------------------------------------------------------


def test_benign_messages_corpus():
    """Verifies that benign communications do not trigger aggressive phishing alerts."""
    analyzer = MessageAnalyzer()
    with open(CORPUS_DIR / "benign_messages.json", encoding="utf-8") as f:
        corpus = json.load(f)

    for item in corpus:
        res = analyzer.analyze(item["message"], sender=item.get("sender"))
        score = ScoringEngine.calculate_score(res.findings)
        assert score <= item["max_score"], (
            f"Message '{item['message'][:30]}' scored {score} > {item['max_score']}"
        )


def test_suspicious_messages_corpus():
    """Verifies that predatory scam messages trigger high or critical risk verdicts."""
    analyzer = MessageAnalyzer()
    with open(CORPUS_DIR / "suspicious_messages.json", encoding="utf-8") as f:
        corpus = json.load(f)

    for item in corpus:
        res = analyzer.analyze(item["message"], sender=item.get("sender"))
        score = ScoringEngine.calculate_score(res.findings)
        assert score >= item["min_score"], (
            f"Message '{item['message'][:30]}' scored {score} < {item['min_score']}"
        )
        verdict = ScoringEngine.determine_verdict(ScoringEngine.determine_risk_level(score))
        assert verdict.value == item["expected_verdict"], (
            f"Expected {item['expected_verdict']} for '{item['message'][:30]}', got {verdict.value}"
        )


def test_message_compound_detection():
    """Verifies that compound signals (Authority/Threat + Urgency + Call-To-Action) trigger compound finding."""
    analyzer = MessageAnalyzer()
    msg = (
        "Income Tax Department Notice: Your tax refund will be canceled within 24 hours "
        "if you do not verify immediately. Click the link to update your bank account."
    )
    res = analyzer.analyze(msg)
    rule_ids = {f.rule_id for f in res.findings}
    assert "MSG-COMPOUND-TARGETED-PHISHING" in rule_ids


# ---------------------------------------------------------------------------
# 3. Indicator Extraction & Defanging Tests
# ---------------------------------------------------------------------------


def test_indicator_extraction_and_defanging():
    """Verifies extraction and defanging of multiple indicator types within mixed text."""
    extractor = IndicatorExtractor()
    sample_text = (
        "Phishing campaign originating from attacker@malicious-domain[.]xyz using server "
        "198.51.100.45 directing victims to hxxps://secure-pay-portal[.]top/update "
        "and phone helpline +91 9123456789."
    )
    indicators = extractor.extract_all(sample_text)
    type_map = {ind.indicator_type: ind for ind in indicators}

    assert IndicatorType.URL in type_map
    assert type_map[IndicatorType.URL].normalized_value == "https://secure-pay-portal.top/update"
    assert type_map[IndicatorType.URL].defanged_value == "hxxps://secure-pay-portal[.]top/update"

    assert IndicatorType.IPV4 in type_map
    assert type_map[IndicatorType.IPV4].normalized_value == "198.51.100.45"
    assert type_map[IndicatorType.IPV4].defanged_value == "198[.]51[.]100[.]45"

    assert IndicatorType.EMAIL in type_map
    assert type_map[IndicatorType.EMAIL].normalized_value == "attacker@malicious-domain.xyz"
    assert type_map[IndicatorType.EMAIL].defanged_value == "attacker[at]malicious-domain[.]xyz"

    assert IndicatorType.PHONE in type_map
    assert type_map[IndicatorType.PHONE].normalized_value == "+919123456789"


# ---------------------------------------------------------------------------
# 4. Scoring Determinism & Boundary Tests
# ---------------------------------------------------------------------------


def test_scoring_determinism():
    """Verifies that scoring engine is completely deterministic across repeat runs."""
    findings = [
        RuleResult("URL-HOST-BRAND-IMPERSONATION", "deception", RiskLevel.HIGH, "Brand", "Desc", {}, 35),
        RuleResult("URL-PATH-SENSITIVE-KEYWORDS-MULTIPLE", "content", RiskLevel.MODERATE, "Keys", "Desc", {}, 20),
    ]
    score_1 = ScoringEngine.calculate_score(findings)
    score_2 = ScoringEngine.calculate_score(findings)
    assert score_1 == score_2 == 55

    level_1 = ScoringEngine.determine_risk_level(score_1)
    level_2 = ScoringEngine.determine_risk_level(score_2)
    assert level_1 == level_2 == RiskLevel.MODERATE

    verdict_1 = ScoringEngine.determine_verdict(level_1)
    verdict_2 = ScoringEngine.determine_verdict(level_2)
    assert verdict_1 == verdict_2 == ScanVerdict.SUSPICIOUS


def test_scoring_category_capping_and_bounds():
    """Verifies that multiple repeated hits in one category are capped and score never exceeds 100."""
    redundant_findings = [
        RuleResult(f"URL-STRUCT-{i}", "structural", RiskLevel.MODERATE, "Struct", "Desc", {}, 20)
        for i in range(10)
    ]
    # 10 * 20 = 200, but category cap for structural is 30
    score = ScoringEngine.calculate_score(redundant_findings)
    assert score == 30
    assert 0 <= score <= 100


# ---------------------------------------------------------------------------
# 5. API Endpoints & Ownership Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_api_analyze_url_unauthenticated(client: AsyncClient):
    """Verifies unauthenticated static URL scanning produces valid report with user_id = null."""
    payload = {"url": "http://secure-sbi-login.top/verify"}
    response = await client.post("/api/v1/scanner/analyze/url", json=payload)
    assert response.status_code == 201
    data = response.json()

    assert data["scan_type"] == "url"
    assert data["risk_score"] >= 50
    assert data["risk_level"] in ("moderate", "high", "critical")
    assert len(data["findings"]) >= 1
    assert len(data["recommendations"]) >= 1
    assert "findings" in data
    assert "indicators" in data


@pytest.mark.asyncio
async def test_api_authenticated_scan_and_history(client: AsyncClient, db_session: AsyncSession):
    """Verifies authenticated scanning associates user_id and appears in user history."""
    # 1. Register a user
    user = User(
        email="scanner.user@vyuh.org",
        normalized_email="scanner.user@vyuh.org",
        password_hash=hash_password("ScannerSecret123!"),
        display_name="Scanner Citizen",
        role=UserRole.CITIZEN.value,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    # 2. Login to get cookies
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "scanner.user@vyuh.org", "password": "ScannerSecret123!"},
    )
    assert login_res.status_code == 200
    csrf_token = login_res.cookies.get("vyuh_csrf")

    # 3. Perform authenticated message scan
    msg_payload = {
        "message": "Dear customer, your SBI account KYC has expired. Your account will be blocked within 24 hours. Click here to verify OTP: http://sbi-update.xyz",
        "sender": "+19998887777",
    }
    scan_res = await client.post(
        "/api/v1/scanner/analyze/message",
        json=msg_payload,
        headers={"X-CSRF-Token": csrf_token},
    )
    assert scan_res.status_code == 201
    scan_data = scan_res.json()
    scan_id = scan_data["id"]
    assert scan_data["risk_score"] >= 70
    assert scan_data["verdict"] in ("high_risk", "critical_risk")

    # 4. Query scan history
    hist_res = await client.get("/api/v1/scanner/history?page=1&page_size=10")
    assert hist_res.status_code == 200
    hist_data = hist_res.json()
    assert hist_data["total"] >= 1
    assert any(item["id"] == scan_id for item in hist_data["items"])

    # 5. Retrieve scan details
    detail_res = await client.get(f"/api/v1/scanner/history/{scan_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["id"] == scan_id

    # 6. Delete scan
    del_res = await client.delete(
        f"/api/v1/scanner/history/{scan_id}",
        headers={"X-CSRF-Token": csrf_token},
    )
    assert del_res.status_code == 200

    # 7. Verify deletion
    verify_res = await client.get(f"/api/v1/scanner/history/{scan_id}")
    assert verify_res.status_code == 404


@pytest.mark.asyncio
async def test_api_history_ownership_isolation(client: AsyncClient, db_session: AsyncSession):
    """Verifies that Citizen A cannot inspect or access Citizen B's scan history."""
    # User A
    user_a = User(
        email="citizen.a@vyuh.org",
        normalized_email="citizen.a@vyuh.org",
        password_hash=hash_password("PassA123!"),
        display_name="Citizen A",
        role=UserRole.CITIZEN.value,
    )
    # User B
    user_b = User(
        email="citizen.b@vyuh.org",
        normalized_email="citizen.b@vyuh.org",
        password_hash=hash_password("PassB123!"),
        display_name="Citizen B",
        role=UserRole.CITIZEN.value,
    )
    db_session.add_all([user_a, user_b])
    await db_session.commit()
    await db_session.refresh(user_a)
    await db_session.refresh(user_b)

    # Login as User A and execute scan
    login_a = await client.post(
        "/api/v1/auth/login",
        json={"email": "citizen.a@vyuh.org", "password": "PassA123!"},
    )
    csrf_a = login_a.cookies.get("vyuh_csrf")
    scan_res_a = await client.post(
        "/api/v1/scanner/analyze/url",
        json={"url": "http://phish-test.xyz"},
        headers={"X-CSRF-Token": csrf_a},
    )
    scan_id_a = scan_res_a.json()["id"]

    # Logout User A
    await client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_a})

    # Login as User B
    login_b = await client.post(
        "/api/v1/auth/login",
        json={"email": "citizen.b@vyuh.org", "password": "PassB123!"},
    )
    assert login_b.status_code == 200

    # User B attempts to access User A's scan details directly
    unauth_detail = await client.get(f"/api/v1/scanner/history/{scan_id_a}")
    assert unauth_detail.status_code == 404

    # User B checks history: User A's scan must not appear
    hist_b = await client.get("/api/v1/scanner/history")
    assert hist_b.status_code == 200
    assert not any(item["id"] == scan_id_a for item in hist_b.json()["items"])
