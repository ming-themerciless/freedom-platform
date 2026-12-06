# RP-11 write-once evidence set writer precursor — handback

2026-12-06 · Implementer: Claude · **Codex R1 and R2 (documentation integrity) remediated; Codex final independent
read-only re-review found no unresolved finding; accepted for this inert, unwired
slice only.** Inert, unwired, uncommitted, on top of `0c957c4`. No gate closes and nothing
operational was done: synthetic temporary trees and fakes only. No real evidence
root, set, approval or identity, host contact, source acquisition, provisioning,
A-2/AUTH, SA-2 build or install, service activation, `run_pass_a`, rehearsal,
staging, production or `oracle-test` was used.

**A completed write proves one invocation's storage mechanics, nothing more.** The
writer judges no content, takes no lock, and is not wired to anything.

## 1. Behavior delivered

* **New module** `tools/rp11_evidence_set_writer.py`, one public operation
  `write_evidence_set(*, activation_id, attempt_id, files)` with no other argument
  and no default. Root, set name, file names and caps, owner, modes and the
  no-replace rule are the policy's (`rp11_marker_storage_policy`); the effective uid
  is read from the module's `Syscalls` layer, never passed.
* **Procedure:** refuse malformed input before any system call (exact tuple of 17
  exactly typed, non-empty, capped files in sorted-name order); require uid
  authority; walk the root chain by descriptor without following links (ancestors
  owned, not group/world-writable, no ACL; root `root:root` `0700` exactly); refuse
  anything at the final name; create a private `.staging-<32 hex>` directory; write
  each file exclusively (`0400`, short writes continued, bounded), set and check
  owner/mode, `fsync`; re-verify listing, metadata, bytes and chain; then
  `renameat2(RENAME_NOREPLACE)` with **no fallback**, `fsync` the root, and read the
  named set back against the input.
* **Outcomes:** `EvidenceSetWritten` (named and read back in this invocation);
  `WriteRefused` (rename never called); `RecoveryRequired` (terminal from the
  moment the rename is called, whatever happened). Errors carry fixed codes only:
  no content, path or underlying text, and no cause or context.
* **The syscall layer has no unlink, rmdir, link, truncate or rename-over call.**
  Every ordinary failure leaves what it made; nothing is deleted, reused or retried.
* **Scope guard:** `tests/web/test_p3_4_static_assets.py` gains one exact-file
  allowlist for the module and a narrow-allowlist test. `rp11_marker_storage_policy`
  now documents the writer as its third importer; nothing imports the writer.

## 2. Trust model `/9`

Version 8 said no writer exists. Successor `rp11-mount-residual-trust-model/9`,
SHA-256 `14a92ca8c2623d9523f7e3ffe91c2f854dfd411d7d974109a0035a44b11cb63e`
(`sha256sum`); the superseded `/8` is `ac1cfe62…0d7c`. It changes statements of
implementation state only: the header, one handback link, a version paragraph, one
added sentence of §2 and the first clause of TM-8's closing statement. That clause
is an assumption of implementation state and is **not** byte-identical to `/8`.
TM-1 to TM-7, §4, §5, §6 and the rest of TM-8 are byte-identical to `/8`; every
protection, storage rule, requirement, refusal, blocker and gate is unchanged in
substance. The single pin is
`tools/rp11_residual_acceptance.py`; records naming `/8` or earlier are refused (no
real record exists). Pointer text in `rp11_activation_marker`, `rp11_evidence_root`,
`rp11_evidence_set` and `rp11_marker_storage_policy` was updated to match.

## 3. Limits and blockers

* Nothing shows authorship, identity, write-once history, retention, confirmation,
  any other set, real-host state, a held lock or attestation. All blockers and
  `HOST_UNATTESTED` stand; `evidence-set-content-unverified` is not removed.
* **The keeper `LOCK_EX` is not taken or verified here.** A future orchestrator must
  hold it for the whole call and honour the 30-second window.
* Checks are descriptor-held and repeated, not an atomic snapshot; a trusted
  principal can change a name between the last check and the rename, and the
  readback then reports `RecoveryRequired`.
* **Mounts and aliases are not judged.** The selected root's mount judgement
  (`rp11_evidence_root`) is still required before any wiring. `fsync` is trusted;
  only POSIX ACL attribute names are inspected.
* Run unprivileged (uid 1000) against temporary trees whose owner is the test
  user; **the real `root:root` ownership path and a real root-selected tree were not
  exercised.**
* Absent and not authorized: orchestration, provisioning, disposal, recovery,
  revocation, identity authentication, CLI, startup hook or service wiring.

