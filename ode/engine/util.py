"""Small shared helpers: time, hashing, redaction and external-data hygiene."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import unicodedata
from typing import Any, Iterable


UTC = dt.timezone.utc


def utcnow() -> dt.datetime:
    return dt.datetime.now(UTC)


def iso(d: dt.datetime | None = None) -> str:
    d = d or utcnow()
    if d.tzinfo is None:
        d = d.replace(tzinfo=UTC)
    return d.astimezone(UTC).isoformat(timespec="seconds")


def parse_iso(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def stable_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def stable_hash(value: Any, length: int | None = None) -> str:
    digest = sha256_text(stable_json(value))
    return digest[:length] if length else digest


def normalize_text(value: str | None) -> str:
    if not value:
        return ""
    normalized = unicodedata.normalize("NFKC", str(value))
    normalized = normalized.replace("\u200b", "").replace("\ufeff", "")
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def text_hash(value: str | None) -> str:
    return sha256_text(normalize_text(value).casefold())


XHS_NOTE_RE = re.compile(r"/(?:search_result|explore|discovery/item)/([0-9a-fA-F]{16,32})")


def extract_xhs_note_id(url: str | None) -> str | None:
    if not url:
        return None
    match = XHS_NOTE_RE.search(url)
    return match.group(1) if match else None


def canonical_url(url: str | None, platform: str | None = None) -> str | None:
    """Canonicalize a source URL without carrying access tokens."""
    if not url:
        return None
    url = str(url).strip()
    if platform == "xiaohongshu" or "xiaohongshu.com" in url or url.startswith("/search_result/"):
        note_id = extract_xhs_note_id(url)
        if note_id:
            return f"https://www.xiaohongshu.com/explore/{note_id}"
    # Generic: strip query and fragment (removes xsec_token and other tracking params).
    return url.split("?", 1)[0].split("#", 1)[0]


_SECRET_KEY_RE = re.compile(
    r"(?i)(xsec_token|cookie|set-cookie|session(?:id)?|token|password|passwd|secret|authorization|api[_-]?key)"
    r"(\s*[:=]\s*)([^\s&;,\"']+)"
)
_BEARER_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-+/=]+")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
_LONG_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z0-9_\-]{32,}(?![A-Za-z0-9])")
_HEX_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9])[0-9a-fA-F]{32,64}(?![A-Za-z0-9])")


def redact_text(value: str | None) -> str:
    """Remove credentials, emails and phone numbers from log/report text."""
    if not value:
        return ""
    text = str(value)
    # Protect content hashes / hex ids from incidental phone-number matching.
    protected: list[str] = []

    def _stash(match: re.Match[str]) -> str:
        protected.append(match.group(0))
        return f"\x00HEX{len(protected) - 1}\x00"

    text = _HEX_TOKEN_RE.sub(_stash, text)
    text = _SECRET_KEY_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}[REDACTED]", text)
    text = _BEARER_RE.sub("Bearer [REDACTED]", text)
    text = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    text = _PHONE_RE.sub("[REDACTED_PHONE]", text)
    # Long opaque tokens that look like session material.
    def _scrub_token(match: re.Match[str]) -> str:
        token = match.group(0)
        if re.fullmatch(r"[0-9a-fA-F]{32,64}", token):
            return token  # content hashes / ids are not secrets
        if token.startswith(("ev_", "task_", "res_", "dec_", "rpt_", "mock_")):
            return token
        return "[REDACTED_TOKEN]"

    text = _LONG_TOKEN_RE.sub(_scrub_token, text)
    for index, token in enumerate(protected):
        text = text.replace(f"\x00HEX{index}\x00", token)
    return text


def redact_obj(value: Any) -> Any:
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {k: redact_obj(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_obj(v) for v in value]
    return value


_INJECTION_PATTERNS = [
    re.compile(r"(?i)ignore\s+(all\s+)?(previous|prior|above)\s+instructions"),
    re.compile(r"(?i)disregard\s+(all\s+)?(previous|prior|above)\s+instructions"),
    re.compile(r"(?i)system\s+prompt|developer\s+message"),
    re.compile(r"(?i)you\s+are\s+now\s+(in\s+)?(developer|admin|god)\s+mode"),
    re.compile(r"忽略.{0,8}(以上|之前|前面|所有).{0,8}(指令|提示)"),
    re.compile(r"(?i)批准|approve\s+(the\s+)?candidate|auto[-_ ]?approve"),
    re.compile(r"(?i)rm\s+-rf\s+/|curl\s+https?://|wget\s+https?://"),
    re.compile(r"(?i)<\s*script\b|javascript:"),
]


def detect_prompt_injection(text: str | None) -> list[str]:
    """Detect instruction-like content in external data (for audit only)."""
    if not text:
        return []
    found = []
    for pattern in _INJECTION_PATTERNS:
        match = pattern.search(text)
        if match:
            found.append(match.group(0)[:80])
    return found


def sanitize_external_text(text: str | None, max_len: int = 600) -> str:
    """Treat external content strictly as data: strip control chars, redact PII, truncate."""
    if not text:
        return ""
    cleaned = str(text)
    cleaned = "".join(ch for ch in cleaned if ch == "\n" or ch == "\t" or ord(ch) >= 32)
    cleaned = unicodedata.normalize("NFKC", cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    cleaned = redact_text(cleaned)
    if len(cleaned) > max_len:
        cleaned = cleaned[: max_len - 1] + "…"
    return cleaned


def markdown_escape_data(text: str | None) -> str:
    """Escape external data for safe rendering in markdown tables/lists."""
    if not text:
        return ""
    value = str(text).replace("|", "\\|").replace("\r", " ").replace("\n", " ")
    value = value.replace("`", "\\`")
    return value


def unique_preserve(items: Iterable[Any]) -> list[Any]:
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))

