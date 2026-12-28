# Optional compiler1.11.3 tooling

Use these commands only when the installed compiler's help advertises them. Frozen1.11.2 compilers and
all tested skill/card/reference files keep their meanings; this is an additive, untested tooling reference.

`lobo context FILE --source FILE --root STABLE_ID --json` returns checked facts about its explicit captured
source revision. Carry the returned base forward. Incomplete output is not a complete context package;
contracts/actions must not be inferred from missing fields. Dynamic call targets and unexecuted test links
remain explicit unknowns.

`lobo author FILE --source FILE --base REV --patch EDIT.json --out NEW_DIRECTORY --json` replaces the
root text in a new ordinary-source draft, synchronizes persistent IDs and checks it. The input files stay
unchanged. Keep failed drafts/diagnostics, preserve old IDs and use explicit rename metadata; never infer
identity continuity from similar spelling. `checked:true` is static acceptance, not passing runtime tests.

Read [the exact CLI/schema/budget rules](../../../../docs/agent-workflow.md) and continue native TDD.
Do not alter frozen evaluation packages or start new experiments merely because tooling became available.
