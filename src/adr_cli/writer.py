"""All-or-nothing writes for a planned decision, serialized per target repo."""

from __future__ import annotations

import fcntl
import hashlib
import os
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from adr_cli.planner import Plan


class ConflictError(Exception):
    """A surface the plan expected to create is already occupied."""


@contextmanager
def _repo_lock(repo: Path) -> Iterator[None]:
    """Serialize concurrent writers without leaving files in the target repo."""
    key = hashlib.sha256(str(repo).encode("utf-8")).hexdigest()[:16]
    lock = Path(tempfile.gettempdir()) / f"adr-cli-{key}.lock"
    with lock.open("a+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def write_plan(repo: Path, plan: Plan) -> None:
    """Write every planned surface, or restore the repo to its prior state."""
    with _repo_lock(repo):
        created: list[Path] = []
        originals: dict[Path, bytes] = {}
        temporary: list[Path] = []
        try:
            for planned in plan.files:
                target = repo / planned.path
                if target.exists():
                    if not planned.replace:
                        raise ConflictError(f"target already exists: {planned.path}")
                    originals[target] = target.read_bytes()
                else:
                    created.append(target)
                target.parent.mkdir(parents=True, exist_ok=True)
                tmp = target.with_name(f".{target.name}.adr-cli.tmp")
                temporary.append(tmp)
                tmp.write_text(planned.content, encoding="utf-8")
                os.replace(tmp, target)
        except (OSError, ConflictError):
            for tmp in temporary:
                tmp.unlink(missing_ok=True)
            for path in created:
                path.unlink(missing_ok=True)
            for path, data in originals.items():
                path.write_bytes(data)
            raise
