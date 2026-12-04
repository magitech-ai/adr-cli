"""Tests for the pure planning seam: same repo state + payload -> same bytes."""

from __future__ import annotations

from pathlib import Path

from adr_cli.model import Payload
from adr_cli.planner import plan

PAYLOAD = Payload(
    title="Second decision",
    status="Accepted (2026-12-03)",
    date="2026-12-03",
    context="Context text.",
    decision="Decision text.",
    why="Why text.",
    revisit_when="Revisit text.",
)

ADR_EXPECTED = """# D-002 — Second decision

**Status:** Accepted (2026-12-03)

Context text.

## Decision

Decision text.

## Why

Why text.

## Revisit when

Revisit text.
"""

MIRROR_EXPECTED = """---
type: Decision
title: "D-002 — Second decision"
description: "Decision D-002: Second decision"
resource: /references/decisions-adr.md
tags: [decision, d-002, second-decision]
generated: { by: "tool:adr-cli", at: "2026-12-03T00:00:00Z" }
sources:
  - id: decisions-adr
    resource: /references/decisions-adr.md
    title: Decision records (docs/adr/)
x-magitech-decision-id: "D-002"
x-magitech-decision-status: "Accepted (2026-12-03)"
x-magitech-date: "2026-12-03"
x-magitech-revisit-when: "Revisit text."
verified: []
---

Context text.

## Decision

Decision text.

## Why

Why text.

## Revisit when

Revisit text.

[^decisions-adr]: Decision record (docs/adr/0002-second-decision.md), D-002
"""


def make_repo(root: Path) -> Path:
    (root / "docs" / "adr").mkdir(parents=True)
    (root / "knowledge" / "decision-record" / "decisions").mkdir(parents=True)
    (root / "docs" / "adr" / "0001-first.md").write_text(
        "# D-001 — First decision\n\n**Status:** Accepted (2026-01-01)\n",
        encoding="utf-8",
    )
    (
        root / "knowledge" / "decision-record" / "decisions" / "d-001-first.md"
    ).write_text(
        '---\nx-magitech-decision-id: "D-001"\n---\n',
        encoding="utf-8",
    )
    (root / "docs" / "adr" / "README.md").write_text(
        "# Decisions (docs/adr/)\n\n## Index\n\n"
        "- [0001-first.md](0001-first.md) — First decision\n",
        encoding="utf-8",
    )
    return root


def test_plan_writes_three_canonical_surfaces(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)

    planned = plan(repo, PAYLOAD)

    assert planned.decision_id == "D-002"
    assert [file.path for file in planned.files] == [
        Path("docs/adr/0002-second-decision.md"),
        Path("docs/adr/README.md"),
        Path("knowledge/decision-record/decisions/d-002-second-decision.md"),
    ]
    assert planned.files[0].content == ADR_EXPECTED
    assert planned.files[1].content == (
        "# Decisions (docs/adr/)\n\n## Index\n\n"
        "- [0001-first.md](0001-first.md) — First decision\n"
        "- [0002-second-decision.md](0002-second-decision.md) — Second decision\n"
    )
    assert planned.files[2].content == MIRROR_EXPECTED


def test_plan_is_deterministic(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)

    assert plan(repo, PAYLOAD) == plan(repo, PAYLOAD)
