# RP-11 selected evidence set observer and judgement — handback

*Later change (2026-12-05): a separate content load was added to the same module
and trust model `/6` replaced `/5`
([loader handback](rp11-evidence-set-loader-handback.md)). The "no loader", "no
content is read" and pin statements below are history for the module; they remain
true of the observer itself.*

2026-12-04 · Implementer: Claude · **Codex R1 (two important findings) remediated,
§6; Codex re-review found one test defect, remediated (§6, R1 re-review); Codex R2
re-review complete: accepted for this inert, unwired slice only, with no unresolved
finding (§8). No gate closes.** Inert and unwired · uncommitted. *The earlier
remediation-time statements of this file that re-review was pending and that the
remediated tree was untested are kept as history; §8 supersedes them.*

**Selected or synthetic facts are neither host observation nor attestation.**
Nothing is provisioned, written, published or contacted. The selected
`/var/lib/fb-rp11-activation-evidence` was not opened and the real mount table was
not given to the new observer. `oracle-test` was not used.

## 1. Behavior delivered

New module `tools/rp11_evidence_set.py`; nothing imports it.

* **Selection:** `observe_evidence_set(activation_id=…, attempt_id=…)` and nothing
  else. Root, set name (`set_name`), file names and caps (`SET_FILES`) come from the
  storage policy; the mount table is the constant `/proc/self/mountinfo`.
* **Observation, metadata only:** mount table read first and, as the **last**
  observation (after every file, listing and directory recheck), read again and
  required identical; descriptor-relative no-follow walk to the root and the set directory; complete set
  listing that stops at the first name outside `SET_FILES`, so an unknown, hidden or
  temporary entry is never examined, opened or named; each of the 17 entries must be
  a regular file (checked before any open) and is held open. Facts: type, mode,
  owner, group, device, inode, POSIX ACL presence from attribute names, and for
  files link count and size. **No set file is read or hashed; nothing is parsed.**
  The evidence root is not listed.
* **Rechecks, in order:** the listing again after the files are held; every file by
  held descriptor and name (metadata and ACL presence); the listing again; every
  directory (root and set by all metadata); then the second mount-table reading.
  All descriptors are closed on every path.
* **Refused, no partial result:** bad identifiers (before any read), missing, extra,
  repeated, linked, non-regular, inaccessible, unlistable or changing state, and an
  unusable table or one over `MAX_TABLE_MOUNTS` (1,024).
* **Judgement** `evidence_set_problems(facts, activation_id=…, attempt_id=…)`, pure:
  the unchanged root judge (root, ancestors, mounts, any mount at or inside the
  root); mount count and total mount text, and the entry count, bounded before
  they are judged; one directory fact at
  the exact set path and exactly one entry fact per name in sorted order (no
  supplied path or name echoed); set directory `root:root` `0700`; files regular
  `root:root` `0400`, one link, size above zero and within cap; no POSIX ACL; no
  repeated object; set and files on the root's device.

### Blocker transition

`evidence_root_problems` is unchanged and still always returns
`evidence-set-objects-unobserved`. Only the new judgement omits it, and **only when
facts of the new types pass every check**; any problem keeps it. Every result of the
new judgement ends with these, and it is never empty:

`evidence-root-mount-residual-unevidenced`,
`evidence-set-write-once-history-unproven`,
`evidence-set-authorship-unauthenticated`, `evidence-set-content-unverified`,
`evidence-set-retention-unproven`, `evidence-set-confirmation-uncovered`,
`evidence-other-sets-unobserved`, `mount-residual-host-unattested`.

The pure judge cannot tell observed facts from invented ones.

## 2. Review risks and choices to check

1. **The pinned `/4` record was behind the code** (Codex R1-1). Its §2 and TM-8 said
   the only observer sees no set object and that nothing observes or judges TM-8's
   set requirements. As first submitted the bytes and pin were unchanged; this is
   remediated by trust model `/5` in §6, and no residual evidence follows from it.
2. **Strict reading of the transition:** a defective but complete observation keeps
   `evidence-set-objects-unobserved` beside its problem codes.
3. **Set files are opened `O_RDONLY`** (no-follow, non-blocking) because attribute
   names need a descriptor that is not `O_PATH`. Nothing reads from them; a test
   that instruments the read calls sees reads of the mount table only. That is
   instrumentation, not an operating-system proof.
