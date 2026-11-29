# RP-11 protected preflight inputs and A-3 review contract

**Status, 2026-11-28:** Claude implemented all three layers as an inert,
unwired precursor. Codex independently reviewed the remediation and observed
**1,972 passing local tests**. G10 and execution remain gated.
[Preflight disposition](rp11-pass-a-preflight-handback.md) ·
baseline commit `3a8bbde`

Sections 1–3 are Codex's review checklist, kept as prepared. Section 4 records
what was built, section 5 gives the test matrix, and section 8 gives the
independent result.

## 1. Protected loading

Use fixed record roles to select files under an explicitly trusted directory
layout. Derive neither names nor trust roots from an environment variable,
untrusted document, or search. Open directories one component at a time
relative to verified descriptors. Reject symlinks and ambiguous components.
Verify directory ownership, type and protection before reading descendants.

For each required leaf, compare the no-follow entry metadata with the opened
descriptor. Require a regular, single-link file in the reviewed owner and
mode policy. Check the recorded size against a per-role cap and bound the
read independently. Verify bytes against the independent digest. Recheck the
descriptor and bound name after reading, including identity, type, ownership,
mode, links, size and change times. Recheck the directory bindings before
returning the assembled snapshot. Refuse changed, missing, inaccessible or
oversized inputs. Read only the known roles and close each descriptor once.
The production layout and any protected owner/mode policy require separate
review before deployment.

The repository already has descriptor-relative, no-follow patterns in
`adapters/rp11/fsops.py` and the D-1 capture reader. Preserve separation
from the role engines and their mutation operations.
[D-1 seam review](rp11-d1-seam-d2-handback.md)

## 2. Independently authenticated pins

Accept an expected SHA-256 and identity for the bounded, canonical pin
envelope from an already authenticated input. The envelope may provide the
independent pins and identities needed for `TrustRoot`, the A-3 snapshot
and the four status roles. Do not derive an expected digest from the
envelope or from any record it pins. Keep a direction that permits later
records to pin earlier ones without a digest cycle.

Protect and verify the envelope before parsing. Refuse missing, malformed,
duplicate or unknown fields. The verification proves that the bytes match
the supplied pin. The later entry needs a reviewed way to authenticate and
refresh that expected pin and identify the applicable scope. An old, valid
pin is insufficient as evidence of the current authorization. Keep G10,
execution authority, acquisition, and the existing consume checks separate.

## 3. A-3 current state

