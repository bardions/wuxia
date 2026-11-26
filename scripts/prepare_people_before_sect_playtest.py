"""Create fresh local playtest accounts with two reproducible founding casts."""

from __future__ import annotations

import argparse
import asyncio
import copy
import json
import os
import secrets
import uuid
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.application.auth_service import AuthService
from wuxia.core.config import settings
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.auth import UserORM
from wuxia.infrastructure.database.orm.sects import SectORM

DEFAULT_DATABASE_URL = "postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia"
DEFAULT_VARIANT_A_SEED = uuid.UUID("00000000-0000-0000-0000-000000000001")
DEFAULT_VARIANT_B_SEED = uuid.UUID("00000000-0000-0000-0000-000000000002")
DEFAULT_CREDENTIALS_PATH = Path("artifacts/people-before-sect-playtest-accounts.json")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database-url",
        default=os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL),
        help="Dedicated local playtest database URL (default: localhost:5433/wuxia).",
    )
    parser.add_argument("--participants-per-variant", type=int, default=4, choices=range(4, 7))
    parser.add_argument(
        "--cast-generation-version",
        type=int,
        choices=(1, 2),
        default=settings.founding_cast_version,
        help="Persisted cast generation to rehearse (defaults to the configured new-sect version).",
    )
    parser.add_argument("--variant-a-seed", type=uuid.UUID, default=DEFAULT_VARIANT_A_SEED)
    parser.add_argument("--variant-b-seed", type=uuid.UUID, default=DEFAULT_VARIANT_B_SEED)
    parser.add_argument("--credentials-file", type=Path, default=DEFAULT_CREDENTIALS_PATH)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the two cast manifests without connecting to PostgreSQL.",
    )
    parser.add_argument(
        "--confirm-empty-local-db",
        action="store_true",
        help="Allow account creation after verifying localhost:5433/wuxia has no users or sects.",
    )
    return parser.parse_args()


def validate_local_database_url(database_url: str) -> None:
    parsed = urlparse(database_url)
    if (
        parsed.hostname not in {"localhost", "127.0.0.1"}
        or parsed.port != 5433
        or parsed.path.strip("/") != "wuxia"
    ):
        raise ValueError("Refusing database URL; only localhost:5433/wuxia is allowed.")


def variant_manifest(
    label: str,
    seed: uuid.UUID,
    generation_version: int,
) -> tuple[dict[str, object], tuple[tuple[str, object, dict[str, object]], ...]]:
    roster = AuthService._compose_founder_roster(
        seed,
        generation_version=generation_version,
    )
    lead_name = roster[2][0]
    elder_name = roster[1][0]
    witness_name = roster[3][0]
    lead_profile = roster[2][2]
    manifest = {
        "label": label,
        "seed": str(seed),
        "cast_generation_version": generation_version,
        "names": [item[0] for item in roster],
        "lead_temperament": lead_profile["temperament"],
        "opening_scene": str(lead_profile["opening_scene"]).format(
            elder=elder_name,
            lead=lead_name,
            witness=witness_name,
        ),
    }
    return manifest, roster


def print_manifests(manifests: list[dict[str, object]]) -> None:
    for manifest in manifests:
        print(
            f"{manifest['label']} v{manifest['cast_generation_version']} seed={manifest['seed']} "
            f"lead={manifest['names'][2]} ({manifest['lead_temperament']})"
        )
        print(f"  cast: {', '.join(manifest['names'])}")
        print(f"  opening: {manifest['opening_scene']}")


