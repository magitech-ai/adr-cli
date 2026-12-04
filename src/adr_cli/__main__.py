"""Allow ``python -m adr_cli`` as well as the console script."""

from __future__ import annotations

from adr_cli.cli import main

raise SystemExit(main())