Require a single externally authenticated current snapshot. It identifies
all four required views from A-3 and pins the exact records. The views are
the active handover, the disposable-server restriction banner, project
status, and implementation-plan §20.
[Authorization draft §4.1](phase-5-0-p5-r5-operational-evidence-authorization-prompt.md#41-authority-preconditions--all-of-them-before-the-first-host-command-of-either-pass)

Each view must explicitly identify the same active prompt by identifier and
digest, together with the same candidate commit, authority binding and
activation scope. Refuse any missing or duplicate role, invalid state,
conflicting binding, revocation, supersession, narrowed authorization or
out-of-window snapshot. Preserve the links to the four source views when
proposing a structured format. Do not decide activity by searching prose for
a hash. The current repository pointers record development only.

Use the same accepted snapshot and injected instant for the A-3 comparison
and the existing `bind_records` validation. Return only the bound result
and snapshot identity. A-3 is a point-in-time check. A deployed entry also
needs a reviewed way to get the current snapshot at pre-start and refuse a
known rollback. A cache expiry alone cannot prove a more recent revocation
does not exist.
[Single-host candidate](rp11-single-host-pass-a-amendment-candidate.md)

## 4. What was implemented (candidate formats, for review)

| File | Content |
|---|---|
| `tools/rp11_protected_files.py` | §1: fifteen fixed `Role`s with fixed file names and caps (64 KiB records, 16 KiB envelope, snapshot and views), `ProtectedLayout`, `ProtectedDirectory.read(role, sha256=…)` and `recheck()`. Read-only; standard library only |
| `tools/rp11_pass_a_inputs.py` | §2 and §3 and the composition: `AuthenticatedAnchor`, `accept_envelope`, `check_current_state`, `load_bound_inputs` |
| `tests/test_rp11_pass_a_inputs.py` | synthetic fixtures under `tmp_path` only |

Design choices to confirm:

* **Layout.** One flat directory holds all inputs. The layout has no defaults.
  Ancestors need a listed owner and no group or world write; a sticky ancestor
  is accepted only when its exact path is listed (`sticky_ancestors`, needed for
  `/tmp` fixtures, expected to be empty in a deployment). One exact file mode
  applies to every leaf, including the machine A-2.
* **Anchor.** The caller supplies envelope digest, identity, generation,
  activation and a provenance value; only `AUTHENTICATED_CURRENT` is accepted.
  The caller also supplies `generation_floor`. No delivery or storage method is
  chosen.
* **Envelope** (`rp11-pin-envelope/1`): identity, generation, prompt id and
  digest, every `TrustRoot` field, the snapshot digest and the four view
  digests.
* **A-3** (`rp11-a3-snapshot/1`, four `rp11-a3-view/1`): canonical JSON, each
  with state, generation, prompt id and digest, commit, authority digest (over
  the nine record digests) and exact scope (activation, pass, host, capture
  root, operator, bands). Only `active` passes. The snapshot adds
  `issued_utc ≤ now < expires_utc` and pins the four views. Each view names its
  fixed source and a source digest.
* **Digest direction:** records ← views ← snapshot ← envelope ← anchor.
* **Result:** `BoundInputs` holds the `BoundRecords`, envelope identity and
  digest, snapshot digest and generation.

Guard declarations, each by exact path, to review:

| File | Change |
|---|---|
| `tests/web/test_p3_4_static_assets.py` | two-file list `PERMITTED_RP11_INPUTS_PRECURSOR` and its narrowness test |
| `tests/test_rp11_cleanup.py` | `tools/rp11_pass_a_inputs.py` may hold the one canonical-serialization import |
| `tests/test_rp11_pass_a_preflight.py` | the "nothing imports the preflight" scan skips the composition module only (**widens** that guard) |
| `tests/test_rp11_pass_a_expectations.py` | comment only |

### Limitations

* Authentication of the anchor is the caller's assertion. A rollback or
  revocation newer than what the caller supplies cannot be detected.
* **The four source documents are not read.** A view's `source_sha256` is a
  vouched claim, not a checked one. The repository's current documents carry no
  such structured view, and no actual view, envelope or record exists.
* The prompt identifier exists only in the envelope, snapshot and views; the
  nine records bind the prompt digest alone.
* The load is point-in-time. The directory and leaves are rechecked before the
  bytes are used and again after every validation, immediately before return.
  A change after that last recheck is not seen; nothing is locked, and the
  descriptors are closed on return.
* A-3 is judged at one instant. Snapshot expiry need not cover the whole-pass
  duration, and nothing rechecks at pre-start or mid-pass.
* The loader checks mode bits, ownership and link count. It does not inspect
  ACLs or extended attributes, mounts or file flags. Change detection by time
  is limited by filesystem timestamp granularity; the digest check does not
  depend on it.
* The existing consume checks, G10, acquisition and execution authority are
  unchanged and are not satisfied by a result. B-1 … B-12 are not closed.
* No covered source, manifest (v40), concrete plan, SA-2 input or pin was
  edited. This was not verified by regeneration or by a diff command.

## 5. Independent verification to run

| Layer | Required negative controls |
|---|---|
| File and directory binding | Missing leaf, symlinked ancestor or file, renamed root, hard-linked file, FIFO, writable ancestor, wrong owner or mode, over-limit body, deterministic replacement during a bounded read, changed descriptor metadata, and stable success |
| Pin provenance | Correct bytes with the wrong independent anchor, uncertain anchor provenance at the call boundary, altered or oversized envelope, malformed canonical data and duplicate fields, record substitution, distinct old and new envelope identities |
| A-3 | Every role individually absent, duplicate or inactive role, wrong prompt/commit/activation or authority digest, mismatched snapshot generation, revoked or superseded record, future time, expired time, and known rollback |
| Composition | One complete synthetic bound snapshot, failure of each of the three layers preventing any bound result, and unchanged preflight and containment guards |

The remediated tests are **unrun** (section 7). No host action, service activation,
SA-2 build or Pass A call is needed. From the repository root:

```text
env -u TEST_DATABASE_URL PYTHONDONTWRITEBYTECODE=1 \
  /opt/freedom-blades/platform/venv-web/bin/python -m pytest -q -rs -p no:cacheprovider \
  tests/test_rp11_pass_a_inputs.py tests/test_rp11_pass_a_preflight.py \
  tests/test_rp11_pass_a_expectations.py tests/test_rp11_pass_a_continuation.py \
  tests/test_rp11_cleanup.py tests/test_rejected_scope_absent.py \
  tests/test_storage_claim_vocabulary.py tests/web/test_p3_4_static_assets.py \
  tests/web/test_request_authority_and_lifecycle.py tests/test_systemd_unit_control.py \
  tests/test_rp11_entry.py tests/test_rp11_h1_artifact.py \
  tests/phase_5_0_evidence/test_no_execution.py tests/phase_5_0_evidence/test_rp11_capture.py
```

`tests/web/test_request_authority_and_lifecycle.py` may skip database cases
without `TEST_DATABASE_URL`; report the skips. Also run `git diff --check` and
`git status` (both refused to Claude). The loader tests derive their ownership
policy from the temporary directory's ancestors; run them as an unprivileged
user and, if useful, as root on `oracle-test`. No formatter, linter or type
checker was run.

The earlier baseline recheck (before this slice, unchanged v40 tree) was **629
passed** for preflight, evaluator, continuation and static scope tests. It says
nothing about these bytes.

## 6. Effects and next action

No deployment, migration or recovery effect. No operational caller, service,
build, host contact, acquisition, grant, secret access, commit or push.
`status.md`, the change log and implementation-plan §20 are not updated: there
is no verified result to record.

**Next:** Codex reruns the tests on the remediated tree and re-reviews
section 7.

## 7. Codex review R1 and remediation

**Initial observed result, as reported by Codex:** five test modules, **967
passed**, on the tree before this remediation. Skips and the exact invocation
were not supplied. It says nothing about the remediated bytes.

| Finding | Remediation |
|---|---|
| **R1-1, blocking.** `load_bound_inputs` rechecked and closed the descriptors before `bind_records` and A-3. Codex reproduced it: a view replaced during binding still returned generation 7 | `ProtectedDirectory` stays open through `bind_records`, the prompt comparison and `check_current_state`. A second `recheck()` is the last step before return. The earlier recheck is kept |
| **R1-2.** `accept_envelope` and `check_current_state` hashed and parsed caller bytes without the loader's per-role type and size limits | One `_bounded(data, role)` helper requires exact `bytes`, non-empty, at most `SIZE_CAPS[role]`, before any hash or parse. `check_current_state` bounds all five inputs before hashing any |

Behavior changes to check:

* New `InputsRefused` reasons `type` and `size`. A non-`bytes` envelope used to
  be refused as `pins`.
* `check_current_state` now reads each view from the supplied mapping once, so
  the bytes hashed are the bytes parsed (previously two lookups).
* C-3 scope comparison, digest pins, loader and guard declarations are
  unchanged.

New controls in `tests/test_rp11_pass_a_inputs.py`:

* a leaf (envelope, `a5`, status view) replaced by identical bytes on another
  inode, after `bind_records` and after `check_current_state`: refused
  `changed`, descriptors closed;
* the record directory replaced at the same two points: refused `changed`;
* oversize envelope, snapshot and each view with a matching synthetic pin:
  refused `size`, with hashing and parsing made to fail the test;
* exactly-at-cap envelope and snapshot still reach the parser;
* `None`, `str`, `bytearray`, `memoryview`, a `bytes` subclass and empty bytes
  on the envelope, snapshot and each view.

**Not run:** Claude's session refused the command that included the test run.
No test, `git diff --check`, formatter, linter or type checker was run on the
remediated tree. No commit, push or real operation.

## 8. Independent Codex disposition

Claude's earlier 401 did not recur on the recovery probe. Claude implemented
the three layers in order. The first Codex selection passed 967 tests, and
review reproduced the timing gap described in §7. Claude remediated it and
bounded the public parsers. The final recheck occurs after semantic validation
with descriptors still held. The bytes bounded and hashed are the bytes
parsed. No blocking finding remains for the inert precursor.

The final database-free selection passed **1,972 tests in 13.97 s**, with
zero failures or skips. It covered the three layers, preflight, evaluator,
continuation, cleanup, static scope, no-execution, capture, retention and R5
pins. The v40 manifest and concrete-plan hashes match baseline `3a8bbde`.

*Later on 2026-11-28 the owner chose a local protected current record for anchor
delivery and put rollback detection out of scope; this supersedes the delivery
and floor items below. See the [handback](rp11-current-approval-handback.md).*

Deployment still needs a reviewed protected layout, authenticated delivery of
the current anchor, a policy for the known generation floor, and production of
the four structured views from their named sources. The implementation checks
the supplied snapshot at the supplied instant. It cannot detect revocations
absent from that snapshot. The existing consume and operational gates still
apply.