## 4. Codex R1 and remediation

* **R1 blocking — harness (fixed).** `tests/test_rp11_evidence_set_writer.py` patches
  `W.Syscalls` to a factory, while `Calls` methods delegated to `W.Syscalls.open`
  and peers, so the first directory open raised `AttributeError` (Codex: 128 failed,
  81 passed). `Calls` now delegates to the module-level `REAL_SYSCALLS` captured at
  import, while the factory is patched. No writer code changed.
* **R2 blocking — `/9` transition (fixed).** The record and pins had moved but eight
  tests had not (Codex: 8 failed, 5,663 passed in the related selection):
  `test_rp11_residual_acceptance.py` (pin test, three reconstruction tests),
  `test_rp11_activation_marker.py`, `test_rp11_evidence_root.py`,
  `test_rp11_evidence_set.py`, `test_rp11_marker_storage_policy.py`. Added
  `VERSION_9_EDITS` and `as_version_8()`; the `/9`→`/8`→`/7`→`/6`→`/5` chain still
  reconstructs each older digest byte for byte. Added `/8` refusal cases (label and
  digest, alone and crossed), a `/8` chain-at-every-layer pair for the activation
  marker, and a test that `/9` states the writer exactly and keeps no "no writer"
  claim.
* **Independent inspection.** With the harness working, the module passed, so to
  test the tests I applied 36 one-line mutants to the writer (scratch scripts, file
  restored byte-identical afterwards: dropped `O_EXCL`, `NOREPLACE`, `fsync`s,
  ACL, chain, listing, device, ownership and mode checks, rename ordering, and so
  on). **Seven survived**, all gaps in the tests, not the writer. Four checks were
  duplicated by a later check with the same reason, so no test pinned where they
  fire (file ACL at write, staging ACL at creation, the staging compare after its
  sync, the named-set entry compare before it is opened); three had no test (the
  recheck-stage file ACL, the named-set directory ACL, and `O_NONBLOCK` on
  read-opens). Six tests were added: stage assertions, an ACL appearing before the
  recheck and after the rename, a staging change during its sync, a FIFO swapped in
  at open under an alarm so a regression cannot hang the run, an `O_NONBLOCK` flag
  assertion, and "a swapped set name is never opened". All seven mutants then die.
  **No writer defect was found.**
* **Codex R2 re-review — documentation integrity (fixed).** The `/9` version
  paragraph (trust model lines 84-86) and this section said every assumption and
  requirement of TM-8 is byte-identical to `/8`, while the same record's closing
  statement of TM-8 is an assumption whose first clause `/9` changed. Narrowest
  correction: the paragraph now says the changed clause is an assumption of
  implementation state and is not byte-identical, that TM-1 to TM-7, §4, §5, §6 and
  the rest of TM-8 are byte-identical, and that every protection, storage rule,
  requirement, refusal, blocker and gate is unchanged in substance. Only the one
  paragraph changed in the record; the pin moved
  `a85a048e…6ef9` → `14a92ca8c2623d9523f7e3ffe91c2f854dfd411d7d974109a0035a44b11cb63e`
  (`sha256sum`, final). At the time of this correction `/9` had not yet been accepted (it is accepted in §4a), so the pin, `VERSION_9_EDITS`, the
  `/9` wording test (plus a check that the paragraph no longer claims TM-8's
  assumptions byte-identical) and the pin in `test_rp11_evidence_set.py` were
  updated; `/8` and every older digest still reconstruct byte for byte, and the
  first-drafted `a85a048e…` digest is now an explicit refused case labelled `/9`. No writer code, scope
  guard or other module changed.

## 4a. Codex final re-review and disposition

The R2 Claude session was interrupted after completing its coherent edits but before
this handback was written; Codex independently validated that preserved tree, and
this handback was completed afterwards by the documentation editor. Codex's final
read-only re-review of the exact current tree found **no unresolved implementation,
test, scope, trust-model, documentation, security or safety finding.**

Codex results on that tree (repository host, read-only):

| Selection | Codex result |
|---|---|
| `tests/test_rp11_evidence_set_writer.py` | 215 passed in 8.25s |
| the exact eight related modules after the R2 repin | 4,247 passed in 20.60s |
| all `tests/test_rp11_*.py` + `tests/web/test_p3_4_static_assets.py` + `tests/test_filesystem_layout.py` | 10,807 passed, 21 skipped in 74.04s |
| hook guards | all 40 passed |
| `sha256sum` of the trust model | `14a92ca8c2623d9523f7e3ffe91c2f854dfd411d7d974109a0035a44b11cb63e`, matching the pin |
| `git diff --check` | clean |

