# Matched behavior repair pilot

See [decision 0080](../../decisions/0080-behavior-repair.md) for the registered question, schedule,
scoring and limits. [Registration](../../research/snapshots/2026-12-29-behavior-repair/registration/manifest.json)
precedes every scored call. [Read the results](../../research/behavior-repair-2026-12-29.md) or download the
[offline comparison](../../research/snapshots/2026-12-29-behavior-repair/repairs.html).

## Inspect the evidence without calling a model

Run from the repository root with Python 3.10 or newer.

```sh
python3 -B benchmarks/behavior-repair/evidence.py
```

This verifies public input and observation hashes, recomputes the paired summary, checks the native
tables against the policy, compares replay data and validates the HTML against its template.
It uses stored results. It does not rerun inference, confirm model identity, reconstruct private events
or independently check Lean proofs. Raw event streams and host diagnostics stay private. Command text,
command exit codes, edits, usage, draft sources and sample feedback let readers inspect the comparison.
The local path and hash inventory in the [results](../results/2026-12-29-behavior-repair.json)
identifies private evidence that is unavailable in a clone.

For example, replay the rental agent's first graph-assisted draft on both native backends.
Use the [preview prerequisites](../../verification/behavior/README.md) and a fresh destination.

```sh
s=research/snapshots/2026-12-29-behavior-repair
v=verification/behavior/lobo-verify
"$v" replay "$s/observations/01/check-0.lobo" "$s/registration/rental/policy.json" \
  --trace "$s/observations/01/replay-0-failure.json" --out target/rental-replay
```

A reproduced failure returns exit code 1 and status reproduced. A stale input must fail as
inconclusive. For the final version, use a new output directory.

```sh
"$v" verify "$s/observations/01/candidate.lobo" "$s/registration/rental/policy.json" \
  --out target/rental-final
```

## Study boundary

- The six tasks differ in state count, routes, terminal rules and orientation of the match.
  Each starts with four to six wrong transitions. Each pair shares five native samples and
  the same frozen Lobo code. Initial samples are precomputed. Subsequent calls to check.py
  recompile the saved version, run samples and compute the graph for both arms. Only the graph arm
  receives the actual changing edges and one shortest counterexample, if available.
- study.py contains the original harness. It expects Linux bubblewrap, a local authenticated
  Codex installation, pinned native and external tools and the registered data.
  The private home lives in a fresh memory filesystem. The CLI uses read-only mounts for its
  existing login and model catalog. The host's projects, skills and other home files are absent.
  The provider endpoint and model weights are outside the study's control.
- The scored path launches real model calls. The study is closed. Do not use that path to
  reproduce the analysis. report.py consumes private first attempts once and invokes native
  replay on defective intermediate drafts. It does not change grades. Public validation uses
  evidence.py. No unregistered reruns are included.
- The runner tests exercise the real filesystem boundary, stub commands, compiler and replay.
  They need the local study setup. They make no model calls. The browser check uses a local
  Playwright installation on NODE_PATH and a CHROME executable, with the page offline.

```sh
python3 -B -m unittest discover -s benchmarks/behavior-repair -v
node benchmarks/behavior-repair/test-view.cjs
```