4. **Refused or reported:** owner, mode, ACL presence, link count and size are facts
   for the judge, so a hard-linked or oversize file is opened (not read) and then
   refused by judgement.
5. **The mount cap** reuses the retained-table cap. A host with more mounts is
   refused. No real host's count was observed.
6. Private helpers of the issuance observer are imported, as the root observer
   does; the root judge is called through its public function and its blockers are
   filtered out of the combined problem list before the set's own are appended.
7. **Limits:** not an atomic snapshot. A change to a file's own metadata after its
   final recheck is not seen unless it also changes a directory; nor is any change
   after the last examination (now the second mount-table reading, which compares
   the table only, so a mount added after it is not seen), one undone between
   examinations, or one inside timestamp granularity. The evidence root observer
   and the issuance observer read their second table before their final recheck,
   as this module did; they were not changed (see §6). Capabilities, security modules, file attributes,
   non-POSIX ACLs and directory link counts are not looked at.
8. **Not exercised:** effective uid 0, a real root-owned set, the real mount table,
   a real device node (its `lstat` result is invented). The end-to-end empty-problem
   case substitutes the test user and the temporary tree's ancestors for the
   selected owner and ancestor rules.

## 3. Remaining blockers

The eight above. The root-only judgement keeps its three. Absent and not
authorized: content loader, semantic validator, writer, disposal, manual recovery
and revocation procedures, identity authentication, and any issuance, activation,
publication, recovery or startup wiring. Nothing is provisioned. All operational
gates remain closed.

## 4. Files changed

* Added: `tools/rp11_evidence_set.py`, `tests/test_rp11_evidence_set.py`, this file.
* `tools/rp11_issuance_observer.py`: two refusal subjects, `evidence-set` and
  `evidence-set-file`; importer sentence. No observation behavior changed.
* Docstrings only: `tools/rp11_evidence_root.py` (its importer; where its
  unobserved blocker is replaced), `rp11_marker_storage_policy.py`,
  `rp11_issuance_policy.py`, `rp11_activation_marker.py`.
* Narrow guards: importer lists in `tests/test_rp11_issuance_observer.py`,
  `test_rp11_issuance_policy.py`, `test_rp11_marker_storage_policy.py` and
  `test_rp11_evidence_root.py` (one test renamed) each admit exactly the new module;
  `tests/web/test_p3_4_static_assets.py` gains a one-file allowlist and its
  narrowness test.
* Current-state documents: implementation plan §20, active delivery plan, status,
  handover, change log; a later-change note in the evidence root observer handback.
* **R1 remediation (§6):** `docs/review/rp11-mount-residual-trust-model.md` (now
  `/5`), `tools/rp11_residual_acceptance.py` (version and SHA-256 only),
  `tools/rp11_evidence_set.py` (order of the second table reading, docstring),
  docstrings of `tools/rp11_evidence_root.py`, `rp11_marker_storage_policy.py` and
  `rp11_activation_marker.py` (the pinned version named); tests
  `test_rp11_evidence_set.py`, `test_rp11_residual_acceptance.py`,
  `test_rp11_activation_marker.py` (helpers for `/4`), `test_rp11_host_attestation_contract.py`,
  `test_rp11_marker_publication.py`, `test_rp11_marker_recovery.py`,
  `test_rp11_marker_storage_policy.py`, `test_rp11_evidence_root.py`; the
  [`/4` handback](rp11-trust-model-v4-handback.md) (superseded note); the
  current-state documents and change log as above.

## 5. Verification

*Historical, as written in the remediation session; superseded by Codex's
independent results in §8.* **The remediated tree (§6) had not been tested.** The remediation session's
permission mode held `pytest`, `mktemp` and `python3 .claude/hooks/test_guards.py`
for approval and could not obtain it, so there is **no test, skip, failure or hook
result for it**. Only `sha256sum` (the digest of §6) and `git diff --check` ran, and
the latter's result is in §6. Nothing in the table below is a figure for the
remediated tree: it is what Claude observed on the tree **as first submitted,
before Codex R1**, kept as history and not carried over.

