import hashlib
import hmac
import json
import uuid

import pytest

from wuxia.core.config import settings
from wuxia.core.security import (
    TokenError,
    _b64url_encode,
    decode_access_token,
    hash_password,
    hash_request_fingerprint,
    issue_access_token,
    verify_password,
)


def test_hash_password_round_trip() -> None:
    password = "correct horse battery staple"
    hashed = hash_password(password)

    assert hashed.startswith("scrypt$")
    assert verify_password(password, hashed)
    assert not verify_password("wrong", hashed)


def test_access_token_round_trip() -> None:
    user_id = uuid.uuid4()
    player_id = uuid.uuid4()
    session_id = uuid.uuid4()

    token, jti = issue_access_token(
        user_id=user_id,
        player_id=player_id,
        session_id=session_id,
        ttl_minutes=5,
    )
    payload = decode_access_token(token)

    assert payload["sub"] == str(user_id)
    assert payload["pid"] == str(player_id)
    assert payload["sid"] == str(session_id)
    assert payload["jti"] == jti


@pytest.mark.parametrize("payload", [[], None, "invalid", 1])
def test_access_token_rejects_non_object_payload(payload: object) -> None:
    encoded_payload = _b64url_encode(json.dumps(payload).encode())
    signed = f"header.{encoded_payload}"
    signature = hmac.new(
        settings.secret_key.encode(), signed.encode(), hashlib.sha256
    ).digest()
    with pytest.raises(TokenError, match="Malformed token payload"):
        decode_access_token(f"{signed}.{_b64url_encode(signature)}")


def test_request_fingerprint_hash_is_deterministic() -> None:
    first = hash_request_fingerprint("198.51.100.8", purpose="auth_ip")
    second = hash_request_fingerprint("198.51.100.8", purpose="auth_ip")

    assert first == second


def test_request_fingerprint_hash_is_purpose_scoped() -> None:
    ip_hash = hash_request_fingerprint("same-input", purpose="auth_ip")
    user_agent_hash = hash_request_fingerprint("same-input", purpose="auth_user_agent")

    assert ip_hash != user_agent_hash
