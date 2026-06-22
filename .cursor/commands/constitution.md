View or amend the Code Guardian **constitution**
(`.specify/memory/constitution.md`).

If I'm only asking a question, read the file and answer — make no edits.

To **amend** (only when I ask, or when a plan I've approved genuinely requires
it):
1. Read the current `.specify/memory/constitution.md`.
2. Make the smallest change that captures the new principle/guidance. Keep
   principles concrete and testable; each needs a one-line rationale.
3. Bump the version (semver):
   - **MAJOR** — remove or redefine a principle incompatibly,
   - **MINOR** — add a principle or materially expand guidance,
   - **PATCH** — wording/clarification only.
4. Update the "Last amended" date and add a one-line note on what changed and why.
5. If the change affects existing specs/plans, list which ones may now need
   review. Do not rewrite history in other docs automatically.
