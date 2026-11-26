"""Password hashing and JWT helpers for authentication."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from wuxia.core.config import settings


class TokenError(Exception):
    pass


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(raw: str) -> bytes:
    padding = "=" * (-len(raw) % 4)
    return base64.urlsafe_b64decode(raw + padding)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${_b64url_encode(salt)}${_b64url_encode(digest)}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, salt_part, digest_part = password_hash.split("$", maxsplit=2)
    except ValueError:
        return False
    if algorithm != "scrypt":
        return False
    salt = _b64url_decode(salt_part)
    expected = _b64url_decode(digest_part)
    actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return hmac.compare_digest(actual, expected)


def hash_refresh_token(token: str) -> str:
    # HMAC protects raw refresh tokens at rest while keeping deterministic lookup capability.
    digest = hmac.new(
        settings.secret_key.encode("utf-8"), token.encode("utf-8"), hashlib.sha256
    ).digest()
    return _b64url_encode(digest)


def hash_request_fingerprint(value: str, *, purpose: str) -> str:
    normalized = value.strip().lower()
    payload = f"{purpose}:{normalized}"
    digest = hmac.new(
        settings.secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
    ).digest()
    return _b64url_encode(digest)


def _sign(payload: dict[str, object]) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    header_encoded = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_encoded = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signed = f"{header_encoded}.{payload_encoded}"
    signature = hmac.new(
        settings.secret_key.encode("utf-8"), signed.encode("ascii"), hashlib.sha256
    ).digest()
    return f"{signed}.{_b64url_encode(signature)}"


def _verify(token: str) -> dict[str, object]:
    parts = token.split(".")
    if len(parts) != 3:
        raise TokenError("Malformed token")
    signed = f"{parts[0]}.{parts[1]}"
    expected_sig = hmac.new(
        settings.secret_key.encode("utf-8"), signed.encode("ascii"), hashlib.sha256
    ).digest()
    if not hmac.compare_digest(_b64url_encode(expected_sig), parts[2]):
        raise TokenError("Invalid signature")
    payload: object = json.loads(_b64url_decode(parts[1]).decode("utf-8"))
    if not isinstance(payload, dict):
        raise TokenError("Malformed token payload")
    exp = int(payload.get("exp", 0))
    now_ts = int(datetime.now(tz=UTC).timestamp())
    if exp <= now_ts:
        raise TokenError("Token expired")
    return payload


def issue_access_token(
    *, user_id: uuid.UUID, player_id: uuid.UUID, session_id: uuid.UUID, ttl_minutes: int
) -> tuple[str, str]:
    now = datetime.now(tz=UTC)
    jti = uuid.uuid4()
    payload: dict[str, object] = {
        "sub": str(user_id),
        "pid": str(player_id),
        "sid": str(session_id),
        "jti": str(jti),
        "iat": int(now.timestamp()),
        "nbf": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl_minutes)).timestamp()),
    }
    return _sign(payload), str(jti)


def issue_refresh_token(*, ttl_days: int) -> tuple[str, datetime]:
    token = secrets.token_urlsafe(48)
    expires_at = datetime.now(tz=UTC) + timedelta(days=ttl_days)
    return token, expires_at


def decode_access_token(token: str) -> dict[str, object]:
    return _verify(token)
