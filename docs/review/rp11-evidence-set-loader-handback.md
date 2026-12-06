# RP-11 evidence set content loader — handback

*Later change (2026-12-05): this slice was committed at `ef166f4`. A pre-publication
semantic review in the same module now calls the load, and trust model `/7`
replaced `/6`
([set review handback](rp11-evidence-set-prepublication-review-handback.md)). The
"no semantic validator", "no caller" and pin statements below are history for the
module; they remain true of the load itself, which calls no validator.*

2026-12-05 · Implementer: Claude · **Codex independent read-only review complete,
no unresolved finding: accepted for this inert, unwired content-loader slice only**
(§7, with Codex's test evidence). Uncommitted. The earlier "pending review" and
"no test has been run" states are superseded; §5 keeps the implementation session's
record as history. **No gate closes.**

**Synthetic files are neither host observation nor attestation, and loaded bytes
are not verified content.** Nothing is provisioned, written to a real path or
contacted. `oracle-test` was not used.

## 1. Behavior delivered

All in `tools/rp11_evidence_set.py`; no new module and no scope allowlist change.

* **New public operation** `load_evidence_set(activation_id=…, attempt_id=…)`, and
  no other input. Root, set name, the 17 names, caps, mount table and filesystem
  policy are the existing fixed ones.
* **`observe_evidence_set` is unchanged in behavior:** metadata only, same
  signature, same order of examinations. Its sequence is now a private function
  that both operations call.
* **One observation of its own**, holding its own descriptors. After all 17 files
  are held and the listing is read again, and **before any byte is read**: every
  observed size is above zero and within its cap (`size`); then the observed facts
  are judged by the unchanged `evidence_set_problems`, and anything but exactly
  `BLOCKERS` is refused (`policy`).
* **Reading:** `pread` on the held descriptor only, at explicit offsets, never
  asking for more than one byte beyond the observed size; short or longer is
  `changed`. All files are read, then all read again and compared.
* **Then** the existing file, listing and directory rechecks, and **last** the
  second mount-table reading.
* **Result:** 17 `rp11_marker_storage_policy.EvidenceFile` values in sorted-name
  order. No semantic validator, parser or hasher is called.
* **No partial result:** any refusal, exception or interruption returns nothing,
  and so does a failure to close any held descriptor (`inaccessible:
  evidence-set`). Each is closed once; an interruption raised by a close is raised
  again after the others are closed. A close failure never replaces an earlier
  refusal.

## 2. Choices put to the reviewer

1. **The load enforces the metadata judgement before reading.** A set that falls
   short of the fixed filesystem policy yields no byte. The refusal carries no
   problem code, because root and mount codes name paths.
2. **One new refusal reason**, `policy`, in `ObservationRefused.REASONS`
   (`tools/rp11_issuance_observer.py`). No observation behavior changed there.
3. **Two content readings** follow the issuance observer's precedent. They add a
   comparison for a rewrite that timestamps would not show; they are not a
   snapshot.
4. **`EvidenceFile`'s `repr` shows its bytes.** The type is unchanged; keeping
   content out of logs is a caller obligation.
5. The loader imports one more private helper constant, `_CHUNK`.

## 3. Trust model `/6`

Version 5 said *No writer or loader exists*, which this made untrue. Successor
`rp11-mount-residual-trust-model/6`, SHA-256
`ff39e8a25d0266302f7df86c414ace15063a9c6a13417f335a0176c4121df2b0` (`sha256sum`);
the superseded `/5` is `458cf93e…7be1`. Changes: the header; one introduction
paragraph; one added sentence in §2; the first clause of TM-8's closing statement.
The observer's sentence *It reads no file content* stays true and is unchanged.
TM-1 to TM-7, §4, §5, §6 and every TM-8 assumption, requirement, protection and
storage rule are unchanged. A new test undoes exactly these edits and requires the
`/5` digest (not run by the implementation session; its module is in Codex's
passing selections, §7).

The single pin is `tools/rp11_residual_acceptance.py`; the pre-issue record,
marker, publication, reconciliation, storage-policy and issuance judgements take
it from there. Records naming `/5` or earlier are refused; no real record exists.

## 4. Limits and blockers

* Not an atomic snapshot. A same-length rewrite leaving every compared field
  identical, between a file being held and its first reading, or undone between
  examinations, is not seen. Nothing after the second mount-table reading is seen,
  and nothing is held after the return.
* No lock is taken and no effective uid read. A later caller needing the keeper
  lock must hold it.
* Reading may update access times, which are not compared.
* Memory: up to the sum of the caps, plus one file during the second reading.
* A mount-table descriptor's close failure is still ignored by the shared reader.
* An asynchronous interruption between an open and its being recorded, or inside a
  close before release, can leave that descriptor open.
* Traceback frames of a failed load may still reference bytes already read.
* All blockers are unchanged, `evidence-set-content-unverified` and
  `mount-residual-host-unattested` included. Absent and not authorized: writer,
  semantic validation of loaded bytes as a wired step, disposal, recovery,
  revocation, identity authentication, CLI, startup hook and any wiring.
* Not exercised: effective uid 0, a root-owned set, the real mount table.

## 5. Verification by the implementation session

*Superseded history (2026-12-05): the state before Codex's review. Current evidence
is in §7. The commands below define the selections §7 refers to.*

**No `pytest` result exists for this tree.** The implementation session's
permission mode required approval for every `pytest` invocation, and none could
be given. No other route to running the tests was tried. The new and changed tests
were checked by reading only and **have not been shown to pass**. The hook guards
were not changed and not run. What ran: `sha256sum` of the trust model, and
`git diff --check` (clean, tracked files; this new file is untracked).

For Codex or a session allowed to run them, local, `TEST_DATABASE_URL` unset,
temporary trees and invented bytes only:

```bash
/opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -rs -p no:cacheprovider \
  -o tmp_path_retention_policy=failed \
  tests/test_rp11_evidence_set.py tests/test_rp11_evidence_root.py \
  tests/test_rp11_issuance_observer.py tests/test_rp11_issuance_policy.py \
  tests/test_rp11_marker_storage_policy.py tests/test_rp11_marker_publication.py \
  tests/test_rp11_marker_recovery.py tests/test_rp11_activation_marker.py \
  tests/test_rp11_host_attestation_contract.py tests/test_rp11_residual_acceptance.py \
  tests/test_rp11_mount_residual.py tests/test_rp11_issuance_contract.py \
  tests/test_rp11_publication_review.py
/opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -rs -p no:cacheprovider \
  -o tmp_path_retention_policy=failed \
  tests/web/test_p3_4_static_assets.py tests/test_filesystem_layout.py \
  tests/test_rp11_a3_projection.py tests/test_rp11_cleanup.py \
  tests/test_rp11_current_approval.py
git diff --check
```

Earlier slices record `/tmp` quota exhaustion invalidating runs. The new bound
tests write files up to the largest cap.

## 6. Files changed

* `tools/rp11_evidence_set.py` — loader, shared private sequence, docstrings.
* `tools/rp11_issuance_observer.py` — refusal reason `policy`.
* `tools/rp11_residual_acceptance.py` — version and SHA-256.
* Docstrings only: `tools/rp11_evidence_root.py`, `rp11_marker_storage_policy.py`,
  `rp11_activation_marker.py`.
* `docs/review/rp11-mount-residual-trust-model.md` (`/6`).
* Tests: `test_rp11_evidence_set.py` (loader tests; containment and pin tests
  revised), `test_rp11_residual_acceptance.py`, `test_rp11_activation_marker.py`,
  `test_rp11_host_attestation_contract.py`, `test_rp11_marker_publication.py`,
  `test_rp11_marker_recovery.py`, `test_rp11_marker_storage_policy.py`,
  `test_rp11_evidence_root.py`.
* Documents: this file, a later-change note in the observer handback, handover,
  implementation plan §20, active delivery plan, status, change log.

## 7. Codex independent review and disposition (2026-12-05)

Codex reviewed the final implementation tree read-only. Claude recorded the result
here in a documentation-only follow-up; the figures below are Codex's, from before
that follow-up.

**Evidence.** Local, unprivileged, `TEST_DATABASE_URL` unset, invented bytes and
temporary directories only. The selections overlap and are not summed.

| Check | Result |
|---|---|
| Focused `tests/test_rp11_evidence_set.py` | **1,377 passed** in 3.97s, 0 failed, 0 skipped |
| Related 13-module RP-11 selection (§5) | **5,801 passed** in 26.97s, 0 failed, 0 skipped |
| Scope selection (§5) | **691 passed** in 2.09s, 0 failed, 0 skipped |
| `.claude/hooks/test_guards.py` | all 40 cases passed: 26 refused, 14 allowed |
| `git diff --check` | clean |
| Trust-model SHA-256 | `ff39e8a25d0266302f7df86c414ace15063a9c6a13417f335a0176c4121df2b0`, independently matched to the pin |

**Reviewed points.**

* `load_evidence_set` has its own descriptor-held observation.
* The selection and the 17-file listing are exact and fixed.
* The metadata policy and size bounds are applied before reading.
* Each held descriptor is read by bounded `pread`, twice.
* The `EvidenceFile` bundle is deterministic.
* All object, listing and directory rechecks are made, and the mount table is read
  last.
* Exception and close handling fail closed.
* The metadata-only observer is unchanged in behavior.
* There is no semantic validator, parser, hasher, writer or wiring.
* Trust model `/6` differs from `/5` only in implementation-state wording, and `/5`
  is refused.
* All blockers remain, including `evidence-set-content-unverified` and
  `HOST_UNATTESTED`.

**Disposition.** No unresolved implementation, safety, security, trust-model, scope
or documentation finding within this inert, unwired content-loader slice.
**Accepted for this slice only.** The limits of §4 stand.

**Not done.** No canonical suite, `oracle-test`, real `/proc` observer run,
root-owned real set, host contact, source acquisition, provisioning, real approval
or evidence record or identity, A-2/AUTH, SA-2 build or install, service
activation, `run_pass_a`, rehearsal, staging or production. All gates remain.
