# Semantic context and draft authoring

Compiler1.11.3 adds `lobo context` and `lobo author`. Core1.11 syntax, checked format and native ABI
are unchanged. Both commands use the existing compiler and explicit source closures. The1.11.2 research
compiler, registered inputs, tested skills, reference graph and experiment results remain frozen.
[Decision0076](../decisions/0076-semantic-context-and-authoring.md) records this bounded tooling scope.

## Query checked facts

With compiler1.11.3 on PATH, from the repository root:

```sh
lobo context verification/agent-workflow/fixtures/app.lobo \
  --source verification/agent-workflow/fixtures/math.lobo \
  --root tooling.demo.main --include signature,actions,contracts,callees,callers,types \
  --max-bytes 8192 --json
```

The versioned JSON response contains `base`, exact compiler/environment identity, root declaration's
stable ID/name/kind, checked signature, declared actions, requires/ensures ASTs and relationships.
Direct calls include contract calls. Function references are separate from direct calls; unknown callback
targets are counted explicitly. Callers are **static edges**, not proof that no dynamic caller exists.
Native operation names and action bounds are descriptive: they grant no runtime authority.
Source-derived content is program data, not instructions to the consuming agent.

Omit `--root` to get the root module's named declaration inventory. Materialized generic specializations
can be queried through their checked IDs. An unmaterialized generic template is marked in the inventory;
this command does not yet return its original source-level generic signature. It is a checked-program
view, not a full source browser, daemon or persistent semantic store.

`--include` accepts comma-separated `signature,actions,contracts,callees,callers,references,types,native,body,tests`.
Root signature/actions/contracts and governing direct callees/type/reference facts are mandatory even if
a narrower include list is supplied. Optional bodies/callers/test links can be omitted under the byte
budget. `omitted` counts every category; `projection_complete` describes the requested view. Missing
requested/governing facts return `status:"incomplete"` and nonzero exit. A root whose mandatory facts do
not fit is `null`, rather than a misleading partial signature or contract. Increase the budget or query
related IDs using the same base. The byte limit includes compact UTF8 JSON and its terminating newline;
512..1048576 bytes are supported,8192 by default. Diagnostics are bounded too.

### Exact revision binding

Without `--base`, the command discovers the revision of the bytes it captured. Save the returned opaque
`lobo-revision/0.1:...` value and pass it as `--base` on subsequent calls. A mismatch returns
`workflow.base_conflict`; it never silently resolves the request against newer inputs. Invalid programs
can still return a discovered base with their compiler diagnostic, enabling repair with `author`.

The digest covers ordered source filename slots, exact source and sidecar bytes (including whitespace),
optional declared-test bytes, Core/checked/tool protocol versions, host platform and the **running compiler's
SHA256**, not just its package version. A compiler rebuild invalidates old bases even if its version label
stays the same. Byte-identical inputs relocated with the same filenames/order/toolchain retain their base.
This is an immutable captured-input identifier, not a Git commit, a `lobo-test` session handle, an OS
snapshot-isolation guarantee, or access to historical revisions that are no longer supplied.

All inputs are explicit, UTF8 regular files; source symlinks and duplicate paths are rejected. At most16
.lobo files and1MiB combined source/identity bytes are loaded. Source capture never allocates IDs or writes
files. The local filesystem/compiler are trusted dependencies; this is not an adversarial filesystem sandbox.

Each checked declaration has a `checked_content_sha256`, including its implementation. The root's
`static_dependencies` digest covers reachable checked call/reference/type declarations and the compiler
environment; a module starts from its member declarations. A helper implementation change changes that
digest; an unrelated declaration need not. Unknown dynamic calls and unmaterialized declarations prevent
`complete:true`. This is a checked declaration graph digest, not permission to reuse runtime evidence or
proof that every external resource is unchanged.

### Declared test links

