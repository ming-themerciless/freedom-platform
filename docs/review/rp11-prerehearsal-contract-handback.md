# RP-11 pre-rehearsal contract — handback

**2026-11-30 · Claude implementation and remediation, through R2. Codex final
re-review complete: no unresolved implementation or safety finding (§5a).**
Inert, unwired, uncommitted, on top of `bc278dc` and the earlier uncommitted
slices, which are preserved. No host was contacted or changed.

## 0. R2: the current design

It replaces two limitations the R1 version accepted: a review of an earlier
attempt with unchanged bytes passed, and mounts were seen as mount points only.

* **Fresh semantic review per attempt, bound exactly.** `IssuanceFacts` states the
  current `Attempt` (new 32-hex id, start) and every earlier `EndedAttempt`;
  `PublicationReviewEvidence` carries `attempt_id`. Order: record issue ≤ attempt
  start ≤ review ≤ lock ≤ approval ≤ comparison ≤ now < expiry. A reused id, a
  start before an earlier attempt ended, or a review of another attempt is
  refused, identical bytes included. `attempt-started` precedes
  `publication-reviewed` in `ISSUE_STEPS` and in the rehearsal `CASES`.
* **Full mountinfo.** The observer reports every field of every line
  (`MountFacts`). The policy refuses aliases, stacked, shadowed, id-mapped,
  ambiguous or device-inconsistent mounts on the judged chains and subtrees, and
  any filesystem type but `ext4` or `xfs` there (`/` included).
