# Active delivery plan — implementation-first baseline v1.9

Status: approved and active; Route 3 S1, post-reboot G1-G6, S3 and S4.1 executed; S4 acceptance probes incomplete because production capture unit is absent; supervisor active and ready (2026-11-22)

Owner and acceptance authority: Peter Duscha

## Working rules

- Deliver small implementation slices and prove them with executable tests.
- Use `oracle-test` for every required test level, including root/systemd,
  PostgreSQL, failure injection, reboot and recovery work.
- Production and staging access or mutation require separate explicit
  authority. Never use real secrets or player data on the disposable host.
- Reversible technical details may be selected and tested by the implementer.
  Ask Peter before changing product scope, data authority,
  authorization/privacy policy, destructive production behavior, irreversible
  architecture or production activation.
- Use one concise handback per slice. Historical prompts and remediation
  records are evidence, not current authority.
- For all work, Claude Code implements and owns every agent working-tree change;
  Codex only reviews, read-only. Every Codex finding returns to Claude and is
  re-reviewed until clear. The rule is in `.agents/AGENTS.md` (*Implementer and
  reviewer roles*); the loop is
  [implementation-plan §16.4](../implementation-plan.md#164-claude-implementation-and-codex-review-loop).
  Do not ask Peter to proceed between steps already within the authorized
  slice. Respect all separate operational and production gates.

## Current delivery position

**Next assignment (2026-12-06): inert held-lock evidence-publication orchestration.
Contract authored and remediated (Codex R1-1 to R1-3, R2-1 to R2-3, R3 and R4, documentation
only; R3 pins one conservative terminal `set_state` normalization, so a terminal error
reports a retained staging directory, or `none` beside a possible marker, as `uncertain`). Codex final R4 read-only re-review: accepted, no unresolved finding. The contract is accepted for the documentation-only precursor definition; the next code slice may proceed only under the existing gates. No code has been accepted or written. Codex evidence: `git diff --check` clean; `.claude/hooks/test_guards.py` 40/40 passed; in the documented `/opt/freedom-blades/runtime/venv-web`, `tests/test_filesystem_layout.py` plus `tests/web/test_p3_4_static_assets.py` 138 passed in 0.55s (system `/usr/bin/python3` lacks pytest, so it was not the test environment).** The
[contract](../review/rp11-held-lock-evidence-publication-contract.md) composes the
existing unwired precursors under the publisher's single keeper lock: root gates,
17-file assembly, write-once set writer, named-set re-load and
`pre_publication_problems` after it, then marker publication, inside the unchanged
30-second window, with typed refusal versus terminal recovery for both no-replace
renames and no deletion or retry. An outcome adapter (a private subclass recording
every collaborator outcome, the base publisher closing and unlocking, then a pure
mapping outside every handler) guarantees that a writer `RecoveryRequired` or untyped
escape is never downgraded to a refusal, whatever the base reports; it guards only
calls the new module itself makes, while the base publisher's own calls (`confirm`,
the clocks, `nonce`, the syscall layer) keep the base's unchanged ending. The public
surface is one function and four types with one pinned mechanism each: two frozen
slotted keyword-only dataclasses (including the `ApprovalSubject` that `approve`
receives) and two custom slotted `Exception` classes with identity equality, attribute-immutable by ordinary syntax only (the inherited empty `__dict__` and `object.__setattr__` stay mutable, inertly, and are not a security boundary);
reasons and stages are closed sets (module-generated plus the 54 publisher reasons,
enumerated and drift-tested), while errno names, problem codes and writer detail are
pattern-checked only. Baseline clean `4d390c9` (the accepted
writer slice is in it). First code slice: one new inert module with a real consumer
for five caller-less precursors, two private publisher hooks, tests, guard updates and
trust model `/10` (wording only). **Open owner decisions remain, none decided here and
none blocking this inert slice, which retries and recovers nothing:** the retry and
manual-recovery policy (this slice stops and retains; **any later attempt after any
named or terminal ending requires that separately decided policy**), marker
revocation, who may call orchestration, collection of confirmation and approval and
what the owner is shown, owner authentication, and the 30-second window if a rehearsal
shows it cannot be met. No gate closes; every blocker and `HOST_UNATTESTED` remain;
nothing operational is authorized.

