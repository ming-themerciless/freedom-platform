# Project status

## RP-11 retained-activation review of one loaded evidence set — 2026-12-06

**Implemented; Codex independent read-only review complete, no unresolved finding;
accepted for this inert, unwired retained-review slice only.** Uncommitted, on
`09983d9`.
`review_evidence_set_retained_activation` in `tools/rp11_evidence_set.py` calls
`load_evidence_set` once, reads an injected clock once after it, and gives the
returned tuple itself to the unchanged `retained_activation_problems` once, with a
directory name derived from the two identifiers. Observation refusals pass through;
semantic refusals are returned problems. An empty result adopts, recovers and
publishes nothing and grants no authority; `evidence-set-content-unverified`, every
other blocker and `HOST_UNATTESTED` remain. Trust model `/8` changes
implementation-state wording only and is pinned; `/7` is refused.

Codex, independent, local, unprivileged, `TEST_DATABASE_URL` unset, invented bytes
and temporary directories only (selections overlap): focused module **1,661 passed**,
related 13-module selection **6,135 passed**, scope selection **691 passed**, each 0
failed, 0 skipped; hook guards all 40; `git diff --check` clean; trust-model SHA-256
matched the pin. *Superseded history:* at implementation, review was pending and no
`pytest` result existed for this tree, because the session's permission mode held
`pytest` and the hook-guard script for approval (only `sha256sum` and
`git diff --check` ran).

