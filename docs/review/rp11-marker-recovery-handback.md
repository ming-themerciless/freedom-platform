# RP-11 activation marker reconciliation precursor — handback

2026-12-01 · Implementer: Claude · **Codex final re-review complete (§9): no unresolved finding within this inert slice; no gate closes.**
Inert and unwired · uncommitted.

**Nothing is adopted, activated, published, deleted or enforced.** The reader has
run only against fakes and temporary synthetic directories. No real candidate,
marker, evidence, keeper directory or current path exists. `mount-residual-host-unattested`
still refuses every issue, release and impact judgement. Startup and the current
approval adapter are unchanged. No gate closes.

## 1. Owner decisions applied (2026-12-01)

1. **One lock.** The publisher's lock *is* the keeper's issue and revocation lock.
   No second lock, no lock order.
2. A future startup or recovery path takes that lock and fully revalidates
   candidate and marker. `reconcile_activation_marker` is that contract.
3. A valid marker is accepted only after a directory `fsync` and a second read of
   identical bytes and metadata, including after an interrupted or
   `RecoveryRequired` publication.
4. Invalid, expired or mismatched state is `ManualRecoveryRequired`. Nothing is
   deleted, replaced or quarantined.
5. The short final-check-to-rename gap is **accepted** under the trusted-writer
   model. It is recorded as accepted, not as closed.

## 2. Delivered

* `tools/rp11_marker_recovery.py` (new). No command line, caller or startup hook;
  imported by nothing. Its module text is the contract.
* **Procedure:** validate the request and listed attestor and confirmer; open the
  directory from `/` following no link; `LOCK_EX|LOCK_NB` on the existing lock
  file; look at the marker.
  * **Absent → `MarkerInactive`**, after directory, lock and absence are checked
    once more. A marker appearing in that window is `marker-appeared`, manual
    recovery. A missing marker is never adopted.
  * **Present →** read marker and candidate (bounded, regular, one link, policy
    owner and mode, stable across the read); judge with the unchanged
    `activation_problems` and the full request (including the confirmation
    evidence); `fsync` the directory; read both again; require identical bytes
    and metadata; recheck directory and lock; take both clocks again and judge
    again; then `MarkerAdopted`.
* **Results** are returned, never raised: `MarkerAdopted` (digests, candidate
  expiry, `verified_utc`; a point-in-time statement, not a lease),
  `MarkerInactive`, `ManualRecoveryRequired` (`reason`, `stage`, `error`,
  `problems`; no path or content). Expiry is reported as `expired`; every other
  judgement problem as `judgement-refused`. Every exception, including
  `KeyboardInterrupt` and `SystemExit`, and a failed close, becomes manual
  recovery.
* **Read-only by construction.** The module reaches the system only through a
  facade with `open`, `stat`, `fstat`, `read`, `flock`, `fsync` and `close`. It
  refuses an `open` that could create, write, truncate or append, and any lock
  other than non-blocking exclusive. It cannot unlink, rename, chmod, chown or
  write.
* **Shared mechanics, refactored.** The directory walk, lock, protected-file
  read, clocks and listed-identity check moved unchanged from the publisher into
  `_Session`, which the publisher and the reader both extend. No publisher
  behavior changed; its 261 tests pass unmodified apart from one importer guard.
* **Documented, not built:** an ordinary read-only startup holds at least
  `LOCK_SH` from before its read until its last use; reconciliation holds
  `LOCK_EX`.
* Publisher docs now state its lock is the keeper lock and record the accepted
  check-to-rename residual. The activation marker docstring and the scope
  allowlist name the reader as an importer; the allowlist gained one exact file.

## 3. Choices to check

* The reader's own uid is **not** checked against `writer_uids`: reading needs no
  authority, and who may reconcile is undecided. The policy is the publisher's,
  unchanged.
* The candidate read-back instant given to the judgement is the **marker's own
  statement**, with the candidate bytes read here; it cannot be measured later.
* Lock contention and clock faults are manual recovery, not "inactive" and not a
  retry. Retry policy is a startup decision.
* The publisher's 30 s observation-to-publication bound is **not** re-judged: the
  marker states no publication instant. A late-published marker is adopted if
  otherwise valid and unexpired. The candidate lifetime (at most 15 minutes)
  is the bound. A test records this.
* A leftover temporary file is neither read nor removed.

## 4. Still undecided or open