*Before R1:* local, unprivileged, `TEST_DATABASE_URL` unset, temporary trees,
synthetic tables and invented facts. Interpreter
`/opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -rs -p
no:cacheprovider`, each run with its own `--basetemp` under a fresh `mktemp`
directory in `/tmp`.

| Check | Result |
|---|---|
| `test_rp11_evidence_set.py` | **919 passed**, 0 skipped |
| it with evidence root, issuance observer, issuance policy, marker storage policy, publication, recovery, activation marker, host attestation, residual acceptance, mount residual, issuance contract, publication review | **4,597 passed**, 0 failed, 0 skipped |
| static assets, filesystem layout, A-3 projection, cleanup, current approval | **691 passed** |
| entry, entry artifact, Pass A expectations, inputs, plan, preflight, SA-2 review, systemd unit control, snapshot parser | **1,395 passed, 2 skipped** (needs real root; no root-owned `env` executable) |
| rejected scope, storage vocabulary, Route 3 release record, static assets, filesystem layout | **875 passed, 10 skipped, 3 failed** (unconfigured database and disposable-host-only skips) |
| `python3 .claude/hooks/test_guards.py` | all 40 cases passed |
| `git diff --check` | clean (tracked files) |

The rows overlap. The three failures are
`test_the_public_import_graph_reaches_no_rejected_module` (local `jeepney`
missing), `test_operator_documentation_only_quotes_the_old_claim` for the approval
procedure's line 90, and
`test_the_read_only_verifications_also_run_the_whole_gate[S2.1]` (local `libc6`
package drift): the ones earlier slices disclosed, not compared with a baseline tree
here. That row is not green.

Two attempts at that row were invalid because `/tmp` reached its user quota while
this session's earlier basetemps were still there (the first: 69 failed, 198 errors,
`git init` and shell writes failing). Only this session's own temporary directories
were removed and the row was rerun with `-o tmp_path_retention_policy=failed`; the
invalid runs are not evidence. The figure above also holds on the tree with the
final document edits.

Not run: the canonical bot, web and Foundry suites; anything on `oracle-test`.

## 6. Codex R1 and remediation (2026-12-04)

Codex's read-only review returned two important findings. Claude remediated both;
Codex re-review was pending and no disposition was claimed when this was written;
the disposition is §8.

### R1-1 — the active pinned record contradicted the delivered capability

Version 4 said that no set directory or file is observed and that nothing observes
or judges TM-8's set requirements, while `tools/rp11_evidence_set.py` observes and
judges exactly those objects. A note in a later document cannot make an actively
consumed pinned record true, so the record has a successor.

**Successor `rp11-mount-residual-trust-model/5`.** SHA-256
`458cf93e3fe6b1ae08d7fa4196aefc4b1605dd36b25ec335f5d68ade600c7be1`; the
superseded `/4` was `1cd5191fbbd0c129ac671f74e9ea7b6fa16fa20464f339a92ed7160cf0757ad3`.
Version 5 changes the header, one added introduction paragraph, one paragraph of §2,
one sentence group and one clause of TM-8, and nothing else. Exact text, `/4` then
`/5`:

1. *Header.* `/4`: "**Record version:** `rp11-mount-residual-trust-model/4` ·
   **Drafter:** Claude, 2026-11-30; version 4, 2026-12-03 · **Direction:** owner,
   2026-11-30 (… option 1) and 2026-12-03 (this successor; [handback](…))".
   `/5`: "`…/5` … version 4, 2026-12-03; version 5, 2026-12-04 … and 2026-12-03
   ([version 4 handback](rp11-trust-model-v4-handback.md)); version 5 corrects
   statements of implementation state only, on Codex review R1 of 2026-12-04
   ([evidence set observer handback](rp11-evidence-set-observer-handback.md))".
2. *Introduction.* `/4`: "… The version stays 4 and the pin changes." `/5`: "… The
   version stayed 4 and the pin changed then." followed by the new paragraph
   "Version 5 follows the inert evidence set observer and its judgement
   (`tools/rp11_evidence_set.py`), which were written after version 4 was pinned and
   which that version therefore could not describe: … Version 5 changes only the
   sentences of §2 and TM-8 that state what is observed or judged, and one clause of
   TM-8 on what is observed. TM-1 to TM-7, the table and blind spots of §4, §5 and §6
   are byte-identical to version 4, and so are every assumption and requirement of
   TM-8, every protection and storage rule, every refusal and every blocker. The
   change claims no host observation, no evidence content, no history, authorship,
   retention or confirmation of any set, no other set, no residual evidence and no
   gate. The pin changes and the pinned version 4 is refused."
