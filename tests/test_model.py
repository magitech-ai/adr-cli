"""Tests for the input contract: every field must be explicit and well-formed."""

from __future__ import annotations

import pytest

from adr_cli.model import Payload

BASE = {
    "title": "Second decision",
    "status": "Accepted (2026-12-03)",
    "date": "2026-12-03",
    "context": "Context text.",
    "decision": "Decision text.",
    "why": "Why text.",
    "revisit_when": "Revisit text.",
}


def test_from_dict_accepts_required_fields() -> None:
    assert Payload.from_dict(BASE) == Payload(**BASE)


def test_from_dict_accepts_optional_fields() -> None:
    payload = Payload.from_dict(
        {**BASE, "consequences": "Slower builds.", "slug": "custom-slug"}
    )
    assert payload.consequences == "Slower builds."
    assert payload.slug == "custom-slug"


@pytest.mark.parametrize("field", list(BASE))
def test_from_dict_rejects_missing_field(field: str) -> None:
    with pytest.raises(ValueError, match=field):
        Payload.from_dict({key: value for key, value in BASE.items() if key != field})


@pytest.mark.parametrize("field", list(BASE))
def test_from_dict_rejects_empty_field(field: str) -> None:
    with pytest.raises(ValueError, match=field):
        Payload.from_dict({**BASE, field: "   "})


@pytest.mark.parametrize("field", ("title", "status", "date"))
def test_from_dict_rejects_multiline_single_line_fields(field: str) -> None:
    with pytest.raises(ValueError, match=field):
        Payload.from_dict({**BASE, field: "one\ntwo"})


def test_from_dict_rejects_non_iso_date() -> None:
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        Payload.from_dict({**BASE, "date": "today"})


def test_from_dict_rejects_impossible_calendar_date() -> None:
    with pytest.raises(ValueError, match="real calendar date"):
        Payload.from_dict({**BASE, "date": "2026-13-01"})


def test_from_dict_rejects_non_object_input() -> None:
    with pytest.raises(ValueError, match="JSON object"):
        Payload.from_dict(["not", "an", "object"])


def test_from_dict_rejects_non_string_value() -> None:
    with pytest.raises(ValueError, match="title"):
        Payload.from_dict({**BASE, "title": 42})


def test_from_dict_rejects_unknown_field() -> None:
    with pytest.raises(ValueError, match="unexpected"):
        Payload.from_dict({**BASE, "extra": "nope"})


def test_from_dict_rejects_bad_optional_slug() -> None:
    with pytest.raises(ValueError, match="slug"):
        Payload.from_dict({**BASE, "slug": "Bad_Slug"})


def test_from_dict_rejects_bad_optional_consequences() -> None:
    with pytest.raises(ValueError, match="consequences"):
        Payload.from_dict({**BASE, "consequences": "  "})
