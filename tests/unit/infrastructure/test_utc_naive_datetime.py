from datetime import UTC, datetime, timedelta, timezone

from sqlalchemy.dialects import postgresql

from wuxia.infrastructure.database.orm.types import UTCNaiveDateTime


def test_naive_values_are_bound_as_utc_instants() -> None:
    value = datetime(2026, 11, 19, 12, 0)
    bound = UTCNaiveDateTime().process_bind_param(value, postgresql.dialect())

    assert bound == value.replace(tzinfo=UTC)


def test_aware_values_are_normalized_to_utc_before_binding() -> None:
    offset = timezone(timedelta(hours=3))
    value = datetime(2026, 11, 19, 15, 0, tzinfo=offset)
    bound = UTCNaiveDateTime().process_bind_param(value, postgresql.dialect())

    assert bound == datetime(2026, 11, 19, 12, 0, tzinfo=UTC)


def test_database_values_are_returned_as_naive_utc() -> None:
    value = datetime(2026, 11, 19, 15, 0, tzinfo=timezone(timedelta(hours=3)))
    result = UTCNaiveDateTime().process_result_value(value, postgresql.dialect())

    assert result == datetime(2026, 11, 19, 12, 0)
    assert result is not None and result.tzinfo is None


def test_none_values_are_preserved() -> None:
    type_ = UTCNaiveDateTime()

    assert type_.process_bind_param(None, postgresql.dialect()) is None
    assert type_.process_result_value(None, postgresql.dialect()) is None
