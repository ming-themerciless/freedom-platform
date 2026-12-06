# RP-11 pre-publication semantic review of one loaded evidence set — handback

*Later change (2026-12-06): this slice was committed at `09983d9`. A
retained-activation semantic review in the same module also calls the load, and
trust model `/8` replaced `/7`
([retained set review handback](rp11-evidence-set-retained-review-handback.md)).
The pin and "only caller" statements below are history; this review itself is
unchanged.*

2026-12-05 · Implementer: Claude · **Codex independent read-only review complete, no
unresolved finding: accepted for this inert, unwired composed-review slice only**
(§8, with Codex's test evidence). Uncommitted, on top of `ef166f4`. The earlier
"review pending" and "no `pytest` result" states are superseded history. No gate
closes.

This is not the earlier
[pre-publication semantic review](rp11-prepublication-review-handback.md) of a
proposed current-approval record and its 15-file source bundle. This one is about
the 17-file activation evidence set.

**A loaded bundle that passes this review is consistent bytes, nothing more.**
Nothing is provisioned, written to a real path or contacted. `oracle-test` was not
used.

## 1. Behavior delivered

All in `tools/rp11_evidence_set.py`; no new module, no scope allowlist change, and
no change to `tools/rp11_marker_storage_policy.py` behavior.

* **New public operation** `review_evidence_set_pre_publication`, all inputs
  keyword-only and without default: `activation_id`, `attempt_id`, `candidate`,
  `marker`, `lock`, `host`, `mounts`, `actors`, `effective_uid`, `clock`.
* **Order, each once:** `load_evidence_set`; `set_name` of the same two
  identifiers; `clock()`; the unchanged `pre_publication_problems` on **the very
  tuple the load returned**. The seven other stated values are forwarded unaltered
  and unchecked. No rule is restated, added or relaxed.
* **No caller-selected** root, path, directory name, file name, cap or bundle.
* **New result type** `PrePublicationSetReview`: `directory_name`, `files` (that
  tuple, left out of `repr`) and `problems` (the policy's, unaltered). The property
  `standing_blockers` is always `BLOCKERS`; it is not a field and cannot be stated.
  Construction requires the exact types, a name `set_name` makes, the loader's
  17-name sorted shape within each cap, and a tuple of non-empty exact strings;
  anything else raises `PolicyRefused("set-review")`.
* **Two kinds of refusal stay apart.** `ObservationRefused` and every other
  exception from the load, the clock or the policy pass through uncaught and yield
  no review. A semantic refusal is a returned review with problems.
* **Unchanged:** `observe_evidence_set`, `load_evidence_set`,
  `evidence_set_problems`, `BLOCKERS` and every refusal. Neither of the first two
  calls the review or the policy.

## 2. Choices put to the reviewer

1. **`clock`, not `now`.** The policy states that a writer must read the clock
   after the named set is read again. This operation does that reading itself, so
   a precomputed instant would always predate it and let the load fall outside the
   30-second window and the expiry checks. The clock is injected, as in the
   unwired publisher, and read once after the load. It remains the caller's: a
   clock returning a stale instant is not detected.
2. **No early authority check.** An unauthorized `effective_uid` still loads, and
   the policy then returns `writer-unauthorized` without judging. Checking first
   would restate a policy rule here. Real read access is the root-only filesystem
   selection.
3. **The result keeps no other input.** It does not record `candidate`, `marker`,
   `lock`, `host`, `mounts`, `actors`, the uid or the instant, so it cannot show
   against what the problems were computed. A later composition must not assume it.
4. **`standing_blockers` on the result**, so that empty `problems` cannot be read
   as an unblocked set.
5. `HostIdentity` is imported through the storage policy module, so that the
   attestation contract gains no new importer.

## 3. Trust model `/7`

Version 6 said of the content load that it **has no caller**. The review calls it,
so that statement became false. Successor `rp11-mount-residual-trust-model/7`,
SHA-256 `98491f3bbdfb5d306a5753c4a83c0024f3e770e198642d1b5cc30712fc4ea2e2`
(`sha256sum`); the superseded `/6` is `ff39e8a2…f2b0`. Changes: the header and
introduction; one clause of §2 on the load; one added sentence of §2 on the
review. **TM-1 to TM-8**, §4, §5, §6 and every protection and storage rule,
refusal, blocker and gate are unchanged. TM-8's sentences that the observers and
their judges cover nothing of what a set holds, and that the only loader is the
load of §2, remain true. A new test undoes exactly these edits and requires the
`/6` digest (not run in the implementation session; Codex's later runs are in §8).

The single pin is `tools/rp11_residual_acceptance.py`; the pre-issue record,
marker, publication, reconciliation, storage-policy and issuance judgements take
it from there. Records naming `/6` or earlier are refused; no real record exists.

## 4. Limits and blockers

* Empty `problems` publish nothing and grant no authority. All blockers stand,
  `evidence-set-content-unverified` and `mount-residual-host-unattested` included.
  Nothing shows authorship, identity, write-once history, retention,
  confirmation, any other set or any real host.
* `evidence-set-content-unverified` is deliberately not removed: the review is
  unwired, the metadata judge never sees it, and its comparison is with
  caller-stated values.
* Shape is not origin. A well-formed `PrePublicationSetReview` can be built by
  hand, and `object.__new__` bypasses construction. Nothing consumes the type.
* The review is of the loaded bytes. The files can differ on disk during the
  clock reading, the judgement or at once afterwards, and no lock is taken.
* `mounts` is the caller's live table. It is compared by the policy with the
  retained one and is not tied to the load's own mount-table readings.
* The keeper candidate and marker are not read. The lock acquisition is not shown
  to be held.
* The loader's limits ([loader handback §4](rp11-evidence-set-loader-handback.md))
  apply unchanged. The result holds the content in memory.
* Absent and not authorized: writer, publication, disposal, recovery, revocation,
  identity authentication, CLI, startup hook, issuance or service wiring.

## 5. Verification

*Superseded history: this section states the position at the end of the
implementation session. Codex's later execution of these selections is recorded in
§8.*

**The tests of this tree have not been run.** The implementation session's
permission mode required approval for `pytest`, and for writing or running a
helper script, and none was given. No other route to running tests was tried. The
new and changed tests were written and checked by reading only and **have not been
shown to pass**. The hook guards were not changed and not run. What ran:
`sha256sum` of the trust model, and `git diff --check` (clean, tracked files; this
new file is untracked).

New tests in `tests/test_rp11_evidence_set.py` cover: the exact signature; single
load, clock read and judgement in order; pass-through identity of the tuple and of
every forwarded value; derived directory selection; the policy's answer for each
forwarded value and for altered bytes; observation refusals and other exceptions
passing through; nothing suppliable in place of the load; later bytes neither
judged nor returned; malformed hand-built reviews and answers; no write, lock,
keeper access, log or output; content kept from `repr`; containment. The existing
trust-model and pin tests were moved to `/7`, with `/6` added as superseded.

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
* `docs/review/rp11-mount-residual-trust-model.md` (`/7`).
* Tests: `test_rp11_evidence_set.py` (review tests; containment, loader-isolation
  and pin tests revised), `test_rp11_residual_acceptance.py`,
  `test_rp11_activation_marker.py`, `test_rp11_host_attestation_contract.py`,
  `test_rp11_marker_publication.py`, `test_rp11_marker_recovery.py`,
  `test_rp11_marker_storage_policy.py`, `test_rp11_evidence_root.py`; a comment
  only in `tests/web/test_p3_4_static_assets.py`.
* Documents: this file, a later-change note in the loader handback, handover,
  implementation plan §20, active delivery plan, status, change log.

## 7. Deployment and next action

No deployment, migration or recovery effect: nothing imports the module. No
commit, push, host contact, source acquisition, provisioning, real approval or
evidence record or identity, A-2/AUTH, SA-2 build or install, service activation,
`run_pass_a`, rehearsal, staging or production.

*Superseded history:* the next action at implementation was Codex independent
read-only review, including execution of §5, with findings returning to Claude. That
review is complete (§8). This slice leaves no finding to remediate, and its
acceptance authorizes no further act.

## 8. Codex independent review and disposition (2026-12-05)

**Disposition:** no unresolved implementation, safety, security, trust-model, scope
or documentation finding within this inert, unwired composed-review slice;
**accepted for this slice only.** This supersedes the "review pending" and "no
`pytest` result" states above and elsewhere, which are history.

**Codex evidence**, independent, on the final implementation tree, before this
documentation-only update; local, unprivileged, `TEST_DATABASE_URL` unset, invented
bytes and temporary directories only (selections overlap):

| Check | Result |
|---|---|
| Focused `tests/test_rp11_evidence_set.py` | **1,510 passed** in 4.32s; 0 failed, 0 skipped |
| Related 13-module RP-11 selection (§5, first command) | **5,959 passed** in 28.37s; 0 failed, 0 skipped |
| Scope selection (§5, second command) | **691 passed** in 2.24s; 0 failed, 0 skipped |
| `.claude/hooks/test_guards.py` | all 40 cases passed (26 refused, 14 allowed) |
| `git diff --check` | clean |
| Trust-model SHA-256 | `98491f3bbdfb5d306a5753c4a83c0024f3e770e198642d1b5cc30712fc4ea2e2`, independently matched the pin |

**Reviewed points:**

* exactly one load, then the clock, then exactly one call of the unchanged semantic
  policy;
* the exact tuple the load returned is the one judged and retained;
* the directory name is fixed by derivation from the two identifiers;
* every other policy input is forwarded without substitution;
* observation exceptions remain exceptions and semantic problems remain returned
  problems;
* the result has an exact immutable shape, with content excluded from `repr`;
* a hand-built shape is explicitly not proof of origin;
* metadata observer and loader behaviors are unchanged;
* no duplicated rule, writer, keeper read, lock acquisition, authentication, wiring
  or side effect;
* trust model `/7` differs from `/6` only in implementation-state wording, and `/6`
  is refused;
* all standing blockers remain, including `evidence-set-content-unverified` and
  `HOST_UNATTESTED`.

**Not done:** no canonical suite, `oracle-test`, real `/proc` observer run,
root-owned real set, host contact, source acquisition, provisioning, real approval
or evidence record or identity, A-2/AUTH, SA-2 build or install, service activation,
`run_pass_a`, rehearsal, staging or production. All gates remain.