Storage and location; who writes; retention and disposal (including leftover
temporary files); authorized attestor, confirmer and reconciler identities;
semantic candidate review and owner-approval binding; where confirmation evidence
is kept (it is a required argument here); the manual-recovery procedure; marker
revocation; startup wiring; retry policy. Root and the directory owner are trusted
and can ignore the advisory lock; `fsync` is trusted; ACLs, mounts, capabilities
and security modules are not inspected. **Adoption is not wired, so no refusal
is removed.**

## 5. Verification

Claude, locally as an unprivileged user, `TEST_DATABASE_URL` unset, invented bytes
and temporary directories only. Interpreter
`/opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -p no:cacheprovider`.

| Check | Result |
|---|---|
| `test_rp11_marker_recovery.py` (new) | **142 passed**, 0 failed, 0 skipped |
| that module with the publisher, marker, host-attestation, residual, issuance-policy, mount-residual, issuance-contract and publication-review modules | **2,585 passed**, 0 failed, 0 skipped |
| `tests/web/test_p3_4_static_assets.py`, `test_filesystem_layout.py` | **134 passed** |
| `test_rp11_a3_projection.py`, `test_rp11_cleanup.py` scope and projection selection | **234 passed** (234 deselected) |
| `test_rejected_scope_absent.py`, `test_storage_claim_vocabulary.py`, `test_route3_release_record.py` (read the edited documents) | **735 passed, 3 failed, 10 skipped** |

`git diff --check` clean. The three failures are those the earlier slices
disclosed: local `jeepney` missing (confirmed this run); the "nothing is saved"
wording in the approval procedure; and
`test_the_read_only_verifications_also_run_the_whole_gate[S2.1]`. No baseline-tree
comparison was made. Skips are the unconfigured database and disposable-host-only
cases. Faults are injected at the reader's call boundary for every call of a
successful reconciliation, five error kinds, with and without effect; two child
processes are killed mid-run. **No power loss or host crash was tested.**

Not run: the canonical suites; `test_rp11_current_approval.py` and the real-`/proc`
observer tests; anything on `oracle-test`.

## 6. Boundaries and next action

No commit or push; no host or `oracle-test` contact; no real keeper or current
path, approval or evidence; no provisioning, source acquisition, AUTH or A-2, SA-2
build or install, service action, activation, rehearsal, `run_pass_a`, staging or
production. No migration or data change. Rollback is removing the reader, its test
and this handback and reverting the supporting edits (the `_Session` extraction in
the publisher, three guard edits and the docs); the earlier uncommitted work is
separate.

**Next:** (as returned; superseded by §9, review complete) Any wiring needs the §4 items decided or designed first;
this record authorizes none of it.

## 7. Codex R1 review and remediation

**R1 (Codex, independent, read-only):** no implementation defect found in the
recovery and startup-reader precursor. One documentation finding.

**R1-DOC-1 (blocking for handback clarity).** The current-state documents say
this slice supersedes the publication precursor's keeper-lock-order blocker (one
keeper issue/revocation lock, so no order) and turns the final-check-to-rename gap
from open to owner-accepted. The inherited "Blockers retained" lists directly
below still said the gap "is not closed" and that lock ordering "is undefined",
as though both were undecided.

**Remediation (documentation only; no implementation, test or tool change).** In
the four active copies (`docs/implementation-plan.md`,
`docs/project-management/active-delivery-plan.md`,
`docs/project-management/status.md`, `docs/review/Handover information`):

* the keeper-lock-ordering bullet is removed from the retained blockers;
* the final-check-gap bullet is removed from the retained blockers and replaced by
  an explicit **Accepted residual** paragraph: a small scheduling window remains
  between the publisher's final check and `renameat2(RENAME_NOREPLACE)`; it is
  not closed technically, is accepted under the trusted-writer model by the
  2026-12-01 owner decision, and stays a documented limitation, not an open
  decision;
* the list heading carries a labelled supersession note naming the 2026-12-01
  slice. The remaining five blockers and the Codex 2026-11-30 disposition text
  are unchanged.

The older publication handback and the change-log entries are historical evidence
and were not rewritten.

**R1 remediation disposition: superseded by R2 below; the final disposition is §9.**

## 8. Codex R2 re-review and remediation

**R2 (Codex, independent, read-only):** no implementation finding. Two related
current-state documentation defects in the same four active copies.