The 21 skips are exactly the documented ones: `RLIMIT_NOFILE` 2, unprovisioned
`RP11_LAUNCH_BUILD_ROOT` 16, opt-in host `Test` measurement 2, real-root 1. (Codex's
10,807 is one more than the 10,806 in §5 because Codex ran the final tree in one
selection, including the refusal case added after my module-by-module run.)

**Disposition: accepted for this inert, unwired writer slice only.** No gate is
closed. Every blocker stands, including `evidence-set-content-unverified`, and
`HOST_UNATTESTED` remains. Not claimed: canonical bot/web/Foundry suites,
`oracle-test`, root-owned real-path coverage, host contact or any operational
action. Uncommitted.

## 5. Verification

Repository host (not `oracle-test`), `venv-web` Python 3.14.4, unprivileged uid
1000, `-o tmp_path_retention_policy=failed`. **This section is Claude's pre-final,
module-by-module implementation evidence**; its rows are not the final tree (the
10,806 row predates one added refusal case). The exact final-tree evidence is
Codex's combined 10,807 run in §4a. This is a focused and related selection, **not the canonical full bot/web/Foundry suites**.

| Selection | Result |
|---|---|
| `tests/test_rp11_evidence_set_writer.py` | 215 passed |
| residual acceptance / activation marker / evidence root / evidence set / marker storage policy / host attestation contract / writer / scope guard (8 modules) | 4,247 passed, 0 failed, 0 skipped |
| all `tests/test_rp11_*.py` + `tests/web/test_p3_4_static_assets.py` + `tests/test_filesystem_layout.py` | 10,806 passed, 0 failed, 21 skipped (run module by module before the one added refusal case below; that case adds one pass, re-run in the 8-module row) |
| `tests/web/test_p3_4_static_assets.py` alone (scope guard) | 130 passed |
| `python3 .claude/hooks/test_guards.py` | 40 cases (26 refused, 14 allowed), all passed |
| `git diff --check` | clean (tracked); the two untracked files have no trailing whitespace |

The 21 skips print their reasons: `RLIMIT_NOFILE` above the hard limit (2), the
unprovisioned `RP11_LAUNCH_BUILD_ROOT` toolchain (16), opt-in host-`Test` pass-A
measurement (2) and a root-only case (1). One earlier run of the related selection
failed with 127 failures and 43 errors, all `Disk quota exceeded` in `/tmp` from
accumulated pytest directories; I removed my own `/tmp/pytest-of-foundry` and
re-ran with failed-only retention, giving the figures above. The same quota
exhaustion hit a single combined run of all `tests/test_rp11_*.py` during the R2
documentation remediation (about 830 failures and 2,400 errors, all in modules that
pass alone), because `/tmp` is shared with large review directories I do not own
and did not touch; I ran the 46 modules one at a time, removing only my own
`/tmp/pytest-of-foundry` between them. No test was changed to
absorb it.

Outside the selection above, `tests/test_route3_release_record.py` (run once with the
Handover edit in place) gave 799 passed, 3 skipped and **1 failed**:
`test_the_read_only_verifications_also_run_the_whole_gate[S2.1]`, a synthetic-host
shell check of Route 3 that this change does not touch. The same test fails
identically on an extracted clean `HEAD` on this host (S2.1 fails, S0.3 passes), so it
is pre-existing here; its disposition belongs to the Route 3 baseline, not this slice.
I did not look into its cause.

## 6. Files changed

New: `tools/rp11_evidence_set_writer.py`, `tests/test_rp11_evidence_set_writer.py`,
this handback. Changed: `docs/review/rp11-mount-residual-trust-model.md` (`/9`),
`tools/rp11_residual_acceptance.py` (pin), pointer text in
`tools/rp11_activation_marker.py`, `tools/rp11_evidence_root.py`,
`tools/rp11_evidence_set.py`, `tools/rp11_marker_storage_policy.py`; tests
`test_rp11_residual_acceptance.py`, `test_rp11_activation_marker.py`,
`test_rp11_evidence_root.py`, `test_rp11_evidence_set.py`,
`test_rp11_marker_storage_policy.py`, `tests/web/test_p3_4_static_assets.py`;
`docs/review/Handover information`. Nothing committed.

## 7. Next action

None for this slice; it is accepted (§4a), and publication is the maintainer's.
Separately gated and not started: wiring
under the keeper lock, the root's mount judgement, provisioning, and any real-host
rehearsal.
