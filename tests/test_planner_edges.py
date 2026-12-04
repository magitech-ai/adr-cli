"""Planner branches that keep the canonical layout safe on unusual repos."""

from __future__ import annotations

from pathlib import Path

import pytest
from test_planner import PAYLOAD, make_repo

from adr_cli.model import Payload
from adr_cli.planner import DriftError, plan


def test_consequences_are_an_optional_section(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    payload = Payload(**{**PAYLOAD.__dict__, "consequences": "Slower builds."})

    adr = plan(repo, payload).files[0].content

    assert "## Consequences\n\nSlower builds.\n\n## Revisit when" in adr


def test_empty_repo_starts_at_d001(tmp_path: Path) -> None:
    planned = plan(tmp_path, PAYLOAD)
    assert planned.decision_id == "D-001"
    assert planned.files[1].content.startswith("- [0001-second-decision.md]")


def test_index_without_entries_gets_a_new_list(tmp_path: Path) -> None:
    (tmp_path / "docs" / "adr").mkdir(parents=True)
    (tmp_path / "knowledge" / "decision-record" / "decisions").mkdir(parents=True)
    (tmp_path / "docs" / "adr" / "README.md").write_text(
        "# Decisions\n\nNo entries yet.\n", encoding="utf-8"
    )

    index = plan(tmp_path, PAYLOAD).files[1].content

    assert index.endswith(
        "\n\n- [0001-second-decision.md](0001-second-decision.md) — Second decision\n"
    )


def test_missing_index_file_is_created(tmp_path: Path) -> None:
    planned = plan(tmp_path, PAYLOAD)
    assert planned.files[1].content.startswith("- [0001-second-decision.md]")


def test_custom_slug_is_used_verbatim(tmp_path: Path) -> None:
    payload = Payload(**{**PAYLOAD.__dict__, "slug": "my-choice"})
    assert plan(tmp_path, payload).files[0].path.name == "0001-my-choice.md"


def test_title_without_ascii_chars_gets_fallback_slug(tmp_path: Path) -> None:
    payload = Payload(**{**PAYLOAD.__dict__, "title": "决定"})
    assert plan(tmp_path, payload).files[0].path.name == "0001-decision.md"


def test_planner_rejects_invalid_slug_even_if_payload_was_hand_built(
    tmp_path: Path,
) -> None:
    payload = Payload(**{**PAYLOAD.__dict__, "slug": "Bad_Slug"})
    with pytest.raises(ValueError, match="invalid slug"):
        plan(tmp_path, payload)


def test_drift_between_adr_and_mirror_fails_closed(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    (repo / "knowledge" / "decision-record" / "decisions" / "d-001-first.md").unlink()

    with pytest.raises(DriftError, match="D-001"):
        plan(repo, PAYLOAD)


def test_ids_above_999_are_rejected(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    high = "D-999"
    (repo / "docs" / "adr" / "0999-high.md").write_text(
        f"# {high} — High\n", encoding="utf-8"
    )
    (repo / "knowledge" / "decision-record" / "decisions" / "d-999-high.md").write_text(
        '---\nx-magitech-decision-id: "D-999"\n---\n', encoding="utf-8"
    )

    with pytest.raises(DriftError, match="D-999"):
        plan(repo, PAYLOAD)