async def create_accounts(
    args: argparse.Namespace, variants: list[tuple[dict[str, object], tuple]]
) -> None:
    validate_local_database_url(args.database_url)
    if not args.confirm_empty_local_db:
        raise ValueError(
            "Pass --confirm-empty-local-db after starting the dedicated local test database."
        )
    if args.credentials_file.exists():
        raise FileExistsError(f"Credentials file already exists: {args.credentials_file}")

    engine = create_async_engine(args.database_url, echo=False)
    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    credentials: list[dict[str, str]] = []
    temporary_credentials_path = args.credentials_file.with_suffix(
        args.credentials_file.suffix + ".tmp"
    )
    try:
        async with session_factory() as session:
            user_count = await session.scalar(select(func.count()).select_from(UserORM))
            sect_count = await session.scalar(select(func.count()).select_from(SectORM))
            if user_count or sect_count:
                raise ValueError(
                    "Refusing to seed a non-empty database; use a fresh isolated playtest database."
                )

            original_composer = AuthService._compose_founder_roster
            try:
                for manifest, roster in variants:
                    label = str(manifest["label"])
                    seed = uuid.UUID(str(manifest["seed"]))
                    AuthService._compose_founder_roster = staticmethod(
                        lambda _sect_id, fixed=roster, **_: fixed
                    )
                    for participant_index in range(1, args.participants_per_variant + 1):
                        suffix = uuid.uuid4().hex[:10]
                        email = f"pbs-{label.lower()}-{participant_index}-{suffix}@example.test"
                        username = f"pbs-{label.lower()}-{participant_index}-{suffix}"
                        password = secrets.token_urlsafe(18)
                        sect_name = f"PBS {label} {participant_index} {suffix}"
                        await AuthService(session).register(
                            email=email,
                            username=username,
                            password=password,
                            sect_name=sect_name,
                        )
                        sect = await session.scalar(
                            select(SectORM).where(SectORM.name == sect_name)
                        )
                        if sect is None:
                            raise RuntimeError(
                                f"Registration did not persist the expected sect for {username}."
                            )
                        agents = (
                            await session.scalars(
                                select(AgentORM).where(AgentORM.sect_id == sect.id)
                            )
                        ).all()
                        if len(agents) != 5:
                            raise RuntimeError(
                                f"Expected five founding characters "
                                f"for {username}; got {len(agents)}."
                            )
                        for agent in agents:
                            traits = copy.deepcopy(agent.traits or [])
                            if not traits or not isinstance(traits[0], dict):
                                raise RuntimeError(f"Founding profile is missing for {agent.name}.")
                            traits[0]["cast_seed"] = str(seed)
                            traits[0]["playtest_variant"] = label
                            agent.traits = traits
                        credentials.append(
                            {
                                "variant": label,
                                "email": email,
                                "username": username,
                                "password": password,
                                "sect_name": sect_name,
                                "cast_seed": str(seed),
                            }
                        )
            finally:
                AuthService._compose_founder_roster = staticmethod(original_composer)

            args.credentials_file.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(temporary_credentials_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as credential_file:
                json.dump(credentials, credential_file, indent=2)
                credential_file.write("\n")
            await session.commit()
        temporary_credentials_path.replace(args.credentials_file)
    except Exception:
        temporary_credentials_path.unlink(missing_ok=True)
        raise
    finally:
        await engine.dispose()

    os.chmod(args.credentials_file, 0o600)
    print(f"Created {len(credentials)} fresh playtest accounts across two variants.")
    print(f"Credentials saved with owner-only permissions: {args.credentials_file}")


async def main() -> None:
    args = parse_args()
    if args.variant_a_seed == args.variant_b_seed:
        raise ValueError("Variant A and B must use different seeds.")

    variants = [
        variant_manifest("A", args.variant_a_seed, args.cast_generation_version),
        variant_manifest("B", args.variant_b_seed, args.cast_generation_version),
    ]
    if (
        variants[0][0]["names"] == variants[1][0]["names"]
        or variants[0][0]["opening_scene"] == variants[1][0]["opening_scene"]
    ):
        raise ValueError("The selected seeds do not produce distinct names and opening scenes.")

    print_manifests([item[0] for item in variants])
    if not args.dry_run:
        await create_accounts(args, variants)


if __name__ == "__main__":
    asyncio.run(main())
