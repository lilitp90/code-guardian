**Implement** an approved Code Guardian feature from its task list.

Target spec: the one I name, otherwise the most recently edited under `specs/`.

Preconditions:
- `tasks.md` exists. Prefer running `/analyze` first; if it reported blockers,
  stop and surface them.

Steps:
1. Read `spec.md`, `plan.md`, `tasks.md`, and `.specify/memory/constitution.md`.
2. Work the tasks **in order** (respect dependencies; `[P]` tasks may be batched).
   Test-first where the task says so: write the failing test, then the code.
3. Honor the Constitution while coding:
   - keep external I/O inside `adapters/`; keep `core/` pure;
   - no new runtime Python dependency unless the plan justified it;
   - fail-soft per repo; tolerant parsing; stdout vs stderr; stable schema.
4. After each meaningful step, mark the task `[x]` in `tasks.md`.
5. Before declaring done, run the **quality gates** and make them green:
   `ruff check .`, `mypy`, `pytest`.
6. Update docs: set the spec Status to **Implemented**, and add any new
   decision/trade-off to the README decision ledger (Principle VIII).
7. Summarize what changed and the gate results. Do not commit unless I ask.
