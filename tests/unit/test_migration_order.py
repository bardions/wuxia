from pathlib import Path


def test_initial_migration_creates_sects_before_daily_simulation_runs() -> None:
    migration_path = (
        Path(__file__).resolve().parents[2]
        / "alembic"
        / "versions"
        / "2026_09_02_0001_auth_and_simulation_pipeline.py"
    )
    text = migration_path.read_text()

    players_index = text.index('op.create_table(\n        "players"')
    sects_index = text.index('op.create_table(\n        "sects"')
    daily_runs_index = text.index('op.create_table(\n        "daily_simulation_runs"')

    assert players_index < sects_index < daily_runs_index
