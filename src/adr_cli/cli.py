"""Agent-facing CLI: JSON in, JSON status out, canonical files on disk."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TextIO

from adr_cli.model import Payload
from adr_cli.planner import DriftError, Plan, plan
from adr_cli.writer import ConflictError, write_plan


def _emit(result: dict[str, object], stream: TextIO | None = None) -> None:
    print(
        json.dumps(result, ensure_ascii=False),
        file=sys.stdout if stream is None else stream,
    )


def _error(message: str) -> None:
    _emit({"ok": False, "error": message}, sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="adr-cli",
        description="Write an ADR, its index entry and OKF mirror deterministically.",
        epilog=(
            "Input is one JSON object on stdin or --input FILE. "
            "See AGENTS.md in this repo for the full contract."
        ),
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=Path.cwd(),
        help="target repo for docs/adr and the knowledge bundle (default: cwd)",
    )
    parser.add_argument(
        "--input",
        type=Path,
        help="JSON payload file instead of stdin",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the exact planned files as JSON; write nothing",
    )
    parser.add_argument("--version", action="version", version="adr-cli 0.1.0")
    args = parser.parse_args(argv)

    try:
        raw = args.input.read_text(encoding="utf-8") if args.input else sys.stdin.read()
        payload = Payload.from_dict(json.loads(raw))
        repo = args.repo.resolve()
        planned: Plan = plan(repo, payload)
        if args.dry_run:
            _emit(
                {
                    "ok": True,
                    "decision_id": planned.decision_id,
                    "dry_run": True,
                    "files": [
                        {"path": str(item.path), "content": item.content}
                        for item in planned.files
                    ],
                }
            )
            return 0
        write_plan(repo, planned)
    except (json.JSONDecodeError, ValueError) as exc:
        _error(str(exc))
        return 2
    except (DriftError, ConflictError, OSError) as exc:
        _error(str(exc))
        return 1

    _emit(
        {
            "ok": True,
            "decision_id": planned.decision_id,
            "dry_run": False,
            "files": [str(item.path) for item in planned.files],
        }
    )
    return 0
