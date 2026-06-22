Break an approved Code Guardian plan into an **ordered task list**.

Target spec: the one I name, otherwise the most recently edited under `specs/`.

Preconditions:
- `plan.md` exists and is approved. If not, stop and point me to `/plan`.

Steps:
1. Read `specs/NNN-slug/plan.md` (and `spec.md` for the acceptance criteria).
2. Fill in `specs/NNN-slug/tasks.md` from `.specify/templates/tasks-template.md`.
3. Produce small, individually verifiable tasks (`T001`, `T002`, …). Each task:
   - names the file(s) it touches,
   - references the acceptance criterion / FR it satisfies (e.g. `(AC-1)`),
   - is **test-first** where practical (write the failing test before the code).
4. Mark independent tasks `[P]` (parallelizable); sequence the rest by real
   dependency.
5. End the list with the Constitution quality-gate checklist (ruff, mypy,
   pytest, docs/spec updated).
6. Do **not** implement yet — that's `/implement`.
