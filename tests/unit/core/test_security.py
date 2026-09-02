import uuid

from wuxia.core.security import (
    decode_access_token,
    hash_password,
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
