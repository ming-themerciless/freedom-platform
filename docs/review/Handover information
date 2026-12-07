# Active handover — Route 3 S4.1 ready; acceptance probes incomplete — 2026-11-22

**IMPLEMENTATION AND FULL DISPOSABLE-SERVER TESTING AUTHORIZED**

Production and staging mutation, real secrets and real player data remain
outside that authority and need Peter's separate explicit, attended
authorization.

**Agent roles (all work, from 2026-11-29).** Claude Code implements and owns
every agent working-tree change. Codex only reviews, read-only, and never edits
the working tree. See *Implementer and reviewer roles* in `.agents/AGENTS.md`
and the [continuation procedure](#claudecodex-continuation-procedure).
C-AGENT-2, which records this rule, completed Codex final re-review with no
unresolved finding. On the post-R2-remediation tree, before this
documentation-only evidence update, Codex ran
`tests/test_filesystem_layout.py` and `tests/web/test_p3_4_static_assets.py`:
**126 passed in 1.02s**, with `git diff --check` clean and no conflicting or
fallback phrase matches. This closes no operational or production gate. Details:
[change log](../project-management/change-log.md).

**Latest slice — handback (2026-12-07): inert held-lock evidence publication and
nonce remediation. Implemented and unwired. Codex independently reviewed the nonce
remediation: no unresolved finding. No gate closed.** The slice is committed at
`757ec2a`; the remediation is included in the commit that carries this handback.
This replaces the earlier "contract accepted, no code written" status.

* **Delivered:** `publish_activation_with_evidence` in
  `tools/rp11_evidence_publication.py` composes the reviewed precursors under the
  publisher's one keeper lock, per the
  [contract](rp11-held-lock-evidence-publication-contract.md): the 17-file set is
  written, named, re-loaded and judged before the marker is published, inside the
  unchanged 30 seconds. It deletes and retries nothing. Trust model `/10` is in
  `757ec2a`.
* **Nonce remediation:** the publisher's private `_on_locked` hook now receives the
  checked temporary-name nonce. A lock acquisition id that is malformed or equal to
  it is refused (`acquisition-refused`) before the first evidence-root gate and
  before any mutation.
* **Remediation files:** `tools/rp11_evidence_publication.py`,
  `tools/rp11_marker_publication.py`, `tests/test_rp11_evidence_publication.py` and
  the contract.
* **Evidence** for the exact remediation code and tests, as supplied by the
  maintainer and not re-run for this record: **2,820 passed, 0 skipped, in 36.27s**;
  all 40 hook guards; `git diff --check` clean. Local, unprivileged, repository
  `venv-web`, `TEST_DATABASE_URL` unset, synthetic only. Selection:
  `tests/test_rp11_evidence_publication.py`,
  `tests/test_rp11_marker_publication.py`,
  `tests/test_rp11_evidence_set_writer.py`, `tests/test_rp11_evidence_set.py`,
  `tests/test_filesystem_layout.py`, `tests/web/test_p3_4_static_assets.py`.
* **Not run:** the canonical suites, `oracle-test` and the real `root:root` path.
* **Effects:** no configuration, migration, deployment or recovery change. Nothing
  imports the new module.
* **Remaining:** every blocker and `HOST_UNATTESTED`. Open owner decisions
  ([contract §10](rp11-held-lock-evidence-publication-contract.md#10-standing-limits-and-open-owner-decisions)):
  marker revocation and set-bound recovery, who may call orchestration, collection
  of confirmation and approval and what the owner is shown, authentication, and the
  30-second window if a rehearsal cannot meet it.
* **Owner decision (2026-12-07, Peter): retry and manual-recovery policy approved**
  ([contract §5.7](rp11-held-lock-evidence-publication-contract.md#57-owner-approved-retry-and-manual-recovery-policy--2026-12-07)).
  No automatic retry; a fresh attempt needs Peter's authorization; all attempts are
  blocked while the public marker exists or is uncertain; artifacts are retained.
  Policy only: no execution, production authorization, host contact, or code or test
  change. Documentation only, reviewed before commit.
* **Owner decision (2026-12-07, Peter): D1–D10 recommendations on marker revocation
  and set-bound recovery approved, as design decisions only**
  ([proposal §2](rp11-marker-revocation-set-bound-recovery-proposal.md#2-decisions-d1-to-d10)).
  This settles the design of the first item under *Remaining*; the proposal's other
  detail is design input, not a reviewed contract. D2: same activation only;
  fresh-attempt preservation stands. D8: intent first, escalate on failure. Open:
  the designated operator's name, authentication, and separate rehearsal,
  operational and production authority. No automatic recovery or execution.
* **Owner decision (2026-12-07, Peter): Codex's OQ-1 to OQ-10 recommendations
  approved, as design decisions only**
  ([contract §11.1](rp11-set-bound-reconciliation-revocation-contract.md#111-peters-decisions-on-oq-1-to-oq-10--2026-12-07)).
  Notably, a marker with wrong owner, mode or link count is now preserved and
  escalated, not moved. Peter emphasized preventing rogue server activity:
  authentication and authorization, least privilege, audited operator access and the
  confidentiality and production boundaries stand; no privacy relaxation.
  **Before any real use** (none exists;
  [§11.2](rp11-set-bound-reconciliation-revocation-contract.md#112-prerequisites-before-any-real-use)):
  P-1 unresolved-candidate identify-and-preserve procedure; P-2 capacity and recovery
  design; P-3 named, authenticated operator and verifiable person-and-act-bound
  authorization; P-4 publisher consultation and refusal under the same lock; P-5
  local host observation; P-6 least privilege and audited operator access; P-7
  rehearsal and separate operational and production authority.
* **Authority:** unchanged. Nothing operational is authorized or was done: no host
  contact, real root, record or identity, source acquisition, provisioning,
  A-2/AUTH, SA-2 build or install, service activation, `run_pass_a`, rehearsal,
  staging or production.
* **Current gate:** independent Codex read-only review of the drafted
  [implementation contract](rp11-set-bound-reconciliation-revocation-contract.md)
  resulting from D1–D10
  ([proposal §7](rp11-marker-revocation-set-bound-recovery-proposal.md#7-gates-in-order),
  gate 1). Its review findings are remediated and the OQ decisions recorded,
  documentation only and uncommitted; re-review is pending and the contract is
  **not accepted**. For that review, two stricter readings by Claude: the OQ-7 rule
  also applies to the candidate (§7.4), and expiry is also rechecked before the
  candidate move. No code slice is assigned or authorized.

**Earlier slice (2026-12-06): inert write-once evidence set writer precursor. Codex
R1 and R2 (documentation integrity) remediated; Codex final independent read-only
re-review found no unresolved finding; accepted for this inert, unwired slice only.
No gate closed.** Uncommitted, on `0c957c4`.
`tools/rp11_evidence_set_writer.py` writes the 17 files of one selected set to a
private staging directory and names it with `renameat2(RENAME_NOREPLACE)` (no
fallback). It judges no content, takes no lock, has no caller and removes no
blocker. Codex R1: the test harness patched `W.Syscalls` while its methods called
`W.Syscalls.open`, so 128 failed; and the trust-model `/9` transition left 8 tests
unupdated. Both fixed (writer code unchanged): the harness keeps the real class, and
`/9` is now tested with exact reconstruction of `/8` and every
older digest, plus refusal of `/8`. Codex R2 (documentation integrity): the `/9`
version paragraph claimed every TM-8 assumption byte-identical to `/8` although
`/9` changed the first clause of TM-8's closing statement, itself an assumption. The
paragraph (and the writer handback §2) now says that clause is not byte-identical,
the rest of TM-8, TM-1 to TM-7, §4, §5 and §6 are, and every protection, storage
rule, requirement, refusal, blocker and gate is unchanged in substance. `/9`'s pin moved to `14a92ca8…b63e`
(`14a92ca8c2623d9523f7e3ffe91c2f854dfd411d7d974109a0035a44b11cb63e`, final) with
the exact-wording tests and reconstruction updated; `/8` and older digests still
reconstruct byte for byte. Independent inspection added six tests after
mutation checks found seven test gaps and no writer defect. Pre-final (historical) Claude evidence, not the final tree; repository
host, unprivileged, synthetic only: writer module 215 passed; 8-module related
selection 4,247 passed; all `tests/test_rp11_*.py` with the scope guard and layout
tests 10,806 passed, 21 skipped (reasons printed; run module by module because a
combined run hit the shared `/tmp` quota, plus one refusal case added since); hook guards 40 of 40;
`git diff --check` clean. Not the canonical suites; no `oracle-test`, host contact
or other operational act; the real `root:root` path was not exercised. All gates
and `HOST_UNATTESTED` remain. Trust model `/9` supersedes the `/8` and "no writer
exists" statements below.

**Final Codex disposition (exact current tree):** no unresolved implementation,
test, scope, trust-model, documentation, security or safety finding. The R2 Claude
session was interrupted after its coherent edits but before the handback; Codex
independently validated the preserved tree. Codex's results: writer module **215
passed** in 8.25s; the exact eight related modules after the R2 repin **4,247
passed** in 20.60s; all `tests/test_rp11_*.py` plus the scope guard and filesystem
layout tests **10,807 passed, 21 skipped** in 74.04s (skips exactly the documented
`RLIMIT_NOFILE` 2, unprovisioned `RP11_LAUNCH_BUILD_ROOT` 16, opt-in host `Test`
measurement 2, real-root 1); hook guards **40 of 40**; trust-model `sha256sum`
`14a92ca8…b63e` matches the pin; `git diff --check` clean. **Accepted for this inert,
unwired slice only; no gate closes, every blocker (including
`evidence-set-content-unverified`) and `HOST_UNATTESTED` remain.** Not claimed:
canonical suites, `oracle-test`, root-owned real-path coverage, host contact or any
operational action.
[Handback](rp11-evidence-set-writer-handback.md).

**Earlier slice (2026-12-06): retained-activation semantic review of one loaded
evidence set. Codex independent read-only review complete, no unresolved finding;
accepted for this inert, unwired retained-review slice only.** Uncommitted, on
`09983d9`.
`review_evidence_set_retained_activation` in `tools/rp11_evidence_set.py` loads the
selected set once, reads an injected clock, and gives that exact tuple to the
unchanged `retained_activation_problems`. It adopts, recovers and publishes
nothing and removes no blocker. Trust model `/8` (implementation-state wording
only) is pinned; `/7` is refused. Codex: focused module 1,661 passed, related
selection 6,135 passed, scope selection 691 passed (overlapping; 0 failed, 0
skipped). All gates and `HOST_UNATTESTED` remain.
[Handback §8](rp11-evidence-set-retained-review-handback.md#8-codex-independent-review-and-disposition-2026-12-06).

**Earlier slice (2026-12-05): pre-publication semantic review of one loaded
evidence set. Codex independent read-only review complete, no unresolved finding;
accepted for this inert, unwired composed-review slice only.** Committed at
`09983d9`. `review_evidence_set_pre_publication` in `tools/rp11_evidence_set.py`
loads the selected set once and gives that exact tuple to the unchanged
`pre_publication_problems`. Empty problems publish nothing and remove no blocker.
Trust model `/7` (implementation-state wording only) is pinned; `/6` is refused.
Codex: focused module 1,510 passed, related selection 5,959 passed, scope selection
691 passed (overlapping; 0 failed, 0 skipped). All gates and `HOST_UNATTESTED`
remain.
[Handback §8](rp11-evidence-set-prepublication-review-handback.md#8-codex-independent-review-and-disposition-2026-12-05).

**Earlier slice (2026-12-05): evidence set content loader. Codex independent
read-only review complete, no unresolved finding; accepted for this inert, unwired
slice only.** Committed at `ef166f4`. A separate
`load_evidence_set` in `tools/rp11_evidence_set.py` returns the bytes of the one
selected set only after its metadata passes the fixed policy; it verifies nothing
and removes no blocker. Trust model `/6` (implementation-state wording only) is
pinned; `/5` is refused. Codex: focused module 1,377 passed, related selection
5,801 passed, scope selection 691 passed (overlapping; 0 failed, 0 skipped). All
gates and `HOST_UNATTESTED` remain.
[Handback §7](rp11-evidence-set-loader-handback.md#7-codex-independent-review-and-disposition-2026-12-05).

**Earlier slice (2026-12-05): observer late mount-table ordering hardening.** Inert,
unwired, uncommitted. Codex R1 **failed** (1,156 passed, 41 failed; test defects) and
was remediated in tests and documents; **Codex final re-review complete, no unresolved
finding, accepted for this inert slice only** (focused modules 1,197 passed). All
gates and `HOST_UNATTESTED` remain. See *Immediate next action* below and the
[handback](rp11-observer-late-mount-recheck-handback.md#6-codex-final-re-review-and-disposition-2026-12-05).

**Two owner decisions (recorded 2026-11-29; Codex final re-review complete).**
Codex R1 (blocking) found that the change log claimed two guard tests that did
not exist. Claude added them on 2026-11-30, in
`tests/test_rp11_current_approval.py` and `tests/test_filesystem_layout.py`, and
corrected the claim; that remediation session held the pytest command for
approval, so it did not run them. On the post-R1-remediation tree, before this
documentation-only evidence update, Codex ran
`/opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -rs tests/test_rp11_current_approval.py tests/test_filesystem_layout.py tests/web/test_p3_4_static_assets.py`:
**213 passed in 0.86s**, with `git diff --check` clean. Independent review
confirmed that the lifetime guard correctly demonstrates a caller-supplied
15-minute start-by boundary and the absence of an adapter default or ceiling,
and that the parent guard correctly pins selected future `oracle-test` state,
not observation, provisioning or authorization. **Final Codex disposition for
C-RP11-OWNER-LIFETIME-PARENT-20261129: no unresolved finding remains.**

1. **Current-approval lifetime: at most 15 minutes**, a start-by deadline checked
   at startup. Expiry does not stop a running pass, and this adds no requirement
   that the approval stay unexpired for the approximately 42.5-minute pass. The
   separate pass-config window rule is unchanged. Since the 2026-11-30
   pre-rehearsal remediation the inert issuance judgement refuses a
   longer record; no startup code does.
2. **Checkout parent:** for the reviewed `oracle-test` layout,
   `/opt/freedom-blades` is **to be** `root:root` `0755`, so `ubuntu` cannot
   rename or replace the `rp11-source` entry. **Not current host state.** It is
   subject to fresh observation, impact verification, rehearsal and separately
   authorized provisioning. If rehearsal shows it cannot be done without
   disruption, **stop and return for a new decision**; no alternate path is
   approved.

Records: [procedure §2](../operations/rp11-current-approval-procedure.md#2-the-record) ·
[candidate §2.1](rp11-single-host-layout-issuance-candidate.md#21-checkout-parent-selected-disposition-owner-recorded-2026-11-29) ·
[change log](../project-management/change-log.md). No gate closes and no host act
is authorized.

**Local layout and issuance (2026-11-29).** Claude implemented the inert
issuance policy checker and a candidate for the two protected directories on
`oracle-test`. Issuance requires fresh attended owner approval of the exact
record under the same local lock used to serialize revocation. The current
record is published after the bundle is in place. Codex completed independent
review of the inert checker with **2,462 passing local tests**. The v40
manifest and plan hashes matched their reviewed values.
[Layout and issuance candidate](rp11-single-host-layout-issuance-candidate.md) ·
[handback](rp11-issuance-policy-handback.md).

**Pre-publication semantic review (2026-11-29; independently reviewed).** Claude
implemented the inert, unwired review of exact proposed approval-record bytes
and the final-path fifteen-file input bundle without asserting that the record
is current. It shares the startup record, envelope, input, immutable-plan and
four-view A-3 semantics, returns a complete byte identity, and fails closed when
the under-lock staged record or independently reverified bundle differs. Codex
found and Claude remediated an initial record-only comparison gap, then hardened
the public comparison against malformed and adversarial identity objects. The
final focused selection passed **2,673 tests** with zero failures or skips.
An additional broad guard selection had **1,177 passed, 25 expected local
environment/database skips and 2 unrelated baseline failures** (missing local
`jeepney`; pre-existing storage-claim wording). No blocking finding remains for
this inert slice. [Handback](rp11-prepublication-review-handback.md).

**Issuance fact observer (2026-11-29; independently reviewed).** Claude added an
inert, unwired, read-only collector for the directory, ancestor, reserved-path,
mount, complete bundle and keeper-record facts consumed by the issuance policy.
Codex R1 found a containment-test defect plus mount-table binding and final ACL
recheck timing gaps; Claude remediated all three. The final focused selection
passed **3,317 tests with 1 expected local systemd-control skip**. A broader
selection passed 3,338 with 8 expected local database/identity skips and only
the previously disclosed missing-local-`jeepney` failure. No host fact was
collected and no blocking finding remains for the inert observer.
[Handback](rp11-issuance-observer-handback.md).

**Local current approval (2026-11-28, independently reviewed).** The
owner adopted a simpler single-server policy: an administrator-controlled
protected current approval record read fresh before startup, revocation by
editing or replacing it, exact run and version binding, and an attended fresh
approval after any restore. Remote authority, certificates and automatic
rollback detection are out of scope. **This supersedes the topology candidate's
remote recommendation.** Claude
added the inert, unwired `tools/rp11_current_approval.py`, synthetic tests and
narrow guard declarations. Codex observed **2,293 passing local tests** after
review and remediation. The v40 pins remain unchanged.
[Handback](rp11-current-approval-handback.md) ·
[procedure](../operations/rp11-current-approval-procedure.md).

**A-3 source projection slice (2026-11-28, later; independently reviewed).**
Claude added an inert, unwired pure projector from four pinned source snapshots
to the A-3 view records (`tools/rp11_a3_projection.py`), synthetic tests, narrow
guard declarations and a
[topology candidate](rp11-current-anchor-topology-candidate.md) since
superseded by the local decision above. After Claude remediated the source
placement finding, Codex observed **2,207 passing tests**.
[Handback](rp11-a3-projection-handback.md). The projector remains inert.

**Protected preflight input slice (2026-11-28).** Claude implemented the three
layers of the
[protected loading, independent pin sourcing and A-3 review contract](rp11-protected-preflight-inputs-review-contract.md)
on baseline `3a8bbde` (uncommitted): an inert, unwired loader and composition
with synthetic tests. The earlier Claude Code HTTP 401 is resolved. Codex
review R1 (967 passed in five modules before remediation) found a recheck
timing gap and unbounded public parser inputs. Claude has remediated both.
Codex independently re-reviewed and observed **1,972 passing tests**. The
v40 pins are unchanged. The local approval slice above supplies the reviewed
inert source for the current anchor. This slice authorizes no start.

**Current RP-11 position (2026-11-28).** Peter approved D-1 through D-10.
The D-1 expectations precursor passed independent review after remediation.
See [the policy record](rp11-single-host-pass-a-amendment-candidate.md#14-owner-policy-decisions--2026-11-28)
and [the implementation handback](rp11-d1-expectations-precursor-handback.md).
The config/authority binding precursor passed independent review before the
protected input slice above.
[Preflight handback](rp11-pass-a-preflight-handback.md)

**G9 disposition (2026-11-27).** Codex independently accepted the
C-1 through C-4 classifier corrections for A-6 at implementation commit
`7373fd405c719f63927eac7c2fc9b87a82d6dbb4` (manifest v39), after Claude
remediated G9-R1. The exact commit was published and re-acquired detached
on `oracle-test`. See the [independent acceptance and validation record](rp11-g9-md5-independent-acceptance.md).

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

Record: [change log C-RP11-G6-20261126](../project-management/change-log.md); figures:
[G6 handback follow-up](rp11-g6-preparation-handback.md).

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

Record: [change log C-RP11-V38-VALIDATION-20261125](../project-management/change-log.md); figures and disposition:
[plan handback follow-up 10](rp11-pass-a-plan-handback.md).

**Owner decisions recorded 2026-11-24.** For disposable feasibility only, use
single-host `oracle-test`, clean checkout
`/opt/freedom-blades/rp11-source`, and capture roots
`/var/lib/fb-rp11-capture-a` and `/var/lib/fb-rp11-capture-b` (**superseded the
same day by the scoped-parent redesign `/var/lib/fb-rp11/capture-a` and
`/var/lib/fb-rp11/capture-b`; see "G4 scoped-parent redesign" below**). The maintainer
publishes the exact commit to the canonical public remote before any separately
authorized acquisition. The dedicated service account is `capture`: locked,
non-login, non-root, no sudo or supplementary groups, and neither `ubuntu` nor
`freedom-executor`; use the same name on `oracle-test` for fidelity. The intended
production identity policy is accepted, but no production account may be
created yet. Peter also accepted measured conservative fixed per-command
timeouts with safe single-path finalization, and provisionally accepted the
reviewed capture mechanism, subject to revision before production. The G2/G3/G7 plan (`pass_a_plan.py`) has since been implemented and reviewed (manifest v35 at review; now v38). G4 disposable filesystem acceptance is complete (2026-11-25, both roots; final suite evidence recorded below). Measurement under the real `capture` identity is done (current position above); remaining technical work is final capture-tool digest plus
integrity-pinned SA-2 build review. No A-2/AUTH grant,
`run_pass_a` call, operational pass, production/staging access, SA-2 build or
install, activation or probe is authorized.

## Current implementation resume — 2026-11-25

**Historical, superseded by the current position above: G7 real-identity measurement (2026-11-25; as recorded before Codex review and v38 publication).** The unchanged plan ran as `capture` (uid 992) against the acquired clean detached checkout `b279de1` and the selected roots: 12 quiet and 12 loaded 51-step runs, every exit as planned, X-3 succeeded and X-4 valid in all 24. Slowest T-local 0.88 s, T-dry 12.99 s, T-read 2.58 s, so the per-command timeouts stay **44 / 161 / 30 s** (the slower synthetic samples still govern). One loaded finalization took **22.38 s** against a 30 s allowance, so the finalization allowance is now **112 s** and the whole-pass bound **2548 s** (49 steps; 2638 s with corroboration). Manifest **v38**. The change moves covered bytes, so `b279de1` is no longer the tree a pass would be pinned to. `run_pass_a` was not called and nothing operational is authorized. Details: [plan handback follow-up 7](rp11-pass-a-plan-handback.md). **Next action:** Codex review; the evidence on `oracle-test` (`/var/tmp/rp11-g7-capture-evidence-2026-11-25`, relocated there from `/var/tmp/rp11-measure-work.M3IBoJ` by another session at 11:04 UTC, hashes unchanged) is preserved until then. Statements below that G7 is unmeasured under `capture` are superseded. **Review remediation (same date):** the harness now serializes real-path runs with a `flock` on the capture parent (local focused suites 6727 passed, 20 skipped; v38 unchanged). Codex's `b279de1` run of the four `laboratory.lock` sentinel tests on `oracle-test` (4 failed, each solely on the pre-existing lock file) shows those failures are host-baseline, not regressions. The new lock code has not been transferred to or tested on `oracle-test`; canonical remote validation needs a successor commit, publication and re-acquisition first: see handback follow-up 8.

### G4 host filesystem acceptance — 2026-11-25 (complete; final suite evidence recorded)

On `oracle-test`, under the `root:capture` mode 0770 parent `/var/lib/fb-rp11`, the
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
cases. These supersede the earlier v35 figures (bot 8400 passed, 280 skipped) as the current-tree result.

**G4 disposable filesystem acceptance is complete** (host result plus the suite evidence
above). It grants no operational authorization. Production and operational gates are
unchanged. The G4 result involved no push, source acquisition, `run_pass_a`, A-2/AUTH, SA-2,
service, activation or probe.

**Publication record (2026-11-25; observed by Codex, not re-observed by the recorder).** The
maintainer-authorized push published commit `b279de11978308b60ee9d491b43952cf9f113871`
(*Implement RP-11 scoped capture parent*) to the canonical origin
`git@github.com:ming-themerciless/freedom-platform.git`, branch `docs/platform-plan`; direct
`ls-remote` verification returned that exact hash for `refs/heads/docs/platform-plan`.
Publication is no longer pending. It does **not** authorize source acquisition, `run_pass_a`,
A-2/AUTH, SA-2, services, staging or production.


The production runtime is intended to run on production Ubuntu. `oracle-test`
is only for proof of concept, feasibility and testing; it has no ongoing or
production role. The runtime-host clarification does not authorize production
installation, activation, real evidence capture or production testing.

The accepted RP-11 direction is in non-production implementation. The launcher
Python 3.14 rebase and prior G11/G12 bootstrap/provenance slice have their own
review handbacks. The latest G11 start-binding helper
(`tools/phase_5_0_evidence/execution/start_binding.py`) is implemented, inert
and unwired. Claude remediated Codex findings about lifecycle wording and the
journal-size cap; Codex's follow-up source review found no remaining blocking
finding. Syntax parsing and `git diff --check` pass. **Its behavioral tests
passed on `oracle-test`: 421 passed, 3 identity-specific skips in the four
focused helper/entry/artifact modules. The first run used `/tmp` as root's
pytest basetemp and had 272 passed, 2 failures, 150 setup errors because the
artifact builder correctly refused that unsafe parent; the prescribed rerun
under `/root` passed. Its temporary test directory was removed. No SA-2 build,
systemd operation, production operation or operational Pass A occurred for
this slice. Full details and limitations are in the
[G11/G12 handback](rp11-g11-g12-implementation-handback.md).

**Update 2026-11-23.** The policy-neutral Pass A orchestrator (never called)
(`tools/phase_5_0_evidence/execution/pass_a.py`, tests in
`tests/test_rp11_pass_a.py`) is now implemented and reviewed. Final focused
`oracle-test` evidence: **1323 passed, 2 `RLIMIT` skips**. The earlier stale-v31 R5-runner test blocker is cleared by the G1 re-derivation below.

**Historical v34 validation (2026-11-24; describes the v34 tree, not the current v35 tree; current-tree results are in the v35 update above).** **Validation 2026-11-24 (Codex; manifest v34 independently reserialized equal: aggregate `2abad119…24cf`, JSON `fe0cff8a…0e29` 377527 bytes, plan `ff17aa3d…64a9` 178764 bytes).** Local focused final: 863 passed. `oracle-test` canonical **bot, first pass: 8322 passed, 278 skipped, 5 failed — not a green canonical bot result; superseded by the final green rerun below.** Four failures were `test_rotate_test_gate_script` SIGINT waits timing out under CPU starvation (that module then passed 33/33 alone); the fifth was the installed-closure provenance test refusing because tzdata 2026e had vanished from the configured archive (only the disposable host's tzdata was upgraded to signed candidate 2026f; that test then passed alone in 102.20s). These are initial environment/load failures with isolated green reruns, not a canonical pass. **Initial-run web: 2894 passed, 80 skipped; Node: 171 passed.** **Final exact-implementation-tree rerun on `oracle-test` (supersedes the initial bot first pass above): canonical bot 8327 passed, 278 skipped, 6 warnings, 0 failures in 2283.08s (38:03); canonical web 2894 passed, 80 skipped, 1137 warnings, 0 failures in 1202.89s (20:02); Foundry Node 171 passed, 0 failed (~7.3s).** The bot skips are the expected reasons (unprivileged root/ownership/provisioning tests, unprovisioned `RP11_LAUNCH_BUILD_ROOT`, an RLIMIT case, a role-grant check). **Full canonical validation is complete for this slice.** This is validation only: no `run_pass_a` call or operational/production gate is closed, and no A-2, AUTH, source acquisition, operational Pass A, production/staging access, SA-2 build/install, activation or probe is authorized. G2/G3 remain open and technical closure of G4/G6/G7 remains incomplete. Earlier pre-fix bot run (superseded): 2 failed, 8320 passed, 280 skipped. The 2026-11-22
paragraph above and the figures in it are the earlier helper slice and are kept
as history.

### Historical, superseded: G4 direct-leaf result — 2026-11-24 (filesystem acceptance FAILED)

Peter explicitly authorized disposable-host actions for this check. The reviewed
slice is committed locally as `592678b` but **not pushed or published**, so
exact-source acquisition stays blocked on maintainer publication; no source was
acquired.

On `oracle-test` preflight, the checkout and both capture roots were absent;
`/opt/freedom-blades` is `ubuntu:ubuntu` 755 and `/var/lib` is `root:root` 755.
The `capture` account was created with system `useradd`: uid 992, gid 978, locked,
home `/nonexistent`, shell `/usr/sbin/nologin`, only its primary `capture` group,
no sudo. Exclusive `mkdir --mode=700` as `capture` for `/var/lib/fb-rp11-capture-a`
and `-b` each returned rc 1, *Permission denied*; both roots remain absent.

**Result: G4 filesystem acceptance FAILED.** Direct `/var/lib` leaves conflict
with exclusive creation by the non-root `capture` account. No remedy is selected.
**Decision needed (Peter):** (a) change the path or parent design, (b) a narrowly
provisioned parent, or (c) revise the exclusive-create lifecycle/security. Do not
weaken `/var/lib` and do not silently precreate the roots.

Production was untouched. No source acquired, no `run_pass_a`, A-2/AUTH, SA-2,
service, activation or probe. No code or pin changed.

### G4 scoped-parent redesign — 2026-11-24 (0770; host validation since done, see 2026-11-25 above)

Peter approved remedy (b), a narrowly provisioned parent. Roots are
`/var/lib/fb-rp11/capture-a` and `/var/lib/fb-rp11/capture-b`. **Parent contract:**
`/var/lib/fb-rp11` is pre-provisioned by root as `root:capture`, mode **0770** (root and
the `capture` group full; others nothing; no special bits), directly below the
unchanged `root:root` 755 `/var/lib`. **Historical, superseded:** the first-approved 0730, and the open finding it raised, was incompatible with the
unmodified capture store (it opens every ancestor `O_RDONLY` and fsyncs the parent
entry), so Peter changed it to 0770 because the directory is purpose-built and `capture`
is its only group member. The leaves stay absent before X-1 and are created exclusively,
mode 0700, by non-root `capture`. `pass_a_plan.py` (manifest **v37**; 66 covered sources;
aggregate `36ad663b…bbe41d5`, JSON `9b6fe73c…14ac87` 377690 bytes, plan `6e502219…87a5e5`
178764 bytes; generator run twice, byte-identical; every dependent pin re-derived)
carries `PARENT_CONTRACT`, `parent_problems`, `leaf_absent_problems`,
`created_leaf_problems` and a stricter `validate_paths`; tests accept 0770 and refuse
0730/0750/0755/0700, broad/other/special-bit, wrong owner/group, links and files by
accurate reason, and an integration test runs the unmodified `PosixCaptureFilesystem` and
`CaptureRootStore` under a 0770 stand-in parent (leaf created 0700, barriers succeed,
existing leaf refused, no residue). The old test that pinned the store failure is
removed. No plan step, argv, environment or measurement changed, so the G7 figures stand
(still unmeasured under `capture` and at the real paths). `run_pass_a` is still uncalled.

**Historical (2026-11-24; superseded by the 2026-11-25 result above):** the 2026-11-24
Claude session could not reach `oracle-test` (documented sandbox SSH artifact), so the
parent was not provisioned and no leaf was tested then.

### Immediate next action

**Current (2026-12-07):** see the held-lock evidence publication handback at the
top of this file. The dated entries below are history.

**Retained-activation semantic review of one loaded evidence set (2026-12-06): Codex
independent read-only review complete; accepted for this inert, unwired
retained-review slice only.** No unresolved implementation, safety, security,
trust-model, scope or documentation finding. This supersedes the "review pending"
and "no test has been run" states of this slice, which are history: the
implementation session's permission mode held `pytest` and the hook-guard script for
approval, and only `sha256sum` and `git diff --check` (clean, tracked files) ran
there. The tree is uncommitted, on `09983d9`. Acceptance covers this slice only and
closes no gate.

Claude composed `load_evidence_set` with the unchanged
`retained_activation_problems` in the inert, unwired `tools/rp11_evidence_set.py`:
each called once, the loaded tuple passed itself, the directory name derived from
the two identifiers, an injected clock read once after the load, and `candidate`,
`marker`, `host`, `actors` and `effective_uid` forwarded unaltered. No lock, mount
table, path or bundle is accepted. The result, `RetainedActivationSetReview`, is a
distinct type that always reports every blocker as standing; a hand-built one is not
proof of origin. Observation refusals pass through. Trust model `/8` is pinned and
`/7` refused.

* **Codex evidence** (final implementation tree, local, unprivileged,
  `TEST_DATABASE_URL` unset, invented bytes and temporary directories only;
  selections overlap): focused evidence-set module **1,661 passed** in 4.65s;
  related 13-module RP-11 selection **6,135 passed** in 27.71s; scope selection
  **691 passed** in 2.13s; each 0 failed, 0 skipped. Hook guards all 40 (26
  refused, 14 allowed); `git diff --check` clean; trust-model SHA-256
  `ac1cfe62522e61a38ececc2ba51158379a68d972c6c3f594e0e1f84b6a790d7c` matched the
  pin. Reviewed points:
  [handback §8](rp11-evidence-set-retained-review-handback.md#8-codex-independent-review-and-disposition-2026-12-06).
* **Remaining:** every blocker, including `evidence-set-content-unverified` and
  `HOST_UNATTESTED`, and every gate. No writer, publication, adoption, disposal,
  manual recovery, revocation, authentication or wiring.
* **Not done:** no commit, canonical suite, `oracle-test`, real `/proc` observer
  run, root-owned real set, host contact, source acquisition, provisioning, real
  approval or evidence record or identity, A-2/AUTH, SA-2 build or install, service
  activation, `run_pass_a`, rehearsal, staging or production.

The entry below is the previous slice, committed at `09983d9`; its `/7` pin and
"only caller" statements are history.

**Pre-publication semantic review of one loaded evidence set (2026-12-05): Codex
independent read-only review complete; accepted for this inert, unwired
composed-review slice only.** No unresolved implementation, safety, security,
trust-model, scope or documentation finding. This supersedes the "review pending"
and "no `pytest` result" states of this slice, which are history: the implementation
session could run no `pytest`.

Claude composed
`load_evidence_set` with the unchanged `pre_publication_problems` in the inert,
unwired `tools/rp11_evidence_set.py`: each called once, the loaded tuple passed
itself, the directory name derived from the two identifiers, the instant read from
an injected clock after the load, every other value forwarded unaltered. The result,
`PrePublicationSetReview`, holds the name, that tuple and the problems, and always
reports every blocker as standing. Observation refusals pass through. Trust model
`/7` is pinned and `/6` refused.

* **Codex evidence**, final implementation tree, before this documentation-only
  update; local, unprivileged, `TEST_DATABASE_URL` unset, invented bytes and
  temporary directories only: focused `tests/test_rp11_evidence_set.py` **1,510
  passed** in 4.32s; related 13-module RP-11 selection **5,959 passed** in 28.37s;
  scope selection **691 passed** in 2.24s; each 0 failed, 0 skipped (selections
  overlap; both listed in
  [handback §5](rp11-evidence-set-prepublication-review-handback.md#5-verification)).
  Hook guards all 40 (26 refused, 14 allowed); `git diff --check` clean;
  trust-model SHA-256
  `98491f3bbdfb5d306a5753c4a83c0024f3e770e198642d1b5cc30712fc4ea2e2` independently
  matched the pin.
* **Reviewed:** exactly one load, then the clock, then exactly one unchanged
  semantic-policy call; the exact loaded tuple judged and retained; fixed derived
  directory name; every other policy input forwarded without substitution;
  observation exceptions remain exceptions and semantic problems remain returned
  problems; exact immutable result shape with content excluded from `repr`; a
  hand-built shape is explicitly not origin; metadata observer and loader behaviors
  unchanged; no duplicated rule, writer, keeper read, lock acquisition,
  authentication, wiring or side effect; trust model `/7` differs from `/6` only in
  implementation-state wording and `/6` is refused.
* *Superseded history:* at implementation no `pytest` result existed for this tree,
  because the session's permission mode required approval; only `sha256sum` and
  `git diff --check` ran, and Codex review was pending.
* Uncommitted.
* **Remaining:** every blocker, including `evidence-set-content-unverified` and
  `HOST_UNATTESTED`, and every gate. No writer, publication, disposal, recovery,
  revocation, authentication or wiring.
* **Not done:** no canonical suite, `oracle-test`, real `/proc` observer run,
  root-owned real set, host contact, source acquisition, provisioning, real
  approval or evidence record or identity, A-2/AUTH, SA-2 build or install, service
  activation, `run_pass_a`, rehearsal, staging or production.

The entry below is the previous slice; its "no semantic validator" and `/6` pin
statements are history.

**Evidence set content loader (2026-12-05): Codex independent read-only review
complete; accepted for this inert, unwired slice only.** No unresolved
implementation, safety, security, trust-model, scope or documentation finding. This
supersedes the "review pending" and "no test has been run" states of this slice,
which are history: the implementation session could run no `pytest`.

* **Codex evidence**, final implementation tree, before this documentation-only
  update; local, unprivileged, `TEST_DATABASE_URL` unset, invented bytes and
  temporary directories only: focused `tests/test_rp11_evidence_set.py` **1,377
  passed** in 3.97s; related 13-module RP-11 selection **5,801 passed** in 26.97s;
  scope selection **691 passed** in 2.09s; each 0 failed, 0 skipped (selections
  overlap). Hook guards all 40 (26 refused, 14 allowed); `git diff --check` clean;
  trust-model SHA-256
  `ff39e8a25d0266302f7df86c414ace15063a9c6a13417f335a0176c4121df2b0` independently
  matched the pin.
* **Reviewed:** the load's own descriptor-held observation; exact fixed selection
  and 17-file listing; metadata policy and size bounds before reading;
  held-descriptor bounded `pread` twice; deterministic `EvidenceFile` bundle; all
  object, listing and directory rechecks with the mount table read last;
  fail-closed exception and close handling; metadata-only observer unchanged in
  behavior; no semantic validator, parser, hasher, writer or wiring; trust model
  `/6` differs from `/5` only in implementation-state wording and `/5` is refused.
* **Remaining:** every blocker, including `evidence-set-content-unverified` and
  `HOST_UNATTESTED`, and every gate.
* **Not done:** no canonical suite, `oracle-test`, real `/proc` observer run,
  root-owned real set, host contact, source acquisition, provisioning, real
  approval or evidence record or identity, A-2/AUTH, SA-2 build or install, service
  activation, `run_pass_a`, rehearsal, staging or production.

No operational act is authorized
([handback §7](rp11-evidence-set-loader-handback.md#7-codex-independent-review-and-disposition-2026-12-05)).
The entry below is the previous slice.

**Observer late mount-table ordering hardening (2026-12-05; Codex R1 remediated; final
re-review complete, accepted for this inert slice).** Claude moved the second mount-table reading and byte-identity check to be
the **last observation** in `observe_evidence_root`, `observe_issuance` and
`observe_checkout_parent`: after every final file recheck, listing and relisting, and
directory descriptor, name and ACL recheck, immediately before the descriptors are
closed, as in the evidence set observer. The first reading, facts, judgement, caps,
paths, refusal codes, trust model `/5` and its pin, blockers and wiring are unchanged,
and a second reading that cannot be made is still refused as `changed: mount-table`.
**Stated trade-off:** nothing after the last reading is seen, and a change to a file,
listing or directory made after its own final recheck, including while the table is
read, is no longer seen unless it is a mount still present then. Synthetic tests cover
every late phase against mounts at and under protected subjects, unchanged controls,
nothing examined after the second reading, order and both limits; existing tests that
injected a change at the second reading were retargeted to the rechecks that now
follow it. The implementation session could run no `pytest`.
**Codex R1 failed:** the two focused observer modules, local, `TEST_DATABASE_URL`
unset, gave **1,156 passed, 41 failed** in 6.22s (a later diagnostic run hit the
temporary filesystem quota and is invalid). Both findings are test defects.
**R1-1** (29 cases: 4 evidence root, 25 issuance): the refusal matrices expected a
same-bytes new table file between the two completed readings to be refused; the
contract compares bytes across readings and binds identity only within each. The case
is removed and replaced by an explicit not-detected control at the same phases; the
intra-reading swap and binding tests are unchanged, and no cross-reading identity
policy was added. **R1-2** (12 cases): a final `_relist` call count of 1 is brittle
under the new order; it is replaced by a one-shot proof of injection at the first
relisting, with each expected refusal unchanged. No file under `tools/` changed in the
remediation. **Not run after remediation (at remediation time; superseded by the final
disposition below):** `pytest`, the hook guards and `git diff --check` were each held
for approval, so no result then existed for the remediated tree, and Codex was asked
to execute them ([handback §4](rp11-observer-late-mount-recheck-handback.md#4-verification)).
*(Re-review was pending when written.)* This slice supersedes the "out-of-scope future
review item" below.
**Final Codex disposition (re-review): no unresolved implementation, safety, security
or documentation finding within this inert, unwired, ordering-only slice; accepted for
this slice only.** R1-1 and R1-2 are resolved. Codex inspected all three call
sequences and the remediated tests: the second mount-table reading is the last
filesystem observation in all three functions; the comparison across readings remains
bytes-only and path binding within each reading remains; the stated after-final-read
window and the trade-off for an object changed after its own recheck are truthful.
Codex's independent results on the post-R1-remediation tree, preceding this
documentation-only update (local, unprivileged, `TEST_DATABASE_URL` unset, synthetic
trees and tables only; selections overlap): the focused modules
`tests/test_rp11_evidence_root.py` and `tests/test_rp11_issuance_observer.py`
**1,197 passed** in 5.55s, 0 failed, 0 skipped; the related 13-module semantic
selection of handback §4.3 **5,424 passed** in 24.94s, 0 failed, 0 skipped; scope
selection (static assets, filesystem layout, A-3 projection, cleanup, current
approval) **691 passed** in 2.14s, 0 failed, 0 skipped;
`.claude/hooks/test_guards.py` all 40 cases passed (26 refused, 14 allowed);
`git diff --check` clean on tracked files. **Preserved history:** the failed R1 run
(1,156 passed, 41 failed in 6.22s); the later quota-hit diagnostic and one interrupted
aggregate are invalid non-evidence. After each quota incident Codex removed only its
exact disposable base temporary directories; the final runs retained failed tests'
directories only, and their exact base temporary directories were removed. No
canonical suite and no `oracle-test` or host run. Trust model `/5`, pins, facts,
judgements, schemas, blockers, paths, authorization and wiring are unchanged; **every
gate and `HOST_UNATTESTED` remain.** No source acquisition, host contact,
provisioning, real record or identity, A-2/AUTH, SA-2, service, `run_pass_a`,
rehearsal, staging or production activity occurred; uncommitted. No review is
outstanding for this slice; the acceptance authorizes no wiring, provisioning or host
act. [Handback §6](rp11-observer-late-mount-recheck-handback.md#6-codex-final-re-review-and-disposition-2026-12-05).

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
wiring; no host contact; no gate closes; uncommitted. **Not run (at remediation time;
superseded by the final disposition below):** the remediation
session's permission mode held pytest and the hook-guard script, so no test, skip or
hook result existed for the remediated tree; only `sha256sum` and `git diff --check`
ran. The figures of the earlier tree (919 and 4,597 passed, 691, 1,395 and 875) are
not carried over. **Codex R1 re-review found one test defect, now remediated:**
`test_an_altered_acceptance_record_is_refused_with_its_own_digest` in
`tests/test_rp11_residual_acceptance.py` mutated the trust-model version to `/5`,
which `accept()` now produces, so nothing changed and the test failed. Claude changed
that case to the superseded `/4`; its expected `mount-residual-trust-model` refusal
and purpose are unchanged, no production behavior changed, and a read of the
neighbouring trust-model and schema mutations found no other no-op. That session
could not run pytest either, so there was still no test result then. *(Re-review was
pending when written; the disposition follows.)*
[Handback](rp11-evidence-set-observer-handback.md).
**Final Codex disposition (R2 re-review, evidence set observer): no unresolved
implementation, safety, security or documentation finding within this inert, unwired
slice; accepted for this slice only.** R1-1, R1-2 and the re-review test defect are
resolved. Codex reviewed the exact observer ordering (the second mount-table reading
is the last observation) and the scope of the successor record `/5`. Codex's
independent results on the post-remediation tree, preceding this documentation-only
update (local, unprivileged, `TEST_DATABASE_URL` unset): the focused evidence-set
module **1,025 passed** in 2.73s, run before the aggregate (overlaps it); 13-module
semantic selection (the evidence-set module and every listed dependent RP-11 module)
**4,729 passed** in 21.86s, 0 failed, 0 skipped; scope selection (static assets,
filesystem layout, A-3 projection, cleanup, current approval) **691 passed** in
1.98s, 0 failed, 0 skipped; `.claude/hooks/test_guards.py` all 40 cases passed (26
refused, 14 allowed); `git diff --check` clean on tracked files; SHA-256
`458cf93e3fe6b1ae08d7fa4196aefc4b1605dd36b25ec335f5d68ade600c7be1` of
`rp11-mount-residual-trust-model.md` independently matched
`tools/rp11_residual_acceptance.py`. **Preserved history:** Codex's first semantic
run after the R1 remediation had **4,728 passed, 1 failed**, the no-op `/5` mutation
above; Claude corrected it to `/4`, and the 4,729-pass run is the disposition
evidence. **Out of scope, future review item (not an unresolved defect here):** the
evidence root observer's and issuance observer's late mount-table recheck ordering.
No canonical suite and no `oracle-test` run. **Remaining product blockers,
unchanged:** `evidence-root-mount-residual-unevidenced`,
`evidence-set-write-once-history-unproven`, `evidence-set-authorship-unauthenticated`,
`evidence-set-content-unverified`, `evidence-set-retention-unproven`,
`evidence-set-confirmation-uncovered`, `evidence-other-sets-unobserved`,
`mount-residual-host-unattested`; absent content loader, semantic validator, writer,
disposal, manual recovery and revocation procedures, identity authentication and any
issuance, activation, publication, recovery or startup wiring; `HOST_UNATTESTED`
remains. **No gate closes, and no host, real record, content, source, provisioning,
A-2/AUTH, SA-2, service, `run_pass_a`, rehearsal, staging or production activity
occurred.** No review is outstanding for this slice; the acceptance authorizes no
wiring, provisioning or host act.
[Handback §8](rp11-evidence-set-observer-handback.md#8-codex-r2-re-review-and-final-disposition-2026-12-04).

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
[Handback](rp11-trust-model-v4-handback.md).
**Final Codex disposition (R1 re-review, trust model `/4`): no unresolved
implementation, safety or documentation finding within the inert, unwired
trust-model `/4` slice.**
Codex's independent results on the post-R1 tree, preceding this documentation-only
update (local, unprivileged, `TEST_DATABASE_URL` unset): post-R1 12-module semantic
selection **3,678 passed** in 20.51s, 0 failed, 0 skipped; scope selection (static
assets, filesystem layout, A-3 projection, cleanup, current approval) **690 passed**
in 2.06s; `.claude/hooks/test_guards.py` all 40 passed; `git diff --check` clean;
SHA-256 `1cd5191fbbd0c129ac671f74e9ea7b6fa16fa20464f339a92ed7160cf0757ad3` verified
and exactly matching `tools/rp11_residual_acceptance.py`; broader guards **873
passed, 10 skipped, 3 failed** in 91.27s. The failures are the disclosed unrelated
local conditions (missing `jeepney` import;
`docs/operations/rp11-current-approval-procedure.md` line 90 wording; Route 3 S2.1
local `libc6`/package drift failing the mutation-log assertion). That row is not
green and no baseline comparison is claimed. No canonical suite and no host was used.
Blockers retained: `evidence-root-mount-residual-unevidenced`,
`evidence-set-objects-unobserved`, `mount-residual-host-unattested`, and absent
writer, loader, recovery and startup wiring. All operational gates remain closed;
no forbidden action was performed.
[Handback §7](rp11-trust-model-v4-handback.md#7-codex-r1-re-review-and-final-disposition).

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
[Handback §7](rp11-evidence-root-observer-handback.md#7-codex-r1-and-remediation-2026-12-03).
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
[Handback §8](rp11-evidence-root-observer-handback.md#8-codex-r1-re-review-and-final-disposition).

**Next:** no review is outstanding for this slice; the review authorizes no wiring,
provisioning or host act. The storage policy statement below that no observer covers the evidence
root is answered only for the root and ancestors, by this unwired precursor.
Trust-model protection and set directory and file observation remain blockers. *(Recorded before trust-model version 4; superseded by the 2026-12-03 version 4 entry above.)*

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
[Handback §8](rp11-marker-storage-policy-handback.md#8-codex-r1-re-review-and-final-disposition).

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
**Final Codex disposition (re-review of the R1 and R2 documentation remediations): no unresolved implementation, safety or documentation finding within this inert slice.** Source review accepts: the one pre-existing keeper issue/revocation lock with no second lock or order; no-follow, bound reads of directory, lock, marker and candidate; full activation-contract revalidation of the exact candidate and marker against the supplied evidence; directory `fsync` followed by identical-byte-and-metadata rereads and a second time and expiry judgement; typed adopted, inactive and manual-recovery outcomes with a missing marker inactive; fail-closed handling of invalid, expired, mismatched, racing, syscall, clock, close and interruption state; no mutation, deletion, quarantine, replacement, startup hook, current-adapter change or `HOST_UNATTESTED` relaxation; valid state after an interrupted or `RecoveryRequired` publication handled by revalidation, not provenance inference; and the final-check-to-rename scheduling window remaining an explicit, accepted limitation under the trusted-writer model. Codex's independent runs (local, `TEST_DATABASE_URL` unset, invented bytes and temporary directories only): recovery and publisher modules **403 passed** in 8.64s; those two plus the activation marker, host attestation, residual acceptance, issuance policy, mount residual, issuance contract and publication review modules **2,585 passed** in 16.04s; static assets, filesystem layout, A-3 projection, observer containment and two cleanup scope scans **371 passed** in 2.19s; broader guards (rejected scope, storage vocabulary, Route 3 release record, static assets) **861 passed, 10 expected skips, 3 failed** in 89.06s, the three being pre-existing, unrelated and already disclosed (local `jeepney` missing; `docs/operations/rp11-current-approval-procedure.md` line 90 wording; `test_the_read_only_verifications_also_run_the_whole_gate[S2.1]`); `git diff --check` clean. An earlier attempt at the broader guard run was invalidated by `/tmp` disk-quota exhaustion (121 setup errors and follow-on failures); Codex removed only the exact disposable pytest directories its review created, restored quota and reran; the invalid run is not product evidence. Not exercised: the canonical suites, a disposable host, the real `/proc` observer suite, startup wiring or any operational gate. **All gates remain: no source acquisition, provisioning, real approval, A-2/AUTH, SA-2 build or install, service activation, `run_pass_a`, rehearsal, staging or production; `HOST_UNATTESTED` remains.** [Handback](rp11-marker-recovery-handback.md).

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
and no gate closes. [Handback §5a](rp11-marker-publication-handback.md#5a-codex-final-review).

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
[Handback §6a](rp11-activation-marker-handback.md#6a-codex-final-review).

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
([handback §5a](rp11-host-attestation-contract-handback.md#5a-codex-final-re-review)).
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
[Handback](rp11-host-attestation-contract-handback.md).

**Next for this slice:** no review is outstanding for the
[activation marker contract](rp11-activation-marker-handback.md#6a-codex-final-review).
Its review authorizes no wiring; the
[retained blockers](rp11-activation-marker-handback.md#6a-codex-final-review) and
[open items](rp11-activation-marker-handback.md#4-open-before-any-wiring) come
first.

**Current (2026-11-30):** the inert pre-publication semantic check is complete
after Claude remediation and Codex re-review. The maximum approval lifetime and
checkout-parent disposition are decided (above), and their record,
[change log](../project-management/change-log.md) entry
C-RP11-OWNER-LIFETIME-PARENT-20261129, passed Codex final re-review with no
unresolved finding. Codex's pre-rehearsal review and its follow-ups were
remediated by Claude through R2. The inert design now is:

* a fresh full semantic review in each attempt, bound to that attempt's exact id;
  a retry is a new attempt, and another attempt's review is refused even for
  identical bytes (`attempt-started` is also a rehearsal case);
* the complete mountinfo table judged, plus explicit fail-closed evidence for
  what a table cannot show. **No procedure produces that evidence**, so these
  judgements cannot pass on a real host today;
* statements only: attempt ids and residual evidence are not verified by code.

**Codex R2 final re-review is complete: no unresolved implementation or safety
finding.** Independent focused run: **3,856 passed, 1 expected skip**
(`tests/test_systemd_unit_control.py:1137`, no root-owned `env` executable), 0
failed, in 22.37s; `git diff --check` clean before the run. Source review
accepted the design above with its documented limitations. The two disclosed
broader failures are not R2 regressions. Details:
[handback §5a](rp11-prerehearsal-contract-handback.md) ·
[rehearsal contract](rp11-issuance-rehearsal-contract.md).
**Still open before any rehearsal:** a reviewed executor (none exists), the
mount residuals (below), a written first-setup procedure and acquisition argv for
the §2.1 impact items, and the
[contract preconditions](rp11-issuance-rehearsal-contract.md#1-preconditions),
including separate authority. No host was contacted; no observation,
provisioning or rehearsal has happened. Source acquisition, real approval
records, A-2/AUTH,
SA-2 build or installation, service activation, `run_pass_a`, staging and
production retain their separate gates.

**Mount residual evidence (2026-11-30; Codex final re-review complete).** The
inert, unwired `tools/rp11_mount_residual.py` retains bounded, attempt-bound
evidence and reports each of the four residuals `open` or `unsupported`, **never
`clear`**: none of those negatives can be established from a snapshot. R1 is
remediated and **no unresolved implementation or safety finding remains**.
Codex's independent focused run: **4,017 passed, 1 expected skip**
(`tests/test_systemd_unit_control.py:1137`, no root-owned `env` executable), 0
failed, in 23.78s; `git diff --check` clean before the run, which precedes this
documentation-only update. The issuance judgement still refuses all four and the
gate stays open. Synthetic process trees only; nothing was read from any host.
The [documented limitations](rp11-mount-residual-handback.md#4-limits-and-choices-to-check)
remain. Its §5 owner decision is made (next paragraph).

**Mount residual acceptance (2026-11-30; Codex final re-review complete).**
Owner decision: a finding may be accepted only when `unsupported`, under an
explicit, reviewed, written
[trust-model record](rp11-mount-residual-trust-model.md); every `open` finding
stops. Claude implemented it, inert and unwired: the issuance judgement re-reads
retained bytes and recomputes the findings, and no clearance can be stated.
Codex R1 found two blocking trust-model defects (TM-2 omitted `CAP_SETFCAP`;
TM-1 contradicted TM-5 on entering mount namespaces), remediated by Claude in
record version `/2`.

**Final Codex disposition on version `/2`: no unresolved implementation or safety
finding.** Source review accepted R1-1 (a fail-closed capability exception) and
R1-2 (protected-namespace wording aligned with TM-5). Codex's independent runs:
the five focused modules, **954 passed** in 4.40s; the two scope guards, **385
passed, 7 expected database skips, 2 failed**, both unrelated and already
disclosed (local `jeepney` missing; the "nothing is saved" wording at
[approval procedure](../operations/rp11-current-approval-procedure.md) line 90),
in 5.96s. `git diff --check` was clean before these runs, which precede this
documentation-only update.
[Handback §3b](rp11-residual-acceptance-handback.md#3b-codex-final-re-review).

**The hard host-unattested stop remains.** A real-host attestation of the
record's assumptions is still required and is not designed, so every issue,
release and impact judgement refuses with `mount-residual-host-unattested`; the
operational gate stays closed and no host was contacted. TM-2 tolerates only
`CAP_NET_BIND_SERVICE`; a real host may not meet that (not observed), and
widening it is a reviewed, owner-level change. The review verifies no kernel or
host behaviour and grants nothing.

**Policy record (2026-11-28; supersedes the 2026-11-27 paragraph below where they
differ).** Peter approved Codex's recommendations on the candidate's policy
choices. Full table and undecided details:
[candidate §14](rp11-single-host-pass-a-amendment-candidate.md#14-owner-policy-decisions--2026-11-28).

* D1: enforce material expected results in-pass, fail closed. In development a
  mismatch goes to Claude remediation and Codex re-review without stopping for
  approval. An actual pass stops and preserves evidence; no retry.
* D2: retire AUTH-SYNC and Pass-A AUTH-DBREAD; move the four cluster host-status
  reads to AUTH-READ; AUTH-ACQUIRE is separate.
* D3: a named actor, one exact commit per separate grant.
* D4: document omitted observations and gaps; restore `chattr` or
  `laboratory/runs` only if required and possible without wider privileges; bind
  the A0-06 suite evidence to the exact commit.
* D5: bind the machine A-2 to the written grant by digest, with matching operator,
  scope, window and pins; keep the consume guard prerequisites; no substitute
  grant.
* D6: a record-only successor is allowed; implementation and decision digests are
  distinct.
* D7: SIGTERM is an interruption: preserve evidence, no X-3.
* D8: the named operator holds a separate execution authority.
* D9: a named read-only evidence grant and mechanism.
* D10: retain the root; a new attempt needs a separately authorized distinct root,
  never `capture-b`.

These are policy decisions, not grants. Codex's first targeted run of the
[D1 expectations precursor](rp11-d1-expectations-precursor-handback.md) reported
294 passed and 1 scope-guard failure. Claude has remediated that and the review
findings. Codex re-reviewed and ran the focused evaluator, static scope,
no-execution and capture tests: **979 passed**. The precursor remains inert.
**Update (2026-11-28, later; independently reviewed).** Claude implemented the
D-2 labels and an opt-in, unwired D-1 continuation seam with trusted read-back
of the latest admitted act, plus synthetic tests; see the
[handback](rp11-d1-seam-d2-handback.md). After remediation, Codex observed
**5,009 passed** across three local selections and verified deterministic
v40 regeneration and pin consistency. G6 remains evidence for its earlier
tree and A-6 is unchanged. **Next action then** (config/authority binding;
see below). SA-2 build, installation, activation and Pass A execution retain
their separate authorization.

**Update (2026-11-28, latest; independently reviewed).** Claude added an inert,
unwired config/authority binding
precursor, `tools/rp11_pass_a_preflight.py`, with synthetic tests. It checks
externally pinned bytes (config, machine and written A-2, A-1, A-6, acquisition,
A-5, execution authorization) against each other, the evaluator expectations,
the exact 49-act plan and a supplied instant. **It authorizes no start**, no
record or grant exists, and nothing builds its trust root. Claude remediated
the unbound plan-duration finding. Codex observed **1,710 passed** after the fix.
No covered source or pin changed. See the
[handback](rp11-pass-a-preflight-handback.md). **Next action:** prepare protected
loading, authenticated trust-root sourcing, and A-3 checks before operational
composition. That preparation subsequently passed independent review. See
the protected input and local current approval slices above.
B-1 … B-12 are not closed by this.

**Earlier (2026-11-27):** the [single-host Pass A amendment candidate](rp11-single-host-pass-a-amendment-candidate.md)
is ready for owner policy review. It incorporates the v39
[A-6 disposition](rp11-g9-md5-independent-acceptance.md) and identifies the
implementation blockers before A-1. G10 requires the reviewed contract,
Peter's written A-2, A-5 and the applicable AUTH grants. Actual
`run_pass_a` requires its own execution authorization.

**Historical (as recorded after G4, before the G7 measurement; superseded):**

Final suite evidence for the current tree is recorded above, so nothing remains pending for
G4 disposable filesystem acceptance. Publication of the successor commit `b279de1` is done
(publication record above). Source acquisition is not authorized by it and still needs its
own separate authorization; publication likewise authorizes no `run_pass_a`, A-2/AUTH,
SA-2, service, staging or production action.
Timing measurement under `capture` and at the selected paths has not been done.

### Next clean-session instruction

*Historical: the slice described here was implemented and reviewed on 2026-11-24. The immediate next action above is current.*

When Peter says **“Start implementation Loop with Claude, proceed without
asking until it's finished.”**, start the authorized slice immediately. Do not
ask Peter to approve ordinary continuation steps inside it. Claude implements
each change; Codex independently reviews the diff, tests and safety boundaries,
sends every concrete finding back to Claude, and re-reviews the remediation.
Repeat until no blocking finding remains and the required tests pass.

The slice is the non-production repository implementation for the accepted
single-host `oracle-test` design: replace the withdrawn two-host command model
with a finite local-only Pass A plan; define every fixed argv and its complete
non-inherited child environment (G2/G3); encode the accepted `capture` identity
as policy/configuration data without creating the account; measure the
redesigned command classes on `oracle-test`, select conservative fixed
per-command timeouts, derive the whole-pass bound, and prove timeout/stop/single-
finalization behavior (G7); then update affected focused tests, the review
manifest, generated pins and concise current-state documentation. Keep the
executable entry path fail-closed: do not call `run_pass_a` and do not execute an
operational pass.

Use only the existing authorized development synchronization and synthetic
disposable-host testing. Do not acquire source from the canonical remote,
create the selected checkout/capture paths or the `capture` account, grant A-2
or AUTH permissions, build or install SA-2, install or activate a service, run
acceptance probes, or access production/staging. Those remain separate gates.
If the repository slice reaches one of those boundaries, finish all independent
implementation, review and testing first, then record that exact boundary as
the next action; do not ask Peter merely to continue work already inside this
slice.

**Update 2026-11-24 (single-host Pass A plan implemented, tested and measured on `oracle-test` with synthetic stand-ins; accepted for review only; no operational action taken).** `tools/phase_5_0_evidence/execution/pass_a_plan.py` (manifest-covered, beside `pass_a.py`) holds the finite local-only plan (49 steps, 51 with the RP-10-gated corroboration; every argv absolute, no ssh/rsync/sudo/shell), four complete non-inherited child environments (G3), the accepted `capture` identity as data with a pure checker, the accepted paths, and three fixed timeout classes with a derived whole-pass bound (G7), computed from 24 measured samples (12 idle-ish + 12 loaded) embedded in the module. **Codex finding remediated:** the measurement harness now enforces `plan.exit_policy()`, re-judges every recorded outcome against it, and has unexpected-exit controls (a pure verifier test and a host test in which a wrong expected exit stops the pass and is refused); the earlier samples were discarded and re-taken. **Measurement (24 whole runs x 51 steps on `oracle-test`, host `Test`, 2 CPUs; synthetic scratch clone and scratch capture root, run as `ubuntu` not `capture`; the selected paths and the `capture` account were untouched, so the figures do not cover them):** all steps exited as planned, none timed out or left a stream incomplete; 12 runs on a not-quiet host (another session active, load average 1.2-3.8) and 12 under three busy loops (load 6.8-9.6); slowest samples T-local 8.70 s, T-dry 32.08 s, T-read 2.71 s; slowest whole run 64.7 s. Resulting timeouts **44 s / 161 s / 30 s**, whole-pass bound **2466 s** (49 steps). An earlier set on a less contended host peaked at 7.1/18.7/4.6 s (timeouts 36/120/30 s) and is superseded; the figures move about twofold with host contention. **Manifest v35** (66 covered sources; aggregate `79ca24be…77f6`, JSON `a6d98d04…78bc` 377690 bytes, plan `0548e277…67e4` 178764 bytes) was regenerated from the final source bytes (generator run twice, byte-identical) and every pin re-derived. **Tests on the final tree:** focused (Codex) local 978 passed, 4 skipped (2 opt-in measurement, 2 `RLIMIT`); `oracle-test` with one strict synthetic measurement round 980 passed, 2 `RLIMIT` skipped in 176.46 s. Canonical final v35 validation on `oracle-test` (serial, default descriptor limit): bot `tests/test_*.py` **8400 passed, 280 skipped, 6 warnings, 0 failures in 2397.65 s** (the +2 skips versus v34 are the new opt-in measurement tests; the other skips keep their documented root/ownership/toolchain/role/`RLIMIT` reasons); web with `TEST_DATABASE_URL` **2894 passed, 80 skipped, 1137 warnings, 0 failures in 1157.90 s**; Foundry Node **171 passed, 0 failed, 0 skipped in 6.79 s**. Focused results are unchanged: local 978 passed, 4 skipped; remote strict synthetic 980 passed, 2 skipped. Codex independent review found no remaining blocking implementation or safety finding after the exit-policy remediation; G2/G3/G7 are implemented and reviewed, but no operational authorization exists and real `capture` identity/path evidence remains gated. The entry still exits 69; `run_pass_a` has no caller. Still not authorized: A-2/AUTH, source acquisition, selected-path or `capture` account creation, SA-2 build/install, service install/activation, probes, operational Pass A, production/staging. See the [handback](rp11-pass-a-plan-handback.md). **Next action:** the separately gated operational steps, in the maintainer's order; the plan module, its tests and the v35 pins are independently reviewed.

**Update 2026-11-23 (G1 re-derived; accepted for review, NOT authorized to run). Historical: its G2/G3/G4/G7 open-gate statements are superseded by the 2026-11-24 and 2026-11-25 records above.**
Peter approved fully re-deriving and accepting G1 for the current Python 3.14 /
PostgreSQL 18 disposable target. Claude rebased the approved-target constants from
the repository's canonical disposable-server record (Python 3.14, PostgreSQL
`18/main` with `/etc/postgresql/18/main`, kernel `7.0.0-1015-oracle`; no host
observed), raised the review manifest to **version 33** (the current-target and
G11 source refresh; 65 covered sources; aggregate `f8dc8d4a…e596`, manifest JSON
`74dbcc9b…7e97`, concrete plan `924d6054…d087`; now history) and then, for the G8
documentation/source-consistency fix to `pass_a.py`'s docstring, to **version 34
(current)**: 65 covered sources including `pass_a.py` (packaged and imported by
the entry, never called) and `start_binding.py`; aggregate `2abad119…24cf`,
manifest JSON `fe0cff8a…0e29` (377,527 bytes), concrete plan `ff17aa3d…64a9`
(178,764 bytes), confirmation token `…#1bf0a32ce925cb85` (unchanged), ran the
canonical dry-run generator twice to scratch with identical output, and
re-derived every pin from the bytes: operational prompt §4.3 and status block, the
R5 assignment's pin tables, appendices and §13, the runner `PINS`, the five
resources (S8's declared amendments unchanged) and `tests/test_r5_runner.py`.
The current commands and value layer are **accepted for review only**; Codex's
independent review of this re-derivation **passed** (against manifest v33, since superseded by v34; current-source equality; focused 4956 passed, 17 skips), so G1 is accepted for review but **not authorized to run**. Author's earlier focused local
run (Python 3.14.4 `venv-web`): 4957 passed, 16 skipped (unprovisioned
`RP11_LAUNCH_BUILD_ROOT` toolchain tests); the full bot, web and Node suites were
not re-run for that slice (see Validation 2026-11-24 above for the later canonical runs). **Not authorized, and no operational or production gate closed:** no A-2, no AUTH-SYNC,
AUTH-READ or AUTH-DBREAD grant, no source acquisition, no operational Pass A, no
production or staging access, no SA-2 build or install, no service activation or
probe. The old two-host commands are withdrawn and must be re-derived for local
execution on the accepted single-host topology. G2/G3/G7 are implemented for review but not accepted; G4
filesystem acceptance, G6 technical evidence, RP-11, A-6 and the clean
pinned-tree/owner inputs remain incomplete. **G8 entry composition (2026-11-23; implemented; independent Codex review passed after remediation).** `infra/rp11-h1/rp11_entry.py` now holds one factory, `build_pass_a_session(GenesisRequest)`, the single reviewed arming/session construction site (`create_capture_session` over `PosixCaptureFilesystem`, `StreamCaptureLauncher(armed=True)`, `SystemUtcClock`, default read-only verifier). Nothing calls it: `main`/`entry` only import `execution.pass_a` to put it in the build closure (`build.ENTRY_SOURCES`), `run_pass_a` is neither imported by name nor called, and the run path still exits 69 after the protected imports. No act list, capture root, activation id, consume journal, exit policy, child environment, stream bound or timeout is invented here (the plan and its measured timeouts live in `pass_a_plan.py`, which the entry does not import); G2/G3/G7 are implemented for review but not accepted, G4/G6 closure remains incomplete, and A-2 is absent. The safety sentinel scans `tools/` and the entry: no arming/session/`run_pass_a` site under `tools/` except `capture_mechanism`'s own constructor, and exactly the factory's two calls in the entry. **Codex's independent review passed after remediation** (the finding that `pass_a.py`'s docstring still called it unimported/unpackaged is fixed; manifest version 34). Codex focused run: **757 passed**; earlier Claude evidence: 1091 passed, 2 skipped and 4122 passed. Canonical results are recorded under "Validation 2026-11-24" above: web and Node green; the first canonical bot pass had 5 environment/load failures with isolated green reruns (not a green bot result, superseded); the final exact-tree rerun is green: bot 8327 passed, 278 skipped, 0 failures; web 2894 passed, 80 skipped; Node 171 passed; full canonical validation is complete for this slice and closes no operational or production gate. Unchanged: no A-2/AUTH grant, no source acquisition, no operational pass, no production/staging, no SA-2 build/install, no activation or probe.

**As of 2026-11-23 (before the G1 re-derivation and G8 composition; kept as history):** entry wiring and a real Pass A plan could not proceed until
(a) a separately governed G8 safety-sentinel amendment and (b) a G1 command/value
re-pin and acceptance. No production, SA-2 or unit work is
authorized. Authority was then: G1 NOT ACCEPTED, G8 unchanged, no
A-2 or AUTH-* grant, no production/staging, no SA-2 rebuild or install, no
operational pass.

*Earlier (2026-11-22) next action, kept as history:* the focused helper and
entry/artifact tests ran on `oracle-test` using
the documented secret-excluding rsync, at Peter's explicit request to run these
tests. This development sync did not acquire source from the canonical GitHub
remote and does not authorize the G1/OP1 source-acquisition or operational
topology. The next action then was to continue the accepted non-production RP-11
implementation loop with Claude; retain the test command and rerun the focused
suite after related changes:

```text
tests/test_rp11_start_binding.py
tests/test_rp11_entry.py
tests/test_rp11_entry_artifact.py
tests/test_rp11_h1_artifact.py
```

Do not use this development sync to infer G1 approval, run tests on production,
or invent a different source-transfer route. After each change, have Claude
remediate failures and Codex review again, repeating until the authorized slice
is clear. The workflow is specified in
[implementation-plan §16.4](../implementation-plan.md#164-claude-implementation-and-codex-review-loop).

### Claude/Codex continuation procedure

This applies to all work, not only RP-11. For each authorized implementation
slice, check that Claude Code is available. Claude makes every working-tree
change, including test fixes, remediation and documentation or evidence
updates. Codex independently inspects the diff, tests and safety boundaries
read-only and never edits the working tree. Every Codex finding goes back to
Claude; Claude returns the change; Codex re-reviews. Repeat until Codex reports
no unresolved finding and the required tests pass. Do not ask Peter to proceed
between steps already authorized within the slice. Keep the work inside the
accepted scope and host boundary. If a real authority or external dependency
blocks a step, finish independent authorized work within the agent's role,
report the exact blocker and next action (Claude records them), and never bypass
the gate or acquire source through an unapproved route. Continue across
authorized non-production slices until that implementation task and its
required tests are complete. If Claude is unavailable, Codex reports the blocker
and may continue read-only review; it does not substitute as implementer. The
canonical rule is *Implementer and reviewer roles* in `.agents/AGENTS.md`.

Current gates (2026-11-27): G6 is technically complete. G9/A-6 is met for v39.
RP-10, G10/A-2/AUTH and actual `run_pass_a` remain open. G7 measurement and
remote lock validation are complete. G4 disposable filesystem acceptance is
complete for both roots. G1 is accepted for review only. A-2, AUTH-SYNC, AUTH-READ and
AUTH-DBREAD remain ungranted; operational Pass A not implemented or run; no SA-2
install (only non-installing G6 reference builds on `oracle-test`); no production installation or activation; S4 probes 2, 3, 5 and 6
remain incomplete. The G8 entry composition is implemented and its Codex review passed (sentinel amended for exactly the one factory; no run path). Preserve the dirty working
tree and unrelated in-progress changes; do not reset or clean it.

**New-session resume:** when Peter starts a new session with “proceed,” resume
from the immediate next action above, read the governing docs listed in
`AGENTS.md`, and continue authorized work, in the agent's own role (Claude
implements; Codex reviews), without asking whether to proceed.
The focused-test sync above does not grant G1 exact-source acquisition or any
production gate; those remain separately governed.

## State at STOP-A (before the reboot; historical S1 record)

**Route 3 S1 inert provisioning was executed on production on 2026-11-18, under
Peter's written provisioning authorization, and stopped at STOP-A.** Deployable
revision `26757f2ab67eb5be4f576dbc2166db5df8870857`; root wrapper SHA-256
`680261d3fdf225f0fbfa6996acd6f509f14eb08ad74c0c71b80b00848687495c`; run evidence
`/root/route3-s1-run.XqEtiYXR`. S1.0 through S1.4 each returned rc 0; S2.1
returned rc 0 and `STOP-A verified`; S2.2 returned rc 12, the status the runbook
expects before the first post-S1 boot. All 32 signed-archive package payloads
and metadata were reverified at every trusted gate. Claude and Codex final
review found no defect and no rollback need.

What now exists: the five reviewed Python 3.14 packages are held;
`/opt/freedom-route3` is published and verified; the dormant `freedom-executor`
account exists without linger; one `tmpfiles.d` fragment is installed. At
STOP-A there is no supervisor unit or enablement, no Route 3 process, no linger
or user manager, no sudoers grant, no SA-2 artifact, no state or runtime
directory, and no activation or cutover. **S3 and S4 had not been run at that point.** An
ordinary reboot could not start Route 3, because nothing existed for the boot to
start. (This section is the pre-reboot S1 record; the reboot and S3 have since happened,
see the next sections. After S3 the unit is enabled and a reboot would start it.)

The outer `/tmp/route3-s1-terminal.rc` is empty only because the caller's final
`printf` was mangled after the wrapper printed its complete result;
`/tmp/route3-s1-terminal.log` is complete.

## Current state: post-reboot verification — 2026-11-18

The production reboot has happened (new boot `7414d026-f72c-4461-ba00-0cee1c14f275`;
pre-reboot boot `09238f67-3a8c-418b-91af-9b9ac4ffc2a4` ended). **G1 to G6 have all
passed** (G1 to G5 read-only, G6 Codex independent review, 2026-11-18): G1 new boot; G2 service health, the 31-sample
observation and the root evaluation of the current-boot warning-priority journal
(11 benign system entries, none from the four services or Route 3, no failed
unit); G3 block D, block F and S2.1 in one root shell, `[S2.1 rc=0]` and `STOP-A
verified` (run twice); G4 S2.2 `[rc=0]`, `verify: ok`; G5 the §6 v2 checklist with
its sudoers enumeration helper and the account-dependent checks, every item
matching STOP-A (no linger, user manager, runtime directory or process of the
account; no sudoers grant reaching `freedom-executor`; no supervisor unit, SA-2
artifact or state directory; Polkit not authorizing the account, `pkcheck` rc 2
`auth_admin`, with an empty `/run/polkit-1/rules.d`). Nothing was mutated and block R
was not needed. Record and the few documented deviations: handback §16.1.
**G6 passed:** Codex independently reverified the extracted blocks, reran S2.1 (rc 0,
`STOP-A verified`) and S2.2 (rc 0, `verify: ok`), reproduced the 11 warning-or-higher
journal entries and matched the targeted live STOP-A facts; no blocking operational
finding and no rollback need.

**Disclosure.** `/etc/sudoers.d/x` was a temporary maintainer-installed NOPASSWD
grant for account `foundry` only (the attending operator account). It was not a
Route 3 or executor grant, did not reach `freedom-executor`, and was not created or
altered by the verification. It was removed after G6 and the final diff review
(Codex root shell; `visudo -c` parsed OK, rc 0). An unprivileged test then confirmed
the file absent and `sudo -n true` returned "interactive authentication required",
rc 1, so general passwordless sudo is no longer available.

## S3 — first attempt, correction and corrected rerun, 2026-11-18

**First attempt.** S3.1 returned rc 0 and S3.2 returned rc 2 on production (`/usr/local/libexec` was assumed to exist and does not), before `begin-C6`; R3 returned rc 0 and the host was back at STOP-A. The correction (S3.2, R3, rollback matrix row C6p, `tests/test_provisioning_plan.py`) was independently approved by Codex. Record: [handback §16.2](route-3-production-readiness-handback.md).

**Corrected rerun — executed.** On the maintainer's explicit S3 authorization to the implementing session, block D, block F, then S3.1 to S3.5 were extracted mechanically from the current runbook and run sequentially in one root shell on production (about 22:58 UTC). **Each returned rc 0**: S3.1 linger and user manager; S3.2 SA-2 artifact (tree digest equal to `ROUTE3_SA2_TREE_SHA256`; `/usr/local/libexec` created by S3.2, markers `begin-C6p`/`done-C6p`); S3.3 sudoers drop-in `/etc/sudoers.d/freedom-executor-sa2` (`visudo -c` OK); S3.4 installer verify status 12 (`not-installed`, as expected); S3.5 installer install status 0. R3 was not needed. **STOP-B reached:** `freedom-blades-executor-supervisor.service` is `LoadState=loaded`, `UnitFileState=enabled`, `ActiveState=inactive`, `MainPID=0`; no supervisor process; no `/run/freedom-blades-executor` or `/var/lib/freedom-blades-executor`; the only process of the `freedom-executor` account is its lingering user manager; bot, worker, PostgreSQL and Caddy active, `freedom-web` inactive; boot id unchanged, no reboot. Record: [handback §16.3](route-3-production-readiness-handback.md).

**Independent review — passed, 2026-11-19.** Codex independently matched the extracted blocks to the current runbook and verified the recorded statuses and live STOP-B state: exact SA-2 digest and one-command sudoers rule, unit enabled but inactive, no supervisor or executor workload process, no Route 3 state/runtime directory, unchanged boot id and no failed unit. The temporary broad `/etc/sudoers.d/x` grant was removed afterwards; `visudo -c` passed and the file is absent. No production-state remediation was required. Record: [handback §16.3](route-3-production-readiness-handback.md).

## Authority and the next action

- The production reboot is **done**; G1 to G6 **passed**; **S3 is done** (STOP-B). The explicit S3 authorization of 2026-11-18 superseded G7. Every executable command remains in the accepted
  [provisioning runbook](../operations/executor-supervisor-provisioning-runbook.md); the gate order is in the
  [reboot and continuation runbook](../operations/production-reboot-and-route-3-continuation-runbook.md).
- **S4.1 was authorized and executed on 2026-11-20**; the supervisor is active and ready. Probes 1 and 4 passed. Probes 2 and 6 require an active production capture service and matching consume evidence; that service is absent. Probe 3 (reboot) and probe 5 remain unrun. See handback §16.4.
- Do not reboot casually: probe 3 requires a controlled stop/reboot/readiness sequence. The unit is enabled and currently active.
- The production capture-unit installer was explicitly outside the accepted executor OC implementation. Its design/deployment is separate work; no dummy capture unit or evidence has been created.
- **Update 2026-11-21:** the repository now has a tested reusable installer mechanics slice, with no production fragment or policy. The production service definition and deployment/activation procedure remain unimplemented; this does not change S4 acceptance or production state. See [installer handback](rp11-capture-unit-installer-handback.md).
- **Update 2026-11-21 (direction accepted):** Peter accepted the [capture service design proposal](rp11-capture-service-design-proposal.md)'s implementation direction (static C launcher re-based to Python 3.14, entrypoint, SA-2 build inclusion, reviewed fragment). Implementation starts on non-production hosts, Claude implementing with a Codex review/remediation loop. Still open and separately gated: production service identity, a proven timeout/finalization contract (no whole-service runtime bound is claimed), the production fragment, the SA-2 artifact rebuild, production install, activation and probes 2, 3, 5 and 6. No production or staging action is authorized by this.
- **Update 2026-11-21 (launcher rebase):** the launcher Python 3.14 rebase slice and the regenerated review manifest (version 32) are complete and **passed Codex independent review with no blocking findings**; see the [handback](rp11-launcher-py314-rebase-handback.md). The entrypoint contract source audit is done and the G11/G12 slice is implemented (see below); the full capture service is not complete. Codex's broad suite had 4 environment sentinel failures from the pre-existing `/run/freedom-blades/laboratory.lock` (not removed or changed). No SA-2 fragment or production step exists or is authorized; the only entry artifact is the inert bootstrap recorded below. Production is untouched and S4 probe status is unchanged.
- **Update 2026-11-21 (entry-contract decisions):** Peter decided two points of the [Pass A entry contract](rp11-pass-a-entry-contract-proposal.md) (G11, G12): (1) systemd `INVOCATION_ID` is **retained as capture provenance**, recorded once per pass in the capture index state chain and the handback binding, **not** in every `CaptureRecord` (schema consequence: `rp11-capture-index/3`, `rp11-capture-binding/2`; record schema unchanged; exact-schema readers, no migration because no real pass exists; tests listed in the contract §3 item 5); (2) the entrypoint **may load tested Python modules under the isolated Python 3.14 launcher**. After inspecting `infra/rp11-h1/build.py`, `infra/rp11-h1/rp11_h1.py` and `python3.14 -I -S` (stdlib-only `sys.path`, no script directory, `PYTHONPATH` ignored), the contract §3a selects the existing SA-2 mechanism: a fixed, root-owned, digest-bound dependency closure in `lib/` beside the entry, named by the entry itself after the root tree check, with no cwd, environment, site or repository lookup. **Scope:** these decisions authorize reversible implementation and testing on `oracle-test` only. They do **not** accept or authorize the DRAFT Pass A operational commands (G1), an operational run, any production or staging mutation, the production service identity, sandbox or timeout, the SA-2 rebuild or install, activation, or S4 probes 2, 3, 5 and 6. **Implemented (2026-11-22); independent Codex review passed (final review of the G11/G12 code and tests, no remaining blocking findings):** G11 `INVOCATION_ID` provenance is in the tree (`rp11-capture-index/3`, `rp11-capture-binding/2`, genesis/advance/final states, binding, X-4; `CaptureRecord` unchanged). G12 is an **inert** bootstrap `infra/rp11-h1/rp11_entry.py` plus a digest-bound `ENTRY_SOURCES` closure in `infra/rp11-h1/build.py` (root-owned tree check before any import, exit 77/64/69; `INVOCATION_ID` read only from the raw `/proc/self/environ`, failing closed when unreadable). See the [G11/G12 handback](../review/rp11-entry-bootstrap-g11-g12-handback.md). **Boundaries unchanged:** no operational Pass A, no safety-sentinel (G8) amendment, no SA-2 production rebuild or install, no production or staging access, no activation. **Final evidence (post-remediation; independent Codex review of the code and final tests passed, no blocking findings; focused runs, not the canonical full suites):** local Python 3.14.4 repository `venv-web`, unprivileged: entry/artifact/H1/install tests **520 passed, 2 skipped** (`RLIMIT_NOFILE` cannot be raised above the hard limit); capture/retention/cleanup **696 passed, 0 skipped**. `oracle-test`, root, Python 3.14.4 `venv-web`, pytest basetemp under protected `/root`: `tests/test_rp11_entry.py tests/test_rp11_entry_artifact.py tests/test_rp11_h1_artifact.py` **354 passed, 3 skipped** (each an expected identity-specific case: root-owned objects accepted, a tree-root-owned case, a non-root marker control). `oracle-test`, unprivileged `ubuntu`, grammar-compatible `/tmp` basetemp: capture/retention/cleanup **696 passed, 0 skipped**. Failed exploratory runs (wrong basetemp or identity) are disclosed and dispositioned in the handback. `rp11_h1.py` source changed, but the installed production SA-2 artifact was **not** changed or rebuilt; any future bundle use needs the separately authorized and reviewed artifact rebuild and digest update. Host activity was `oracle-test` testing only; no production or staging action. G1–G10 stay open.
- The temporary broad sudo grant used in the S4 window is not confirmed removed; verify and remove it through the documented sudoers-safe process before closing the window.
- Route 3 is bounded to explicitly authorized, attended migration/cutover
  evidence activations; it is not a general maintenance facility.

## Pass A G1 candidate-command review — 2026-11-22

**Disposition (2026-11-22, historical; the value layer is superseded by the 2026-11-23 G1 re-derivation above, which is accepted for review only and not authorized to run): NOT ACCEPTED; G1 had not passed.** Codex reviewed the candidate
commands in the [operational evidence prompt](phase-5-0-p5-r5-operational-evidence-authorization-prompt.md).
Claude corrected the draft documentation and Codex reviewed the remediation.
The draft's repository host is the production Ubuntu server, so its local A0
tests, capture-root creation and `rsync`/`ssh` activity cannot run under the
current boundary. No commands were run or authorized by this review.

Before G1 can be reconsidered, document a maintainer-approved execution and
capture topology with an approved source-delivery method; re-pin the harness
and review manifest to current Python 3.14, PostgreSQL 18 and kernel facts; and
resolve RP-11, C-11, the child environment, A-6, clean pinned-tree and owner
inputs. This review grants no AUTH-SYNC, AUTH-READ, AUTH-DBREAD or A-2
authority. See the [entry-contract proposal §0a](rp11-pass-a-entry-contract-proposal.md).

**Update 2026-11-22 (proposal only):** the recommended single-host `oracle-test` topology is now documented as an **unaccepted proposal** in [entry-contract proposal §0b](rp11-pass-a-entry-contract-proposal.md#0b-g4-topology-proposal--single-host-oracle-test-2026-11-22); it was reviewed by Codex on 2026-11-22 with no blocking documentation finding, but it is not accepted by Peter and not authorized. Acceptance and re-derivation remain open: its acceptance, the checkout and capture-root path values, source-publication/acquisition authorization (exact-source acquisition from the canonical GitHub remote is **not** authorized by OP1 or A-2; it is a separately controlled pre-pass action), re-derivation of the sync row, C-11, the child environment and the AUTH rows, and G1 itself. G1 stayed NOT ACCEPTED then (historical; accepted for review only since 2026-11-23); no A-2; AUTH-SYNC, AUTH-READ and AUTH-DBREAD remain ungranted; nothing runs on production.

**Owner clarification 2026-11-22 (runtime host; scope only):** Peter clarified that production runtime must run on the production Ubuntu server; `oracle-test` is proof-of-concept, feasibility passes and testing only and has **no ongoing or production role**. The eventual production RP-11 capture runtime therefore belongs on production Ubuntu, but this clarifies scope only: production installation, access, activation and any real pass remain **unauthorized and separately gated** (identity, sandbox, timeout, SA-2 build, installation, activation and real-run gates all open). The §0b topology applies to the disposable feasibility exercise only and cannot decide or move a production runtime onto `oracle-test` ([entry-contract proposal §0b](rp11-pass-a-entry-contract-proposal.md#0b-g4-topology-proposal--single-host-oracle-test-2026-11-22)). G1 stayed NOT ACCEPTED then (historical; accepted for review only since 2026-11-23); no A-2; AUTH-SYNC, AUTH-READ and AUTH-DBREAD remain ungranted; the source-acquisition authorization boundary is unchanged (exact-source acquisition is not authorized by OP1 or A-2).

## Production baseline (unchanged by S1)

Ubuntu 26.04.1, Ubuntu Python 3.14.4 and Ubuntu PostgreSQL 18.6; Caddy 2.11.9
and Node 24.22.2; worker, bot, PostgreSQL and Caddy active, `freedom-web`
inactive. The Ubuntu remediation and Lavalink residue removal (music is removed
under OD-40) closed on 2026-11-11 with no open item; five phased Ubuntu updates
stay deferred by apt policy. Peter's pre-production currency policy (§14.1 of
the implementation plan) stands. Details: the
[production-upgrade handback](production-ubuntu-26-04-upgrade-handback.md).

`oracle-test` (Ubuntu 26.04.1, Python 3.14.4, PostgreSQL 18.6) is the only host
for database suites. Exact-tree figures of the last full runs (2026-11-14/15):
release-record 350 passed; provisioning module as root 235 passed; bot 7,928
passed / 252 skipped; web 2,894 passed / 80 skipped; Foundry 171 passed. Quote a
figure only from a run of the tree being submitted (`.agents/AGENTS.md`). The
`nobody:nogroup` owners once seen on production were an agent-sandbox
user-namespace artifact, not a defect.

## Where the history is

The complete previous handover (S0.A attestation, the 2026-11-07 to 2026-11-11
production-baseline narrative, review rounds and suite figures) is preserved
verbatim at
[`Handover-information-through-2026-11-15-route-3-s0a-attestation.md`](Handover-information-through-2026-11-15-route-3-s0a-attestation.md)
and indexed in the [handover archive](handover-archive/README.md). It is
evidence, not authority. Completed production-baseline and release-record
prompts are in the
[November 2026 prompt archive](archive/production-baseline-and-route-3-release-2026-11/README.md).

[Current status](../project-management/status.md) ·
[Active delivery plan](../project-management/active-delivery-plan.md) ·
[Reboot and continuation runbook](../operations/production-reboot-and-route-3-continuation-runbook.md) ·
[Cumulative Route 3 handback](route-3-production-readiness-handback.md) ·
[Disposable test server](../operations/disposable-test-server.md)
