# adr-cli

A deterministic, agent-facing CLI that writes an ADR and the surfaces that must
stay in sync with it: `docs/adr/00NN-<slug>.md`, the index entry in
`docs/adr/README.md`, and the matching concept file in
`knowledge/decision-record/decisions/`.

The CLI is a mechanical writer. It does **not** decide whether a decision
deserves an ADR and it does not invent rationale — the agent or human supplies
the content. See `AGENTS.md` for the machine contract and the canonical skill in
`magitech-ai/agents-home` at `skills/adr-cli/` for the policy layer.

## Install

From PyPI:

```sh
uv tool install adr-cli
```

Or run without installing: `uvx adr-cli --help`. A tag of the form `vX.Y.Z`
runs the release workflow, which builds the sdist/wheel and publishes them to
PyPI through trusted publishing (no API token in the repository).

## Use

```sh
cat decision.json | adr-cli --repo /path/to/target --dry-run
cat decision.json | adr-cli --repo /path/to/target
```

The input is one JSON object on stdin (or `--input FILE`). See `AGENTS.md` for
the schema and exit codes. `--dry-run` prints the exact planned files and
writes nothing.

## Why a CLI

An ADR in this pattern is three coordinated writes plus a hard drift gate. Doing
that by hand is where numbering, index entries and OKF frontmatter drift. The
CLI owns the mechanics; the skill owns "when to record a decision" and "what
content is required". The existing `check_decision_drift.py` gate stays
independent and authoritative — this tool never replaces it.

## Development

```sh
uv sync --dev
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run mypy .
```

Coverage is enforced at 100% with branch coverage. Tests are red-green;
`uv run python scripts/check_counterfactuals.py` re-breaks eight pinned
behaviors in throwaway copies and confirms the suite goes red for each.
