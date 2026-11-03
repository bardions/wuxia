from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient

import wuxia.api.v1.sects as sects_api
from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.core.api_errors import ApiError
from wuxia.main import app


class _Auth:
    async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
        return None


class _Session:
    def __init__(self, owned_ids):
        self.owned_ids = owned_ids

    async def execute(self, _query):
        return SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: self.owned_ids))


class _SubmissionStore:
    def __init__(self):
        self.rows = {}
        self.calls = 0

    async def __call__(
        self,
        _session,
        *,
        player_id,
        sect_id,
        site_id,
        leader_agent_id,
        member_agent_ids,
        strategy,
        idempotency_key,
        request_hash,
    ):
        self.calls += 1
        key = (player_id, idempotency_key)
        if key not in self.rows:
            self.rows[key] = SimpleNamespace(
                id=uuid.uuid4(),
                site_id=site_id,
                sect_id=sect_id,
                leader_agent_id=leader_agent_id,
                member_agent_ids=[str(value) for value in member_agent_ids],
                strategy=strategy,
                request_hash=request_hash,
                status="submitted",
                resolution_status="pending",
                submitted_at=datetime.now(UTC),
            )
        return self.rows[key]


async def _visible_site(_session, *, sect_id, site_id):
    return SimpleNamespace(
        id=site_id,
        origin_sect_id=sect_id,
        visibility_scope="private",
        lifecycle_state="ruined",
    )


async def _client(monkeypatch, *, owned_ids, deny=False):
    monkeypatch.setattr(sects_api.settings, "alpha_history_layer_enabled", True)
    player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    site_id = uuid.uuid4()
    leader_id = uuid.uuid4()
    member_id = uuid.uuid4()
    repository = _SubmissionStore()

    async def principal():
        return Principal(
            user_id=uuid.uuid4(), player_id=player_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    class AuthDenied:
        async def ensure_sect_owner(self, *, player_id, sect_id):
            raise ApiError(code="AUTH_FORBIDDEN", message="not owner", status=403)

    monkeypatch.setattr(sects_api, "get_visible_site_for_sect", _visible_site)
    monkeypatch.setattr(sects_api, "record_expedition_submission", repository)
    app.dependency_overrides[dependencies.get_current_principal] = principal
    app.dependency_overrides[dependencies.get_session] = lambda: _Session(owned_ids)
    app.dependency_overrides[dependencies.get_auth_service] = AuthDenied if deny else _Auth
    client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
    return client, repository, player_id, sect_id, site_id, leader_id, member_id


@pytest.mark.asyncio
async def test_submission_returns_pending_receipt_and_exact_replay(monkeypatch):
    leader_id, member_id = uuid.uuid4(), uuid.uuid4()
    client, repo, _player, sect, site, _leader_unused, _member_unused = await _client(
        monkeypatch, owned_ids=[leader_id, member_id]
    )
    try:
        body = {
            "leader_agent_id": str(leader_id),
            "member_agent_ids": [str(leader_id), str(member_id)],
            "strategy": "grouped",
        }
        path = f"/api/v1/sects/{sect}/historical-sites/{site}/expeditions"
        first = await client.post(path, json=body, headers={"Idempotency-Key": "expedition-1"})
        replay = await client.post(path, json=body, headers={"Idempotency-Key": "expedition-1"})
        assert first.status_code == 202
        assert first.json()["status"] == "submitted"
        assert first.json()["resolution_status"] == "pending"
        assert first.json()["member_agent_ids"] == [str(leader_id), str(member_id)]
        assert replay.json()["id"] == first.json()["id"]
        assert repo.calls == 2
    finally:
        await client.aclose()
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_reusing_key_for_changed_inputs_returns_conflict(monkeypatch):
    leader_id, member_id, other_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    client, _repo, _player, sect, site, _leader_unused, _member_unused = await _client(
        monkeypatch, owned_ids=[leader_id, member_id, other_id]
    )
    path = f"/api/v1/sects/{sect}/historical-sites/{site}/expeditions"
    try:
        first_body = {
            "leader_agent_id": str(leader_id),
            "member_agent_ids": [str(leader_id), str(member_id)],
            "strategy": "split",
        }
        changed_body = {
            "leader_agent_id": str(leader_id),
            "member_agent_ids": [str(leader_id), str(other_id)],
            "strategy": "split",
        }
        first = await client.post(path, json=first_body, headers={"Idempotency-Key": "same-key"})
        assert first.status_code == 202, first.text
        response = await client.post(
            path, json=changed_body, headers={"Idempotency-Key": "same-key"}
        )
        assert response.status_code == 409
    finally:
        await client.aclose()
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_foreign_or_invalid_roster_is_rejected_before_persistence(monkeypatch):
    leader_id, member_id = uuid.uuid4(), uuid.uuid4()
    client, repo, _player, sect, site, _leader_unused, _member_unused = await _client(
        monkeypatch, owned_ids=[leader_id]
    )
    path = f"/api/v1/sects/{sect}/historical-sites/{site}/expeditions"
    try:
        body = {
            "leader_agent_id": str(leader_id),
            "member_agent_ids": [str(leader_id), str(member_id)],
            "strategy": "grouped",
        }
        response = await client.post(path, json=body, headers={"Idempotency-Key": "foreign-member"})
        assert response.status_code == 403
        assert repo.calls == 0

        duplicate_body = {
            "leader_agent_id": str(leader_id),
            "member_agent_ids": [str(leader_id), str(leader_id)],
            "strategy": "grouped",
        }
        duplicate_response = await client.post(
            path, json=duplicate_body, headers={"Idempotency-Key": "duplicate-member"}
        )
        assert duplicate_response.status_code == 422
        assert repo.calls == 0
    finally:
        await client.aclose()
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_non_owner_cannot_submit_before_site_lookup(monkeypatch):
    leader_id = uuid.uuid4()
    client, repo, _player, sect, site, _leader_unused, _member_unused = await _client(
        monkeypatch, owned_ids=[leader_id], deny=True
    )

    async def unexpected_site_lookup(*_args, **_kwargs):
        raise AssertionError("owner check must precede site lookup")

    monkeypatch.setattr(sects_api, "get_visible_site_for_sect", unexpected_site_lookup)
    try:
        response = await client.post(
            f"/api/v1/sects/{sect}/historical-sites/{site}/expeditions",
            json={
                "leader_agent_id": str(leader_id),
                "member_agent_ids": [str(leader_id)],
                "strategy": "split",
            },
            headers={"Idempotency-Key": "not-owner"},
        )
        assert response.status_code == 403
        assert repo.calls == 0
    finally:
        await client.aclose()
        app.dependency_overrides.clear()
