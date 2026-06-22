**Analyze** a Code Guardian feature for consistency before implementing.
Read-only — do not change code or specs; produce a findings report.

Target spec: the one I name, otherwise the most recently edited under `specs/`.

Steps:
1. Read `spec.md`, `plan.md`, `tasks.md` in `specs/NNN-slug/`, plus
   `.specify/memory/constitution.md`.
2. Cross-check for:
   - **Coverage** — every Functional Requirement / acceptance criterion in the
     spec maps to at least one task; flag orphans in both directions.
   - **Consistency** — the plan doesn't add requirements the spec lacks; tasks
     don't drift from the plan.
   - **Constitution** — no principle is violated without a justified exception
     (especially II: new dependencies, and V: contract/exit-code/schema changes).
   - **Testability** — each acceptance criterion has a corresponding test task.
   - **Ambiguity** — any leftover `[NEEDS CLARIFICATION]` or vague wording.
3. Output a short table: Finding | Severity (blocker/warn/nit) | Where | Suggested fix.
4. Recommend go / no-go for `/implement`. Make no edits.
