"""
Domain exceptions for Chronicles of the Unknown.

Hierarchy:
    WuxiaError
    ├── DomainError          — invalid state / business rule violations
    │   ├── InsufficientQiError
    │   ├── AgentNotFoundError
    │   ├── SectNotFoundError
    │   └── EventNotFoundError
    └── InfrastructureError  — external system failures
        └── StorytelllerError
"""


class WuxiaError(Exception):
    """Base exception for the Chronicles of the Unknown application."""


class DomainError(WuxiaError):
    """A domain invariant was violated."""


class PlayerNotFoundError(DomainError):
    """Player does not exist."""


class InsufficientQiError(DomainError):
    """Sect does not have enough Qi for the requested operation."""


class InsufficientMomentumError(DomainError):
    """Sect does not have enough Momentum for the requested action."""


class RequestIdempotencyConflictError(DomainError):
    """A request idempotency key was reused with a different mutation payload."""


class AgentNotFoundError(DomainError):
    """Agent does not exist within the sect."""


class SectNotFoundError(DomainError):
    """Sect does not exist."""


class EventNotFoundError(DomainError):
    """Event does not exist."""


class InfrastructureError(WuxiaError):
    """An external system call failed."""


class StorytellerError(InfrastructureError):
    """Azure OpenAI storytelling call failed."""
