# RP-11 activation marker contract precursor — handback

2026-11-30 · Implementer: Claude · **Codex final review: no unresolved
implementation or safety finding** (§6a) · inert and unwired · uncommitted.

**Nothing is activated, published or enforced.** No candidate, marker, evidence
or attestation exists, no host was observed and no gate closes.
`mount-residual-host-unattested` still refuses every issue, release and impact
judgement. **Startup and the current approval code are unchanged, so they still
accept an `rp11-current-approval/1` record with no marker.** The rule below is a
source-reviewed contract, not a control.

**Later (2026-11-30).** An inert
[marker publication precursor](rp11-marker-publication-handback.md) now exists;
its [Codex final review](rp11-marker-publication-handback.md#5a-codex-final-review)
left no unresolved implementation or safety finding. It resolves none of the §6a blockers for wiring or policy. The
rest of this document is the record of the contract slice.

## 1. Owner decision implemented

A release may not rest solely on the TM-7 and TM-8 undertakings; confirmation is
a prerequisite to activation. This answers the first question of the
[attestation handback §3](rp11-host-attestation-contract-handback.md#3-undecided--not-chosen-here)
(no) and the second as far as it must: **a failed or missing confirmation
activates nothing.** It supersedes the post-release confirmation.

## 2. Delivered

* `tools/rp11_activation_marker.py` (new): pure, imported by nothing.
  `activation_problems` judges stated bytes and returns fixed codes.
  * **Candidate** `rp11-approval-candidate/1`, state `candidate`: the keys of the
    current approval record. The unchanged approval judgement refuses it.
  * **Marker** `rp11-activation-marker/1`: the final confirmation and completion
    certificate.

  | Bound | Compared with |
  |---|---|
  | exact candidate bytes (SHA-256, length) | the supplied candidate; the bytes read back must equal it |
  | activation id; attempt id and start | required arguments; the candidate's own activation id |
  | candidate read-back instant | the stated read-back |
  | host identity, trust-model version and digest | required argument; the code's pins |
  | pre-issue attestation digest | the record, judged again as of the read-back |
  | residual snapshot and acceptance digests | the evidence, judged for this table and attempt |
  | TM-7 `held-through-confirmation-observation`, TM-8 `held-as-of-observation`, each with evidence digest and length | computed from the supplied bytes; no reuse |
  | confirmer identity and role | required argument |

  Order: record issue ≤ attempt start ≤ read-back ≤ observation start ≤
  observation end ≤ attestation ≤ now < candidate expiry. Lifetime at most 15
  minutes. Missing, truncated, non-canonical, extra, boolean or mismatched
  content refuses.
* **The marker claims no future fact.** It has no field for its publication,
  location, read-back or digest, and no `activated` flag.
* **Trust model `rp11-mount-residual-trust-model/3`**, re-pinned. TM-7 ends at the
  end of the confirmation observation, the last observation before the marker.
  The activation act is the trusted atomic publication of the marker; TM-7 covers
  neither it, the gap before it, nor anything after. TM-8 is confirmed only as of
  the observation and never for the marker. §5 and §6 aligned. TM-1 to TM-6 and
  §4 are unchanged.
* `tools/rp11_host_attestation_contract.py`: now the pre-issue record only,
  schema `/2`. `confirmation_problems` and its schema are removed.
* **Old records refuse:** acceptance records under model `/1` or `/2`; pre-issue
  `/1`; the single `rp11-host-attestation/1`; the post-release confirmation `/1`;
  an `rp11-current-approval/1` record offered as candidate.
* Policy and acceptance modules: docstrings and the trust-model pin only. One-file
  scope declaration with its narrowness test; importer tests updated.

## 3. Choices to check

Reversible technical choices made here:

* A **separate candidate schema** rather than the current record format. With the
  current format, a bare candidate at the current name would activate under
  today's startup. Cost: the publication review and startup cannot yet judge a
  candidate (§4).
* The candidate's other fields are checked **for form only**.
* Candidate expiry is judged at `now`. No separate age limit applies to the
  confirmation; the 15-minute lifetime and the ordering already bound it.
* The pre-issue record is judged as of the candidate read-back. Nothing checks
  that it preceded the writing of the candidate.
* The host identity, including boot id, must equal the one supplied. A caller who
  supplies the current boot id refuses after a restart.
* The post-release confirmation was removed rather than kept beside the marker.

## 4. Open before any wiring

| Item | State |
|---|---|
| Startup requires candidate **and** marker, and no longer accepts a bare current record | not designed or done; **until then the owner's rule is not enforced** |
| Pre-publication semantic review of candidate bytes (`review_proposed_publication` refuses them) | not done |
| Issue order, rehearsal contract and approval procedure: candidate write, read-back, confirmation, marker publication. They still describe one swap of the current record | not rewritten; the [approval procedure](../operations/rp11-current-approval-procedure.md) was not edited |
| The atomic, durable publication of the marker; what a startup does with a marker after a restart; revocation of a marker or candidate | not designed |
| Whether an unactivated candidate may be reused by a later attempt (the contract alone would allow it within its lifetime), and its cleanup | undecided |

**Still undecided, unchanged by the owner decision:** where candidate, marker,
records and evidence are kept and under what names; the writer; retention and
disposal; which identity and role may attest or confirm, and whether they may be
the same; per-issue owner approval and whether the marker binds it; whether TM-8
should name the attestation records and evidence; how host identity, outcomes,
evidence and instants are obtained.

Because TM-8 says location, writer and retention are not decided, a confirmer
has no sound basis to record `held-as-of-observation` until they are. So **no
honest marker can be made today.**

## 5. Limits

* All content is stated. Fabricated bytes that match each other return no problem.
* The judgement is at one instant. It cannot bound or detect how long afterwards a
  marker is published; a later reader must judge expiry again.
* The interval from the observation end to publication is covered by no assumption
  about quiescence, only by trust in the writer (TM-1).
* The read-back and observation instants are stated, not measured.
* The checkout-parent impact judgement has no marker; for it TM-7 still runs until
  the change is made, without confirmation.

## 6. Verification

Claude, locally as an unprivileged user, `TEST_DATABASE_URL` unset, invented bytes
and synthetic trees only. Interpreter
`/opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -rs -p no:cacheprovider`.

| Check | Result |
|---|---|
| `test_rp11_activation_marker.py`, `test_rp11_host_attestation_contract.py`, `test_rp11_residual_acceptance.py`, `test_rp11_issuance_policy.py`, `test_rp11_mount_residual.py`, `test_rp11_issuance_contract.py`, `test_rp11_publication_review.py` | **2,182 passed**, 0 failed, 0 skipped (458 in the marker module) |
| `tests/web/test_p3_4_static_assets.py`, `tests/test_filesystem_layout.py`, the observer's one containment test | **133 passed** |
| the two role-import and dynamic-program scans in `test_rp11_cleanup.py` | **2 passed** |
| `test_rejected_scope_absent.py`, `test_storage_claim_vocabulary.py` | **387 passed, 2 failed, 7 skipped** (`TEST_DATABASE_URL` not configured) |

| `test_rp11_a3_projection.py`, `test_filesystem_layout.py`, `test_rp11_issuance_contract.py` (they read the edited documents) | **332 passed** |
| `test_route3_release_record.py` (reads the edited documents) | **346 passed, 1 failed, 3 skipped** (disposable-host-only cases) |

The release-record failure is
`test_the_read_only_verifications_also_run_the_whole_gate[S2.1]`, the case the
mount residual slice already recorded in the change log. Its test, tool and
runbook are unchanged here; the cause was not investigated and no baseline-tree
run was made. One earlier combined run of these four modules ended with 13
failures and 121 errors after `/tmp` hit its quota (`Disk quota exceeded`); two
temp trees from my own runs were removed and the modules rerun as above.

The other two failures are those earlier slices disclosed: local `jeepney` missing, and
the "nothing is saved" wording at line 90 of the approval procedure.

Not run: `test_rp11_current_approval.py` and the rest of
`test_rp11_issuance_observer.py` (they read the test process's real `/proc`); the
other RP-11 modules; the canonical suites; anything on `oracle-test`.

## 6a. Codex final review

As relayed to Claude with this documentation task. **Final disposition: no
unresolved implementation or safety finding.**

Source review accepts that:

* a separate candidate remains invalid to the unchanged startup;
* a missing, malformed or mismatched marker refuses;
* the marker binds the exact candidate and its read-back, the activation and
  attempt, the host and trust model, the pre-issue and residual evidence and the
  confirmation evidence;
* trust model `/3` and old records fail closed;
* `HOST_UNATTESTED` and the wiring are unchanged.

| Codex independent run | Result |
|---|---|
| seven focused modules | **2,182 passed** in 7.34s |
| combined static, filesystem, observer containment, A-3 and issuance contract selection | **457 passed** in 2.72s |
| the two cleanup scope scans | **2 passed** in 0.17s |

`git diff --check` was clean. The runs precede this documentation-only update.
Codex reported no rerun of the broader guards: the rejected-scope,
storage-vocabulary and release-record figures in §6, including their failures,
remain Claude's only.

**Retained as explicit blockers** (detail in §4 and §5). Acceptance of the source
resolves none of them:

1. the atomic marker writer and its procedure;
2. the uncontrolled interval from the confirmation observation to publication;
3. storage, writer, retention and the authorized identities;
4. semantic review of candidate bytes;
5. startup wiring;
6. binding of owner approval;
7. candidate cleanup and retry.

This accepts the source of an inert precursor. It accepts no host, evidence,
attestation or marker, enforces nothing and closes no gate.

## 7. Boundaries and next action

No commit, push, host or `oracle-test` contact, real `/proc` read, provisioning,
source acquisition, real approval, A-2 or AUTH grant, SA-2 build or install,
activation, `run_pass_a`, rehearsal, staging or production action. No migration or
data change. Rollback is discarding the uncommitted change.

**Next:** no review is outstanding for this precursor. The §6a blockers come
before any wiring, which is not authorized by this review.