**R2-DOC-1.** The retained blocker "a reader cannot distinguish a completed
marker from one left by `RecoveryRequired` or a crashed writer" is no longer a
blocker under the owner's accepted rule this slice implements. The recovery
contract does not need that provenance distinction: while holding the keeper lock
it fully revalidates the exact candidate and marker, syncs and rereads; valid
state is adopted even after interruption or `RecoveryRequired`, and invalid,
expired or mismatched state is manual recovery.

**R2-DOC-2.** The inherited bullet "startup, recovery and revocation are not
designed" was false or ambiguous, because this slice is the inert recovery
contract.

**Remediation (documentation only; no implementation, test or tool change).** In
the four active copies:

* the provenance bullet is removed from the retained blockers and described as
  superseded by revalidation-based handling; the text does not claim crash or
  power-loss testing or startup wiring (neither exists);
* the "supersedes only two" paragraph and the list-heading note now say this slice
  supersedes **three** publication blockers: provenance distinction (via
  revalidation handling), keeper-lock ordering, and the final-check gap (converted
  to an accepted residual);
* the "not designed" bullet is replaced by the actual retained blockers: startup
  wiring and the ordinary reader are absent (merged with the existing
  "no reader is wired" bullet), and the operational manual-recovery procedure,
  retry policy and marker revocation remain undesigned and open. The retained list
  is now four bullets, not five.

The current recovery row of `docs/project-management/change-log.md`
(C-RP11-MARKER-RECOVERY-20261201) carried a now-false "supersedes only" count and
was corrected to three. The publication handback and all other change-log rows
are historical evidence and were not rewritten.

**Disposition at the time (historical): pending.** Superseded by §9, which records Codex's re-review of this remediation.

## 9. Codex final re-review and disposition

**Disposition (Codex, independent, read-only): R1-DOC-1, R2-DOC-1 and R2-DOC-2 are
remediated and independently re-reviewed. No unresolved implementation, safety or
documentation finding remains within this inert slice.**

Source review accepts:

* the one pre-existing keeper issue/revocation lock, with no second lock and no
  order;
* no-follow, bound reads of the directory, lock, marker and candidate;
* full activation-contract revalidation using the exact candidate and marker and
  the supplied evidence;
* directory `fsync`, then identical-byte-and-metadata rereads and a second time and
  expiry judgement;
* typed adopted, inactive and manual-recovery outcomes, with a missing marker
  inactive;
* fail-closed handling of invalid, expired, mismatched, racing, syscall, clock,
  close and interrupted state;
* no mutation, deletion, quarantine, replacement, startup hook, current-adapter
  change or `HOST_UNATTESTED` relaxation;
* valid state after an interrupted or `RecoveryRequired` publication handled by
  revalidation, not provenance inference; and
* the final-check-to-rename scheduling window remaining an explicit limitation,
  accepted under the trusted-writer model (not closed technically).

**Codex's independent runs** (local, `TEST_DATABASE_URL` unset, invented bytes and
temporary directories only). These are Codex's figures, not re-run by Claude here:

| # | Check | Result |
|---|---|---|
| 1 | recovery and publisher modules | **403 passed** in 8.64s |
| 2 | those two plus activation marker, host attestation, residual acceptance, issuance policy, mount residual, issuance contract and publication review | **2,585 passed** in 16.04s |
| 3 | static assets, filesystem layout, A-3 projection, observer containment, two cleanup scope scans | **371 passed** in 2.19s |
| 4 | broader guards: rejected scope, storage vocabulary, Route 3 release record, static assets | **861 passed, 10 expected skips, 3 failed** in 89.06s |
| 5 | `git diff --check` | clean |

The three item 4 failures are pre-existing and unrelated, and were disclosed
earlier (§5): local `jeepney` missing;
`docs/operations/rp11-current-approval-procedure.md` line 90 wording; and
`test_the_read_only_verifications_also_run_the_whole_gate[S2.1]`.

**Invalidated attempt, not product evidence.** A first attempt at item 4 was
invalidated by `/tmp` disk-quota exhaustion (121 setup errors and follow-on
failures). Codex removed only the exact disposable pytest directories its own
review created, restored quota, and reran item 4 to the stable result above.

**Not exercised:** the canonical suites, a disposable host, the real `/proc`
observer suite, startup wiring, any operational gate.

**No gate changes.** All existing gates remain: no source acquisition,
provisioning, real approval, A-2/AUTH, SA-2 build or install, service activation,
`run_pass_a`, rehearsal, staging or production. `HOST_UNATTESTED` remains. The §4
open items remain open; this acceptance is of an inert precursor only and is not a
broader approval. Nothing is committed or pushed.
