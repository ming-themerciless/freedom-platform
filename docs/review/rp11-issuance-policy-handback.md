# RP-11 layout and issuance policy — handback

**2026-11-29 · Claude implementation and Codex independent review complete
for the inert checker.** Inert and unwired.
Uncommitted, on top of the earlier uncommitted slices, which are preserved.

## Delivered

| File | Change |
|---|---|
| [candidate](rp11-single-host-layout-issuance-candidate.md) (new) | disposable-host layout, release order, concurrency, failure, revoke, restore; decisions kept apart from candidate controls |
| `tools/rp11_issuance_policy.py` (new) | pure judge of stated facts: `candidate_problems`, `publication_problems`, `release_problems`, `revocation_problems`. Standard library only; builds no record |
| `tests/test_rp11_issuance_policy.py` (new) | synthetic facts; one `tmp_path` case showing the real loader refuses a `0770` ancestor |
| `tests/web/test_p3_4_static_assets.py` | one-file list `PERMITTED_RP11_ISSUANCE_POLICY_PRECURSOR` and its narrowness test |
| [procedure](../operations/rp11-current-approval-procedure.md) | one pointer to the candidate in §3 |

The loader, composition and approval adapter were outside this slice. Codex
checked the tracked v40 paths and verified the manifest JSON and concrete plan
against their reviewed SHA-256 values.

## R2 (2026-11-29): single host, attending owner

R1's C-8 wrongly assumed a remote authority could hold a cancellation. R2
supersedes the last R1 row below and the `PendingAuthority` and
`CancellationRecord` types, which are removed.

| Direction | Change |
|---|---|
| approval only under the lock | step `owner-approved` follows `lock-acquired`; `ApprovalEvidence` (`source` attending owner, `under_lock`, `approved_utc`) and `lock_acquired_utc`; an answer older than the acquisition is `approval-before-lock`, so a retry needs a new one |
| same lock for revocation; exact id | `RevocationReadBack.activation_id`; a present record for another id is `activation-mismatch`; absence needs no id and no state |
| A-1 apart from byte verification | `ReviewEvidence`/`bundle-reviewed` renamed `ByteVerification`/`bundle-verified`; candidate §4 tabulates the three acts |
| timing | candidate §4–§6; procedure §3 now states the lock, fresh approval and exact-id readback |

The record's `issued_utc` is part of the bytes presented for approval. The
owner's separate attended decision must follow preparation of those bytes and
the lock acquisition. Publication requires
`issued <= approved <= now < expires` and `lock acquired <= approved`.
The restore check uses the actual attended decision time, `approved_utc`.

Kept from R1: lock held through confirmation, release re-judging the pre-swap
facts, unchanged predecessor, absent/present coherence, UTC instants.

Limits: the lock, the asking and the times are the caller's statements. The wait
for the owner holds the lock and delays revocation. A revocation arriving after
the swap lands only after release.

## Historical R1 remediation (2026-11-29)

| Finding | Change |
|---|---|
| `release_problems` accepted `lock_held=False` | release judges the pre-swap facts with the same helper as publication (lock, predecessor, staged record, pending authority) and also needs `ReadBack.lock_held_through_confirmation` |
| `revocation_problems` accepted absent with `state="active"` | presence must be an exact boolean; absent needs `state=None`; present needs `revoked`, `superseded` or `narrowed`. `still-active`, `state-unconfirmed` (malformed or unknown), `contradictory` and `presence` are distinct |
| publication accepted `issued_utc` before `granted_utc` | `granted <= issued <= now < expires` |
| a revocation could be ignored when no record existed | new `PendingAuthority` recheck before the swap (new step `pending-authority-rechecked`); a `CancellationRecord` is needed to confirm a revocation; candidate C-8 |

Regression tests for each are in `tests/test_rp11_issuance_policy.py`.

Choices beyond the findings, for review:

* A revocation also needs the lock held through its confirmation.
* The cancellation record is required for **every** confirmed revocation, not only
  when no record existed: a pending issue can equally take a revoked record as its
  unchanged predecessor.

**Still open (R2).** Bundle sync, bundle naming and the post-swap keeper sync
rest on step labels. C-3's new activation id for an unused correction remains a
candidate only; the owner requirement is a new one after an actual attempt or a
restore.

## Review focus

* C-1 … C-8 in the candidate, especially C-8 and C-3.
* The root-only lock file, chosen because any user who can read a lock target can
  hold it.
* `BUNDLE_FILES` and the activation grammar are copied, not imported, and held
  equal by a test. This avoids widening the existing "nothing imports" guards.
* `RESERVED_TREES`: whether anything is missing.

## Findings to carry

* `/opt/freedom-blades` is recorded as `ubuntu`-owned on `oracle-test`, so the
  source checkout's parent is not protected. Not resolved here.
* **Resolved by the next inert slice:** `review_proposed_publication` runs the
  shared binding and A-3 checks without asserting that the proposed record is
  current, and identifies the exact record and fifteen bundle files for a later
  under-lock comparison. See the
  [pre-publication handback](rp11-prepublication-review-handback.md).
* The existing code compares only keeper against inputs for overlap; separation
  from capture, evidence and source trees is judged only by the new verifier
  (on stated facts) and the deployment check.

## Verification

Claude's session could not run pytest. Codex ran the focused R2 selection
locally. One test initially failed because missing owner approval also produced
digest-mismatch findings with no approved digest to compare. Codex corrected
the two comparisons and reran the selection: **2,462 passed in 15.53 seconds**,
with zero failures or skips. The tests covered fresh approval after lock
acquisition, retry, lock continuity and exact-activation revocation read-back.
They used synthetic data and involved no database or host rehearsal.

The final test command, from the repository root:

```text
env -u TEST_DATABASE_URL PYTHONDONTWRITEBYTECODE=1 \
  /opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -rs -p no:cacheprovider \
  tests/test_rp11_issuance_policy.py tests/test_rp11_current_approval.py \
  tests/test_rp11_a3_projection.py \
  tests/test_rp11_pass_a_inputs.py tests/test_rp11_pass_a_preflight.py \
  tests/test_rp11_pass_a_expectations.py tests/test_rp11_pass_a_continuation.py \
  tests/test_rp11_cleanup.py tests/web/test_p3_4_static_assets.py \
  tests/phase_5_0_evidence/test_no_execution.py tests/phase_5_0_evidence/test_rp11_capture.py \
  tests/phase_5_0_evidence/test_rp11_retention.py tests/test_r5_runner.py
```

## Effects and next action

No deployment, migration or recovery effect. No host contact, `sudo`, build,
install, `run_pass_a`, acquisition, grant, record, systemd, secret, staging,
production, commit or push.

**Disposition:** the checker is ready for continued inert development. The
layout and procedure still require real host observations and a reviewed
rehearsal. See [candidate §8](rp11-single-host-layout-issuance-candidate.md#8-open-before-any-provisioning).