3. *§2, last paragraph.* `/4`: "… so **no finding, acceptance or limitation of §4
   covers them**. The only observer of them, unwired, reads the metadata of the root
   and its ancestors and the mount table; **it observes no set directory and no set
   file**. Protecting an object in this record shows nothing about it." `/5`: "… Two
   read-only observers of them exist, inert and unwired. The root observer reads the
   metadata of the root and its ancestors and the mount table. The evidence set
   observer reads, for **one** set that a caller selects by activation and attempt,
   the metadata of that set directory and of each file in it (type, mode, owner,
   group, device, inode, whether a POSIX access or default ACL is present, and for
   files the link count and size), the names listed in the set directory and the
   mount table. **It reads no file content, looks up no other set and has observed no
   real host.** A pure judgement of its facts always ends with blockers: nothing
   shows when or how a set was written, who wrote it, that it is unchanged or
   retained, or that any confirmation covers it. Protecting an object in this record
   shows nothing about it."
4. *TM-8, observer sentence.* `/4`: "The unwired observer of §2 and its judge cover
   an ACL on the root only; **nothing observes or judges any of these on a set
   object**." `/5`: "The unwired observers of §2 and their judges cover, as those
   facts show them: the presence of such an ACL on the evidence root and, for the one
   selected set, on its directory and each of its files; the exact names in that
   directory; the type, owner and mode of that directory and those files; and the
   link count of those files. They cover nothing else of TM-8: not who wrote a set,
   that it was written once and never changed or replaced, what it holds, that it is
   retained, or any set other than the one selected, and **neither has observed a
   real host**."
5. *TM-8, one clause.* `/4`: "**No writer or loader exists, none of these objects is
   provisioned or observed, and nothing saves these bytes today.**" `/5`: "**No
   writer or loader exists, none of these objects is provisioned, none has been
   observed on a real host, and nothing saves these bytes today.**"

**Preserved, byte for byte:** TM-1 to TM-7; the table and blind spots of §4; §5; §6;
§1; §3's introduction; every TM-8 assumption and requirement (path, modes, owner,
17 file names, no POSIX ACL, one hard link, write-once, uid 0 writing, retention,
"no confirmation covers a named set directory or its files"); every blocker. Not
claimed: host observation, evidence content, history, authorship, retention,
confirmation, any other set, residual evidence, gate closure or operational
readiness.

**Pin and consumers.** `tools/rp11_residual_acceptance.py` pins `/5` and the digest.
Residual acceptance, the issuance judgement, the pre-issue record, the activation
marker, publication, reconciliation and both storage-policy judgements read that one
pin, so each now refuses a record naming `/4` (and `/3`, and the pre-R1 `/4` digest
`50ece9d0…140c`). Two label/digest mixes (`/5` label with the `/4` digest, `/4`
label with the `/5` digest) are also refused at residual acceptance. No record
schema changed, no real record exists, and nothing is migrated.

**Tests.** `/4` refusal at residual acceptance (two digests and the label/digest
mixes), the issuance judgement, the pre-issue record (current schema, and the
residual evidence it binds), the marker at each of three chain depths, publication, reconciliation and both
storage-policy judgements, each with a control showing the `/4` chain passes under
the `/4` pin so that the pin is the only difference; the `/5` §2 and TM-8 wording;
the absence of `/4`'s sentences; unchanged section digests (existing); and the
module's selection held to the record.

### R1-2 — the second mount-table reading did not bracket the observation

`observe_evidence_set` read `table_again` before the file, listing and directory
rechecks, while its module and handback said the readings surround everything else. A
mount added under the evidence root after `table_again` and before the final
rechecks left the returned mount facts stale.

