"""Pure planning seam: repo state + payload -> exact file contents."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from adr_cli.model import SLUG_RE, Payload

ADR_DIR = Path("docs/adr")
MIRROR_DIR = Path("knowledge/decision-record/decisions")
INDEX = ADR_DIR / "README.md"

_HEADING = re.compile(r"^# D-(\d{3})\b", re.MULTILINE)
_MIRROR_ID = re.compile(
    r'^x-magitech-decision-id:\s*"?D-(\d{3})"?\s*$', re.MULTILINE | re.IGNORECASE
)


class DriftError(Exception):
    """The target repo's ADRs and OKF mirror disagree; refuse to add to it."""


@dataclass(frozen=True)
class PlannedFile:
    path: Path
    content: str
    replace: bool = False


@dataclass(frozen=True)
class Plan:
    decision_id: str
    files: tuple[PlannedFile, ...]


def _ids(repo: Path, directory: Path, pattern: re.Pattern[str]) -> set[int]:
    root = repo / directory
    if not root.is_dir():
        return set()
    found: set[int] = set()
    for path in sorted(root.glob("*.md")):
        found.update(
            int(match) for match in pattern.findall(path.read_text(encoding="utf-8"))
        )
    return found


def _slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "decision"


def _yaml(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def _body(payload: Payload) -> str:
    parts = [
        payload.context,
        f"## Decision\n\n{payload.decision}",
        f"## Why\n\n{payload.why}",
    ]
    if payload.consequences is not None:
        parts.append(f"## Consequences\n\n{payload.consequences}")
    parts.append(f"## Revisit when\n\n{payload.revisit_when}")
    return "\n\n".join(parts) + "\n"


def _adr(decision_id: str, payload: Payload) -> str:
    header = f"# {decision_id} — {payload.title}\n\n**Status:** {payload.status}\n\n"
    return header + _body(payload)


def _index(existing: str, filename: str, title: str) -> str:
    entry = f"- [{filename}]({filename}) — {title}\n"
    lines = existing.splitlines(keepends=True)
    for position in range(len(lines) - 1, -1, -1):
        if lines[position].startswith("- ["):
            lines.insert(position + 1, entry)
            return "".join(lines)
    return existing.rstrip("\n") + "\n\n" + entry if existing.strip() else entry


def _mirror(decision_id: str, slug: str, payload: Payload, adr_filename: str) -> str:
    frontmatter = "\n".join(
        (
            "---",
            "type: Decision",
            f"title: {_yaml(f'{decision_id} — {payload.title}')}",
            f"description: {_yaml(f'Decision {decision_id}: {payload.title}')}",
            "resource: /references/decisions-adr.md",
            f"tags: [decision, {decision_id.lower()}, {slug}]",
            f'generated: {{ by: "tool:adr-cli", at: "{payload.date}T00:00:00Z" }}',
            "sources:",
            "  - id: decisions-adr",
            "    resource: /references/decisions-adr.md",
            "    title: Decision records (docs/adr/)",
            f"x-magitech-decision-id: {_yaml(decision_id)}",
            f"x-magitech-decision-status: {_yaml(payload.status)}",
            f"x-magitech-date: {_yaml(payload.date)}",
            f"x-magitech-revisit-when: {_yaml(payload.revisit_when)}",
            "verified: []",
            "---",
            "",
        )
    )
    footnote = (
        f"[^decisions-adr]: Decision record (docs/adr/{adr_filename}), {decision_id}\n"
    )
    return frontmatter + "\n" + _body(payload) + "\n" + footnote


def plan(repo: Path, payload: Payload) -> Plan:
    """Compute all three surfaces without touching the filesystem."""
    adr_ids = _ids(repo, ADR_DIR, _HEADING)
    mirror_ids = _ids(repo, MIRROR_DIR, _MIRROR_ID)
    if adr_ids != mirror_ids:
        adr_labels = sorted(f"D-{value:03d}" for value in adr_ids)
        mirror_labels = sorted(f"D-{value:03d}" for value in mirror_ids)
        raise DriftError(f"ADR ids {adr_labels} != mirror ids {mirror_labels}")

    number = max(adr_ids, default=0) + 1
    if number > 999:
        raise DriftError(
            " decision ids above D-999 are not supported by the drift gate"
        )
    decision_id = f"D-{number:03d}"
    slug = payload.slug or _slugify(payload.title)
    if not SLUG_RE.fullmatch(slug):
        raise ValueError(f"invalid slug: {slug!r}")
    filename = f"{number:04d}-{slug}.md"
    adr_filename = filename
    index_path = repo / INDEX
    existing = index_path.read_text(encoding="utf-8") if index_path.is_file() else ""

    return Plan(
        decision_id=decision_id,
        files=(
            PlannedFile(ADR_DIR / filename, _adr(decision_id, payload)),
            PlannedFile(INDEX, _index(existing, filename, payload.title), replace=True),
            PlannedFile(
                MIRROR_DIR / f"d-{number:03d}-{slug}.md",
                _mirror(decision_id, slug, payload, adr_filename),
            ),
        ),
    )