* **Explicit residual evidence, fail-closed.** Four things a table cannot show
  (`MOUNT_RESIDUALS`) need `MountResidualEvidence` for that exact table; missing,
  partial or stale evidence refuses. **No procedure produces it**, so these
  judgements and the rehearsal's `layout-observed` case cannot pass on a real host
  today. Detail: [candidate §2.1](rp11-single-host-layout-issuance-candidate.md#21-checkout-parent-selected-disposition-owner-recorded-2026-11-29).
* **No host or operational action.**

Completing the interrupted R2 work added the missing `attempt-started` case and
its conditions (attempt id and residual evidence), gave the integration test in
`tests/test_rp11_publication_review.py` the attempt and its id, with a refusal
for another id, and brought the records up to date. Before that, Codex's run had
**2 failed, 3,852 passed, 1 expected systemd skip**, `git diff --check` clean and
433 scope-guard tests passed.

## 1. R1: findings and remediation

Codex ran the selection of §6 on the first version of this slice: **2,685 passed,
1 expected systemd skip, 19.10s**. It then raised five findings. That figure
predates the changes below. F3's order and F4's replacement are extended by §0.

| Finding | Change |
|---|---|
| **F1** (blocking): the pre-provisioning, pre-acquisition gate required `rp11-source` to exist | `observe_checkout_parent` observes the parent chain and complete listing and walks the checkout only if listed. Appearing or disappearing during the call is `changed`; a listed link or non-directory is still refused. `impact_problems` accepts the checkout present or absent; a link, file or facts contradicting the listing match neither. The `source-acquisition` finding states `checkout_state` (must match) and `operations_evaluated` (`first-acquisition`, `re-acquisition`, `replacement`, all three in either state). No source is acquired. **The judgement of an issue still requires the checkout** |
| **F2** (blocking): a lifetime over 15 minutes was accepted | `MAX_APPROVAL_LIFETIME`, a constant, judged before the swap and at release: `record-lifetime` above exactly 15 minutes. The review now carries the record's own `issued_utc` (`PublicationReview.record_issued`, in the adapter, and in the evidence), and a different stated issue instant is `mismatch:reviewed-issue`. Instants must be exact `datetime` UTC values, so a subclass is not measured. Start-by only: no minimum, nothing about a running pass |
| **F3** (important): the full semantic review was under the lock | `publication-reviewed` moves before `layout-observed` and `lock-acquired`. Under the lock: predecessor recheck, owner approval, staging, then the comparison, last before the swap. Evidence order: record issue ≤ review ≤ lock ≤ approval ≤ comparison ≤ now < expiry. `under_lock` → `compared_under_lock`; `publication-review-stale` → `publication-comparison-stale` |
| **F4** (important): blanket refusal of mounts at `/opt` and the parent | Removed; C-10 withdrawn. The complete mount table is still required; identity aliases are still refused; C-6 (keeper and bundle root) is unchanged. The limit is recorded in candidate §2.1 (see §3) |
| **F5** (important): `revoke-waits-for-issuer` never unlocked | The case requires `LOCK_UN` and `released-after-proof`; the temp-tree test makes both calls through the recorder and then takes the lock from another descriptor |

## 2. The first version of the slice

It answered three earlier findings: a required pre-swap reviewed-publication
comparison and its evidence; observation and judgement of the selected checkout
parent with five impact items (candidate §2.1); and the
[rehearsal contract](rp11-issuance-rehearsal-contract.md) with
`tools/rp11_issuance_contract.py`. **No executor was written.**

Files, both versions: `tools/rp11_issuance_policy.py`,
`tools/rp11_issuance_observer.py`, `tools/rp11_issuance_contract.py` (new),
`tools/rp11_current_approval.py` (one review field; no startup rule changed), the
five matching `tests/test_rp11_*` files, `tests/web/test_p3_4_static_assets.py`
(scope list), the candidate, the rehearsal contract and the
[approval procedure](../operations/rp11-current-approval-procedure.md) §2.

**Existing test expectations that changed**, to check rather than take on trust:
the shared approval fixture lived 30 minutes and now lives exactly 15; several
ordering, stale and restore expectations follow the new order; the five mount
refusals are now acceptances; the procedure phrase pinned by the lifetime guard
is now "No startup code enforces 15 minutes".

## 3. Choices and limits for review

* **Statements are not facts.** The attempt id and start, the list of earlier
  attempts and the residual evidence are the issuer's. A false id, an unstated
  earlier attempt or an untrue residual statement is not detected. The adapter's
  `PublicationReview` carries no attempt id.
* **Mount residuals, open.** A procedure that clears the four residuals is not
  written. The accepted filesystem types are a reviewable choice. A passing
  result alone does not clear the checkout parent.
* **Impact gate evidence** has no attempt: only the table and a time not in the
  future are checked, so its age is unbounded.
* **Time-dependent review results** (window, A-3 state) are judged at the review,
  in the same attempt. The comparison checks bytes only; startup judges them
  again.
* **Absent checkout, creation criterion:** candidate §2.1 applies the existing
  rules (no changed command, account, path or ownership; root creating a direct
  child at setup is listed) to first acquisition. Check that this adds no policy.
* **Rehearsal** still needs the checkout present for `layout-observed`
  (precondition 7) and the residual evidence step (precondition 8). Acquisition
  keeps its own gate.
* Parent mode is exactly `0755`; ancestor gid is reported, not judged; the
  checkout's owner, mode and ACL are not judged. Impact outcomes are only
  `no-disruption` or `disrupts`. A leftover `.revoke` file is removed under the
  lock.

## 4. Other limits

* All evidence is stated. A review identity passed back as the rebuilt one, two
  consistently false instants, an invented trace or an untrue finding is not
  detected.
* Temp-tree tests are unprivileged, use the test user for `0:0`, use synthetic
  mount tables and inject the sync failure. They exercise no `capture`, `strace`,
  kill or power-loss case.
* The observer is not an atomic snapshot and sees no file attributes or
  capabilities. No startup code enforces 15 minutes.

## 5. Verification of the R2 tree

Claude, locally as an unprivileged user, `TEST_DATABASE_URL` unset:

| Check | Result |
|---|---|
| §6 first selection | **3,856 passed, 1 skipped** (`test_systemd_unit_control.py:1137`, host has no root-owned `env`), 0 failed |
| scope guards (`test_no_execution.py`, `test_p3_4_static_assets.py`, `test_filesystem_layout.py`) | **433 passed**, 0 skipped |
| §6 second selection | **383 passed, 2 failed, 7 skipped** (database not configured); the failures are the missing local `jeepney` and the procedure's "nothing is saved" phrase, both present in committed `HEAD` and unchanged here |
| `git diff --check` (tracked files) | clean |

These are focused runs, not the canonical full suites. Nothing ran on
`oracle-test`.

## 5a. Codex R2 independent re-review

**Disposition: no unresolved implementation or safety finding.**

* Independent focused run: **3,856 passed, 1 expected skip**
  (`tests/test_systemd_unit_control.py:1137`, no root-owned `env` executable),
  0 failed, in 22.37s. `git diff --check` was clean before the run.
* Source review accepts the attempt boundary, the exact attempt binding, the
  complete mountinfo parsing and judgement, and the explicit fail-closed
  residual-evidence design with its documented limitations.
* The two broader failures disclosed in §5 are not R2 regressions: the "nothing
  is saved" wording exists in committed `HEAD`, and the missing `jeepney` is a
  local environment dependency.

The run precedes the documentation-only update that records it. The limits in §3
and §4 stand, and this disposition closes no gate.

## 6. Commands

From the repository root:

```text
env -u TEST_DATABASE_URL PYTHONDONTWRITEBYTECODE=1 \
  /opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -rs -p no:cacheprovider \
  tests/test_rp11_issuance_contract.py tests/test_rp11_issuance_observer.py \
  tests/test_rp11_publication_review.py tests/test_rp11_issuance_policy.py \
  tests/test_rp11_current_approval.py tests/test_rp11_a3_projection.py \
  tests/test_rp11_pass_a_inputs.py tests/test_rp11_pass_a_preflight.py \
  tests/test_rp11_pass_a_expectations.py tests/test_rp11_pass_a_continuation.py \
  tests/test_rp11_pass_a_plan.py tests/test_rp11_cleanup.py \
  tests/test_filesystem_layout.py tests/web/test_p3_4_static_assets.py \
  tests/test_systemd_unit_control.py \
  tests/phase_5_0_evidence/test_no_execution.py tests/phase_5_0_evidence/test_rp11_capture.py \
  tests/phase_5_0_evidence/test_rp11_retention.py tests/test_r5_runner.py
```

and, separately, because earlier records disclose failures in them:

```text
env -u TEST_DATABASE_URL PYTHONDONTWRITEBYTECODE=1 \
  /opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -rs -p no:cacheprovider \
  tests/test_rejected_scope_absent.py tests/test_storage_claim_vocabulary.py
```

No file under `tools/phase_5_0_evidence/` was edited; the v40 pins were not
recomputed.

## 7. Boundaries and next action

No commit, push, host contact, observation, provisioning, source acquisition,
approval record, A-2 or AUTH grant, SA-2 build or install, activation,
`run_pass_a`, rehearsal, staging or production access. No deployment, migration or
recovery effect. No gate closes.

Codex re-review is complete (§5a). **Still open before any rehearsal:** the
[contract preconditions](rp11-issuance-rehearsal-contract.md#1-preconditions), a
reviewed executor, a reviewed residual-evidence procedure, and a written
first-setup procedure and acquisition argv for the §2.1 impact items.
