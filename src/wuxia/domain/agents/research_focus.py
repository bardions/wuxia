"""Player-declared research focus values, independent of simulation outcomes."""

from enum import StrEnum


class ResearchFocus(StrEnum):
    ARCHIVE_RECORDS = "archive_records"
    NATURAL_OBSERVATION = "natural_observation"
    METHODS_AND_PRACTICE = "methods_and_practice"


RESEARCH_FOCUS_LABELS: dict[ResearchFocus, str] = {
    ResearchFocus.ARCHIVE_RECORDS: "Texts and records",
    ResearchFocus.NATURAL_OBSERVATION: "Natural observation",
    ResearchFocus.METHODS_AND_PRACTICE: "Methods and practice",
}


def parse_research_focus(value: object) -> ResearchFocus | None:
    if value is None:
        return None
    try:
        return ResearchFocus(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("Research focus is not a recognized code.") from exc