**Remediation.** The second reading and its identity check are now the last
observation, after the file rechecks, the final listing and the directory recheck,
and before the descriptors are closed. The order is documented in the module and in
§1. Limits stated: nothing after that reading is seen, and the reading compares the
table only. **Tests:** a table change (a mount added, one under the root, one on the
set, `idmapped`, empty, removed, replaced by a link) at each of eight late phases —
after the last file is held, after the first listing, after one and after all file
rechecks, before and after the final listing, before and after the directory recheck
— is refused as `changed` on `mount-table`, with no descriptor left; the same hooks
with nothing changed observe equal facts; nothing is walked, listed, opened or
examined after the second reading; and a mount added after it is documented as
unseen. The former `after-second-table` phase no longer exists, and the structural
and file-metadata change tests now use phases that precede the rechecks.

**Not changed:** the evidence root observer and the issuance observer have the same
earlier ordering. The review did not cover them and they were left alone. This is a
disclosed residual risk for those modules, not a claim about them.

### R1 re-review — one test defect (2026-12-04)

Codex re-reviewed the remediation and found one defect, in a test and not in
behavior. `tests/test_rp11_residual_acceptance.py`,
`test_an_altered_acceptance_record_is_refused_with_its_own_digest`, mutated
`trust_model_version` to `rp11-mount-residual-trust-model/5`. That is now the value
`accept()` produces, so the mutation changed nothing, `raw == evidence.acceptance`
and the test's own `assert raw != evidence.acceptance` failed. It was the
pre-successor case that named the then-future version, left unchanged when `/5`
became current.

**Remediation (Claude).** That one case now names the superseded
`rp11-mount-residual-trust-model/4`. The record's digest field is untouched, so the
version label alone differs from the pin and the expected refusal
`mount-residual-trust-model` is the one the case was written for. No production
code, pin or digest changed, and no other test was edited.

**Same pattern elsewhere, searched.** Every other test that writes a trust-model
version, digest or record schema into a record was read against the current value
(`/5`, `458cf93e…7be1`, `rp11-mount-residual-acceptance/1`,
`rp11-activation-marker/1`, `rp11-host-pre-issue-attestation/2`):
`test_rp11_residual_acceptance.py` (the superseded-record cases at both parametrized
tests use `/1` to `/4` or a `/5` label with the `/4` digest, whose digest differs;
the schema and digest cases use `/2` and zeros), `test_rp11_activation_marker.py`
(`/2`, zeros, and the `VERSION_3` and `VERSION_4` chains) and
`test_rp11_host_attestation_contract.py` (`/1`, `/2`, `/3`, `/4`, zeros). None
mutates to the current value; no further no-op mutation was found. This was a reading
of the files, not a run.

**Not run.** The session's permission mode again held `pytest`, so there is no
result for this correction or for the rest of the tree. `git diff --check` is
recorded below. Codex reruns the tests; **re-review was pending**, and no
disposition was claimed then. Codex's reruns and disposition are §8.

### Evidence and what is not established

* `sha256sum` of the record: the digest above, computed after the last edit of it.
* `git diff --check`: clean on tracked files after the last edit.
* **Not run (in the remediation session; superseded by §8):** pytest on any module,
  the hook guards, and every check of §5. No figure, skip or failure existed for the
  remediated tree then. The tests above were written and unexecuted; a failing one
  was not yet known. Codex's first semantic run found exactly one (§8).
* Blockers retained, unchanged: `evidence-root-mount-residual-unevidenced`,
  `evidence-set-write-once-history-unproven`, `evidence-set-authorship-unauthenticated`,
  `evidence-set-content-unverified`, `evidence-set-retention-unproven`,
  `evidence-set-confirmation-uncovered`, `evidence-other-sets-unobserved`,
  `mount-residual-host-unattested`; no loader, validator, writer, disposal, recovery,
  revocation, startup or operational wiring. All gates remain closed.

## 7. Effects and next action

No migration, deployment or database effect. Rollback: delete the three added files
and revert the edits in §4 and §6; the superseded `/4` bytes are printed in §6 only
as the changed paragraphs, so a rollback of the record restores them from those and
the `/4` digest. No commit or push; no source acquisition, host contact,
provisioning, real record or identity, A-2/AUTH, SA-2, service, `run_pass_a`,
rehearsal, staging or production.

**Next (as written before §8; completed there):** run the remediated tree's tests
(the selections of §5, the hook guards and `git diff --check`) in a session that can
run them, and Codex's read-only re-review; findings return to Claude. A review
authorizes no wiring, provisioning or host act and closes no gate.

