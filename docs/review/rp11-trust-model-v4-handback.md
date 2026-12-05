# RP-11 mount residual trust model version 4 — handback

2026-12-03 · Implementer: Claude · **Codex R1 remediated (§6); re-review complete
with no unresolved finding within this slice (§7).** Inert and unwired · uncommitted.

**Superseded 2026-12-04 by `rp11-mount-residual-trust-model/5`** (SHA-256
`458cf93e3fe6b1ae08d7fa4196aefc4b1605dd36b25ec335f5d68ade600c7be1`), which corrects
only this record's statements of what is observed or judged once the evidence set
observer existed; `/4` is refused. What follows describes `/4` as it was reviewed,
including its digest `1cd5191f…7ad3` and its statement that no set object is
observed or judged. See the
[evidence set observer handback §6](rp11-evidence-set-observer-handback.md#6-codex-r1-and-remediation-2026-12-04).

**Selected policy only. Nothing was observed, attested, provisioned, written or
contacted.** `oracle-test` was not used. No gate closes.

## 1. Behavior delivered

Owner decision accepted 2026-12-03: the successor
`rp11-mount-residual-trust-model/4`.

| Change | Where |
|---|---|
| §2 protects, additionally, `/var/lib/fb-rp11-activation-evidence` and its chain, every set directory and every set file; it says they are selected and not observed, and that no residual finding, acceptance or §4 limitation covers them | [record](rp11-mount-residual-trust-model.md) |
| TM-8: root and each `<activation id>.<attempt id>` directory `root:root` `0700` with no POSIX access or default ACL (R1-1, §6); exactly the 17 files of `SET_FILES`; each a regular `root:root` `0400` file, no POSIX ACL, one hard link; write-once by the selected procedure (private staging, sync, no-replace naming), **no filesystem attribute**; uid 0 writing, which is not approval; 90-day retention, holds, no disposal. "Location, writer and retention not decided" is removed | record |
| TM-8 still says no writer exists and nothing saves bytes; keeps the confirmation and activation-marker sentences; adds that **no confirmation covers a named set directory or its files**, and that TM-3's "at most read" does not let others read evidence | record |
| §6: "no storage is defined" becomes "storage is selected, not provisioned" | record |
| TM-1 to TM-7, §4 (table and blind spots) and §5: byte-identical to version 3, held by section digests in a test | `tests/test_rp11_residual_acceptance.py` |
| Version and SHA-256 re-pinned: `1cd5191fbbd0c129ac671f74e9ea7b6fa16fa20464f339a92ed7160cf0757ad3`. Pre-issue record, marker, publisher, reconciliation reader and storage-policy judgements inherit the one pin | `tools/rp11_residual_acceptance.py` |
| `evidence-root-mount-protection-missing` replaced by `evidence-root-mount-residual-unevidenced` and `evidence-set-objects-unobserved`; `mount-residual-host-unattested` stays. The judge still never returns empty | `tools/rp11_evidence_root.py` |
| Docstrings only | `rp11_marker_storage_policy.py`, `rp11_activation_marker.py`, `rp11_host_attestation_contract.py` |

**Why two blockers.** The old one covered two things: the record did not protect
the root, and no residual evidence was collected or accepted for it. Version 4
answers only the first. The collector's `SUBJECTS` are unchanged.

**No record schema version changed**: no shape changed. The model pin refuses
version 3. No migration exists or is needed; no real record exists.

## 2. Tests added or changed

* Version 3 refused at residual acceptance, the issuance judgement, the pre-issue
  record, the activation marker, publication, reconciliation (marker left in place,
  untouched) and both storage-policy judgements. Chains are refused at each of three
  depths. Controls restore the old pin and show the full version 3 chain passes the
  marker, publication and set judgements, so the pin is the only difference.
* TM-8 file names equal `SET_FILES` exactly; path, modes, uid and retention are held
  to the policy constants; the object, write-once and no-observation wording is held.
* Protected objects; unchanged sections; `SUBJECTS` unchanged and apart from the
  evidence root; clean evidence-root facts leave exactly the three blockers.

## 3. Verification

Figures are from the post-R1 tree. Local, unprivileged, `TEST_DATABASE_URL` unset, invented bytes and temporary trees.
Interpreter `/opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -p
no:cacheprovider`, with a bounded `--basetemp` under `/tmp`, removed afterwards.

| Check | Result |
|---|---|
| 12 modules: evidence root, issuance observer, issuance policy, marker storage policy, publication, recovery, activation marker, host attestation, residual acceptance, mount residual, issuance contract, publication review | **3,678 passed**, 0 failed, 0 skipped |
| static assets, filesystem layout, A-3 projection, cleanup, current approval | **690 passed** |
| entry, entry artifact, Pass A expectations, inputs, plan, preflight, SA-2 review, systemd unit control, snapshot parser | **1,395 passed, 2 skipped** (needs real root; no root-owned `env` executable) |
| rejected scope, storage vocabulary, Route 3 release record, static assets, filesystem layout | **873 passed, 10 skipped, 3 failed** (unconfigured database and disposable-host-only skips) |
| `python3 .claude/hooks/test_guards.py` | all 40 cases passed |
| `git diff --check` | clean (tracked files) |

The three failures are the ones earlier slices disclosed, with the same causes seen
here and not compared with a baseline tree:
`test_the_public_import_graph_reaches_no_rejected_module` (local `jeepney` missing);
`test_operator_documentation_only_quotes_the_old_claim` for
`docs/operations/rp11-current-approval-procedure.md` line 90; and
`test_the_read_only_verifications_also_run_the_whole_gate[S2.1]` (local `libc6`
package drift). That row is therefore not green.

The rows overlap. Not run: the canonical bot, web and Foundry suites; anything on
`oracle-test`.

## 4. For review

1. **ACL clause scope:** raised here as an open question; decided by Codex R1-1
   and remediated (§6).
2. **Pre-confirmation copies.** The selected order keeps snapshot and acceptance
   under the evidence root before the named set exists, and the policy names no
   object for them there. TM-8's retained first sentence (`0400` in `0700`) states
   them; the set file clauses do not, §2 does not name a staging object, and no
   confirmation covers the named set. A later writer and attestation design must
   settle this. It is not settled here.
3. **Wider reach of unchanged words.** *Protected object* in TM-1, TM-2, TM-3, TM-5
   and TM-7 now includes the evidence objects, so those assumptions claim more of a
   host than before, with identical text.
4. **§4 reach.** An acceptance under version 4 accepts limitations only of findings
   over the unchanged subjects. That is stated in §2; no code can express an
   evidence-root acceptance.
5. Only the ACL requirement on the evidence root has a judge and an observer, both
   unwired. TM-8's requirements on set directories and set files have **neither**.

## 5. Boundaries, effects and next action

Pure, inert and unwired: no observer extension, writer, loader, disposal, recovery
procedure, revocation, startup or operational composition. No commit or push; no
source acquisition, host contact, provisioning, real approval or identity, A-2/AUTH,
SA-2, service, `run_pass_a`, rehearsal, staging or production. No deployment or
database effect. Rollback: revert this slice's edits in the files of §1, their tests
and the current-state documents, and delete this file; the tree was already
uncommitted, so the version 3 pin is
`dc914c1b3033d9ebb04148be28a00d771647c4447a0af6c6eb315be0ce8f823d`.

**Still blockers:** `evidence-root-mount-residual-unevidenced`,
`evidence-set-objects-unobserved`, `mount-residual-host-unattested`, and no writer,
loader, recovery or startup wiring. All gates remain.

**Next (as first submitted; completed, see §6 and §7):** Codex's read-only review of
this slice.

## 6. Codex R1 and remediation (2026-12-03)

Codex's independent read-only review returned one finding.

| Finding | Remediation |
|---|---|
| **R1-1 (important, security policy).** TM-8 required no POSIX ACL only of the 17 set files. A `0700` mode does not stop an access or default ACL on the evidence root or a set directory from admitting another identity, against the owner-accepted owner/mode/ACL policy and TM-8's statement that only trusted principals read or write retained evidence. The unwired root observer's refusal is no substitute, and set directories are unobserved | TM-8 requires **no POSIX access or default ACL** on the evidence root and on every set directory; set files keep no POSIX ACL, regular file and exactly one hard link. No hard-link count is stated for a directory. The introduction says what is judged: an ACL on the root only; nothing on a set object. A header note records the correction. `rp11_marker_storage_policy.py` docstring aligned |

Unchanged: owner, mode, type and file link-count rules, write-once wording, TM-1 to
TM-7, §2, §4 to §6, every blocker including `mount-residual-host-unattested`, and
every boundary of §5. No judgement logic changed.

**Pin.** The version stays `/4`, since no `/4` record was accepted. New SHA-256
`1cd5191fbbd0c129ac671f74e9ea7b6fa16fa20464f339a92ed7160cf0757ad3`; the reviewed
`/4` bytes were `50ece9d0b7fa04759f64cae53ddd0ad8854b7a2b24f831fd3519cd35f8b3140c`,
and an acceptance naming that digest is now refused by test.

**Tests.** `test_rp11_marker_storage_policy.py` pins the root and set directory
bullets whole, the absence of a directory link count and the judged/unjudged
statement. `test_rp11_residual_acceptance.py` adds the superseded `/4` digest case
(the one added test). Results are in §3.

**At remediation:** no Codex final disposition was claimed and the re-review was
outstanding; it is recorded in §7.

## 7. Codex R1 re-review and final disposition

2026-12-03. Facts as supplied by Codex; not re-observed by the recorder.

**Final disposition: no unresolved implementation, safety, or documentation finding
within the inert, unwired trust-model `/4` slice.**

Codex's independent evidence on the post-R1 tree, preceding this documentation-only
update: local, unprivileged, `TEST_DATABASE_URL` unset.

| Check | Result |
|---|---|
| Post-R1 12-module semantic selection | **3,678 passed** in 20.51s, 0 failed, 0 skipped |
| Scope selection: static assets, filesystem layout, A-3 projection, cleanup, current approval | **690 passed** in 2.06s |
| `.claude/hooks/test_guards.py` | all 40 cases passed |
| `git diff --check` | clean |
| SHA-256 `1cd5191fbbd0c129ac671f74e9ea7b6fa16fa20464f339a92ed7160cf0757ad3` | independently verified; exactly matches `tools/rp11_residual_acceptance.py` |
| Broader guards, independently rerun | **873 passed, 10 skipped, 3 failed** in 91.27s |

The three failures are the disclosed unrelated local conditions: missing `jeepney`
import; `docs/operations/rp11-current-approval-procedure.md` line 90 wording; Route 3
S2.1 local `libc6`/package drift causing the mutation-log assertion. That row is not
green, and no baseline comparison is claimed.

Codex's initial semantic run, before remediation, was 3,677 passed; its finding R1-1
(the ACL security policy) is recorded in §6. No canonical suite and no host was used.

**Blockers retained:** `evidence-root-mount-residual-unevidenced`,
`evidence-set-objects-unobserved`, `mount-residual-host-unattested`, and absent
writer, loader, recovery and startup wiring. The disposition covers this slice only:
it closes no gate and claims no operational readiness. All operational gates remain
closed, and every forbidden action of §5 remains not performed.
