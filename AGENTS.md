# adr-cli — agent calling contract

`adr-cli` writes one decision into the canonical surfaces of an agents-home
pattern repo. It is a mechanical writer: it never decides whether a decision
deserves an ADR, never writes prose for you, and never calls a model. The
policy layer — when to record, what evidence to include — lives in the
canonical skill at `magitech-ai/agents-home/skills/adr-cli/`.

Read this file before scripting against the CLI.

## Install and entry points

```sh
uv tool install adr-cli      # console script: adr-cli
python -m adr_cli --help     # module entry point
```

The CLI is POSIX-only (it uses `fcntl.flock` to serialize concurrent writers).

## Input schema

One JSON object on stdin, or `--input FILE`. The object is closed: unknown
fields are an error. All required fields must be non-empty strings; `title`,
`status` and `date` must be single-line.

| Field | Required | Meaning |
|---|---|---|
| `title` | yes | Short decision title, used in the `# D-0NN — Title` heading |
| `status` | yes | Free text after `**Status:**`, e.g. `Accepted (2026-12-04)` |
| `date` | yes | Real calendar date `YYYY-MM-DD`; also sets the mirror's `generated.at` |
| `context` | yes | Why this decision came up |
| `decision` | yes | What was chosen |
| `why` | yes | Alternatives considered and why they lost |
| `revisit_when` | yes | The condition that reopens the decision |
| `consequences` | no | Added as a `## Consequences` section when present |
| `slug` | no | Lowercase hyphenated filename slug; derived from `title` if absent |

```sh
cat decision.json | adr-cli --repo /path/to/target --dry-run
cat decision.json | adr-cli --repo /path/to/target
```

`--repo` defaults to the current directory. `--dry-run` prints the exact
planned files (paths and content) as JSON and writes nothing.

## Output

Success is one JSON object on stdout; stdout stays pipe-clean. Errors are one
JSON object on stderr: `{"ok": false, "error": "..."}`.

```json
{
  "ok": true,
  "decision_id": "D-040",
  "dry_run": false,
  "files": ["docs/adr/0040-example.md", "docs/adr/README.md",
            "knowledge/decision-record/decisions/d-040-example.md"]
}
```

## Exit codes

| Code | Meaning |
|---:|---|
| `0` | Success, including a successful dry run |
| `1` | Target conflict, drift between ADRs and mirror, or a write/OS failure |
| `2` | Invalid JSON, invalid payload, or bad arguments |

## Determinism contract

- Same repo state + same payload → byte-identical planned files. No wall-clock
  timestamps: the mirror's `generated.at` comes from the supplied `date`.
- Numbering is the highest existing `D-0NN` heading plus one. If the ADR and
  mirror id sets disagree, the CLI fails closed (exit 1) instead of adding to a
  drifted repo.
- Writes are serialized per target repo by a lock in the system temp directory;
  the target repo gets no lock file. A conflict with an existing ADR or mirror
  fails closed rather than overwriting (the index is the only replaced file).
- If any surface fails, every already-written surface is restored or removed.

## Scope

- `adr-cli` writes `docs/adr/00NN-<slug>.md`, appends to `docs/adr/README.md`,
  and writes `knowledge/decision-record/decisions/d-NNN-<slug>.md`.
- It never edits `docs/DECISIONS.md` (retired by D-035) and never changes an
  existing ADR: amendments are a new decision that names the old one.
- The `check_decision_drift.py` gate in agents-home stays independent and
  authoritative. Run it after writing.
- This repo's test suite is red-green with 100% branch coverage.
  `scripts/check_counterfactuals.py` re-breaks eight pinned behaviors in a
  throwaway copy and confirms the suite goes red for each.

## Issues

Issues live in this repo's GitHub Issues (magitech-ai/adr-cli), used via `gh`.
