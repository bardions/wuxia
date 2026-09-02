from __future__ import annotations

import pytest

import wuxia.main as main_module


@pytest.mark.asyncio
async def test_healthz_returns_ok(client) -> None:
    response = await client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_readyz_returns_ready_when_db_available(client, monkeypatch) -> None:
    class _HealthySession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def execute(self, _query):
            return 1

    class _HealthySessionFactory:
        def __call__(self):
            return _HealthySession()

    monkeypatch.setattr(main_module, "AsyncSessionLocal", _HealthySessionFactory())

    response = await client.get("/readyz")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


@pytest.mark.asyncio
async def test_readyz_returns_503_when_db_unavailable(client, monkeypatch) -> None:
    class _BrokenSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def execute(self, _query):
            raise RuntimeError("db unavailable")

    class _BrokenSessionFactory:
        def __call__(self):
            return _BrokenSession()

    monkeypatch.setattr(main_module, "AsyncSessionLocal", _BrokenSessionFactory())

    response = await client.get("/readyz")

    assert response.status_code == 503
    assert response.json() == {"status": "not_ready"}