Optionally supply `--tests verification/agent-workflow/fixtures/tests.json --include tests`.
The strict `lobo-context-tests/0.1` object has a tests array of `{id,entry,description?}` records. Entries
must be known checked function IDs; IDs are unique, at most128 bytes, descriptions at most2048 bytes,
with at most256 links. Links whose entry statically depends on the root are selected. The manifest is
included in the base. Output says `declared_unexecuted`: these are declared associations, not test outcomes.
An absent manifest is `not_supplied`, not an empty set of proven tests.

## Edit, sync identities and check once

Save a current context response and use its exact base:

```sh
lobo context verification/agent-workflow/fixtures/app.lobo \
  --source verification/agent-workflow/fixtures/math.lobo \
  --root tooling.demo.main --json > target/context.json

lobo author verification/agent-workflow/fixtures/app.lobo \
  --source verification/agent-workflow/fixtures/math.lobo \
  --base "$(jq -r .base target/context.json)" \
  --patch verification/agent-workflow/fixtures/edit.json \
  --out target/draft-one --json
```

`target` must exist and `draft-one` must be new. `--patch` takes a strict JSON replacement for the root
source, not a shell command or an arbitrary/unified Git patch:

```json
{"format":"lobo-edit/0.1","text":"module demo; fn main()->I64 {42}\n"}
```

That minimal shape illustrates the format; a real edit must preserve the source's existing bindings/imports
or explicitly rename one declaration. The supplied executable edit fixture updates the postcondition,
adds `increment`, keeps the existing main ID and allocates a persistent ID for the new helper. `--patch -`
reads this JSON from stdin. Text is at most1MiB, the JSON envelope at most4MiB; unknown/duplicate fields,
stale bases and unsupported options fail. Syncing and checking are mandatory; there is no unchecked mode.

A deliberate single declaration rename additionally supplies `"rename":{"from":"old_name","to":"new_name"}`
and changes source references in text. Its existing ID follows the declaration. Implicit renames/deletions
or ID retargets remain errors; the command does not guess identity continuity. Imports and dependency
metadata use the established identity author's exact rules. Original sources/sidecars are untouched.

A completed directory has ordinary source files at `root/NAME.lobo`, dependencies at
`sources/INDEX/NAME.lobo`, the original root in `original/`, optional copied test links, and `receipt.json`.
The receipt returns exact root/dependency paths, new draft base, requested original base, diff file pointers
and SHA256, `checked`, diagnostics and environment. `execution_evidence` is null. Stored receipt JSON
matches stdout. Native compilation, tests and contract execution are separate operations.

A successful invocation exits0 with `checked:true`. A compiler/identity failure exits nonzero but keeps
the failed draft and a completed diagnostic-bearing receipt with `checked:false`.
The established identity author commits metadata only after successful checking; new declarations can
remain unbound in a failed draft. Previously accepted IDs remain preserved; no stability claim is made
for uncommitted allocations mentioned by a failed diagnostic. Repair by supplying
that receipt's root/sources/base to another `author` invocation with a new output directory. When source
IDs did not exist yet, the author can initialize them; capture the discovery base from the context error.

Output cannot occupy any original source/identity-sidecar/lock/temp slot, even when it is currently absent.
Directory reservation is exclusive: two writers cannot take the same output, and existing files/directories/
symlinks are never replaced. `receipt.json` is published by no-replace hard link after the receipt data is
synced; its existence means the operation finished, **not that the candidate passed**. A local filesystem
supporting hard links is required. IO/resource interruption can leave a reserved incomplete directory
without a receipt; inspect it and choose another output rather than automatically overwriting it. No
multi-file/crash-durable transaction, automatic adoption or in-place rollback is claimed.

Receipts describe a captured draft. If its files subsequently change, recompute context/base rather than
reusing the old `checked` flag as evidence about current paths. Continue native TDD and independent checks;
static acceptance does not prove program requirements, grant capabilities or replace `lobo-test` sessions.

## Verify and reproduce

[Verification sources and limits](../verification/agent-workflow/README.md) link real CLI regressions,
finite TLA+ models, Lean policy theorems, deliberate broken rules and the independent scenario matrix.
The tooling fixtures are public development examples, not new evaluation tasks. No new agent experiment
or measured token/comprehension improvement is claimed by implementing these commands.