No canonical suite, `oracle-test`, real `/proc` observer run, root-owned real set,
host contact, source acquisition, provisioning, real approval or evidence record or
identity, A-2/AUTH, SA-2 build or install, service activation, `run_pass_a`,
rehearsal, staging or production. All gates remain.
[Handback §8](../review/rp11-evidence-set-retained-review-handback.md#8-codex-independent-review-and-disposition-2026-12-06).

## RP-11 pre-publication review of one loaded evidence set — 2026-12-05

**Implemented; Codex independent read-only review complete, no unresolved finding;
accepted for this inert, unwired composed-review slice only.** Uncommitted, on
`ef166f4`. `review_evidence_set_pre_publication` in
`tools/rp11_evidence_set.py` calls `load_evidence_set` once and gives the returned
tuple itself to the unchanged `pre_publication_problems` once, with a directory name
derived from the two identifiers and an instant read from an injected clock after
the load. Observation refusals pass through; semantic refusals are returned problems.
An empty result publishes nothing and grants no authority;
`evidence-set-content-unverified`, every other blocker and `HOST_UNATTESTED` remain.
Trust model `/7` changes implementation-state wording only and is pinned; `/6` is
refused.

**Codex evidence** (local, unprivileged, `TEST_DATABASE_URL` unset, invented bytes
and temporary directories only; selections overlap): focused module **1,510
passed**, related 13-module RP-11 selection **5,959 passed**, scope selection **691
passed**, each 0 failed, 0 skipped; hook guards all 40; `git diff --check` clean;
trust-model digest matched the pin. *Superseded history:* at implementation review
was pending and no `pytest` result existed, because that session could not run it;
only `sha256sum` and `git diff --check` (clean, tracked files) ran.

No canonical suite, `oracle-test`, real `/proc` observer run, root-owned real set,
host contact, source acquisition, provisioning, real approval or evidence record or
identity, A-2/AUTH, SA-2 build or install, service activation, `run_pass_a`,
rehearsal, staging or production. All gates remain.
[Handback §8](../review/rp11-evidence-set-prepublication-review-handback.md#8-codex-independent-review-and-disposition-2026-12-05).

## RP-11 evidence set content loader — 2026-12-05

**Implemented; Codex independent read-only review complete, no unresolved finding;
accepted for this inert, unwired slice only.** The inert, unwired
`tools/rp11_evidence_set.py` gained a separate `load_evidence_set`: one
descriptor-held observation that reads the 17 files of the selected set only after
its metadata passes the fixed policy, and returns them or nothing. It verifies no
content; `evidence-set-content-unverified`, every other blocker and
`HOST_UNATTESTED` remain. Trust model `/6` changes implementation-state wording
only and is re-pinned; `/5` is refused.

Codex, final implementation tree, local, unprivileged, `TEST_DATABASE_URL` unset,
invented bytes and temporary directories only: focused module **1,377 passed**,
related 13-module RP-11 selection **5,801 passed**, scope selection **691 passed**
(overlapping; 0 failed, 0 skipped); hook guards all 40 (26 refused, 14 allowed);
`git diff --check` clean; trust-model digest matched the pin. The earlier "pending
review; not tested" state, from an implementation session that could run no
`pytest`, is superseded.

No canonical suite, `oracle-test`, real `/proc` observer run, root-owned real set,
host contact, source acquisition, provisioning, real approval or evidence record or
identity, A-2/AUTH, SA-2 build or install, service activation, `run_pass_a`,
rehearsal, staging or production occurred. Uncommitted; all gates remain.
[Handback §7](../review/rp11-evidence-set-loader-handback.md#7-codex-independent-review-and-disposition-2026-12-05).

## RP-11 observer late mount-table ordering — 2026-12-05

**Hardening (2026-12-05; Codex R1 remediated; final re-review complete, accepted for this inert slice).** The second mount-table
reading and byte-identity check are now the last observation in the inert, unwired
`observe_evidence_root`, `observe_issuance` and `observe_checkout_parent`, after every
final file, listing and directory recheck and immediately before the descriptors are
closed; the first reading, facts, judgement, records, pins, blockers and wiring are
unchanged, and an unreadable second reading is still `changed: mount-table`. Stated
trade-off: nothing after the last reading is seen, and a change made after its own
final recheck, including while the table is read, is seen only if it is a mount still
present then. Codex R1 ran the two focused modules: **1,156 passed, 41 failed** (a later
diagnostic run hit the temporary filesystem quota and is invalid). Both findings are
test defects, remediated in tests and documents; `pytest`, the hook guards and `git
diff --check` were held afterwards, so no result then existed for the remediated tree
(at remediation time; superseded below). This slice supersedes the "out-of-scope
future review item" in the section below.
**Final Codex disposition (re-review): no unresolved implementation, safety, security
or documentation finding within this inert, unwired, ordering-only slice; accepted for
this slice only.** R1-1 and R1-2 are resolved. Codex inspected all three call
sequences and the remediated tests: the second reading is the last filesystem
observation in all three functions; the across-read comparison remains bytes-only and
within-read path binding remains; the after-final-read window and the trade-off above
are truthful. Codex's independent results on the post-R1-remediation tree, preceding
this documentation-only update (local, unprivileged, `TEST_DATABASE_URL` unset,
synthetic trees and tables only; selections overlap): two focused modules **1,197
passed** in 5.55s, 0 failed, 0 skipped; related 13-module semantic selection **5,424
passed** in 24.94s, 0 failed, 0 skipped; scope selection (static assets, filesystem
layout, A-3 projection, cleanup, current approval) **691 passed** in 2.14s, 0 failed,
0 skipped; `.claude/hooks/test_guards.py` all 40 passed (26 refused, 14 allowed);
`git diff --check` clean on tracked files. The failed R1 run stays as history; the
quota-hit diagnostic and one interrupted aggregate are invalid non-evidence. Codex
removed only its exact disposable base temporary directories after each quota
incident; the final runs retained failed tests' directories only and their exact base
temporary directories were removed. No canonical suite and no `oracle-test` or host
run. Trust model `/5`, pins, facts, judgements, schemas, blockers, paths,
authorization and wiring are unchanged; every gate and `HOST_UNATTESTED` remain. No
source acquisition, host contact, provisioning, real record or identity, A-2/AUTH,
SA-2, service, `run_pass_a`, rehearsal, staging or production; uncommitted.
[Handback §6](../review/rp11-observer-late-mount-recheck-handback.md#6-codex-final-re-review-and-disposition-2026-12-05).

## RP-11 evidence set observer precursor — 2026-12-04

**Evidence set observer precursor (2026-12-04; Codex R1 remediated; R2 re-review complete, accepted for this inert slice).** Claude
added the inert, unwired, read-only `tools/rp11_evidence_set.py`: for one set named
by exact activation and attempt ids under the fixed
`/var/lib/fb-rp11-activation-evidence`, a no-follow, descriptor-bound observation of
the root chain, the set directory, its complete listing and each of the 17 entries'
metadata (type, owner, mode, POSIX ACL presence, identity, link count, size), the
mount table read twice (the second time as the **last** observation, after every file,
listing and directory recheck), and rechecks that refuse swaps, additions and removals. **No
set file is read.** A pure judgement requires `root:root` `0700` directories and
exactly `SET_FILES` as regular `root:root` `0400` single-link files within their
nonzero caps, with no POSIX ACL. It never returns empty. The root-only judgement is
unchanged and still returns `evidence-set-objects-unobserved`; only a problem-free
set judgement replaces it, with `evidence-set-write-once-history-unproven`,
`-authorship-unauthenticated`, `-content-unverified`, `-retention-unproven`,
`-confirmation-uncovered` and `evidence-other-sets-unobserved`, beside
`evidence-root-mount-residual-unevidenced` and `mount-residual-host-unattested`.
**Selected or synthetic facts are not host observation or attestation.**
**Codex R1 found two important issues; both are remediated.** R1-1: the active
digest-pinned trust model `/4` still said that nothing observes a set directory or
file or judges TM-8's set requirements, which this module made untrue. The successor
`rp11-mount-residual-trust-model/5` (SHA-256 `458cf93e…7be1`) changes only the §2
and TM-8 sentences on what is observed or judged, plus one TM-8 clause. It preserves
TM-1 to TM-8, all protection policy, refusals and blockers, and claims no host
observation, evidence content, history, authorship, retention, confirmation, other
set or residual evidence. Every pin consumer takes `/5` and refuses `/4`. R1-2: the
second mount-table reading came before the file, listing and directory rechecks, so
a mount added after it was missed; it is now the last observation, and tests refuse a
table change at each late phase. No loader, validator, writer, disposal, recovery or revocation procedure or
wiring; no host contact; no gate closes; uncommitted. At remediation time the session's permission
mode held pytest and the hook-guard script, so no test result then existed; the
earlier tree's figures (919 and 4,597 passed, 691, 1,395 and 875) are not carried
over. **Final Codex disposition (R2 re-review): no unresolved implementation,
safety, security or documentation finding within this inert, unwired slice.** R1-1,
R1-2 and the re-review test defect (a no-op `/5` mutation in
`test_an_altered_acceptance_record_is_refused_with_its_own_digest`, corrected by
Claude to `/4`) are resolved; Codex reviewed the exact observer ordering and the
successor record's scope. Codex's independent results on the post-remediation tree,
preceding this documentation-only update (local, unprivileged, `TEST_DATABASE_URL`
unset): focused evidence-set module **1,025 passed** in 2.73s (overlaps the
aggregate); 13-module semantic selection **4,729 passed** in 21.86s, 0 failed, 0
skipped (Codex's first semantic run after R1 had 4,728 passed, 1 failed, the no-op
mutation; the 4,729 run is the disposition evidence); scope selection (static assets,
filesystem layout, A-3 projection, cleanup, current approval) **691 passed** in
1.98s, 0 failed, 0 skipped; `.claude/hooks/test_guards.py` all 40 passed (26
refused, 14 allowed); `git diff --check` clean on tracked files; the trust model's
SHA-256 `458cf93e…7be1` independently matched `tools/rp11_residual_acceptance.py`.
The evidence-root and issuance observers' late mount-table recheck ordering is an
explicitly out-of-scope future review item, not an unresolved defect in this slice.
**Remaining product blockers unchanged:** the eight judgement blockers above, absent
loader, validator, writer, disposal, manual recovery, revocation, identity
authentication and wiring, and `HOST_UNATTESTED`. No gate closes; no host, real
record, content, source, provisioning, A-2/AUTH, SA-2, service, `run_pass_a`,
rehearsal, staging or production activity; no canonical suite and no `oracle-test`
run. [Handback §8](../review/rp11-evidence-set-observer-handback.md#8-codex-r2-re-review-and-final-disposition-2026-12-04).

## RP-11 trust-model version 4 — 2026-12-03

**Trust-model version 4 (2026-12-03; Codex R1 remediated, re-review complete).** On the
owner decision of 2026-12-03, Claude revised the record to
`rp11-mount-residual-trust-model/4` and re-pinned it. The selected
`/var/lib/fb-rp11-activation-evidence`, its set directories and set files are now
protected objects; TM-8 states the storage policy's location, 17 set files, `0700`
directories, `0400` files, write-once rule, uid 0 writing and retention. Each set
file is a regular file with no POSIX ACL and one hard link. **Codex R1** (R1-1,
important) found that no ACL rule covered the evidence root or the set directories;
remediated: both must have no POSIX access or default ACL, with no hard-link count
stated for a directory. The `/4` bytes were re-pinned (SHA-256 `1cd5191f…7ad3`). **Superseded
2026-12-04 by `/5` (see above); `/4` is refused.**
TM-1 to TM-7
and §4 to §5 are byte-identical to version 3. Records naming version 3 are refused;
no real record exists, so nothing is migrated. **This states policy, not
observation or attestation.** In the unwired evidence root judge,
`evidence-root-mount-protection-missing` is replaced by two blockers that remain:
`evidence-root-mount-residual-unevidenced` (the residual collector's subjects do not
include the evidence objects) and `evidence-set-objects-unobserved`;
`mount-residual-host-unattested` stays. No observer extension, writer, loader or
wiring; no host contact; no gate closes; uncommitted. Local, `TEST_DATABASE_URL`
unset, after the R1 remediation: 12 semantic modules **3,678 passed**; scope guards **690 passed**; entry and
Pass A modules **1,395 passed, 2 skipped**; broader guards **873 passed, 10 skipped,
3 failed** (the previously disclosed three); hook guards all 40 passed.
[Handback](../review/rp11-trust-model-v4-handback.md).
**Final Codex disposition (R1 re-review, trust model `/4`): no unresolved
implementation, safety or documentation finding within the inert, unwired
trust-model `/4` slice.**
Codex independent, post-R1 tree, preceding this documentation-only update (local,
unprivileged, `TEST_DATABASE_URL` unset): 12-module semantic selection **3,678
passed**; scope selection **690 passed**; hook guards all 40; `git diff --check`
clean; broader guards **873 passed, 10 skipped, 3 failed** (disclosed, unrelated;
not green). No canonical suite or host was used.
Blockers retained: `evidence-root-mount-residual-unevidenced`,
`evidence-set-objects-unobserved`, `mount-residual-host-unattested`, and absent
writer, loader, recovery and startup wiring. All operational gates remain closed;
no forbidden action was performed.
[Handback §7](../review/rp11-trust-model-v4-handback.md#7-codex-r1-re-review-and-final-disposition).

## RP-11 evidence root observer precursor — 2026-12-03

**Evidence root observer precursor (2026-12-03; Codex R1 remediated, re-review
complete).** Claude
added the inert, unwired, read-only `tools/rp11_evidence_root.py`: no-follow,
descriptor-bound owner, mode, identity and POSIX ACL facts of the selected
`/var/lib/fb-rp11-activation-evidence` and its ancestors, the complete mount table
read twice, change checks, and a containment judgement (`root:root` `0700`; safe
root-owned ACL-free ancestors; aliases, stacked, `idmapped`, filesystem type,
device mismatch and any mount at or inside the root refused). No evidence content
is listed or read. **The judgement never returns empty:**
`evidence-root-mount-protection-missing` (the digest-pinned trust model, unchanged,
does not protect the evidence root) and `mount-residual-host-unattested` stay. *(Recorded before trust-model version 4; superseded by the 2026-12-03 version 4 entry above.)* Set
directories and files are not observed. No writer, loader, recovery or startup
wiring. **Codex R1** found two defects, remediated: (R1-1, important, fail-closed)
the judge accepted identical duplicate facts and any order, so the directory tuple
was unbounded; it now requires exactly one fact per chain step, in order, checks
the count before examining any element, and otherwise returns only
`evidence-root-facts-not-chain` and the blockers. (R1-2, important, documentation)
the older storage policy blocker sentence is now locally marked superseded for the
root and ancestors only. Local synthetic tests after R1, `TEST_DATABASE_URL` unset:
new module **200 passed**; with the eleven related modules **3,648 passed**;
broader guards **873
passed, 10 skipped, 3 failed** (the previously disclosed three). No host contact,
no acceptance claimed, no gate closes, uncommitted.
[Handback §7](../review/rp11-evidence-root-observer-handback.md#7-codex-r1-and-remediation-2026-12-03).
**Final Codex disposition (R1 re-review, evidence root observer): no unresolved
implementation, safety or documentation finding within this inert, unwired slice.**
Codex's independent results on the post-R1 tree, preceding this documentation-only
update (local, unprivileged, `TEST_DATABASE_URL` unset): expanded 12-module semantic
selection **3,648 passed** in 19.68s; scope selection **690 passed** in 2.09s;
`.claude/hooks/test_guards.py` all 40 passed; `git diff --check` clean;
documentation-sensitive rejected-scope and storage-vocabulary selection **391 passed,
7 skipped, 2 failed** in 6.00s, exactly the disclosed unrelated failures (missing
local `jeepney`; the approval procedure's line 90 wording). Codex did not rerun the
Route 3 broad guard: the broader **873 passed, 10 skipped, 3 failed** above is
Claude's run, not independent evidence. **Still blockers:**
`evidence-root-mount-protection-missing`, unobserved set directories and set files,
`HOST_UNATTESTED`, and no writer, loader, recovery or startup wiring. *(Recorded before trust-model version 4; superseded by the 2026-12-03 version 4 entry above.)* No host contact,
no gate closes, uncommitted.
[Handback §8](../review/rp11-evidence-root-observer-handback.md#8-codex-r1-re-review-and-final-disposition).

## RP-11 marker storage-and-authority policy precursor — 2026-12-02

**Marker storage-and-authority policy precursor (2026-12-02; Codex R1 remediated,
re-review complete).** Owner decisions applied conservatively: the existing keeper
`/var/lib/fb-rp11-approval` and its one issue/revocation lock are the only lock;
fixed leaves for the inactive candidate and the marker beside
`current-approval.json`; a separate protected sibling
`/var/lib/fb-rp11-activation-evidence` holds one immutable evidence set per
activation and attempt (core manifest, no digest cycle); mutation, issue,
revocation, reconciliation and manual recovery are effective uid 0 only, which is
not approval; attestor, confirmer and owner are exact `(identity, role)` allowlist
pairs; the owner approval is fresh per attempt and lock acquisition, non-reusable,
and grants only permission to publish that exact marker; the set is kept 90 days
after the later of candidate expiry and revocation, a hold forbids disposal and
nothing is deleted. Claude added the inert, unwired, pure
`tools/rp11_marker_storage_policy.py`; these are **selected future policy**, not
observed state and not authenticated authorship. **Codex R1** (independent run 884
passed) found four defects, remediated: the publisher's policy now admits exactly
`.lock` as the lock name and no other hidden name; both judgements require
`effective_uid` and refuse any but 0; pre-publication enforces the existing 30 s
observation-to-publication bound (an operational and rehearsal constraint; retained
recovery is not held to it); and the documents no longer put implementation matters
to the owner. Nothing is provisioned, written, published or contacted; the recovery
reader, startup and `HOST_UNATTESTED` are unchanged. Local: new module **554
passed**, expanded focused selection **3,146 passed**, guards **991 passed**.
**Future implementation blocker (as recorded 2026-12-02):** no observer covers the
evidence root. **Superseded 2026-12-03 for the root and its ancestors only:** that
much is answered by the unwired evidence root observer precursor (Codex re-review
complete). **Still blockers:** trust-model protection of the evidence root
(`evidence-root-mount-protection-missing`) and observation of set directories and
set files. *(Recorded before trust-model version 4; superseded by the 2026-12-03 version 4 entry above.)*
**Selected consequences, mechanics still to design:** reading evidence needs root;
the fixed keeper names hold one marker until revocation frees them. **Explicit
inputs:** the actual stable human identity values. **Separate:** identity
authentication, writer and loader, disposal and manual recovery, revocation,
startup wiring, rehearsal.
**Final Codex disposition (R1 re-review): no unresolved implementation, safety or
documentation finding within this inert slice.** Codex's independent results, as
supplied to the implementer and preceding this documentation-only update: storage,
publication and recovery modules **964 passed** in 10.28s; expanded 10-module
semantic set **3,146 passed** in 16.03s; scope guards **991 passed** in 3.95s;
`.claude/hooks/test_guards.py` all 40 passed; `git diff --check` clean; broader
guards **871 passed, 10 skipped, 3 failed** in 84.85s, exactly the disclosed
unrelated failures (missing local `jeepney`;
`docs/operations/rp11-current-approval-procedure.md` line 90 wording; Route 3 S2.1
local `libc6`/package drift). No review is outstanding for this slice. All gates
and `HOST_UNATTESTED` remain, the work is uncommitted, and no wiring or host act is
authorized.
[Handback §8](../review/rp11-marker-storage-policy-handback.md#8-codex-r1-re-review-and-final-disposition).

## RP-11 marker reconciliation precursor — 2026-12-01

**Marker reconciliation precursor (2026-12-01; Codex final review complete).** Owner
decisions: the marker publisher's lock is the keeper's issue and revocation lock,
with no second lock or order; a future startup or recovery path takes it and fully
revalidates candidate and marker; a valid marker is adopted only after a directory
`fsync` and a second read, including after an interrupted or `RecoveryRequired`
publication; invalid, expired or mismatched state fails closed for manual recovery
and is never deleted, quarantined or replaced; and the small final-check-to-rename
gap is accepted under the trusted-writer model. Claude added the inert, unwired,
read-only `tools/rp11_marker_recovery.py` (typed adopted, inactive and
manual-recovery results; a missing marker is inactive, never adopted) and moved
the directory, lock and read mechanics into a shared session the publisher also
uses. Exercised only with fakes and temporary directories; startup, the current
approval adapter and `mount-residual-host-unattested` are unchanged.
**This supersedes only three items of the publication blockers below:** the
completed-versus-interrupted marker provenance distinction (superseded by
revalidation-based handling: under the keeper lock the exact candidate and marker
are fully revalidated, synced and reread; a valid state is adopted even after an
interruption or `RecoveryRequired`, and an invalid, expired or mismatched state is
manual recovery, so provenance need not be distinguished); lock ordering with the
keeper lock (now one lock); and the final-check gap (now an accepted residual, not
closed). Crash and power-loss behavior is not tested and nothing is wired. **Retained:** startup wiring and a wired reader; storage,
location, writer, retention and authorized identities; semantic candidate review
and owner-approval binding; evidence storage; the manual-recovery procedure and
revocation. No gate closes.
**Final Codex disposition (re-review of the R1 and R2 documentation remediations): no unresolved implementation, safety or documentation finding within this inert slice.** Source review accepts: the one pre-existing keeper issue/revocation lock with no second lock or order; no-follow, bound reads of directory, lock, marker and candidate; full activation-contract revalidation of the exact candidate and marker against the supplied evidence; directory `fsync` followed by identical-byte-and-metadata rereads and a second time and expiry judgement; typed adopted, inactive and manual-recovery outcomes with a missing marker inactive; fail-closed handling of invalid, expired, mismatched, racing, syscall, clock, close and interruption state; no mutation, deletion, quarantine, replacement, startup hook, current-adapter change or `HOST_UNATTESTED` relaxation; valid state after an interrupted or `RecoveryRequired` publication handled by revalidation, not provenance inference; and the final-check-to-rename scheduling window remaining an explicit, accepted limitation under the trusted-writer model. Codex's independent runs (local, `TEST_DATABASE_URL` unset, invented bytes and temporary directories only): recovery and publisher modules **403 passed** in 8.64s; those two plus the activation marker, host attestation, residual acceptance, issuance policy, mount residual, issuance contract and publication review modules **2,585 passed** in 16.04s; static assets, filesystem layout, A-3 projection, observer containment and two cleanup scope scans **371 passed** in 2.19s; broader guards (rejected scope, storage vocabulary, Route 3 release record, static assets) **861 passed, 10 expected skips, 3 failed** in 89.06s, the three being pre-existing, unrelated and already disclosed (local `jeepney` missing; `docs/operations/rp11-current-approval-procedure.md` line 90 wording; `test_the_read_only_verifications_also_run_the_whole_gate[S2.1]`); `git diff --check` clean. An earlier attempt at the broader guard run was invalidated by `/tmp` disk-quota exhaustion (121 setup errors and follow-on failures); Codex removed only the exact disposable pytest directories its review created, restored quota and reran; the invalid run is not product evidence. Not exercised: the canonical suites, a disposable host, the real `/proc` observer suite, startup wiring or any operational gate. **All gates remain: no source acquisition, provisioning, real approval, A-2/AUTH, SA-2 build or install, service activation, `run_pass_a`, rehearsal, staging or production; `HOST_UNATTESTED` remains.** [Handback](../review/rp11-marker-recovery-handback.md).

## RP-11 marker publication precursor — 2026-11-30

**Marker publication precursor (2026-11-30; Codex final review complete).** Claude
added the inert, unwired `tools/rp11_marker_publication.py`: under one
non-blocking `flock` it reads the candidate, takes the read-back instant, obtains
the confirmation, judges it and publishes the marker with
`renameat2(RENAME_NOREPLACE)`, with a 30-second observation-to-publication
deadline and a terminal recovery-required state after publication. Path, names,
uid and gid, modes, writer, attestor and confirmer identities and retention are
required inputs. Exercised only with fakes and temporary directories.
**Final Codex disposition: no unresolved implementation or safety finding.**
Source review accepts the protected no-follow directory walk and lock binding;
the candidate read under the exclusive lock; confirmation, judgement and
deadline before the no-replace rename; exact write, metadata and `fsync` of a
private temporary file; directory `fsync` and public read-back; conservative
pre- and post-publication outcomes; removal of the writer's own temporary file
only, with the public marker preserved; and the shared lock contract for future
readers.
Codex's independent runs: writer module **261 passed** in 2.99s; eight focused
modules **2,443 passed** in 10.96s; static, filesystem, A-3, observer containment
and two cleanup scope scans **370 passed** in 2.05s; broader guards **388
passed, 7 expected database skips, 2 already disclosed unrelated failures** in
5.73s. The runs precede this documentation-only update.
**Blockers retained; nothing is wired, published or enforced** (as amended by the 2026-12-01 marker-recovery slice, which supersedes three items of the 2026-11-30 list: the marker-provenance bullet is superseded by revalidation-based handling (the recovery contract fully revalidates the exact candidate and marker under the keeper lock, syncs and rereads, adopts valid state even after interruption or `RecoveryRequired`, and sends invalid, expired or mismatched state to manual recovery, so it does not need to tell a completed marker from a crashed one); keeper-lock ordering is removed because there is now one keeper issue/revocation lock and so no order; and the final-check-to-rename gap is recorded below as an accepted residual, not as a blocker):

* **startup wiring and the ordinary reader are absent, and no reader is wired to
  take the same lock;**
* **the operational manual-recovery procedure, the retry policy and marker
  revocation remain undesigned and open;**
* **policy, storage, writer, retention and identity decisions are open;** and
* **evidence storage and candidate and owner-approval semantics are open.**

**Accepted residual (owner decision 2026-12-01, not a blocker and not an open decision):** a small scheduling window remains between the publisher's final check and the `renameat2(RENAME_NOREPLACE)`. It is not closed technically; it is accepted under the trusted-writer model and stays a documented limitation.

`mount-residual-host-unattested` stays; acceptance is of an inert precursor only
and no gate closes. [Handback §5a](../review/rp11-marker-publication-handback.md#5a-codex-final-review).

## RP-11 activation marker contract — 2026-11-30

**Activation marker contract (2026-11-30; Codex final review complete).** Owner
decision: a release may not rest solely on the TM-7 and TM-8 undertakings;
confirmation is a prerequisite to activation. Claude added an inert, unwired
contract: an inactive approval candidate and an activation marker bound to its
exact bytes, the activation and attempt, the pre-issue record, the residual
evidence, the confirmation evidence and the candidate read-back. The trust model
is now `/3`: TM-7 ends at the confirmation observation and publishing the marker
is the activation act. The post-release confirmation is removed and old records
refuse. This supersedes statements below that await that owner decision.
**Nothing is wired or enforced:** startup is unchanged and still accepts a current
record with no marker; `mount-residual-host-unattested` stays; no gate closes.
**Final Codex disposition: no unresolved implementation or safety finding.**
Source review accepts that a separate candidate stays invalid to the unchanged
startup; a missing, malformed or mismatched marker refuses; the marker binds the
exact candidate and read-back, activation and attempt, host and model, pre-issue
and residual evidence and confirmation evidence; model `/3` and old records fail
closed; and `HOST_UNATTESTED` and wiring are unchanged.
Codex's independent runs: seven focused modules **2,182 passed** in 7.34s;
static, filesystem, observer containment, A-3 and issuance contract selection
**457 passed** in 2.72s; two cleanup scope scans **2 passed** in 0.17s;
`git diff --check` clean. Codex reported no broader guard rerun. The runs precede
this documentation-only update.
**Explicit blockers retained:** atomic marker writer and procedure; the
uncontrolled observation-to-publication interval; storage, writer, retention and
authorized identities; semantic candidate review; startup wiring; owner approval
binding; candidate cleanup and retry.
[Handback §6a](../review/rp11-activation-marker-handback.md#6a-codex-final-review).

## Route 3: S4.1 active and ready; acceptance probes partly complete — 2026-11-22

Baseline v1.9 remains active. Phase 3 and Phase 4 gates are approved; Phase 5
implementation and unrestricted testing on the disposable `oracle-test` server
remain authorized.

### RP-11 implementation continuation — current as of 2026-11-29

Peter approved the [single-host D-1 through D-10 policies](../review/rp11-single-host-pass-a-amendment-candidate.md#14-owner-policy-decisions--2026-11-28).
The inert D-1 validator passed 979 focused tests after Claude remediation and
Codex re-review. [Independent handback](../review/rp11-d1-expectations-precursor-handback.md).

**Later the same day (independently reviewed):** the four cluster host-status
acts are `AUTH-READ` (D-2) and an opt-in, unwired continuation seam can bind
evidence read back from the current session's admitted chain and stop before the
next act (D-1). Codex observed **5,009 passed** across three local test selections
and verified reproducible v40 artifacts and pins. G6 remains evidence for its
earlier tree and A-6 is unchanged. Operational entry, G10 and execution remain gated.
[Handback](../review/rp11-d1-seam-d2-handback.md).

**Config and authority binding precursor.** The v40 baseline is committed at
`bf3875d`. Claude implemented a pure companion for pinned Pass A records.
After binding the whole-pass duration to the immutable plan snapshot, the
independent rerun passed **1,710 tests**. This preceded the protected-input
and A-3 slices below.
[Preflight handback](../review/rp11-pass-a-preflight-handback.md).

**Protected inputs and A-3.** Claude implemented the fixed-role reader, the
anchored pin envelope and the four-view A-3 agreement check. The independent
rerun passed **1,972 tests** after remediation.
[Review contract and disposition](../review/rp11-protected-preflight-inputs-review-contract.md).

**A-3 source views.** The inert projector passed independent review and
**2,207 local checks** after a source-placement fix. The remote topology
proposal was superseded by local approval below.
[Projector handback](../review/rp11-a3-projection-handback.md).

**Local current approval.** The owner chose protected local state with fresh
approval after restore, superseding the remote proposal above. The inert
adapter passed independent review and **2,293 local tests**.

[Handback](../review/rp11-current-approval-handback.md) ·
[Procedure](../operations/rp11-current-approval-procedure.md).

**Local layout and issuance.** The disposable-host candidate records the
protected paths, attended owner approval, and publish-last procedure.
The inert checker passed independent review and **2,462 local tests**.
The subsequent inert pre-publication semantic validator passed independent
review after remediation and **2,673 focused tests**. Host evidence and the
remaining separately controlled gates still precede operational composition.
The inert read-only host-fact observer then passed independent review after R1
remediation and **3,317 focused tests**; it has not contacted a host.
[Candidate](../review/rp11-single-host-layout-issuance-candidate.md) ·
[Issuance handback](../review/rp11-issuance-policy-handback.md) ·
[Semantic-review handback](../review/rp11-prepublication-review-handback.md) ·
[Observer handback](../review/rp11-issuance-observer-handback.md).

**Host attestation contract (2026-11-30; Codex final re-review complete).** Codex R1 found two blocking defects: a pre-release record could
claim TM-7 and TM-8 met, and evidence digests were compared with nothing. The
contract now has a pre-issue record (TM-1 to TM-6 outcomes; TM-7 and TM-8
undertakings only) and a post-release confirmation, and both compare the supplied
evidence bytes. **Final Codex disposition: no unresolved
implementation or safety finding.** Source review accepts that the pre-issue
record cannot state TM-7 or TM-8 complete, the post-release confirmation is
bounded, exact evidence bytes are required with identities recomputed and
compared whole, and the policy remains unwired with `HOST_UNATTESTED` unchanged.
Codex's independent runs: six focused modules **2,080 passed** in 5.94s;
observer containment with the static and filesystem scope guards **132 passed**
in 1.56s; rejected-scope and storage guards **386 passed, 7 expected database
skips, 2 unrelated disclosed failures** (missing local `jeepney`; approval
procedure line 90 wording) in 6.02s; `git diff --check` clean before the runs,
which precede this documentation-only update
([handback §5a](../review/rp11-host-attestation-contract-handback.md#5a-codex-final-re-review)).
**An explicit owner decision is required first: no release wiring until the owner
decides whether undertakings may support publication and how a failed or missing
confirmation is handled.** Claude added
this inert, unwired contract for the bytes and bindings of real-host records
about the trust model, and corrected the rehearsal condition that claimed residuals
were "cleared" (contract `rp11-issuance-rehearsal/2`). This supersedes
statements below that the attestation's content and binding are not designed:
they now have a draft. **No procedure or attestation exists, no host was observed,
no layout has been observed, the `mount-residual-host-unattested` stop stays and
no gate closes.** Retention, location, writer, who may attest and any per-issue
owner approval are undecided.
[Handback](../review/rp11-host-attestation-contract-handback.md).

**Pre-rehearsal contract (2026-11-30; R2 remediated, Codex re-review
complete).** Claude's inert answer to Codex's pre-rehearsal findings: observation
and judgement of the checkout parent with impact-verification inputs, a rehearsal
contract, and the 15-minute maximum in the inert issuance judgement. Each attempt
now needs a fresh semantic review bound to its exact id, and mounts are judged
from the complete mountinfo table with explicit fail-closed evidence for what it
cannot show. **No procedure produces that evidence** and no executor exists.
Codex's final re-review left **no unresolved implementation or safety finding**;
its independent focused run was **3,856 passed, 1 expected systemd skip**, 0
failed. The executor and residual-evidence procedure remain open. The selected
parent state is not current host state and no host was contacted.
[Handback](../review/rp11-prerehearsal-contract-handback.md) ·
[Rehearsal contract](../review/rp11-issuance-rehearsal-contract.md).

**Mount residual evidence (2026-11-30; Codex final re-review complete).**
An inert, unwired precursor retains bounded evidence about what a mount table
cannot show. It reports the four residuals `open` or `unsupported` and clears
none, because a snapshot cannot establish those negatives, so the issuance
judgement still refuses. Codex left **no unresolved implementation or safety
finding**; its independent focused run was **4,017 passed, 1 expected systemd
skip**, 0 failed. Synthetic fixtures only; no host was read. The documented
limitations remain; no gate closes.
[Handback](../review/rp11-mount-residual-handback.md).

**Mount residual acceptance (2026-11-30; Codex final re-review complete).** The
owner decided that only `unsupported` findings may be accepted, under a written
trust-model record, and that every `open` finding stops. Claude implemented this
inert and unwired, and remediated Codex R1's two blocking trust-model defects in
record version `/2`. Codex's final re-review left **no unresolved implementation
or safety finding**; its independent focused run was **954 passed**, and its
scope guards **385 passed, 7 expected database skips, 2 unrelated disclosed
failures**. The hard host-unattested stop remains: a real-host attestation is
required and is not designed, so the judgements still refuse. No host was
contacted; no gate closes.
[Handback §3b](../review/rp11-residual-acceptance-handback.md#3b-codex-final-re-review) ·
[Trust model](../review/rp11-mount-residual-trust-model.md).

**Owner decisions recorded 2026-11-29 (documentation and two guard tests).**
Codex R1 found that the claimed guards did not exist; Claude added them on
2026-11-30. Codex's final re-review of that remediation ran the focused
selection, **213 passed**, and left no unresolved finding
([change log](change-log.md), C-RP11-OWNER-LIFETIME-PARENT-20261129). The current
approval lives at most 15 minutes, as a start-by deadline checked at startup; it
stops no running pass and need not outlast one. The inert issuance judgement now
refuses a longer record; no startup code does. On `oracle-test`,
`/opt/freedom-blades` is selected to become
`root:root` `0755`: **not current host state**, and still subject to observation,
impact verification, rehearsal and separately authorized provisioning, with a
stop for a new decision if it would disrupt. No gate closes.
[Candidate §2.1](../review/rp11-single-host-layout-issuance-candidate.md#21-checkout-parent-selected-disposition-owner-recorded-2026-11-29) ·
[Procedure](../operations/rp11-current-approval-procedure.md#2-the-record).

**G9 disposition (2026-11-27).** Codex independently accepted the
C-1 through C-4 classifier corrections for A-6 at implementation commit
`7373fd405c719f63927eac7c2fc9b87a82d6dbb4` (manifest v39), after Claude
remediated G9-R1. The exact commit was published and re-acquired detached
on `oracle-test`. See the [independent acceptance and validation record](../review/rp11-g9-md5-independent-acceptance.md).

G6 remains technically complete at `2afca20`. For G9, A-6 is met for the
accepted classifier digest. RP-10 remains open and A1-C is
`not_run (RP-10 unmet)`. G1 remains accepted for review only. G10 requires
the reviewed single-host contract and Peter's written A-2 grant naming the
operator, with A-5 data attestation and the applicable AUTH grants. Pass A
execution remains separately gated.

**Earlier RP-11 position (2026-11-26, G6 technical completion). This superseded every
dated RP-11 statement here that differs, including those saying G6, the final
capture-tool digest or the integrity-pinned SA-2 build review is open.** Facts
supplied with the documentation instruction; not re-observed by the recorder.

* **G6 is technically complete** at implementation commit
  `2afca2098625a3e09b05d3f51918c82ccebeb543`: `tree_sha256`
  `824c973907f9b954651973796bdc37633cb7fa931a1a56cd9aca1e66e62bdaca`,
  `capture_tool_sha256`
  `f831d38c884822cd261b2da2c99da3d4958474d21eee2691b3e5e08028ea5134`.
  Two non-installing reference builds on `oracle-test` were byte-identical; Codex review
  has no blocking finding (G6-R1 remediated).
* **Remaining gates:** G9 (A-6), G10 (A-2/AUTH) and the actual `run_pass_a`. G1 remains
  accepted for review only.
* No install, A-2/AUTH, `run_pass_a`, service action or activation, staging or production
  action occurred or is authorized.

Record: [change log C-RP11-G6-20261126](change-log.md); figures:
[G6 handback follow-up](../review/rp11-g6-preparation-handback.md).

**Earlier RP-11 position (2026-11-25, final v38 validation and publication; superseded
where the current position above differs, including G6). It superseded earlier statements
that the manifest is v37, G7 is unmeasured, source acquisition is absent, Codex review is
pending, or v38 publication, re-acquisition or remote lock validation is pending.**
Facts observed by Codex; not re-observed by the recorder.

* **G7 v38 successor publication, re-acquisition and remote lock validation are
  complete.** The maintainer-authorized push published
  `575218e0410a5c97200fb11c94c8111f5b86e0ce` to `docs/platform-plan` on the canonical
  origin (`ls-remote` matched). `/opt/freedom-blades/rp11-source` on `oracle-test` went
  from clean `b279de1`, via a canonical HTTPS fetch, to clean detached `575218e`
  (`git fsck` clean); the v38 hashes matched.
* The real capture advisory-lock/measurement module, as uid 992 / gid 978 with one
  plan-timeout round: **12 passed** (10.19 s). `run_pass_a` was not called.
* Canonical bot **8448 passed, 280 skipped**; final web **2894 passed, 80 skipped**;
  Foundry Node **171 passed**. The **initial web run failed** (1 failed, 2893 passed);
  an isolated rerun and then a full rerun passed. Disposition and exact figures are in
  the handback.
* **Remaining gates:** G6 (final capture-tool digest and integrity-pinned SA-2 build
  review), G9 (A-6), G10 (A-2/AUTH), and the actual `run_pass_a`. G1 remains accepted
  for review only.
* Services, staging and production remain unauthorized.

Record: [change log C-RP11-V38-VALIDATION-20261125](change-log.md); figures and disposition:
[plan handback follow-up 10](../review/rp11-pass-a-plan-handback.md).

**Historical, superseded by the current position above: G7 real-identity measurement (2026-11-25; as recorded before Codex review and v38 publication).** The unchanged plan ran as `capture` (uid 992) against the acquired clean detached checkout `b279de1` and the selected roots: 12 quiet and 12 loaded 51-step runs, every exit as planned, X-3 succeeded and X-4 valid in all 24. Slowest T-local 0.88 s, T-dry 12.99 s, T-read 2.58 s, so the per-command timeouts stay **44 / 161 / 30 s** (the slower synthetic samples still govern). One loaded finalization took **22.38 s** against a 30 s allowance, so the finalization allowance is now **112 s** and the whole-pass bound **2548 s** (49 steps; 2638 s with corroboration). Manifest **v38**. The change moves covered bytes, so `b279de1` is no longer the tree a pass would be pinned to. `run_pass_a` was not called and nothing operational is authorized. Details: [plan handback follow-up 7](../review/rp11-pass-a-plan-handback.md). Next: Codex review. **Review remediation (same date):** the harness now serializes real-path runs with a `flock` on the capture parent (local focused suites 6727 passed, 20 skipped; v38 unchanged). Codex's `b279de1` run of the four `laboratory.lock` sentinel tests on `oracle-test` (4 failed, each solely on the pre-existing lock file) shows those failures are host-baseline, not regressions. The new lock code has not been transferred to or tested on `oracle-test`; canonical remote validation needs a successor commit, publication and re-acquisition first: see handback follow-up 8.

**G4 host filesystem acceptance (2026-11-25): complete for disposable feasibility; final suite evidence recorded.** On `oracle-test`, under the `root:capture` mode 0770 parent `/var/lib/fb-rp11`, the
unmodified `CaptureRootStore` / `PosixCaptureFilesystem` ran as the capture account
(UID 992, GID 978) for both `/var/lib/fb-rp11/capture-a` and
`/var/lib/fb-rp11/capture-b`. Each leaf started absent; X-1 created it mode 0700, owned
992:978, with the durability path; a duplicate create was refused
(`X-1:create-root` / `object-exists`); cleanup restored it to absent. The parent ended
empty. Exact outputs:

```text
ok root=/var/lib/fb-rp11/capture-a uid=992 gid=978 mode=0700 duplicate=refused cleanup=absent
ok root=/var/lib/fb-rp11/capture-b uid=992 gid=978 mode=0700 duplicate=refused cleanup=absent
```

**Final suite evidence (2026-11-25; supplied with the documentation instruction, not
re-observed by the recorder).** On `oracle-test`: focused reviewer suite **780 passed in
68.20 s, no skips or failures**; canonical bot suite **8437 passed, 280 skipped, 6 warnings
in 2494.81 s (0:41:34), exit 0**; canonical web suite **2894 passed, 80 skipped, 1137
warnings in 1212.82 s (0:20:12), exit 0**; Foundry Node suite **171 passed, 0 failed, 0
skipped in 7689.042305 ms, exit 0**. The bot skips are the documented root/toolchain/opt-in
environment gates; the web skips are permitted matrix cells asserted by per-route success
cases. These supersede the earlier v35 figures as the current-tree result.

**G4 disposable filesystem acceptance is complete** (host result plus the suite evidence
above). It grants no operational authorization. Production and operational gates are
unchanged. The G4 result involved no push, source acquisition, `run_pass_a`, A-2/AUTH, SA-2,
service, activation or probe.

**Publication record (2026-11-25; observed by Codex, not re-observed by the recorder).** The
maintainer-authorized push published commit `b279de11978308b60ee9d491b43952cf9f113871`
(*Implement RP-11 scoped capture parent*) to the canonical origin
`git@github.com:ming-themerciless/freedom-platform.git`, branch `docs/platform-plan`; direct
`ls-remote` verification returned that exact hash for `refs/heads/docs/platform-plan`.
Publication is no longer pending. It does **not** authorize source acquisition (which still
needs its own authorization), `run_pass_a`, A-2/AUTH, SA-2, services, staging or production.

**Historical: next clean-session trigger (the slice was implemented and reviewed 2026-11-24).** Peter may say **“Start implementation Loop with
Claude, proceed without asking until it's finished.”** That starts the bounded
non-production repository slice recorded in the active handover: local-only
Pass A argv and child environments (G2/G3), `capture` identity policy data,
measured conservative timeouts and whole-pass bound (G7), associated tests,
pins and documentation, with Claude implementation and Codex review/remediation
until clear. `run_pass_a` remains uncalled. Source acquisition, account/path
creation, A-2/AUTH, SA-2 build/install, service activation/probes and all
production/staging access remain outside the slice.

**Owner decisions recorded 2026-11-24.** The disposable feasibility topology
is now single-host `oracle-test`, with clean checkout
`/opt/freedom-blades/rp11-source` and capture roots
`/var/lib/fb-rp11-capture-a` and `/var/lib/fb-rp11-capture-b` (superseded the same
day by the scoped parent `/var/lib/fb-rp11`, below); the maintainer
publishes the exact commit to the canonical public remote before separately
authorized acquisition. The dedicated locked non-login account is `capture`
(non-root, no sudo or supplementary groups, not `ubuntu` or
`freedom-executor`), used on `oracle-test` for fidelity and intended for the
eventual production service. Peter accepted measured conservative fixed
per-command timeouts with timeout stopping through the single finalization path,
and provisionally accepted the reviewed capture mechanism, subject to revision
before production. These decisions settle direction only. As of 2026-11-24, filesystem acceptance (since passed,
above),
the single-host G2/G3 command/environment redesign, measured timeout values and
whole-pass bound, final tool digest, integrity-pinned SA-2 build and review all
remain incomplete. No account or path was created. No A-2/AUTH grant, source
acquisition, `run_pass_a` call, operational pass, production/staging access,
SA-2 build/install, activation or probe is authorized.

**Historical, superseded: G4 direct-leaf result (2026-11-24): filesystem acceptance FAILED.** With
Peter's explicit disposable-host authorization, `oracle-test` was checked. The
reviewed slice is committed locally as `592678b` but not pushed, so exact-source
acquisition remains blocked on maintainer publication; no source was acquired.
Preflight: checkout and roots absent; `/opt/freedom-blades` `ubuntu:ubuntu` 755;
`/var/lib` `root:root` 755. The `capture` account was created via system
`useradd` (uid 992, gid 978, locked, home `/nonexistent`, shell
`/usr/sbin/nologin`, primary group only, no sudo). Exclusive `mkdir --mode=700` as
`capture` for `/var/lib/fb-rp11-capture-a` and `-b` each returned rc 1 *Permission
denied*; the roots remain absent. Direct `/var/lib` leaves conflict with exclusive
creation by non-root `capture`. **Decision needed:** change the path/parent design,
use a narrowly provisioned parent, or revise the exclusive-create
lifecycle/security; no remedy is selected, `/var/lib` must not be weakened and the
roots must not be silently precreated. Production untouched; no source
acquisition, `run_pass_a`, A-2/AUTH, SA-2, service, activation or probe. No code or
pin change.

**G4 scoped-parent redesign (2026-11-24; implemented in data and tests; host validation since done, see 2026-11-25 above).**
Roots are `/var/lib/fb-rp11/capture-a` and `/var/lib/fb-rp11/capture-b`; the parent `/var/lib/fb-rp11`
is pre-provisioned `root:capture` **0770** (Peter's correction of the first-approved 0730; that mode and its open finding are historical and
superseded: it withheld
the read the unmodified capture store needs) and the leaves are absent before X-1 and created 0700 by
non-root `capture`; `/var/lib` stays 755 and untouched. `pass_a_plan.py` carries `PARENT_CONTRACT` and pure
checkers; manifest **v37** (aggregate `36ad663b…bbe41d5`) and every pin were regenerated twice
byte-identically and re-derived. An integration test runs the unmodified `PosixCaptureFilesystem` /
`CaptureRootStore` under a 0770 stand-in parent: X-1 creates the leaf exclusively as 0700, both entry
barriers succeed, an existing leaf is refused and nothing is left behind. At that date the parent was not
provisioned and no leaf had been tested on `oracle-test` (superseded 2026-11-25). `run_pass_a`
uncalled; no source acquisition, A-2/AUTH, SA-2, service, probe or production/staging action. Handback:
[follow-up 3](../review/rp11-pass-a-plan-handback.md).

**Pass A plan slice (2026-11-24; implemented, tested, measured with synthetic stand-ins, accepted for review only).**
`tools/phase_5_0_evidence/execution/pass_a_plan.py` holds the finite local-only Pass A plan
(49 fixed argv), four complete child environments (G2/G3), the `capture` identity as policy
data and timeouts measured on `oracle-test` (T-local 44 s, T-dry 161 s, T-read 30 s; whole-pass
bound 2466 s; G7). The measurement now runs under the plan's own exit policy and asserts every
recorded outcome, with a failing control. Review manifest **version 35** (66 covered sources;
aggregate `79ca24be…77f6`) and every pin were regenerated from the final bytes. Focused tests:
local 978 passed, 4 skipped; `oracle-test` strict synthetic 980 passed, 2 skipped. Canonical final v35 validation on `oracle-test` (serial, default descriptor limit): bot `tests/test_*.py` **8400 passed, 280 skipped, 6 warnings, 0 failures in 2397.65 s** (the +2 skips versus v34 are the new opt-in measurement tests; the other skips keep their documented root/ownership/toolchain/role/`RLIMIT` reasons); web with `TEST_DATABASE_URL` **2894 passed, 80 skipped, 1137 warnings, 0 failures in 1157.90 s**; Foundry Node **171 passed, 0 failed, 0 skipped in 6.79 s**. Focused results are unchanged: local 978 passed, 4 skipped; remote strict synthetic 980 passed, 2 skipped. Codex independent review found no remaining blocking implementation or safety finding after the exit-policy remediation; G2/G3/G7 are implemented and reviewed, but no operational authorization exists and real `capture` identity/path evidence remains gated. The entry still exits 69 and `run_pass_a`
has no caller. Unauthorized and not done: source acquisition, selected-path and `capture`
account creation, A-2/AUTH, SA-2 build/install, service install/activation, probes,
operational Pass A, production/staging.
Handback: [rp11-pass-a-plan-handback.md](../review/rp11-pass-a-plan-handback.md).

**G1 re-derivation (2026-11-23; accepted for review, NOT authorized to run). Historical: its G2/G3/G4/G7 open-gate statements are superseded by the 2026-11-24 and 2026-11-25 records.**
Peter approved fully re-deriving and accepting G1 for the current Python 3.14 /
PostgreSQL 18 disposable target. The approved-target constants were rebased from
the repository's canonical disposable-server record (Python 3.14, PostgreSQL
`18/main` with `/etc/postgresql/18/main`, kernel `7.0.0-1015-oracle`; no host was
observed), review-manifest version 33 (aggregate `f8dc8d4a…e596`, 65 covered
sources) was generated by the canonical dry-run generator twice with identical
output, and every pin was re-derived from the actual bytes. **Version 33 is
superseded by version 34 (aggregate `2abad119…24cf`, 2026-11-23, G8
documentation/source-consistency refresh):** only the module docstring of the
covered `pass_a.py` moved, so the manifest, plan and every dependent pin were
regenerated and re-derived again (twice to scratch, byte-identical manifest,
plan and stdout; same 65 covered sources, no step, vector or target fact
changed). The pin set was: operational prompt
§4.3, the R5 assignment's pin tables, runner `PINS`, five resources and
`tests/test_r5_runner.py`. The current commands and value layer are accepted for
review only. **Codex's independent review of the re-derivation passed** (against manifest v33,
since superseded by v34; current-source equality; focused 4956 passed, 17 skips), so G1 is accepted for review
but **not authorized to run**. **No A-2, no AUTH-SYNC/AUTH-READ/AUTH-DBREAD grant, no source
acquisition, no operational Pass A, no production or staging access, no SA-2
build or install and no service activation or probe is authorized.** The old
two-host commands are withdrawn and must be re-derived for local execution on
the accepted single-host topology. G2/G3 remain open; G4 filesystem acceptance,
G6/G7 technical evidence, RP-11, A-6 and the clean pinned-tree/owner inputs
remain incomplete.

**Update 2026-11-23.** The policy-neutral Pass A orchestrator (imported by the entry's closure, never called)
(`tools/phase_5_0_evidence/execution/pass_a.py`, tests in
`tests/test_rp11_pass_a.py`) is implemented and reviewed. Final focused
`oracle-test` evidence: **1323 passed, 2 `RLIMIT` skips**. The earlier stale-v31 test blocker in the R5 runner tests is cleared by the G1 re-derivation above.

**Historical v34 validation (2026-11-24; describes the v34 tree, not the current v35 tree; current-tree results are in the v35 slice above).** **Validation 2026-11-24 (Codex; manifest v34 independently reserialized equal: aggregate `2abad119…24cf`, JSON `fe0cff8a…0e29` 377527 bytes, plan `ff17aa3d…64a9` 178764 bytes).** Local focused final: 863 passed. `oracle-test` canonical **bot, first pass: 8322 passed, 278 skipped, 5 failed — not a green canonical bot result; superseded by the final green rerun below.** Four failures were `test_rotate_test_gate_script` SIGINT waits timing out under CPU starvation (the module then passed 33/33 alone); the fifth was the installed-closure provenance test refusing because tzdata 2026e vanished from the configured archive (only the disposable host's tzdata was upgraded to signed candidate 2026f; the test then passed alone in 102.20s). These are initial environment/load failures with isolated green reruns. **Initial-run web: 2894 passed, 80 skipped; Node: 171 passed.** **Final exact-implementation-tree rerun on `oracle-test` (supersedes the initial bot first pass above): canonical bot 8327 passed, 278 skipped, 6 warnings, 0 failures in 2283.08s (38:03); canonical web 2894 passed, 80 skipped, 1137 warnings, 0 failures in 1202.89s (20:02); Foundry Node 171 passed, 0 failed (~7.3s).** The bot skips are the expected reasons (unprivileged root/ownership/provisioning tests, unprovisioned `RP11_LAUNCH_BUILD_ROOT`, an RLIMIT case, a role-grant check). **Full canonical validation is complete for this slice.** This is validation only: no `run_pass_a` call or operational/production gate is closed, and no A-2, AUTH, source acquisition, operational Pass A, production/staging access, SA-2 build/install, activation or probe is authorized. A real Pass A plan and any call of the orchestrator still wait for G2/G3 implementation, G4/G6/G7 technical evidence and A-2. No production, SA-2 or unit work is authorized.

**G8 entry composition (2026-11-23; implemented; independent Codex review passed after remediation).** The narrow G8 slice Peter approved is in the working tree: `infra/rp11-h1/rp11_entry.py` gained one factory, `build_pass_a_session(GenesisRequest)`, the single reviewed arming/session construction site (`create_capture_session` over `PosixCaptureFilesystem`, `StreamCaptureLauncher(armed=True)`, `SystemUtcClock` and the default read-only verifier). Nothing calls it: `main`/`entry` import `execution.pass_a` only so it joins the build closure (`build.ENTRY_SOURCES`), `run_pass_a` is neither imported by name nor called, and the executable run path still ends at exit 69 after the protected imports. No act list, capture root, activation id, consume journal, exit policy, child environment, stream bound or timeout exists in the entry; G2/G3 remain open, technical closure of G4/G6/G7 remains incomplete, and A-2 is absent. The safety sentinel now scans `tools/` and the entry: zero arming/session/`run_pass_a` sites under `tools/` (except `capture_mechanism`'s own constructor) and exactly the factory's two calls in the entry. **Codex's independent review of this slice passed after remediation** (one docstring finding in `pass_a.py`, which wrongly still said the entry neither imports nor lists it; corrected, which moved the manifest to version 34). Codex focused run: **757 passed**; earlier Claude evidence: 1091 passed, 2 skipped and 4122 passed. Canonical results: see "Validation 2026-11-24" above (web and Node green; first bot pass had environment/load failures with isolated green reruns; superseded by the final green exact-tree rerun: bot 8327 passed, 278 skipped, 0 failures; web 2894 passed, 80 skipped; Node 171 passed; full canonical validation complete for this slice, no operational or production gate closed). Unchanged: no A-2/AUTH-SYNC/AUTH-READ/AUTH-DBREAD grant, no source acquisition, no operational Pass A, no production or staging access, no SA-2 build or install, no service activation or probe.
The
2026-11-22 helper-slice record below is kept as history.

The production runtime target is production Ubuntu. `oracle-test` is for proof
of concept, feasibility and testing only, with no ongoing or production role.
This clarification does not authorize production-host tests, service
installation, activation or evidence capture.

The G11 start-binding helper is implemented and (2026-11-22 record) was then inert/unwired; it is now reached only through `pass_a`, which nothing calls.
Claude remediated the Codex review findings about the helper's lifecycle claim
and its 1 MiB cap; Codex's second source review found no blocking issue. The
focused helper/entry/artifact suite passed on `oracle-test`: **421 passed, 3
identity-specific skips**. An initial run with `/tmp` as pytest basetemp had
272 passed, 2 failures and 150 setup errors because the builder refused that
unsafe root build parent; the rerun with a root-owned basetemp under `/root`
passed. Its 3.4 MiB temporary directory was removed. Syntax parsing and
`git diff --check` pass. No SA-2 build, systemd operation, production test or
operational Pass A occurred. The test files are
`tests/test_rp11_start_binding.py`, `tests/test_rp11_entry.py`,
`tests/test_rp11_entry_artifact.py` and `tests/test_rp11_h1_artifact.py`.

The current workspace was synced to `oracle-test` by the documented
secret-excluding rsync at Peter's explicit request to run these tests. No source
was acquired from the canonical remote. This does not authorize G1 source
acquisition or operational commands; OP1 and A-2 remain unchanged. Continue
with the Claude implementation/remediation and Codex review loop in [§16.4 of
the implementation plan](../implementation-plan.md#164-claude-implementation-and-codex-review-loop),
without asking Peter to proceed between already authorized steps.

G1 is accepted for review only (2026-11-23; not run-authorized; the "NOT ACCEPTED" wording
in the 2026-11-22 paragraphs below is historical); no A-2, AUTH-SYNC, AUTH-READ or AUTH-DBREAD grant is in
force. Operational Pass A and its capture entry remain incomplete. SA-2 has
not been rebuilt; production install and activation remain unauthorized. S4
probes 2, 3, 5 and 6 remain incomplete; G8 composition is implemented and its Codex review passed, with no run path (final exact-tree canonical validation complete; see Validation 2026-11-24). Preserve the existing
dirty worktree and its unrelated edits.

**S1 on production, 2026-11-18 (historical record of the state at STOP-A, before the reboot)** (Peter's written S1 authorization,
attended root session): deployable revision
`26757f2ab67eb5be4f576dbc2166db5df8870857`; S1.0 through S1.4 each rc 0; S2.1 rc 0
with `STOP-A verified`; S2.2 rc 12, expected before the first post-S1 boot; all
32 signed-archive package payloads and metadata reverified at every trusted
gate. The five reviewed Python 3.14 packages are held, `/opt/freedom-route3` is
published and verified, the dormant `freedom-executor` account exists without
linger, and the `tmpfiles.d` fragment is installed. At STOP-A there is no
supervisor unit or enablement, no Route 3 process, no linger or user manager, no
sudoers grant, no SA-2 artifact, no state or runtime directory and no
activation or cutover. S3 and S4 had not been run at that point (S3 ran later on 2026-11-18, see below). Claude and Codex final review
found no defect and no rollback need. Run evidence is `/root/route3-s1-run.XqEtiYXR`;
the empty outer `/tmp/route3-s1-terminal.rc` is a mangled final `printf`, and
`/tmp/route3-s1-terminal.log` is complete. Evidence record:
[handback §16](../review/route-3-production-readiness-handback.md).

**Post-reboot verification, 2026-11-18 (new boot `7414d026-f72c-4461-ba00-0cee1c14f275`;
the pre-reboot boot `09238f67-3a8c-418b-91af-9b9ac4ffc2a4` has ended): G1 to G6 passed.**
G1 new boot. G2: the 31-sample observation (bot, worker, PostgreSQL
and Caddy active with zero restarts, `freedom-web` inactive, PostgreSQL accepting
connections, no failed unit, Foundry hosts answering as before) plus the root
evaluation of the current-boot warning-priority journal: 11 entries, all benign
system noise, none from the four services or Route 3. G3: block D, block F and
S2.1 in one root shell returned `[S2.1 rc=0]` and `STOP-A verified` (run twice).
G4: S2.2 `[rc=0]`, `verify: ok`, as required after the boot. G5: the §6 v2
read-only checklist, its sudoers enumeration helper and the account-dependent checks
all match STOP-A: no linger, user manager, runtime directory or process of
`freedom-executor`; no sudoers grant reaches it; no supervisor unit, SA-2 artifact,
state directory or Polkit rules file; `pkcheck` does not authorize the account
(rc 2). The host is still exactly at STOP-A; nothing was mutated and block R was
not needed. Documented deviations (non-interactive run of the verbatim blocks, a
scratch-copy helper placement line, the checklist's `pkcheck --details` comment
being rejected by this polkit, and a G1 old-boot end time that did not reproduce from
the journal) are in handback §16.1; the last two were corrected after G6. **`/etc/sudoers.d/x` was the
maintainer's temporary NOPASSWD grant for the attending account `foundry` only,
not an executor grant; it existed during the attended verification and did not reach
`freedom-executor`. It was removed after G6 and the final diff review (`visudo -c`
parsed OK, rc 0; the file confirmed absent; unprivileged `sudo -n true` rc 1,
"interactive authentication required"), so general passwordless sudo is no longer
available.** **G6 passed:** Codex independently reverified the
extracted blocks, reran S2.1 (rc 0, `STOP-A verified`) and S2.2 (rc 0, `verify: ok`),
reproduced the 11 warning-or-higher journal entries and matched the targeted live
STOP-A facts; no blocking operational finding and no rollback need. Record: handback
§16.1. S3 and S4.1 were later executed (see below).

**Reboot: done.** The attended production reboot and its post-reboot
verification are specified in the
[reboot and continuation runbook](../operations/production-reboot-and-route-3-continuation-runbook.md);
the reboot has been performed (boot ids above). Route 3 could not start on it,
because at STOP-A nothing existed for the boot to start.

**First S3 attempt, 2026-11-18 (defect found, host back at STOP-A).** Under Peter's S3
authorization S3.1 returned rc 0 and S3.2 returned rc 2 (`/usr/local/libexec` does
not exist on a stock host; the block stopped at its pre-check, before `begin-C6`);
R3 returned exact rc 0 and the host was at STOP-A. The reviewed correction (S3.2 validates `/usr/local`, keeps a trusted
pre-existing parent or creates exactly `/usr/local/libexec` `root:root` `0755` behind
intent and confirmation markers; R3 `rmdir`s it only when S3 created it) is
implemented in the runbook and `tests/test_provisioning_plan.py`. Record: handback §16.2.

**Corrected S3 rerun, 2026-11-18 (STOP-B reached).** The maintainer explicitly authorized the S3 rerun to the implementation agent, after Codex independently approved the corrected S3.2/R3 C6p remediation: block D, block F, then S3.1 to S3.5 sequentially, each rc 0 (S3.4 installer verify status 12 as expected; S3.5 installer install status 0). **STOP-B reached:** the supervisor unit is installed and ENABLED but `inactive` (`ActiveState=inactive`, `UnitFileState=enabled`, `MainPID=0`) with no supervisor process, no `/run/freedom-blades-executor` or `/var/lib/freedom-blades-executor`, and no activation. S4 is not authorized and was not run; no reboot occurred (boot id unchanged). Record: handback §16.3.
The new objects: linger and the `freedom-executor` user manager, the SA-2 artifact under `/usr/local/libexec/freedom-blades-rp11` (tree digest equal to `ROUTE3_SA2_TREE_SHA256`; the parent `/usr/local/libexec` was created by S3.2, `done-C6p`), the one-command sudoers drop-in `/etc/sudoers.d/freedom-executor-sa2` (`visudo -c` OK) and the enabled supervisor unit.

**Independent post-S3 review, 2026-11-19: passed.** Codex matched every extracted block to the current runbook and independently confirmed the execution statuses and live STOP-B state, including the exact SA-2 digest, exact one-command sudoers rule, installed/enabled-but-inactive unit, zero supervisor or executor workload processes, no Route 3 state/runtime directories, unchanged boot id and zero failed units. The temporary broad `/etc/sudoers.d/x` grant was then removed; `visudo -c` passed and the file is absent. Evidence: handback §16.3.

**S4.1 activation, 2026-11-20: passed.** Under Peter's written S4 authorization, with Peter as attending operator and escalation contact and the current window, the trusted gate passed, `systemctl start` succeeded, and `route3_installer verify-ready` returned `ready`, rc 0. Acceptance probe 1 passed: `freedom-executor` was refused unrestricted sudo. Probe 4 passed: `freedom-blades-executor-supervisor.service` was `not-found` in `foundry`'s user manager and no matching unit files were found under `/etc/systemd/user` or `/home`. The supervisor was observed active and ready. Record: handback §16.4.

**Acceptance remains incomplete.** Probes 2 and 6 require an actual RP-11 capture pass with an active `rp11-capture-pass-a.service` and matching valid consume journal. The production unit is `not-found`/inactive, so there is no eligible activation ID; no dummy unit or evidence was created. The OC implementation handback states that a production capture-unit installer was not included in that accepted work. Probe 3, the reboot test, was not run. The supervisor remains active and ready; do not reboot until the documented test is deliberately prepared. The temporary broad sudo grant installed by the maintainer for the S4 window has not been confirmed removed in this record.

**Next work:** determine and implement the separately governed production capture-unit deployment path, then run the capture-dependent probes with genuine evidence. Keep the S4 acceptance incomplete until probes 2, 3, 5 and 6 are completed and recorded. Route 3 remains bounded to explicitly authorized, attended migration/cutover evidence activations.

**Installer mechanics update (2026-11-21).** The reusable capture-unit installer/verifier/remover is now implemented as a mechanics slice, with no production fragment or selected service policy. Its focused suite passed 165 tests locally and 9 tests against real systemd on `oracle-test`; see the [implementation handback](../review/rp11-capture-unit-installer-handback.md). This does not change production state or S4 probe status. The production service command, sandbox profile, timeout and deployment/activation procedure remain to be defined and reviewed.

**Capture service direction accepted (2026-11-21).** Peter accepted the [design proposal](../review/rp11-capture-service-design-proposal.md)'s implementation direction; implementation starts (Claude implementation, Codex review/remediation). Production state and S4 probe status are unchanged. Open and separately gated: production service identity, a proven timeout/finalization contract (no whole-service runtime bound is claimed), the production fragment, the SA-2 artifact rebuild, production install, activation and probes 2, 3, 5 and 6.

**Launcher Python 3.14 rebase (2026-11-21).** The static launcher rebase and the regenerated review manifest (version 32) are complete and **passed Codex independent review with no blocking findings**; see the [handback](../review/rp11-launcher-py314-rebase-handback.md). The entrypoint contract source audit is done and the G11/G12 slice is implemented (see below); the full capture service is not complete. Codex's broad suite had 4 environment sentinel failures from the pre-existing `/run/freedom-blades/laboratory.lock` (not removed or changed). No SA-2 fragment or production step exists or is authorized; the only entry artifact is the inert bootstrap recorded below. Production is untouched; S4 probe status is unchanged.

 **Entry-contract decisions accepted (2026-11-21).** Peter decided two points of the [Pass A entry contract](../review/rp11-pass-a-entry-contract-proposal.md) (G11, G12): (1) systemd `INVOCATION_ID` is **retained as capture provenance**, recorded once per pass in the capture index state chain and the handback binding, **not** in every `CaptureRecord` (schema consequence: `rp11-capture-index/3`, `rp11-capture-binding/2`; record schema unchanged; exact-schema readers, no migration because no real pass exists; tests listed in the contract §3 item 5); (2) the entrypoint **may load tested Python modules under the isolated Python 3.14 launcher**. After inspecting `infra/rp11-h1/build.py`, `infra/rp11-h1/rp11_h1.py` and `python3.14 -I -S` (stdlib-only `sys.path`, no script directory, `PYTHONPATH` ignored), the contract §3a selects the existing SA-2 mechanism: a fixed, root-owned, digest-bound dependency closure in `lib/` beside the entry, named by the entry itself after the root tree check, with no cwd, environment, site or repository lookup. **Scope:** these decisions authorize reversible implementation and testing on `oracle-test` only. They do **not** accept or authorize the DRAFT Pass A operational commands (G1), an operational run, any production or staging mutation, the production service identity, sandbox or timeout, the SA-2 rebuild or install, activation, or S4 probes 2, 3, 5 and 6. **Implemented (2026-11-22); independent Codex review passed (final review of the G11/G12 code and tests, no remaining blocking findings):** G11 `INVOCATION_ID` provenance is in the tree (`rp11-capture-index/3`, `rp11-capture-binding/2`, genesis/advance/final states, binding, X-4; `CaptureRecord` unchanged). G12 is an **inert** bootstrap `infra/rp11-h1/rp11_entry.py` plus a digest-bound `ENTRY_SOURCES` closure in `infra/rp11-h1/build.py` (root-owned tree check before any import, exit 77/64/69; `INVOCATION_ID` read only from the raw `/proc/self/environ`, failing closed when unreadable). See the [G11/G12 handback](../review/rp11-entry-bootstrap-g11-g12-handback.md). **Boundaries unchanged:** no operational Pass A, no safety-sentinel (G8) amendment, no SA-2 production rebuild or install, no production or staging access, no activation. **Final evidence (post-remediation; independent Codex review of the code and final tests passed, no blocking findings; focused runs, not the canonical full suites):** local Python 3.14.4 repository `venv-web`, unprivileged: entry/artifact/H1/install tests **520 passed, 2 skipped** (`RLIMIT_NOFILE` cannot be raised above the hard limit); capture/retention/cleanup **696 passed, 0 skipped**. `oracle-test`, root, Python 3.14.4 `venv-web`, pytest basetemp under protected `/root`: `tests/test_rp11_entry.py tests/test_rp11_entry_artifact.py tests/test_rp11_h1_artifact.py` **354 passed, 3 skipped** (each an expected identity-specific case: root-owned objects accepted, a tree-root-owned case, a non-root marker control). `oracle-test`, unprivileged `ubuntu`, grammar-compatible `/tmp` basetemp: capture/retention/cleanup **696 passed, 0 skipped**. Failed exploratory runs (wrong basetemp or identity) are disclosed and dispositioned in the handback. `rp11_h1.py` source changed, but the installed production SA-2 artifact was **not** changed or rebuilt; any future bundle use needs the separately authorized and reviewed artifact rebuild and digest update. Host activity was `oracle-test` testing only; no production or staging action. G1–G10 stay open.

**Production baseline (unchanged by S1):** Ubuntu 26.04.1, Python 3.14.4,
PostgreSQL 18.6, Caddy 2.11.9, Node 24.22.2; worker, bot, PostgreSQL and Caddy
active, `freedom-web` inactive. The Ubuntu remediation and Lavalink residue
removal closed on 2026-11-11 with no open item.

**Last disposable-host figures** (`oracle-test`, exact trees 2026-11-14/15):
release-record 350 passed; provisioning module as root 235 passed; bot 7,928
passed / 252 skipped; web 2,894 passed / 80 skipped; Foundry 171 passed. This
documentation consolidation ran no behavioral suite.

## Pass A G1 candidate commands — NOT ACCEPTED — 2026-11-22 (historical; superseded 2026-11-23)

*Historical: the 2026-11-23 G1 re-derivation (above) replaced this value layer and Codex's review of it passed; G1 is accepted for review only and not run-authorized. The text below is the 2026-11-22 record.*

Codex reviewed the candidate commands in the
[operational evidence prompt](../review/phase-5-0-p5-r5-operational-evidence-authorization-prompt.md).
Claude corrected the draft and Codex independently reviewed the remediation.
**G1 has not passed.** The prompt's repository host is the production Ubuntu
server; its local project tests, capture-root creation and `rsync`/`ssh`
operations cannot run there under the current boundary. The prompt remains
DRAFT / NOT ACCEPTED / NOT AUTHORIZED. No commands were run or authorized by
the review.

Reconsider G1 only after a maintainer-approved execution/capture topology and
source-delivery method are documented; the harness pins and review manifest
are re-pinned for Python 3.14, PostgreSQL 18 and current kernel facts; and
RP-11, C-11, the pinned child environment, independent A-6, clean pinned-tree
and owner inputs are resolved. G1 review grants no AUTH-SYNC, AUTH-READ,
AUTH-DBREAD or A-2. See the
[entry-contract proposal §0a](../review/rp11-pass-a-entry-contract-proposal.md)
for findings and remediation details.

**Update 2026-11-22 (proposal only):** the recommended single-host `oracle-test` topology is now documented as an **unaccepted proposal** in [entry-contract proposal §0b](../review/rp11-pass-a-entry-contract-proposal.md#0b-g4-topology-proposal--single-host-oracle-test-2026-11-22); it was reviewed by Codex on 2026-11-22 with no blocking documentation finding, but it is not accepted by Peter and not authorized. Acceptance and re-derivation remain open: its acceptance, the checkout and capture-root path values, source-publication/acquisition authorization (exact-source acquisition from the canonical GitHub remote is **not** authorized by OP1 or A-2; it is a separately controlled pre-pass action), re-derivation of the sync row, C-11, the child environment and the AUTH rows, and G1 itself. G1 stayed NOT ACCEPTED then (historical; accepted for review only since 2026-11-23); no A-2; AUTH-SYNC, AUTH-READ and AUTH-DBREAD remain ungranted; nothing runs on production.

**Owner clarification 2026-11-22 (runtime host; scope only):** Peter clarified that production runtime must run on the production Ubuntu server; `oracle-test` is proof-of-concept, feasibility passes and testing only and has **no ongoing or production role**. The eventual production RP-11 capture runtime therefore belongs on production Ubuntu, but this clarifies scope only: production installation, access, activation and any real pass remain **unauthorized and separately gated** (identity, sandbox, timeout, SA-2 build, installation, activation and real-run gates all open). The §0b topology applies to the disposable feasibility exercise only and cannot decide or move a production runtime onto `oracle-test` ([entry-contract proposal §0b](../review/rp11-pass-a-entry-contract-proposal.md#0b-g4-topology-proposal--single-host-oracle-test-2026-11-22)). G1 stayed NOT ACCEPTED then (historical; accepted for review only since 2026-11-23); no A-2; AUTH-SYNC, AUTH-READ and AUTH-DBREAD remain ungranted; the source-acquisition authorization boundary is unchanged (exact-source acquisition is not authorized by OP1 or A-2).

## History

Every earlier status entry (the 2026-11-15 S0.A record, the 2026-11-07 to
2026-11-11 production-baseline narrative, the accepted provisioning plan and the
review rounds) is preserved verbatim in
[`status-through-2026-11-15-route-3-s0a-attestation.md`](status-through-2026-11-15-route-3-s0a-attestation.md),
indexed in the [status archive](status-archive/README.md). It is evidence, not
current authority; its `UNSET`, "NO-GO" and "next step is artifact delivery"
statements describe the state on their dates.

[Active handover](../review/Handover%20information) ·
[Active delivery plan](active-delivery-plan.md) ·
[Implementation plan](../implementation-plan.md) ·
[Provisioning runbook](../operations/executor-supervisor-provisioning-runbook.md) ·
[Reboot and continuation runbook](../operations/production-reboot-and-route-3-continuation-runbook.md)
