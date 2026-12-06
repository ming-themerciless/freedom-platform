# RP-11 retained-activation semantic review of one loaded evidence set — handback

2026-12-06 · Implementer: Claude · **Codex independent read-only review complete, no
unresolved finding: accepted for this inert, unwired retained-review slice only**
(§8, with Codex's test evidence). Uncommitted, on top of `09983d9`. The earlier
"review pending" and "no `pytest` result" states are superseded history (§5). No gate
closes.

**A loaded bundle that passes this review is consistent, unexpired bytes, nothing
more. It performs no adoption or recovery act.** Nothing is provisioned, written to
a real path or contacted. `oracle-test` was not used.

## 1. Behavior delivered

All in `tools/rp11_evidence_set.py`; no new module, no scope allowlist change, and
no rule, signature or behavior change in `tools/rp11_marker_storage_policy.py`.

* **New public operation** `review_evidence_set_retained_activation`, all inputs
  keyword-only and without default: `activation_id`, `attempt_id`, `candidate`,
  `marker`, `host`, `actors`, `effective_uid`, `clock`. **No lock and no mount
  table**: `retained_activation_problems` takes neither.
* **Order, each once:** `load_evidence_set`; `set_name` of the same two
  identifiers; `clock()`; the unchanged `retained_activation_problems` on **the
  very tuple the load returned**. The five other stated values are forwarded
  unaltered and unchecked. No rule is restated, added or relaxed.
* **No caller-selected** root, path, directory name, file name, cap, bundle or
  relaxation.
* **New result type** `RetainedActivationSetReview`: `directory_name`, `files`
  (that tuple, left out of `repr`) and `problems` (the policy's, unaltered), and
  the property `standing_blockers`, always `BLOCKERS`. Construction requires the
  exact types, a name `set_name` makes, the loader's 17-name sorted shape within
  each cap and a tuple of non-empty exact strings; anything else raises
  `PolicyRefused("retained-set-review")`.
* **Refusals stay apart.** `ObservationRefused` and every other exception from the
  load, the clock or the policy pass through uncaught and yield no review. A
  semantic refusal is a returned review with problems.
* **Unchanged:** `observe_evidence_set`, `load_evidence_set`,
  `review_evidence_set_pre_publication`, `PrePublicationSetReview`,
  `evidence_set_problems`, `BLOCKERS` and every refusal. None of them calls the new
  review or the retained policy.

## 2. Choices put to the reviewer

1. **A distinct result type.** `PrePublicationSetReview` names the other
   judgement, so reusing it would make its name and docstring untrue. The new type
   shares only the three private shape checks; neither type inherits from the
   other. The few lines of construction are repeated on purpose, to leave the
   reviewed type untouched.
2. **`clock`, not `now`**, read once after the load, so the expiry checks are not
   answered with an instant that predates the load. The clock remains the caller's.
3. **No early authority check.** An unauthorized `effective_uid` still loads; the
   policy then returns `writer-unauthorized` without judging. Real read access is
   the root-only filesystem selection.
4. **The result keeps no other input** (`candidate`, `marker`, `host`, `actors`,
   the uid or the instant). A later composition must not assume them.

## 3. Trust model `/8`

Version 7 said of the content load that **its only caller is the pre-publication
review**. The new operation calls it, so that statement became false. Successor
`rp11-mount-residual-trust-model/8`, SHA-256
`ac1cfe62522e61a38ececc2ba51158379a68d972c6c3f594e0e1f84b6a790d7c` (`sha256sum`);
the superseded `/7` is `98491f3b…a2e2`. Changes: the header; one introduction
paragraph; one clause of §2 on the load; one added sentence of §2 on the new review
(with the re-wrap of the sentence that follows it). **TM-1 to TM-8**, §4, §5, §6
and every protection and storage rule, refusal, blocker and gate are unchanged. A
new test undoes exactly these edits and requires the `/7` digest (not run in the
implementation session; part of the focused module in §8).

The single pin is `tools/rp11_residual_acceptance.py`; the pre-issue record,
marker, publication, reconciliation, storage-policy and issuance judgements take it
from there. Records naming `/7` or earlier are refused; no real record exists.

## 4. Limits and blockers

* Empty `problems` adopt, recover and publish nothing and grant no authority. All
  blockers stand, `evidence-set-content-unverified` and
  `mount-residual-host-unattested` included. Nothing shows authorship, identity,
  write-once history, retention, confirmation, any other set, real-host state, that
  any lock is or was held, that anything was published, or eligibility for
  recovery.
* `evidence-set-content-unverified` is deliberately not removed: the review is
  unwired, the metadata judge never sees it, and its comparison is with
  caller-stated values.
* The retained policy applies no publication window and judges the retained mount
  table, not a live one. It requires candidate and approval to be unexpired.
* Shape is not origin. A well-formed `RetainedActivationSetReview` can be built by
  hand, and `object.__new__` bypasses construction. Nothing consumes the type.
* The review is of the loaded bytes. The files can differ on disk during the clock
  reading, the judgement or at once afterwards, and no lock is taken.
* `candidate` and `marker` are caller statements. The keeper is not read, and the
  existing unwired reconciliation reader is neither called nor changed.
* The loader's limits ([loader handback §4](rp11-evidence-set-loader-handback.md))
  apply unchanged. The result holds the content in memory.
* Absent and not authorized: writer, publication, adoption, disposal, manual
  recovery, revocation, identity authentication, CLI, startup hook, issuance,
  recovery or service wiring.

## 5. Verification

*Superseded history: this section records the implementation session. Codex later ran
the selections below; current evidence and disposition are in
[§8](#8-codex-independent-review-and-disposition-2026-12-06).*

**The tests of this tree have not been run.** The implementation session was
non-interactive and its permission mode required approval for `pytest` and for
`python3 .claude/hooks/test_guards.py`. No other route to running them was tried.
The new and changed tests were written and checked by reading only and **have not
been shown to pass**. Figures in the earlier handbacks belong to earlier trees.

What ran: `sha256sum` of the trust model, matching the pin as written; and
`git diff --check` (clean; tracked files only, so this new untracked file is not
covered). No guard or hook file changed. The scope guard
`tests/web/test_p3_4_static_assets.py` is part of the unrun selection.

New tests in `tests/test_rp11_evidence_set.py` cover: the exact signature and
absence of lock, mount and bundle inputs; every input required; single load, clock
read and judgement in order; pass-through identity of the tuple and of every
forwarded value; derived directory selection; the policy's answer for forwarded
values and altered bytes; observation refusals and other exceptions passing
through; later bytes neither judged nor returned, and a new load on the next call;
malformed hand-built reviews of both types and malformed answers; no write, lock,
keeper access, log or output; content kept from `repr`; neither review nor the
observer or loader reaching the other judgement; containment. Trust-model and pin
tests move to `/8`, with `/7` added as superseded.

To run, local, `TEST_DATABASE_URL` unset, temporary trees and invented bytes only:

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
python3 .claude/hooks/test_guards.py
git diff --check
```

Earlier slices record `/tmp` quota exhaustion invalidating runs.

## 6. Files changed

* `tools/rp11_evidence_set.py` — review operation, result type, docstrings.
* `tools/rp11_residual_acceptance.py` — version and SHA-256.
* Docstrings only: `tools/rp11_evidence_root.py`,
  `tools/rp11_marker_storage_policy.py`, `tools/rp11_activation_marker.py`.
* `docs/review/rp11-mount-residual-trust-model.md` (`/8`).
* Tests: `test_rp11_evidence_set.py` (review tests; hand-built, containment,
  loader-isolation and pin tests revised), `test_rp11_residual_acceptance.py`,
  `test_rp11_activation_marker.py`, `test_rp11_host_attestation_contract.py`,
  `test_rp11_marker_publication.py`, `test_rp11_marker_recovery.py`,
  `test_rp11_marker_storage_policy.py`, `test_rp11_evidence_root.py`; a comment
  only in `tests/web/test_p3_4_static_assets.py`.
* Documents: this file, a later-change note in the pre-publication set review
  handback, handover, implementation plan §20, active delivery plan, status, change
  log.

## 7. Deployment and next action

No deployment, migration or recovery effect: nothing imports the module. No
commit, push, host contact, source acquisition, provisioning, real approval or
evidence record or identity, A-2/AUTH, SA-2 build or install, service activation,
`run_pass_a`, rehearsal, staging or production.

*Superseded history:* the next action at implementation was Codex independent
read-only review, including execution of §5. That review is complete (§8).

## 8. Codex independent review and disposition (2026-12-06)

**Disposition:** no unresolved implementation, safety, security, trust-model, scope
or documentation finding within this inert, unwired retained-review slice;
**accepted for this slice only.** This supersedes the "review pending" and "no
`pytest` result" states above and elsewhere, which are history.

**Codex evidence**, independent, on the final implementation tree, before this
documentation-only update; local, unprivileged, `TEST_DATABASE_URL` unset, invented
bytes and temporary directories only (selections overlap):

| Check | Result |
|---|---|
| Focused `tests/test_rp11_evidence_set.py` | **1,661 passed** in 4.65s; 0 failed, 0 skipped |
| Related 13-module RP-11 selection (§5, first command) | **6,135 passed** in 27.71s; 0 failed, 0 skipped |
| Scope selection (§5, second command) | **691 passed** in 2.13s; 0 failed, 0 skipped |
| `.claude/hooks/test_guards.py` | all 40 cases passed (26 refused, 14 allowed) |
| `git diff --check` | clean |
| Trust-model SHA-256 | `ac1cfe62522e61a38ececc2ba51158379a68d972c6c3f594e0e1f84b6a790d7c`, independently matched the pin |

**Reviewed points:**

* exactly one load, then the clock, then exactly one call of the unchanged retained
  policy;
* the exact tuple the load returned is the one judged and retained;
* the directory name is fixed by derivation from the two identifiers;
* `candidate`, `marker`, `host`, `actors` and `effective_uid` are forwarded without
  substitution;
* no lock, mount-table, path or bundle input;
* observation exceptions remain exceptions and semantic problems remain returned
  problems;
* the result is a distinct, exact, immutable type, with content excluded from
  `repr`;
* a hand-built shape is explicitly not proof of origin;
* observer, loader and pre-publication review behaviors are unchanged;
* no duplicated rule, writer, keeper read, lock acquisition, adoption, recovery
  action, authentication, wiring or side effect;
* trust model `/8` differs from `/7` only in implementation-state wording, and `/7`
  is refused;
* all standing blockers remain, including `evidence-set-content-unverified` and
  `HOST_UNATTESTED`.

**Not done:** no canonical suite, `oracle-test`, real `/proc` observer run,
root-owned real set, host contact, source acquisition, provisioning, real approval
or evidence record or identity, A-2/AUTH, SA-2 build or install, service activation,
`run_pass_a`, rehearsal, staging or production. All gates remain.
