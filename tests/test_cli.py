"""End-to-end tests at the CLI seam: stdin/file JSON in, exit code + files out."""

from __future__ import annotations

import json
import runpy
import subprocess
import sys
from pathlib import Path

import pytest
from test_planner import PAYLOAD, make_repo

from adr_cli.cli import main

SECOND = {**PAYLOAD.__dict__, "title": "Second decision"}


def input_file(root: Path, payload: dict[str, object]) -> Path:
    path = root / "payload.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_dry_run_prints_plan_without_writing(tmp_path: Path, capsys: object) -> None:
    repo = tmp_path / "repo"
    make_repo(repo)
    payload = input_file(tmp_path, SECOND)
    before = {path: path.read_bytes() for path in repo.rglob("*.md")}

    code = main(["--repo", str(repo), "--input", str(payload), "--dry-run"])

    out = capsys.readouterr().out  # type: ignore[attr-defined]
    assert code == 0
    assert json.loads(out)["dry_run"] is True
    assert len(json.loads(out)["files"]) == 3
    assert {path: path.read_bytes() for path in repo.rglob("*.md")} == before


def test_write_creates_all_three_surfaces(tmp_path: Path, capsys: object) -> None:
    repo = tmp_path / "repo"
    make_repo(repo)
    payload = input_file(tmp_path, SECOND)

    code = main(["--repo", str(repo), "--input", str(payload)])

    out = capsys.readouterr().out  # type: ignore[attr-defined]
    assert code == 0
    assert json.loads(out)["decision_id"] == "D-002"
    adr = repo / "docs" / "adr" / "0002-second-decision.md"
    mirror = (
        repo
        / "knowledge"
        / "decision-record"
        / "decisions"
        / "d-002-second-decision.md"
    )
    assert adr.read_text(encoding="utf-8").startswith("# D-002 — Second decision")
    assert 'x-magitech-decision-id: "D-002"' in mirror.read_text(encoding="utf-8")
    assert "- [0002-second-decision.md]" in (
        repo / "docs" / "adr" / "README.md"
    ).read_text(encoding="utf-8")


def test_second_write_uses_the_next_number(tmp_path: Path, capsys: object) -> None:
    repo = tmp_path / "repo"
    make_repo(repo)
    first = input_file(tmp_path, SECOND)
    main(["--repo", str(repo), "--input", str(first)])
    second = input_file(tmp_path, {**SECOND, "title": "Third decision"})

    code = main(["--repo", str(repo), "--input", str(second)])

    assert code == 0
    assert (repo / "docs" / "adr" / "0003-third-decision.md").is_file()


def test_invalid_json_exits_2(tmp_path: Path, capsys: object) -> None:
    repo = tmp_path / "repo"
    make_repo(repo)
    bad = tmp_path / "bad.json"
    bad.write_text("{", encoding="utf-8")

    code = main(["--repo", str(repo), "--input", str(bad)])

    assert code == 2
    assert json.loads(capsys.readouterr().err)["ok"] is False  # type: ignore[attr-defined]


def test_invalid_payload_exits_2(tmp_path: Path, capsys: object) -> None:
    repo = tmp_path / "repo"
    make_repo(repo)
    payload = input_file(
        tmp_path, {key: value for key, value in SECOND.items() if key != "why"}
    )

    code = main(["--repo", str(repo), "--input", str(payload)])

    assert code == 2
    assert "why" in capsys.readouterr().err  # type: ignore[attr-defined]


def test_existing_target_exits_1_without_touching_other_surfaces(
    tmp_path: Path, capsys: object
) -> None:
    repo = tmp_path / "repo"
    make_repo(repo)
    (repo / "docs" / "adr" / "0002-second-decision.md").write_text(
        "claimed", encoding="utf-8"
    )
    index_before = (repo / "docs" / "adr" / "README.md").read_bytes()
    payload = input_file(tmp_path, SECOND)

    code = main(["--repo", str(repo), "--input", str(payload)])

    assert code == 1
    assert (repo / "docs" / "adr" / "0002-second-decision.md").read_text() == "claimed"
    assert (repo / "docs" / "adr" / "README.md").read_bytes() == index_before


def test_drifted_repo_exits_1(tmp_path: Path, capsys: object) -> None:
    repo = tmp_path / "repo"
    make_repo(repo)
    (repo / "knowledge" / "decision-record" / "decisions" / "d-001-first.md").unlink()
    payload = input_file(tmp_path, SECOND)

    code = main(["--repo", str(repo), "--input", str(payload)])

    assert code == 1
    assert "D-001" in capsys.readouterr().err  # type: ignore[attr-defined]


def test_mirror_conflict_rolls_back_the_adr_and_index(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    make_repo(repo)
    (
        repo
        / "knowledge"
        / "decision-record"
        / "decisions"
        / "d-002-second-decision.md"
    ).write_text("claimed", encoding="utf-8")
    index_before = (repo / "docs" / "adr" / "README.md").read_bytes()
    payload = input_file(tmp_path, SECOND)

    code = main(["--repo", str(repo), "--input", str(payload)])

    assert code == 1
    assert not (repo / "docs" / "adr" / "0002-second-decision.md").exists()
    assert (repo / "docs" / "adr" / "README.md").read_bytes() == index_before


def test_partial_failure_rolls_back_every_surface(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "docs" / "adr").mkdir(parents=True)
    (repo / "docs" / "adr" / "README.md").write_text("# Decisions\n", encoding="utf-8")
    (repo / "docs" / "adr" / "0001-first.md").write_text(
        "# D-001 — First\n", encoding="utf-8"
    )
    decisions = repo / "knowledge" / "decision-record" / "decisions"
    decisions.mkdir(parents=True)
    (decisions / "d-001-first.md").write_text(
        '---\nx-magitech-decision-id: "D-001"\n---\n', encoding="utf-8"
    )
    decisions.chmod(0o500)
    index_before = (repo / "docs" / "adr" / "README.md").read_bytes()
    payload = input_file(tmp_path, SECOND)

    code = main(["--repo", str(repo), "--input", str(payload)])

    decisions.chmod(0o700)
    assert code == 1
    assert not (repo / "docs" / "adr" / "0002-second-decision.md").exists()
    assert (repo / "docs" / "adr" / "README.md").read_bytes() == index_before


def test_console_script_help_is_available() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "adr_cli", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "--dry-run" in result.stdout


def test_module_entry_point_exits_with_cli_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "argv", ["adr-cli", "--version"])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module("adr_cli", run_name="__main__")
    assert exc.value.code == 0
