import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from wuxia.api.v1.sects import SafeRetreatRequest
from wuxia.application.survival_retreat_service import respond_safe_retreat
from wuxia.core.api_errors import ApiError


def test_client_cannot_supply_preparation_or_difficulty():
    for key in ("preparation", "retreat_difficulty", "survival_value"):
        with pytest.raises(ValidationError):
            SafeRetreatRequest.model_validate({"responder_agent_id": str(uuid.uuid4()), key: 100})


@pytest.mark.asyncio
async def test_unknown_exposure_fails_privately_without_actor_or_flag_fallback():
    session = SimpleNamespace(scalar=AsyncMock(side_effect=[None, None, None]))
    with pytest.raises(ApiError) as exc:
        await respond_safe_retreat(
            session,
            player_id=uuid.uuid4(),
            sect_id=uuid.uuid4(),
            submission_id=uuid.uuid4(),
            exposure_id=uuid.uuid4(),
            responder_agent_id=uuid.uuid4(),
            idempotency_key="private",
        )
    assert exc.value.code == "EXPOSURE_NOT_FOUND"
    assert session.scalar.await_count == 3
