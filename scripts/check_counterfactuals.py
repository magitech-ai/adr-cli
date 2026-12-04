#!/usr/bin/env python3
"""Reproducible counterfactual evidence for the adr-cli regression suite.

Each mutation deliberately breaks one pinned behavior in a throwaway copy of the
repo and asserts the suite fails. A mutation that stays green is a defect in the
tests, not a passing check.

Usage: uv run python scripts/check_counterfactuals.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

MUTATIONS: dict[str, tuple[str, str, str]] = {
    "numbering": (
        "src/adr_cli/planner.py",
        "number = max(adr_ids, default=0) + 1",
        "number = max(adr_ids, default=0)",
    ),
    "frontmatter-field": (
        "src/adr_cli/planner.py",
        'f"x-magitech-date: {_yaml(payload.date)}",',
        'f"x-magitech-removed: {_yaml(payload.date)}",',
    ),
    "index-entry": (
        "src/adr_cli/planner.py",
        '            return "".join(lines)',
        "            return existing",
    ),
    "rollback": (
        "src/adr_cli/writer.py",
        "            for path in created:\n"
        "                path.unlink(missing_ok=True)\n",
        "",
    ),
    "dry-run": ("src/adr_cli/cli.py", "        if args.dry_run:", "        if False:"),
    "drift-gate": (
        "src/adr_cli/planner.py",
        "    if adr_ids != mirror_ids:",
        "    if False:",
    ),
    "conflict": (
        "src/adr_cli/writer.py",
        "                    if not planned.replace:",
        "                    if False:",
    ),
    "date-validation": (
        "src/adr_cli/model.py",
        '            date.fromisoformat(values["date"])',
        "            None",
    ),
}


def main() -> None:
    sandbox = os.environ.get(
        "ADR_CLI_MUTATION_DIR", tempfile.mkdtemp(prefix="adr-cli-mutations-")
    )
    root = Path(sandbox)
    root.mkdir(parents=True, exist_ok=True)
    unexpected: list[str] = []
    for name, (relative, old, new) in MUTATIONS.items():
        target = root / name
        if target.exists():
            shutil.rmtree(target)
        target.mkdir()
        shutil.copytree(REPO / "src", target / "src")
        shutil.copytree(REPO / "tests", target / "tests")
        shutil.copy(REPO / "pyproject.toml", target / "pyproject.toml")

        path = target / relative
        text = path.read_text(encoding="utf-8")
        if old not in text:
            unexpected.append(f"{name}: mutation anchor not found")
            continue
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "--no-cov"],
            cwd=target,
            env={**os.environ, "PYTHONPATH": str(target / "src")},
            capture_output=True,
            text=True,
            check=False,
        )
        verdict = "red, expected" if result.returncode else "GREEN, DEFECT"
        print(f"{name}: exit {result.returncode} ({verdict})")
        if result.returncode == 0:
            unexpected.append(f"{name}: suite stayed green after mutation")

    if unexpected:
        raise SystemExit("\n".join(unexpected))
    print(f"All {len(MUTATIONS)} counterfactuals failed the suite as required.")


if __name__ == "__main__":
    main()
