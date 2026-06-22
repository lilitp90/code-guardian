Create a new feature **specification** for Code Guardian.

The feature to specify is what I describe in my message (the text after the
command). If I didn't describe one, ask me for it before doing anything else.

Steps:
1. Run `.specify/scripts/new-feature.sh "<my feature description>"` to scaffold
   `specs/NNN-slug/{spec,plan,tasks}.md` from the templates. (If bash is
   unavailable, create the next-numbered folder manually by copying
   `.specify/templates/`.)
2. Fill in **only `spec.md`**. Follow `.specify/templates/spec-template.md`
   exactly: Summary, Motivation, Given/When/Then acceptance criteria (include at
   least one failure path), atomic testable Functional Requirements, NFRs,
   Out of scope.
3. Describe behaviour only — **no** tech stack, file names, or code in the spec.
4. For anything underspecified, insert `[NEEDS CLARIFICATION: question]` instead
   of guessing.
5. Verify the spec against `.specify/memory/constitution.md` — flag any conflict.
6. Do **not** write a plan or code yet. End by listing the open clarifications.
