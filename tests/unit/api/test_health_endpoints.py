from __future__ import annotations

import pytest

import wuxia.main as main_module


@pytest.mark.asyncio
async def test_healthz_returns_ok(client) -> None:
    response = await client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_readyz_returns_ready_when_all_checks_pass(client, monkeypatch) -> None:
    async def _ok() -> tuple[bool, str]:
        return True, "ok"

    monkeypatch.setattr(main_module, "_check_database_ready", _ok)
    monkeypatch.setattr(main_module, "_check_migrations_current", _ok)
    monkeypatch.setattr(main_module, "_check_simulation_queue_healthy", _ok)
    monkeypatch.setattr(main_module, "_check_outbox_healthy", _ok)

    response = await client.get("/readyz")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ready"
    assert payload["checks"]["database"]["ok"] is True
    assert payload["checks"]["migrations"]["ok"] is True
    assert payload["checks"]["simulation_queue"]["ok"] is True
    assert payload["checks"]["outbox"]["ok"] is True


@pytest.mark.asyncio
async def test_readyz_returns_503_when_db_unavailable(client, monkeypatch) -> None:
    async def _db_unhealthy() -> tuple[bool, str]:
        return False, "database_unavailable: db unavailable"

    async def _healthy() -> tuple[bool, str]:
        return True, "ok"

    monkeypatch.setattr(main_module, "_check_database_ready", _db_unhealthy)
    monkeypatch.setattr(main_module, "_check_migrations_current", _healthy)
    monkeypatch.setattr(main_module, "_check_simulation_queue_healthy", _healthy)
    monkeypatch.setattr(main_module, "_check_outbox_healthy", _healthy)

    response = await client.get("/readyz")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["checks"]["database"]["ok"] is False


@pytest.mark.asyncio
async def test_readyz_returns_503_when_migrations_are_stale(client, monkeypatch) -> None:
    async def _migrations_stale() -> tuple[bool, str]:
        return False, "migration_out_of_date: head=abc123 current=def456"

    async def _healthy() -> tuple[bool, str]:
        return True, "ok"

    monkeypatch.setattr(main_module, "_check_database_ready", _healthy)
    monkeypatch.setattr(main_module, "_check_migrations_current", _migrations_stale)
    monkeypatch.setattr(main_module, "_check_simulation_queue_healthy", _healthy)
    monkeypatch.setattr(main_module, "_check_outbox_healthy", _healthy)

    response = await client.get("/readyz")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["checks"]["migrations"]["ok"] is False


@pytest.mark.asyncio
async def test_readyz_returns_503_when_queue_is_unhealthy(client, monkeypatch) -> None:
    async def _queue_unhealthy() -> tuple[bool, str]:
        return False, "stale_running_jobs=3"

    async def _healthy() -> tuple[bool, str]:
        return True, "ok"

    monkeypatch.setattr(main_module, "_check_database_ready", _healthy)
    monkeypatch.setattr(main_module, "_check_migrations_current", _healthy)
    monkeypatch.setattr(main_module, "_check_simulation_queue_healthy", _queue_unhealthy)
    monkeypatch.setattr(main_module, "_check_outbox_healthy", _healthy)

    response = await client.get("/readyz")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["checks"]["simulation_queue"]["ok"] is False


@pytest.mark.asyncio
async def test_readyz_returns_503_when_outbox_is_unhealthy(client, monkeypatch) -> None:
    async def _outbox_unhealthy() -> tuple[bool, str]:
        return False, "dead_letter_count_exceeded: observed=1 threshold=0"

    async def _healthy() -> tuple[bool, str]:
        return True, "ok"

    monkeypatch.setattr(main_module, "_check_database_ready", _healthy)
    monkeypatch.setattr(main_module, "_check_migrations_current", _healthy)
    monkeypatch.setattr(main_module, "_check_simulation_queue_healthy", _healthy)
    monkeypatch.setattr(main_module, "_check_outbox_healthy", _outbox_unhealthy)

    response = await client.get("/readyz")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["checks"]["outbox"]["ok"] is False
