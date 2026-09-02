"""
Infrastructure layer.

Contains all I/O implementations:
  database/   — SQLAlchemy ORM models, session factory, repository implementations
  ai/         — Azure OpenAI client (storytelling only)

Nothing in the domain layer may import from here.
"""