**Retained-activation semantic review of one loaded evidence set (2026-12-06;
implemented; Codex review complete, accepted for this inert, unwired retained-review
slice only).** An operation in
`tools/rp11_evidence_set.py` loads the selected set once and judges that exact
bundle with the unchanged `retained_activation_problems`. It is a read-only
precursor: no adoption, recovery, publication, writer, authentication, lock, keeper
read or wiring. Trust model `/8` is pinned and `/7` refused. No unresolved finding.
Codex local runs: 1,661 focused, 6,135 related, 691 scope passed (overlapping; 0
failed, 0 skipped); hook guards all 40; `git diff --check` clean. *Superseded
history:* at implementation review was pending and no `pytest` result existed for
this tree. All blockers, gates and `HOST_UNATTESTED` remain; no canonical suite,
`oracle-test`, host or other operational act; uncommitted.
[Handback §8](../review/rp11-evidence-set-retained-review-handback.md#8-codex-independent-review-and-disposition-2026-12-06).

**Pre-publication semantic review of one loaded evidence set (2026-12-05;
implemented; Codex review complete, accepted for this inert, unwired composed-review
slice only).** An operation in `tools/rp11_evidence_set.py` loads the selected set
once and judges that exact bundle with the unchanged `pre_publication_problems`.
Trust model `/7` is pinned and `/6` refused. Codex found nothing unresolved; its
local runs passed 1,510 focused, 5,959 related and 691 scope checks (overlapping; 0
failed, 0 skipped), superseding the earlier "review pending, tests not run" state,
which is history. This entry supersedes, for this composition only, the "no semantic
validation step" statements below, which stay as history. No writer, publication,
disposal, recovery, revocation, authentication or wiring. No canonical suite,
`oracle-test`, real `/proc` observer run, root-owned real set, host contact, source
acquisition, provisioning, real approval or evidence record or identity, A-2/AUTH,
SA-2 build or install, service activation, `run_pass_a`, rehearsal, staging or
production. All blockers, gates and `HOST_UNATTESTED` remain.
[Handback §8](../review/rp11-evidence-set-prepublication-review-handback.md#8-codex-independent-review-and-disposition-2026-12-05).

**Evidence set content loader (2026-12-05; implemented; Codex review complete,
accepted for this inert slice only).** A separate `load_evidence_set` in the inert, unwired
`tools/rp11_evidence_set.py` loads the bytes of the one selected set after its
metadata passes the fixed policy. It verifies nothing and removes no blocker. Trust
model `/6` is pinned and `/5` refused. Codex found nothing unresolved; its local
runs passed 1,377 focused, 5,801 related and 691 scope checks (overlapping; 0
failed, 0 skipped), superseding the earlier "pending review, not tested" state. This
entry supersedes, for loading only, the "no loader" statements of the entries below,
which stay as history. No writer, semantic validation step, disposal, recovery,
revocation, authentication or wiring; no canonical suite, `oracle-test`, host or
other operational act; all gates and `HOST_UNATTESTED` remain.
[Handback §7](../review/rp11-evidence-set-loader-handback.md#7-codex-independent-review-and-disposition-2026-12-05).

**Observer late mount-table ordering hardening (2026-12-05; Codex R1 remediated; final
re-review complete, accepted for this inert slice).** The second mount-table reading and byte-identity
check are now the last observation in the inert, unwired `observe_evidence_root`,
`observe_issuance` and `observe_checkout_parent`, after every final file, listing and
directory recheck and immediately before the descriptors are closed; the first reading,
facts, judgement, records, pins, blockers and wiring are unchanged, and an unreadable
second reading is still `changed: mount-table`. Stated trade-off: nothing after the last
reading is seen, and a change made after its own final recheck, including while the
table is read, is seen only if it is a mount still present then. Codex R1 ran the two
focused modules: **1,156 passed, 41 failed**, both findings test defects, remediated in
tests and documents; at remediation time no result existed for the remediated tree
(superseded below).
**Final Codex disposition: no unresolved implementation, safety, security or
documentation finding within this inert, unwired, ordering-only slice; accepted for
this slice only.** Codex's post-R1-remediation results (local, unprivileged,
`TEST_DATABASE_URL` unset, synthetic only; selections overlap): focused modules
**1,197 passed**, related 13-module selection **5,424 passed**, scope selection **691
passed**, each with 0 failed and 0 skipped; hook guards all 40 passed; `git diff
--check` clean on tracked files. The quota-hit diagnostic and one interrupted
aggregate are invalid non-evidence. No canonical suite and no host run. All gates and
`HOST_UNATTESTED` remain; no host act; uncommitted. No review is outstanding for this
slice, and its acceptance authorizes no wiring, provisioning or host act.
[Handback §6](../review/rp11-observer-late-mount-recheck-handback.md#6-codex-final-re-review-and-disposition-2026-12-05).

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
supplied to the implementer: storage, publication and recovery modules **964
passed**; expanded 10-module semantic set **3,146 passed**; scope guards **991
passed**; hook guards all 40 passed; broader guards **871 passed, 10 skipped, 3
failed**, the disclosed unrelated three. The review authorizes no wiring and no
gate closes.
[Handback §8](../review/rp11-marker-storage-policy-handback.md#8-codex-r1-re-review-and-final-disposition).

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

**RP-11 single-host development, 2026-11-29.** D-1 through D-10 are approved
policy. The inert D-1 validator passed 979 focused checks after independent
review and remediation. The D-2 labels and opt-in D-1 continuation passed
independent review and 5,009 local checks. The v40 artifacts reproduced and
the dependent pins passed. The subsequent inert preflight, protected-input,
A-3 projection and local approval slices passed independent review. Local
approval implements the chosen single-server policy. The proposed protected
paths and administrator issuance sequence are recorded for the disposable host.
The inert pre-publication semantic validator passed independent review after
three Claude remediation rounds and **2,673 focused checks**. Operational entry
remains gated on host evidence; the inert read-only observer for that evidence
passed independent review after remediation and **3,317 focused checks** but
has not contacted a host. Operational entry also remains gated on the separately controlled issuance,
authority, build, installation, activation and execution steps.
**Owner decisions recorded 2026-11-29:** the current approval lives at most
15 minutes as a start-by deadline checked at startup (it stops no running pass
and need not outlast one; the inert issuance judgement now refuses a longer
record, no startup code does); and on `oracle-test`
`/opt/freedom-blades` is **selected to become** `root:root` `0755`. That is not
current host state. It awaits fresh observation, impact verification, rehearsal
and separately authorized provisioning, and returns to the owner if it cannot be
done without disruption
([candidate §2.1](../review/rp11-single-host-layout-issuance-candidate.md#21-checkout-parent-selected-disposition-owner-recorded-2026-11-29)).
Codex R1 found the claimed guard tests missing; Claude added them on 2026-11-30.
Codex's final re-review ran the focused selection, **213 passed**, and left no
unresolved finding
([change log](change-log.md), C-RP11-OWNER-LIFETIME-PARENT-20261129).
**Mount residual evidence (2026-11-30):** an inert, unwired precursor that clears
none of the four residuals. Codex's final re-review is complete with **no
unresolved implementation or safety finding**; its independent focused run was
**4,017 passed, 1 expected systemd skip**, 0 failed. The documented limitations
remain and the gate stays open.
**Mount residual acceptance (2026-11-30):** the owner decided that only
`unsupported` findings may be accepted, under a written trust-model record.
Claude remediated Codex R1's two blocking trust-model findings. Codex's final
re-review of the inert slice left **no unresolved implementation or safety
finding** (954 focused passed)
([handback §3b](../review/rp11-residual-acceptance-handback.md#3b-codex-final-re-review)).
The real-host attestation it requires is not designed, so the judgements still
refuse and the gate stays closed.

**Pre-rehearsal contract (2026-11-30):** inert and remediated by Claude through
R2: a fresh semantic review per attempt bound to its exact id, and the complete
mountinfo table with explicit fail-closed residual evidence, for which no
procedure exists. Codex's final re-review is complete with **no unresolved
implementation or safety finding**; its independent focused run was **3,856
passed, 1 expected systemd skip**, 0 failed. No host was contacted
([handback](../review/rp11-prerehearsal-contract-handback.md),
[rehearsal contract](../review/rp11-issuance-rehearsal-contract.md)). **Still
open before any rehearsal:** a reviewed executor and residual-evidence
procedure, the first-setup procedure and acquisition argv, and the contract
preconditions, including separate authority.
[Layout and issuance candidate](../review/rp11-single-host-layout-issuance-candidate.md) ·
[semantic-review handback](../review/rp11-prepublication-review-handback.md) ·
[observer handback](../review/rp11-issuance-observer-handback.md).

**Production baseline.** Ubuntu 26.04.1, Ubuntu Python 3.14.4 and Ubuntu
PostgreSQL 18.6 are current; the attended Ubuntu continuation and the Lavalink
residue removal (music is removed under OD-40) closed on 2026-11-11 with no open
item. Peter's pre-production currency policy (implementation plan §14.1) stands:
supported OS, database, runtimes and dependencies are brought current before the
platform begins production use, without waiving backup, recovery, observation or
review evidence.

**Route 3, executed (S1 record, as at STOP-A before the reboot).** Peter bounded Route 3 to explicitly authorized, attended
migration/cutover evidence activations. It is not a general maintenance facility
and is not approved for recurring or unattended use; the transient
inspection-failure residual is accepted only inside that bounded use (named
attending operator, pre/post residual-state checks, verified root removal or
reboot if cleanup is uncertain). The provisioning plan (runbook part P) was
accepted on 2026-11-03; block F was completed on 2026-11-15; and on 2026-11-18,
under Peter's written S1 authorization, S1 inert provisioning ran on production
for deployable revision `26757f2ab67eb5be4f576dbc2166db5df8870857`: S1.0 through
S1.4 rc 0, S2.1 rc 0 with `STOP-A verified`, S2.2 rc 12 as expected before the
first post-S1 boot, all 32 package payloads reverified at every gate. Claude and
Codex final review found no defect or rollback need. STOP-A holds: no supervisor
unit, process, linger, sudoers grant, SA-2 artifact, state or runtime directory,
activation or cutover. Evidence: handback §16.

**After the reboot, 2026-11-18 (current).** The production reboot has happened
(new boot `7414d026-f72c-4461-ba00-0cee1c14f275`; it interrupted and restarted
the Freedom bot, worker, PostgreSQL, Caddy and Foundry backends, and could not
start Route 3 because nothing for the boot to start existed at STOP-A). **G1 to G6
passed** (G1 to G5 read-only in an attended root session; G6 Codex independent review): G2 (service health, the
31-sample observation, and the root evaluation of the warning-priority journal,
11 benign system entries and none from the four services or Route 3); G3 block D,
block F and S2.1 `[S2.1 rc=0]` with `STOP-A verified`; G4 S2.2 `[rc=0]`; G5 the §6
v2 checklist with the sudoers enumeration helper and the account-dependent checks,
every item matching STOP-A (S3-only objects absent; no sudoers grant reaches
`freedom-executor`; Polkit does not authorize it). Nothing was mutated and block R
was not needed. The temporary `/etc/sudoers.d/x` grant existed during the attended
verification and reached the attending account `foundry` only (not an executor
grant; it did not reach `freedom-executor`). It was removed after G6 and the final
diff review (`visudo -c` parsed OK, rc 0; `/etc/sudoers.d/x` confirmed absent;
unprivileged `sudo -n true` rc 1), so general passwordless sudo is no longer
available. **G6 passed:** Codex
independently reverified the extracted blocks, reran S2.1 and S2.2 (rc 0 each) and
reproduced the G2 journal result; no blocking operational finding, no rollback need.
Evidence: handback §16.1.

**S3 executed (2026-11-18, STOP-B).** After a first attempt stopped at S3.2 (missing `/usr/local/libexec`, host returned to STOP-A by R3 rc 0) and Codex's independent approval of the corrected S3.2/R3 C6p remediation, the maintainer explicitly authorized the rerun. Block D, block F, then S3.1 to S3.5 ran sequentially on production, each rc 0 (S3.4 installer verify 12 as expected, S3.5 install 0). The supervisor unit is enabled and inactive with no supervisor process. Evidence: handback §16.3.

**S4.1 executed (2026-11-20).** Peter authorized S4 with himself as attending operator and escalation contact for the current window. The full trusted attestation passed; `systemctl start` succeeded; `verify-ready` returned `ready` rc 0. Acceptance probes 1 and 4 passed. Probes 2 and 6 cannot run because production has no `rp11-capture-pass-a.service` and no valid consume-evidence activation. Probe 3 (reboot) was not run; probe 5 remains unrun. See handback §16.4. The supervisor is active and ready.

**RP-11 installer mechanics slice (2026-11-21).** A reusable installer/verifier/remover is implemented and passed 165 focused local tests and 9 real-systemd tests on `oracle-test`; its handback is [here](../review/rp11-capture-unit-installer-handback.md). No production fragment or policy is included, so it cannot install the production capture unit. The approved `ExecStart`, sandbox settings, timeout budget and production deployment/activation procedure remain undecided and unimplemented.

**RP-11 capture service: implementation direction accepted (2026-11-21).** Peter accepted the [design proposal](../review/rp11-capture-service-design-proposal.md)'s direction (static C launcher re-based to Python 3.14, entrypoint, SA-2 build inclusion, reviewed fragment); implementation starts, by Claude implementation with a Codex review/remediation loop on non-production hosts. Open and separately gated: production service identity, a proven timeout/finalization contract (no whole-service runtime bound is claimed), the production fragment, the SA-2 artifact rebuild, production install, activation and probes 2, 3, 5 and 6. No production or staging step is authorized.

**RP-11 launcher Python 3.14 rebase (2026-11-21).** The launcher rebase slice (proposal §4 step 1) and the regenerated review manifest (version 32) are complete and **passed Codex independent review with no blocking findings**; see the [handback](../review/rp11-launcher-py314-rebase-handback.md). The entrypoint contract source audit is done and the G11/G12 slice is implemented (see below); the full capture service is not complete. Codex's broad suite had 4 environment sentinel failures from the pre-existing `/run/freedom-blades/laboratory.lock` (not removed or changed). No SA-2 fragment or production step exists or is authorized; the only entry artifact is the inert bootstrap recorded below. Production is untouched and the S4 probe status is unchanged.

 **Entry-contract decisions accepted (2026-11-21).** Peter decided two points of the [Pass A entry contract](../review/rp11-pass-a-entry-contract-proposal.md) (G11, G12): (1) systemd `INVOCATION_ID` is **retained as capture provenance**, recorded once per pass in the capture index state chain and the handback binding, **not** in every `CaptureRecord` (schema consequence: `rp11-capture-index/3`, `rp11-capture-binding/2`; record schema unchanged; exact-schema readers, no migration because no real pass exists; tests listed in the contract §3 item 5); (2) the entrypoint **may load tested Python modules under the isolated Python 3.14 launcher**. After inspecting `infra/rp11-h1/build.py`, `infra/rp11-h1/rp11_h1.py` and `python3.14 -I -S` (stdlib-only `sys.path`, no script directory, `PYTHONPATH` ignored), the contract §3a selects the existing SA-2 mechanism: a fixed, root-owned, digest-bound dependency closure in `lib/` beside the entry, named by the entry itself after the root tree check, with no cwd, environment, site or repository lookup. **Scope:** these decisions authorize reversible implementation and testing on `oracle-test` only. They do **not** accept or authorize the DRAFT Pass A operational commands (G1), an operational run, any production or staging mutation, the production service identity, sandbox or timeout, the SA-2 rebuild or install, activation, or S4 probes 2, 3, 5 and 6. **Implemented (2026-11-22); independent Codex review passed (final review of the G11/G12 code and tests, no remaining blocking findings):** G11 `INVOCATION_ID` provenance is in the tree (`rp11-capture-index/3`, `rp11-capture-binding/2`, genesis/advance/final states, binding, X-4; `CaptureRecord` unchanged). G12 is an **inert** bootstrap `infra/rp11-h1/rp11_entry.py` plus a digest-bound `ENTRY_SOURCES` closure in `infra/rp11-h1/build.py` (root-owned tree check before any import, exit 77/64/69; `INVOCATION_ID` read only from the raw `/proc/self/environ`, failing closed when unreadable). See the [G11/G12 handback](../review/rp11-entry-bootstrap-g11-g12-handback.md). **Boundaries unchanged:** no operational Pass A, no safety-sentinel (G8) amendment, no SA-2 production rebuild or install, no production or staging access, no activation. **Final evidence (post-remediation; independent Codex review of the code and final tests passed, no blocking findings; focused runs, not the canonical full suites):** local Python 3.14.4 repository `venv-web`, unprivileged: entry/artifact/H1/install tests **520 passed, 2 skipped** (`RLIMIT_NOFILE` cannot be raised above the hard limit); capture/retention/cleanup **696 passed, 0 skipped**. `oracle-test`, root, Python 3.14.4 `venv-web`, pytest basetemp under protected `/root`: `tests/test_rp11_entry.py tests/test_rp11_entry_artifact.py tests/test_rp11_h1_artifact.py` **354 passed, 3 skipped** (each an expected identity-specific case: root-owned objects accepted, a tree-root-owned case, a non-root marker control). `oracle-test`, unprivileged `ubuntu`, grammar-compatible `/tmp` basetemp: capture/retention/cleanup **696 passed, 0 skipped**. Failed exploratory runs (wrong basetemp or identity) are disclosed and dispositioned in the handback. `rp11_h1.py` source changed, but the installed production SA-2 artifact was **not** changed or rebuilt; any future bundle use needs the separately authorized and reviewed artifact rebuild and digest update. Host activity was `oracle-test` testing only; no production or staging action. G1–G10 stay open.

**Remaining work:** complete the governed production capture-unit definition and deployment path before attempting probes 2 and 6. The accepted executor OC handback excluded a production-ready capture service; do not treat the synthetic host test or this mechanics slice as a production deployment artifact. Probe 3 needs a planned stop/reboot/readiness check; preserve the current active state until that test is prepared. Any status other than the
runbook's expected one is a stop and an escalation; R3 is the exit back to STOP-A and block R is run only on Peter's
instruction.

The executor coordinator, start orchestration, automatic attestation, production capture-unit policy/deployment, migration/cutover and RB-1 remain unassigned unless separately approved and staffed.

## G1 candidate-command review — 2026-11-22: NOT ACCEPTED

Codex reviewed the candidate commands in the
[operational evidence prompt](../review/phase-5-0-p5-r5-operational-evidence-authorization-prompt.md);
Claude corrected its documentation and Codex reviewed the remediation. G1 has
not passed. The draft's repository host is the production Ubuntu server, so its
local A0 tests, capture-root creation and `rsync`/`ssh` activity cannot run
under the current boundary. No commands were run or authorized by this review.
Before G1 can be reconsidered, document a maintainer-approved execution and
capture topology with approved source delivery; re-pin the harness and review
manifest to current Python 3.14, PostgreSQL 18 and kernel facts; and resolve
RP-11, C-11, the child environment, A-6, clean pinned-tree and owner inputs.
This review grants no AUTH-SYNC, AUTH-READ, AUTH-DBREAD or A-2 authority. Full
disposition: [entry-contract proposal §0a](../review/rp11-pass-a-entry-contract-proposal.md).

**Update 2026-11-22 (proposal only):** the recommended single-host `oracle-test` topology is now documented as an **unaccepted proposal** in [entry-contract proposal §0b](../review/rp11-pass-a-entry-contract-proposal.md#0b-g4-topology-proposal--single-host-oracle-test-2026-11-22); it was reviewed by Codex on 2026-11-22 with no blocking documentation finding, but it is not accepted by Peter and not authorized. Acceptance and re-derivation remain open: its acceptance, the checkout and capture-root path values, source-publication/acquisition authorization (exact-source acquisition from the canonical GitHub remote is **not** authorized by OP1 or A-2; it is a separately controlled pre-pass action), re-derivation of the sync row, C-11, the child environment and the AUTH rows, and G1 itself. G1 stays NOT ACCEPTED; no A-2; AUTH-SYNC, AUTH-READ and AUTH-DBREAD remain ungranted; nothing runs on production.

**Owner clarification 2026-11-22 (runtime host; scope only):** Peter clarified that production runtime must run on the production Ubuntu server; `oracle-test` is proof-of-concept, feasibility passes and testing only and has **no ongoing or production role**. The eventual production RP-11 capture runtime therefore belongs on production Ubuntu, but this clarifies scope only: production installation, access, activation and any real pass remain **unauthorized and separately gated** (identity, sandbox, timeout, SA-2 build, installation, activation and real-run gates all open). The §0b topology applies to the disposable feasibility exercise only and cannot decide or move a production runtime onto `oracle-test` ([entry-contract proposal §0b](../review/rp11-pass-a-entry-contract-proposal.md#0b-g4-topology-proposal--single-host-oracle-test-2026-11-22)). G1 stays NOT ACCEPTED; no A-2; AUTH-SYNC, AUTH-READ and AUTH-DBREAD remain ungranted; the source-acquisition authorization boundary is unchanged (exact-source acquisition is not authorized by OP1 or A-2).

**Implementation continuation update (2026-11-22).** The G11 start-binding helper has been implemented by Claude and source-reviewed by Codex after one remediation loop, with no remaining blocking finding. It validates the consume journal's `run-start.invocation_id` pairing but intentionally does not establish lifecycle completion; it is unwired and the entry remains inert. Its focused helper/entry/artifact tests passed on `oracle-test`: 421 passed, 3 identity-specific skips. The first run's `/tmp` basetemp caused 2 failures and 150 setup errors (272 passed); the rerun with a root-owned basetemp passed. The generated test directory was removed. The documented secret-excluding rsync synchronized the current workspace at Peter's explicit request; no canonical-remote source acquisition occurred. G1 source acquisition remains unauthorized; no production test or operation occurred. Continue with the next authorized implementation slice using the Claude/Codex loop. Preserve the dirty worktree. Current gate state and session-resume procedure: [active handover](../review/Handover%20information#current-implementation-resume-2026-11-22) and [status](status.md).

## Evidence and boundaries

- Accepted provisioning-plan evidence: exact-tree 309 / 51 / 315 passed, guard
  suite 40 passed (2026-11-03), clean independent R6/R7 re-review.
- Release-record and reference tooling (2026-11-14/15, `oracle-test`):
  release-record module 350 passed; provisioning module as root 235 passed; bot
  7,928 passed / 252 skipped; web 2,894 passed / 80 skipped; Foundry 171 passed.
  Those validate the repository tree and the disposable host; the production
  result is the S1/S2 record above.
- Production facts and the v2 checklist are in the cumulative
  [handback](../review/route-3-production-readiness-handback.md) (§6 checklist,
  §15 S0.A, §16 S1 result).
- Discord remains the community platform and identity/integration source. Only
  the legacy Freedom bot is eventually retired under implementation-plan §15.2
  after the full completion criteria are met.

## History

The previous plan (S0.A attestation state; the 2026-11-07 to 2026-11-11
production-baseline paragraphs; the 2026-10-25 to 2026-11-03 Route 3
decisions) is preserved verbatim in
[`active-delivery-plan-through-2026-11-15-route-3-s0a-attestation.md`](active-delivery-plan-through-2026-11-15-route-3-s0a-attestation.md);
an earlier predecessor is
[`active-delivery-plan-through-2026-10-24-route-3-production-readiness.md`](active-delivery-plan-through-2026-10-24-route-3-production-readiness.md).
Both are indexed in the [plan archive](active-delivery-plan-archive/README.md)
and are evidence, not authority.

[Active handover](../review/Handover%20information) ·
[Current status](status.md) ·
[Implementation plan](../implementation-plan.md) ·
[Reboot and continuation runbook](../operations/production-reboot-and-route-3-continuation-runbook.md)
