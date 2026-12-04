"""Payload contract. The caller owns every word; the CLI invents no prose."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

REQUIRED = ("title", "status", "date", "context", "decision", "why", "revisit_when")
OPTIONAL = ("consequences", "slug")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class Payload:
    """Explicit content for one decision.

    Every narrative field is supplied by the agent or human. The CLI only
    arranges it into the canonical surfaces; it never summarises or generates.
    """

    title: str
    status: str
    date: str
    context: str
    decision: str
    why: str
    revisit_when: str
    consequences: str | None = None
    slug: str | None = None

    @classmethod
    def from_dict(cls, data: object) -> Payload:
        """Validate a closed JSON object and build a payload."""
        if not isinstance(data, dict):
            raise ValueError("input must be a JSON object")
        unknown = set(data) - set(REQUIRED) - set(OPTIONAL)
        if unknown:
            raise ValueError(f"unexpected field(s): {', '.join(sorted(unknown))}")

        values: dict[str, str] = {}
        for field in REQUIRED:
            if field not in data:
                raise ValueError(f"missing required field: {field}")
            value = data[field]
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
            if field in ("title", "status", "date") and "\n" in value:
                raise ValueError(f"{field} must be a single line")
            values[field] = value

        if not _DATE_RE.fullmatch(values["date"]):
            raise ValueError("date must use YYYY-MM-DD")
        try:
            date.fromisoformat(values["date"])
        except ValueError:
            raise ValueError("date must be a real calendar date") from None

        consequences = data.get("consequences")
        if consequences is not None and (
            not isinstance(consequences, str) or not consequences.strip()
        ):
            raise ValueError("consequences must be a non-empty string")
        slug = data.get("slug")
        if slug is not None and (
            not isinstance(slug, str) or not SLUG_RE.fullmatch(slug)
        ):
            raise ValueError("slug must be lowercase words joined by hyphens")

        return cls(**values, consequences=consequences, slug=slug)
