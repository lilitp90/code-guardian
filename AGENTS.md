# Working on Code Guardian (for humans and AI agents)

This project uses **spec-driven development (SDD)**: the specification is the
source of truth and code is derived from it. This file is the agent-agnostic
entry point — it works in Cursor, Claude Code, Copilot, any other agent, or by
hand. (Cursor users also get the same steps as slash commands in
`.cursor/commands/`.)

## Start here

1. **Read the constitution:** `.specify/memory/constitution.md`. These
   principles are binding. The most load-bearing ones:
   - **Trivy is the engine; we orchestrate** — never reimplement scanning.
   - **Zero runtime Python dependencies** (stdlib-first); new deps need a
     written justification in the plan.
   - **Fail-soft per repository**; tolerant parsing.
   - **Stable contracts**: stdout = report, stderr = logs, exit codes are a CI
     gate, result-file `schema_version` changes deliberately.
   - **Done = ruff + mypy + pytest green**, with covering tests.

## The workflow

```
specify ─▶ clarify ─▶ plan ─▶ tasks ─▶ analyze ─▶ implement
```

For any non-trivial change, create a feature folder and work through the
artifacts rather than editing code directly:

```bash
.specify/scripts/new-feature.sh "short description of the feature"
# → specs/NNN-slug/{spec,plan,tasks}.md
```

- `spec.md` — WHAT & WHY only (behaviour, Given/When/Then acceptance criteria,
  testable requirements). Mark unknowns `[NEEDS CLARIFICATION: ...]`.
- `plan.md` — HOW: design, the **Constitution check** table, and the
  **alternatives considered** with trade-offs.
- `tasks.md` — ordered, test-first, individually verifiable units mapped back to
  the spec's acceptance criteria.

Templates live in `.specify/templates/`. The full process is described in
`specs/README.md`.

## Project map

```
src/code_guardian/
  cli.py            entry: args, wiring, exit codes
  orchestrator.py   bounded-concurrency fan-out + aggregation
  pipeline.py       per-repo flow (fail-soft): scan → parse → analyze → enrich
  models.py         the shared domain vocabulary (depend on this; it depends on nothing)
  logging_setup.py  stderr logging
  adapters/         the ONLY place with side effects (trivy, git, popularity registry + github)
  core/             pure logic, no I/O (parser, analyzer, depgraph)
  report/           output (stdout summary, JSON writer)
tests/              pytest; mocks the adapter boundary so it stays fast/hermetic
```

**Dependency rule:** `adapters/` may touch the outside world; `core/` must stay
pure; everything depends on `models.py`. Keep new I/O in an adapter.

## Quality gates (run before calling anything done)

```bash
ruff check .      # lint
mypy              # types (strict)
pytest            # tests
```

Then update the relevant `spec.md` Status and add any new decision/trade-off to
the decision ledger in `README.md`.

## House rules

- Don't add a runtime Python dependency without justifying it against the
  constitution in `plan.md`.
- Don't print logs to stdout (it's reserved for the report).
- Don't change the result-file schema or exit codes without bumping/​documenting.
- Don't commit unless asked.
