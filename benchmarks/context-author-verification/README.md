# Matched-tool pilot validation

[Decision0077](../../decisions/0077-matched-context-author-pilot.md) defines outcomes and scope.
`context_author.py` and its tests implement the experiment; product1.11.3 remains frozen.

Validation processes are separate from participant calls:

1. Unit TDD checks source/answer shape, permissions, IDs/paths and timely admission.
2. Independent Python oracles grade native reference candidates and deliberately broken boundary policies.
3. `process_smoke.py OUT` runs the real runner, mailbox client, controller and native compiler with
   synthetic agents. It validates a complete context/author/check path and three forbidden neighbors:
   seven compiler requests,17commands and a short synthetic timeout. No LLM is called; synthetic usage is
   not participant usage. The timeout probe changes only its isolated in-memory deadline to0.2s.
4. `check.py --out NEW_DIRECTORY` checks the finite TLA+ admission/access model, two broken variants,
   weakened-spec challenge, Lean policy proofs and two broken-rule controls. It then loads deliberate
   Python policy mutations in fresh subprocesses and requires assertion failures against unchanged tests.
   Original source is never changed. Pinned TLC1.7.4/Lean4.19.0 identities reuse toolchain.json.
5. The root `context-author-study.contract.json` compares an independent policy adapter with actual
   harness admission/access functions across ten cases and executes strict observed formal/fault details.

`permitted` describes whether a requested operation is available; `accepted` describes final-answer
admission given correctness/budgets/identity flags. A rejected operation does not itself disqualify a later
correct answer, but consumes one request and cannot disclose unavailable facts. Native grader correctness,
actual transport behavior and model outcomes are separate from this finite policy comparison.

The model explores command counts16/17,request counts6/7,all complete/correct/preserved/tools/comprehension
booleans and four operations. Unit/matrix tests also cover zero/smaller counts and unknown operations.
Weak fairness forces evaluation. The weakened Decision clause accepts the request-limit defect while the
original counterexample and independent unit witness reject it. Lean audits axioms without placeholders.
There is no Rust/compiler refinement, OS/process proof, adversarial sandbox guarantee or model-performance
claim from these checks. Source hashes and raw process results bind the actual study registration.

Run `conformance plan --contract context-author-study.contract.json --json`, then
`conformance verify --contract context-author-study.contract.json --strict-details --json`.
