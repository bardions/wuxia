"""Consistent API error contract and typed API exceptions."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(slots=True)
class ApiErrorPayload:
    code: str
    message: str
    status: int
    request_id: str
    details: dict[str, object] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "status": self.status,
                "request_id": self.request_id,
                "details": self.details,
                "timestamp": datetime.now(tz=UTC).isoformat(),
            }
        }


class ApiError(Exception):
    """Base API exception with stable code and HTTP status."""

    def __init__(
        self, *, code: str, message: str, status: int, details: dict[str, object] | None = None
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details or {}
