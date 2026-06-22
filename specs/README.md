# Specifications

This folder holds one subfolder per feature, each containing the three
spec-driven-development artifacts. The specs are the **source of truth**; code
is derived from them.

## Layout

```
specs/
  NNN-short-slug/
    spec.md     # WHAT & WHY  — behaviour, acceptance criteria (no tech)
    plan.md     # HOW         — design, constitution check, trade-offs
    tasks.md    # STEPS       — ordered, testable units mapped to the spec
```

`NNN` is a zero-padded sequence number (`001`, `002`, …). Create a new feature
folder with:

```bash
.specify/scripts/new-feature.sh "warn on unpinned manifests"
```

(Pure bash, no dependencies. It picks the next number, slugifies the title, and
copies the templates from `.specify/templates/`.)

## The workflow

```
constitution ─▶ specify ─▶ clarify ─▶ plan ─▶ tasks ─▶ analyze ─▶ implement
   (once)        spec.md    spec.md   plan.md  tasks.md  (check)    code+tests
```

1. **Constitution** (`.specify/memory/constitution.md`) — the principles every
   feature must satisfy. Set once; amend deliberately.
2. **Specify** — write `spec.md`: behaviour and acceptance criteria only.
3. **Clarify** — resolve every `[NEEDS CLARIFICATION]` before planning.
4. **Plan** — write `plan.md`: the design, the Constitution check, and the
   trade-offs / alternatives considered.
5. **Tasks** — write `tasks.md`: small, ordered, test-first units.
6. **Analyze** — read-only consistency check (spec ↔ plan ↔ tasks ↔ constitution).
7. **Implement** — execute the tasks; keep ruff/mypy/pytest green; update docs.

In Cursor these are slash commands (`/specify`, `/clarify`, `/plan`, `/tasks`,
`/analyze`, `/implement`, `/constitution`) in `.cursor/commands/`. They are just
prompts — the workflow above works by hand, or with any other agent, too (see
`AGENTS.md`).

## Status vocabulary

Each `spec.md` carries a Status: **Draft → Clarified → Planned → Implemented**.

## Index

_The current tool (milestones 1–9) predates this process and is documented in
the root `README.md`; new work goes through the flow above._

The single entry below is a **worked example** that takes a feature through
spec → clarify → plan → tasks → analyze to demonstrate the workflow. It is a
**process demonstration only — the feature is intentionally not implemented**
(no code was written for it).

| ID | Feature | Status |
|----|---------|--------|
| 001 | GitLab popularity adapter | Planned (demonstration only — not implemented) |