## 8. Codex R2 re-review and final disposition (2026-12-04)

**Final Codex disposition: no unresolved implementation, safety, security or
documentation finding within this inert, unwired slice. The slice is accepted as
inert and unwired only.** R1-1 (the pinned record trailing the code), R1-2 (the
second mount-table reading not bracketing the observation) and the re-review test
defect (§6) are resolved. Codex reviewed the exact observer ordering, with the second
mount-table reading as the last observation, and the scope of the successor record
`/5`, which changes only statements of implementation state. This section is
documentation only: no code, test, pin, trust model or behavior changed to write it.

**Codex's independent results on the post-remediation tree**, preceding this
documentation-only update (local, unprivileged, `TEST_DATABASE_URL` unset, temporary
trees, synthetic tables and invented facts):

| Check | Result |
|---|---|
| focused evidence-set module, run before the aggregate | **1,025 passed** in 2.73s (overlaps the next row) |
| 13-module semantic selection: the evidence-set module and every dependent RP-11 module listed in §5 (evidence root, issuance observer, issuance policy, marker storage policy, publication, recovery, activation marker, host attestation, residual acceptance, mount residual, issuance contract, publication review) | **4,729 passed** in 21.86s, 0 failed, 0 skipped |
| scope selection: static assets, filesystem layout, A-3 projection, cleanup, current approval | **691 passed** in 1.98s, 0 failed, 0 skipped |
| `.claude/hooks/test_guards.py` | all 40 cases passed (26 refused, 14 allowed) |
| `git diff --check` | clean on tracked files |
| SHA-256 of `docs/review/rp11-mount-residual-trust-model.md` | `458cf93e3fe6b1ae08d7fa4196aefc4b1605dd36b25ec335f5d68ade600c7be1`, independently matching `tools/rp11_residual_acceptance.py` |

**Preserved history.** Codex's first semantic run after R1 remediation had **4,728
passed, 1 failed**: the no-op `/5` mutation of §6 (R1 re-review), which Claude
corrected to `/4`. The 4,729-pass run above is the disposition evidence for that
defect. Claude's pre-R1 figures in §5 and the untested state recorded in §6 stand as
history and are not carried over.

**Out of scope, future review item (not a defect here).** The evidence root observer
and the issuance observer read their second mount-table reading before their final
rechecks (§6, not changed). Their late mount-table recheck ordering is an explicitly
out-of-scope item for a future review of those modules. It is not an unresolved
defect in this slice.

*Later change, 2026-12-05:* the out-of-scope item above is taken up by the
[late mount-table ordering slice](rp11-observer-late-mount-recheck-handback.md),
which gives the evidence root and issuance observers the same final ordering. This
module and its disposition are unchanged. Codex final re-review of that slice is
complete and it is accepted for its inert, unwired, ordering-only scope; see
[§6 of that handback](rp11-observer-late-mount-recheck-handback.md#6-codex-final-re-review-and-disposition-2026-12-05).
No gate is closed.

**Not exercised:** the canonical bot, web and Foundry suites; any run on
`oracle-test`; effective uid 0, a real root-owned set, the real mount table and a
real device node (§2 item 8).

**Remaining product blockers, unchanged.** Judgement blockers:
`evidence-root-mount-residual-unevidenced`, `evidence-set-write-once-history-unproven`,
`evidence-set-authorship-unauthenticated`, `evidence-set-content-unverified`,
`evidence-set-retention-unproven`, `evidence-set-confirmation-uncovered`,
`evidence-other-sets-unobserved` and `mount-residual-host-unattested`. Still absent
and not authorized: content loader, semantic validator, writer, disposal, manual
recovery and revocation procedures, identity authentication, and any issuance,
activation, publication, recovery or startup wiring. `HOST_UNATTESTED` remains.

**No gate closes.** No host contact, real approval or evidence record, evidence
content, source acquisition, provisioning, A-2/AUTH grant, SA-2 build or install,
service activation, `run_pass_a`, rehearsal, staging or production activity
occurred. No review is outstanding for this slice; this acceptance authorizes no
wiring, provisioning or host act. Uncommitted.
