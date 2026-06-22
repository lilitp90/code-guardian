# Tasks: <FEATURE NAME>

> The plan broken into small, ordered, individually verifiable units. Prefer
> test-first. Mark independent tasks that can run in parallel with `[P]`.
> Each task names the file(s) it touches and the acceptance criterion / FR it
> serves so progress maps back to the spec.

- **Spec ID:** <NNN-short-slug>
- **Status:** Not started | In progress | Done

## Legend
- `[ ]` todo · `[x]` done
- `[P]` parallelizable (no dependency on a sibling task)
- `(AC-n / FR-n)` the spec item this task satisfies

## Tasks

- [ ] **T001** — <Write failing test for ...> · `tests/test_<x>.py` · (AC-1)
- [ ] **T002** — <Implement ... to pass T001> · `src/code_guardian/<x>.py` · (FR-1)
- [ ] **T003 [P]** — <Independent piece ...> · `src/.../<y>.py` · (FR-2)
- [ ] **T004** — <Wire into CLI / orchestrator> · `cli.py` · (AC-2)
- [ ] **T005** — <Update result-file schema + writer test> · `report/writer.py` · (FR-3)
- [ ] **T006** — <Docs: README decision ledger + spec/plan status> · `README.md`

## Definition of done (per Constitution quality gates)

- [ ] `ruff check .` clean
- [ ] `mypy` clean
- [ ] `pytest` green, new behaviour covered
- [ ] spec.md / plan.md status updated to reflect reality
- [ ] new decisions/trade-offs recorded in README
