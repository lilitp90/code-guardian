Create the **implementation plan** for a clarified Code Guardian spec.

Target spec: the one I name, otherwise the most recently edited under `specs/`.

Preconditions:
- The spec exists and its Status is **Clarified** (no `[NEEDS CLARIFICATION]`
  markers left). If not, stop and tell me to run `/clarify` first.

Steps:
1. Read `specs/NNN-slug/spec.md` and `.specify/memory/constitution.md`.
2. Fill in `specs/NNN-slug/plan.md` from `.specify/templates/plan-template.md`.
3. Complete the **Constitution check** table honestly. If the design needs a new
   runtime Python dependency (Principle II) or changes a contract (Principle V —
   result-file schema, exit codes, stdout/stderr), call it out explicitly with
   justification; otherwise prefer the stdlib and a `schema_version` bump only
   when truly needed.
4. Record real **alternatives considered** with trade-offs (Principle VIII) —
   this is the most important part; an unmade decision scores worse than a
   justified one.
5. Map the approach onto the existing seams (adapter / parser / analyzer /
   report) rather than inventing new layers.
6. Do **not** write code yet. Set the spec Status to **Planned** and tell me
   it's ready for `/tasks`.
