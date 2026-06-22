**Clarify** an existing Code Guardian spec before any planning starts.

Target spec: the one I name in my message, otherwise the most recently edited
folder under `specs/`.

Steps:
1. Read `specs/NNN-slug/spec.md`.
2. Find every `[NEEDS CLARIFICATION: ...]` marker, plus any requirement that is
   ambiguous, untestable, or silently assumes a technical choice.
3. Ask me the open questions — **one at a time**, most decision-critical first.
   For each, propose a recommended default and the trade-off, so I can just
   confirm.
4. As I answer, edit `spec.md`: replace the marker with the decision and, where
   useful, a one-line rationale.
5. Do not invent answers and do not start planning. When zero markers remain,
   set the spec **Status: Clarified** and tell me it's ready for `/plan`.
