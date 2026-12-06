<p align="center">
  <picture>
    <source
      media="(prefers-color-scheme: dark)"
      srcset="https://raw.githubusercontent.com/magitech-ai/.github/main/brand/collateral/readme-banner-dark.svg"
    />
    <source
      media="(prefers-color-scheme: light)"
      srcset="https://raw.githubusercontent.com/magitech-ai/.github/main/brand/collateral/readme-banner-light.svg"
    />
    <img
      alt="Magitech"
      src="https://raw.githubusercontent.com/magitech-ai/.github/main/brand/collateral/readme-banner-light.svg"
      width="100%"
    />
  </picture>
</p>

# adr-cli

A deterministic, agent-facing CLI that writes a decision into the three surfaces
that must stay in sync: `docs/adr/00NN-<slug>.md`, its index entry in
`docs/adr/README.md`, and the matching concept file in
`knowledge/decision-record/decisions/`. Built for agents that need the mechanics
of an ADR without inventing its rationale.

**Status:** 0.1.0, early release. The input object is closed and the writer fails
closed on drift; the full contract is in `AGENTS.md`.

## Install

From PyPI:

```sh
uv tool install adr-cli
```

Or run without installing (pin a release with `adr-cli@0.1.0`):

```sh
uvx adr-cli --help
```

A `vX.Y.Z` tag runs the release workflow, which builds the sdist and wheel and
publishes them to PyPI through trusted publishing — no API token in the
repository.

## Quick start

From a target repo that has `docs/adr/` and `knowledge/decision-record/`, feed
one JSON object on stdin. Preview the exact writes first:

```sh
cat decision.json | adr-cli --repo . --dry-run
```

Then write them:

```sh
cat decision.json | adr-cli --repo .
```

`--repo` defaults to the current directory. `--dry-run` prints the planned files
as JSON and writes nothing. See [Usage](#usage) for the payload and output shape,
and `AGENTS.md` for the complete contract.

## What you get

- **Three coordinated writes.** ADR, index entry and OKF mirror land together or
  not at all; numbering and frontmatter cannot drift by hand.
- **A mechanical writer.** It never decides whether a decision deserves an ADR
  and never invents rationale — the agent or human supplies the content.
- **Deterministic output.** Same repo state plus same payload produces
  byte-identical planned files; the mirror's timestamp comes from your `date`.
- **Fail-closed conflict handling.** A conflict or a drifted mirror stops the
  write instead of overwriting, and a partial failure is rolled back.
- **A separation of concerns.** The CLI owns mechanics; the canonical
  `adr-cli` skill owns "when to record" and "what content is required".

## Usage

Input is one JSON object on stdin, or `--input FILE`. Unknown fields are an
error; all required fields are non-empty strings, and `title`, `status` and
`date` are single-line. `date` is a real `YYYY-MM-DD` calendar date.

| Field | Required | Meaning |
|---|---|---|
| `title` | yes | Short decision title, used as the `# D-0NN — Title` heading |
| `status` | yes | Free text after `**Status:**`, e.g. `Accepted (2026-12-05)` |
| `date` | yes | Decision date; also sets the mirror's `generated.at` |
| `context` | yes | Why this decision came up |
| `decision` | yes | What was chosen |
| `why` | yes | Alternatives considered and why they lost |
| `revisit_when` | yes | The condition that reopens the decision |
| `consequences` | no | Added as a `## Consequences` section when present |
| `slug` | no | Lowercase hyphenated filename; derived from `title` if absent |

Success is one JSON object on stdout, which stays pipe-clean; errors are one
JSON object on stderr:

```json
{
  "ok": true,
  "decision_id": "D-040",
  "dry_run": false,
  "files": ["docs/adr/0040-example.md", "docs/adr/README.md",
            "knowledge/decision-record/decisions/d-040-example.md"]
}
```

| Exit code | Meaning |
|---:|---|
| `0` | Success, including a successful dry run |
| `1` | Target conflict, ADR/mirror drift, or a write/OS failure |
| `2` | Invalid JSON, invalid payload, or bad arguments |

## Boundaries

- POSIX only: concurrent writers are serialized with `fcntl.flock`.
- Writes `docs/adr/00NN-<slug>.md`, the index and the OKF mirror; never edits
  `docs/DECISIONS.md` (retired by D-035) and never changes an existing ADR —
  amendments are a new decision that names the old one.
- No model calls and no prose generation. Policy about *when* to write an ADR
  lives in the canonical skill, not here.
- The `check_decision_drift.py` gate in agents-home remains independent and
  authoritative; run it after writing.

## Documentation

- [`AGENTS.md`](AGENTS.md) — input schema, output contract, determinism rules
  and exit codes; read it before scripting against the CLI.
- [Canonical skill](https://github.com/magitech-ai/agents-home/tree/main/skills/adr-cli) —
  when to record a decision and what content is required.
- [Drift gate](https://github.com/magitech-ai/agents-home/blob/main/scripts/check_decision_drift.py) —
  authoritative check after a write.
- [Issues](https://github.com/magitech-ai/adr-cli/issues) — bugs and requests.

## Development

From the repository root:

```sh
uv sync --dev
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run mypy .
uv run python scripts/check_counterfactuals.py
```

Coverage is enforced at 100% with branch coverage. Tests are red-green; the
counterfactual script re-breaks eight pinned behaviors in throwaway copies and
confirms the suite goes red for each.

## Contributing

Issues live in this repo's GitHub Issues (magitech-ai/adr-cli), used via `gh`.
Changes must pass the full gate above; a fix verified only by green tests is not
verified. Use the canonical skill for decision-policy questions, not this CLI.

## License

[MIT](LICENSE)
