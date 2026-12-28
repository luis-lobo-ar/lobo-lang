# Did the added validation procedure help?

**It helped detect mistakes and improve the reliability of our conclusions. Better coding results or
net development efficiency have not been demonstrated.** This is an observational assessment of the
[completed pilot](context-author-study-2026-12-28.md), not a new matched procedure experiment. No new
model call was made, and all published study data/primary scores remain unchanged.

| Validation step | What actually happened | Supported benefit |
| --- | --- | --- |
| Pre-run grader regression | Equivalent contract domains in reverse order failed the grader; fixed before calls | Removes a real false-rejection risk. All four actual answers used canonical ordering, so no observed score changed |
| Actual command/output audit | Four attempts successfully read unrelated global taskvm content | Exposes incomplete isolation and prevents presenting token differences as clean command effects |
| Native oracle and synthetic process probes | Seeded wrong answers and over-budget/timed-out synthetic runs were rejected | Shows checks discriminate intended faults; injected faults are not newly discovered production bugs |
| TLA+, Lean and policy mutations | Scoped policy checks pass; broken policies fail | Supports the modeled admission rules. No additional naturally occurring admission bug was demonstrated |
| Validation integration | Schema metadata, synthetic launcher and audit-field adapters needed repair | Improves the validation apparatus; also illustrates extra complexity and overhead |

The strongest practical benefit was the actual trace audit. Automated scores were6/6 in both arms and
median paired reported tokens were10.4%lower with tools available. Without checking actual behavior,
we could have overstated that result. Context was used once, author never, and unrelated global-skill
content reached three control attempts and one treatment attempt. The honest conclusion is no demonstrated
command usefulness or clean command-caused cost gain. The audit changed the interpretation, not the scores.

The procedure also **failed to prevent** that isolation problem before the run. Temporary Codex homes,
policy proofs and synthetic agents did not establish the real Codex environment's skill boundary. Passing
modeled checks cannot establish an environmental assumption omitted from the model. A future study needs
an actual environment/skill-access preflight before scoring, followed by runtime observation.

We did not run matched development tasks with and without this validation procedure. We also did not
measure its incremental time, token/billing cost, or escaped-error reduction against a control procedure.
Therefore we cannot claim it makes agents faster, cheaper, better programmers, or that all added steps
pay for themselves. The original experiment assigned command availability, not validation procedures.

My assessment is to retain the checks that produced useful evidence: TDD, independent native calibration,
actual process boundary probes and command/output audits. Keep formal checks focused on important policy
invariants and state their limits; their seeded negative controls demonstrate coverage, not observed ROI.
Before scaling the process further, measure its cost and actual errors prevented. No extra processes or
proofs substitute for testing the real environment. Stronger isolation or further model comparisons are
proposals requiring a new selection; this assessment makes no tool/language/skill change.

[Structured assessment](../benchmarks/results/2026-12-28-procedure-evaluation.json) distinguishes observed
natural findings, deliberately injected faults, failures of prevention and unmeasured benefits. All52earlier
paper entry objects/203pins are preserved. The new assessment is additive.
