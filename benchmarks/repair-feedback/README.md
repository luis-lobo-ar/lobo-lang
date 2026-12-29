# When should an agent see a counterexample?

[Full report](../../research/repair-feedback-2026-12-29.md) ·
[Registration](../../research/snapshots/2026-12-29-repair-feedback/registration/manifest.json) ·
[Decision 0081](../../decisions/0081-repair-feedback.md) ·
[All attempts](../results/2026-12-29-repair-feedback.json)

Download [compare.html](../../research/snapshots/2026-12-29-repair-feedback/compare.html) and open it
locally. Choose a workflow to compare the three repairs. A draft can pass every sample and
still have an incorrect transition. Where available the page distinguishes a trace returned to
the agent from one withheld during the session and replayed later. The page does not call a model.

## Verify without making model calls

From the repository root use Python 3.10 or newer. These commands read the published evidence.

```sh
python3 -B benchmarks/repair-feedback/offline.py
python3 -B benchmarks/repair-feedback/view.py
```

The first checks the registered inputs and outcome hashes, per-arm feedback, draft feedback labels,
recorded native replays, final observations, admission and aggregate statistics. The second compares
the standalone page with the verified measurements and template. Neither re-executes Lean, TLC,
native programs or Codex. The retained private event files are needed for command-output auditing.
File hashes let a holder verify those logs. A public clone cannot independently recover private
events, the provider's token count or its serving configuration.

## Reproduce one withheld failure

Use the frozen [behavior preview prerequisites](../../verification/behavior/README.md).
The first locker submission in the samples-only arm fails a visible case. The agent did not
receive a trace. Replay its shortest mismatch on both native backends in a fresh directory.

```sh
s=research/snapshots/2026-12-29-repair-feedback
v=verification/behavior/lobo-verify
"$v" replay "$s/outcomes/00/check-0.lobo" "$s/registration/locker/policy.json" \
  --trace "$s/outcomes/00/replay-0/failure.json" --out target/feedback-locker-witness
```

Expected exit 1 with status reproduced. Changing a draft invalidates its trace.
For a successful check, use the graph-assisted locker's saved candidate and a new output directory.

```sh
"$v" verify "$s/outcomes/01/candidate.lobo" "$s/registration/locker/policy.json" \
  --out target/feedback-locker-verified
```

## Files and scope

- trial.py loads a private module instance from the [unchanged prior runner](../behavior-repair/study.py)
  and supplies new task, schedule, feedback and registration callbacks. Its scored path launches
  real inference and requires an unused study directory. The registered campaign is closed.
- The schedule index starting at 00 identifies the folder in
  [outcomes](../../research/snapshots/2026-12-29-repair-feedback/outcomes).
  Each check is indexed from zero. The result JSON pairs saved drafts with the exact client feedback
  and any independently replayed trace. The initial prompt is in the task registration folder.
- archive.py reduces private evidence once after scoring, checks the recorded responses against
  event output and uses the existing replay command on the exact submitted revisions.
  analysis.py and offline.py provide the read-only calculations. The driver enforces the policy.
  The offline checker verifies the available public observations and recorded admission inputs.
- The tests below include an isolated synthetic client using Linux bubblewrap and a local
  installation of the pinned CLI, compiler and Graphviz. They make no model calls. The optional
  browser test uses Playwright on NODE_PATH with CHROME pointing to a local Chrome executable.

```sh
python3 -B -m unittest discover -s benchmarks/repair-feedback -v
node benchmarks/repair-feedback/test-view.cjs
```
