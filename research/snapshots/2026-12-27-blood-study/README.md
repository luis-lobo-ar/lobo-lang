# Matched Blood pilot evidence

Registered at commita5516fd before availability/scored calls; design-model slice4a85094 is separate.
See the [study report](../../blood-matched-study-2026-12-27.md) and
[proposal alternatives](../../blood-inspired-lobo-design-2026-12-27.md).

The [registration](registration/manifest.json) pins36 assignments, exact delivered files and prompts,
controller/grader/report source, guide bytes, the frozen Lobo compiler and Blood release archive/toolchain.
It is a new four-language cohort; old studies remain unchanged. The
[calibration](validation.json) has48 variants/4584 observations and
[comprehension calibration](comprehension-calibration.json) has96 executable/reference checks.
Python uses its runtime; the other languages emit native binaries. Source-only answers have no tools.

registration/inputs and prompt-NN.txt are exact registered inputs. Files logically named *.md were
published as *.md.txt to prevent relocated fixture links from being interpreted as maintained docs;
the [path map](document-path-map.json) retains logical paths and SHA256. Other source/ID bytes are
unchanged. The duplicate source/guide/prompt copies record delivered context, not new independent tasks.

The [proposal model results](proposal-models/results.json) are a separate finite TLA+ experiment:
three correct abstractions and nine deliberate defects. Correct models complete; defects must violate
named invariants. No proposed Lobo syntax is implemented and no compiler refinement proof is claimed.
Authoring failures and their original logs are retained alongside final checks.

The final result register and per-attempt fixture exports contain primary scores, strict candidate results,
public-check feedback, prompts, response text, source snapshots, raw-event hashes and event streams.
Cost analysis counts reported input+output tokens once, including cache hits in input; cached input is a
subset, not an extra addition. No billing or parent/development-token estimate is available. Content-only
comprehension and documentation-impact diagnostics are labeled posthoc; primary scores remain intact.

Reconstruct aggregate results without more participant calls using blood_report.aggregate/contrast on
benchmarks/results/2026-12-27-blood-study.json. Running the registered driver again requires explicit new
selection, matching pinned local toolchains and a new output directory; it never downloads them. The
code's original private-path layout is recorded for reproduction. Model aliases are not immutable weights.

capture-evidence.py, posthoc-audit.py, prepare-text-export.py and archive-evidence.py are after-run evidence utilities, not
participant treatments or changes to the registered analysis. The raw archive is local/ignored, verified
member-by-member and identified by hash/size; it is not an off-device backup. Authentication homes stay
outside evidence and are removed. The frozen Lobo binary is separately retained at its registered path.
Final link/index checks occur outside the closed raw archive to keep it immutable.

The first public export failed when it read generated Python bytecode as UTF-8. Preserve that failed
export/log, capture final workspaces, run prepare-text-export.py to move only the18 trusted generated
bytecode files to a retained artifact directory, then run the unchanged registered blood_report.py.
Sources, inputs, grading and primary scores stay unchanged. The text-export-preparation.json receipt
records original/retained paths and hashes. Finish postchecks before closing the raw archive; document
checks afterward are retained separately. Do not overwrite an export or rerun participants to repair it.
