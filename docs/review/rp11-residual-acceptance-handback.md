# RP-11 mount residual acceptance — handback

**2026-11-30 · Claude implementation. Codex R1 found two blocking trust-model
defects, which Claude remediated (§3a). Codex final re-review of record version
`/2`: no unresolved implementation or safety finding (§3b). No gate closes and
nothing here grants authority.** Inert, unwired, uncommitted, on top of `bc278dc` and the earlier
uncommitted slices, which are preserved.

## 1. Owner decision

Given to Claude by the owner, 2026-11-30: accept option 1 of the
[mount residual handback §5](rp11-mount-residual-handback.md#5-decision-needed).
A residual finding may be accepted only when it is `unsupported`, under an
explicit, reviewed, written trust-model record; **every `open` finding is an
unconditional stop**. No real host fact is to be assumed or asserted.

The decision is a policy direction. It does not accept this implementation or the
trust-model text, and it grants no operational authority.

## 2. Delivered

* [Trust-model record](rp11-mount-residual-trust-model.md),
  now `rp11-mount-residual-trust-model/2` (§3a): assumptions TM-1 to TM-8 (who may mount,
  enter namespaces or export; `ubuntu` and `sudo` as root-equivalent; other
  routes to privilege; service identities; privileged services; unprivileged user
  namespaces; collector position; timing and quiescence; retained evidence) and
  the nine limitations it accepts.
* `tools/rp11_residual_acceptance.py`: pure. Pins that file's SHA-256 and writes
  the accepted limitations out literally. Re-reads the snapshot bytes against the
  exact table and attempt, recomputes the findings, and builds a canonical
  acceptance record (model version and digest, snapshot digest, attempt,
  collection and acceptance instants, each accepted limitation). On judgement the
  record is rebuilt and compared whole.
* `tools/rp11_issuance_policy.py`:
  * `MountResidualEvidence` is now four byte or digest fields. `verifier`,
    `verified_utc`, `mounts` and `cleared` are gone, so there is no clearance for
    a caller to state.
  * The policy has the evidence re-read and recomputed (an import inside the
    judgement, since the acceptance module imports the policy).
  * Acceptance after the lock is `mount-residual-stale`.
  * `impact_problems` takes a new required `attempt`.
  * `HOST_UNATTESTED` adds `mount-residual-host-unattested` to every issue,
    release and impact judgement.
* `tools/rp11_mount_residual.py`: `residual_evidence` removed; docstring.
* Tests: new `tests/test_rp11_residual_acceptance.py`; the policy, collector and
  observer tests moved to byte evidence; one-file scope declaration with its
  narrowness test.

**The gate is closed in code as well as procedurally.** The policy tests lift
`HOST_UNATTESTED` in one autouse fixture so the other judgements stay visible;
three tests restore it and show that consistent, accepted facts still refuse.

## 3. Behaviour changes to check

* The residual judgement now reads the whole snapshot, so an id-mapped, overlay
  or FUSE mount **anywhere** stops, where the table judgement alone passes it.
* The table-only policy tests now drop `mount-residual-*` codes from what they
  compare; the residual codes are tested separately.
* Refusals changed names: `mount-residual-refused:<reason>`,
  `-unaccepted:<residual>`, `-acceptance`, `-acceptance-time`, `-trust-model`.
  `-other-table` and the old `-evidence` shape checks are replaced by these.

## 3a. Codex R1 and its remediation

Codex independent review R1 reported two blocking defects in version 1 of the
record.

| Finding | Remediation in `rp11-mount-residual-trust-model/2` |
|---|---|
| **R1-1.** TM-2's list omitted `CAP_SETFCAP`, which can place arbitrary file capabilities on an owned executable and so give the prohibited ones | The list of prohibited names is replaced: no identity outside TM-1 holds **any** capability in the initial user namespace except `CAP_NET_BIND_SERVICE`, including capabilities a later kernel adds. `CAP_SETFCAP` is named with its reason. The helper sentence now also covers gaining a prohibited capability |
| **R1-2.** TM-1 reserved entering any other mount namespace, but TM-5 permits user namespaces in which a process can do that | TM-1 reserves mounting and entering only for a defined **protected mount namespace**: owned by the initial user namespace, or by another that gives more access to a protected object than exists outside it. TM-5 now states that a process with the capabilities may mount in and enter a namespace of an unprivileged user namespace, and what is relied on when it does |

Claude changes found while making R1-2 consistent:

* TM-2 had the same contradiction (it forbade `CAP_SYS_ADMIN` without naming a
  user namespace). It is now scoped to the initial user namespace and leaves the
  rest to TM-5.
* TM-5 now also relies on mounts there not changing what a protected namespace
  shows. This is unverified kernel behaviour, like the rest of TM-5.
* §4: `future-mounts-not-observable` now also cites TM-5, since TM-1 no longer
  covers mounts in those namespaces. The accepted codes are unchanged.

The pin is now version `/2`,
`fdbdf5c7d97ba0b435b6c2d2b22ff4ae246846ba2cc5a64410bd940f7445b59a`.
`tools/rp11_residual_acceptance.py` changed in those two constants only. No
judgement logic changed. Records made under version 1 are refused
(`mount-residual-trust-model`); none is known to be retained, since nothing saves
them. Three tests were added to `tests/test_rp11_residual_acceptance.py` (TM-2
completeness, TM-1/TM-5 agreement, refusal of a version 1 record); all three
failed against version 1 before the record was edited (3 failed, 68 passed). The
"other version" case there moved from `/2` to `/3`. The two text tests hold the
wording; they do not show that it is correct about any kernel or host.

**For the reviewer and owner.** Naming the one tolerated capability, rather than
adding `CAP_SETFCAP` to the list, is Claude's choice: the old list also left out
others (for example `CAP_SETPCAP`, `CAP_SYS_BOOT`, `CAP_BPF`). It is stricter and
fails closed. From general knowledge, **not observed on any host**, stock Ubuntu
daemons running as non-root identities may hold other capabilities (network and
time services, for example). Where they do, TM-2 is not met. Tolerating them
would be a further reviewed version and a risk acceptance for the owner; none is
made here.

## 3b. Codex final re-review

Codex re-reviewed the remediated slice (record version `/2`), as relayed to
Claude on 2026-11-30. **Final disposition: no unresolved implementation or safety
finding.**

Source review accepted:

* **R1-1:** TM-2's capability rule as a fail-closed exception (only
  `CAP_NET_BIND_SERVICE` tolerated);
* **R1-2:** the protected-mount-namespace definition and its alignment with TM-5.

**The hard host-unattested stop remains**
(`mount-residual-host-unattested`).

Codex's independent runs:

| Check | Result |
|---|---|
| the five focused modules (§5) | **954 passed**, 4.40s |
| `tests/test_rejected_scope_absent.py`, `tests/test_storage_claim_vocabulary.py` | **385 passed, 7 skipped** (expected, database), **2 failed**, 5.96s |

Both failures are unrelated and already disclosed: the missing local `jeepney`,
and the "nothing is saved" wording at line 90 of the
[approval procedure](../operations/rp11-current-approval-procedure.md).
`git diff --check` was clean before these runs. They precede the
documentation-only update that records them.

The disposition does not show that any host meets TM-1 to TM-8, or verify the
kernel behaviour TM-5 states. The limits of §4 stand. The trust-model file is
unchanged, so its pin is too.

## 4. Limits and choices to check

* **The trust-model text is Claude's draft**, reviewed by Codex (§3b). TM-5
  states kernel behaviour that has not been verified, and TM-2's group list may
  be incomplete (its capability rule is by exception, §3a). It treats all of TM-1
  as trusted outright.
* The pin identifies the record; it does not show that anyone reviewed it, and
  the code does not check review status. The review of version `/2` is recorded
  in §3b only. Any later change to the record changes the pin, normally with a new
  version.
* **The acceptance record names no person.** It is derived: it shows what was
  accepted and under what, not who decided. Whether the attending owner must see
  or approve it per issue is not decided.
* Nothing saves or protects the bytes; TM-8's location, writer and retention are
  undecided. The record's digest is not part of the approval or current record.
* A fabricated snapshot with nothing adverse in it is accepted as
  `unsupported`. The attempt remains the issuer's statement.
* No age limit on an impact snapshot (TM-7). Quiescence and reboot are not
  detected.
* The rehearsal case `layout-observed` still names
  `mount-residuals-cleared-for-this-table-in-this-attempt`. That wording predates
  the decision and cannot truthfully be held; the contract version was not
  changed. It needs rewording with the attestation design. **Later change:**
  reworded in `rp11-issuance-rehearsal/2`
  ([attestation contract handback](rp11-host-attestation-contract-handback.md)).
* On a real host some findings are likely to be `open`
  ([earlier limits](rp11-mount-residual-handback.md#4-limits-and-choices-to-check));
  not observed. The decision does not help those.

## 5. Verification

**After the R1 remediation** (current tree; same interpreter, unprivileged,
`TEST_DATABASE_URL` unset, no host and no database):

| Check | Result |
|---|---|
| `tests/test_rp11_residual_acceptance.py`, `test_rp11_issuance_policy.py`, `test_rp11_mount_residual.py`, `test_rp11_issuance_contract.py`, `test_rp11_publication_review.py` | **954 passed**, 0 failed, 0 skipped |
| `tests/test_storage_claim_vocabulary.py` (documents changed) | **364 passed, 1 failed**: the already disclosed approval-procedure "nothing is saved" line, in a file this remediation did not edit |

`test_rp11_issuance_observer.py` and `test_rp11_current_approval.py` were left out
on purpose: they read the test process's own real `/proc`, which this
remediation's instruction excluded. Neither imports a changed file's logic. The
broader selections below were **not rerun**; their figures describe the tree
before R1. Codex has since run the second selection on the remediated tree (§3b);
the 4,087 selection was not rerun.

**Before R1.** Claude, locally as an unprivileged user, `TEST_DATABASE_URL` unset, invented
bytes and synthetic trees only. Interpreter
`/opt/freedom-blades/runtime/venv-web/bin/python`.

| Check | Result |
|---|---|
| [previous first selection](rp11-prerehearsal-contract-handback.md#6-commands) plus `tests/test_rp11_mount_residual.py` and `tests/test_rp11_residual_acceptance.py` | **4,087 passed, 1 skipped** (`test_systemd_unit_control.py:1137`, no root-owned `env`), 0 failed |
| previous second selection (`test_rejected_scope_absent.py`, `test_storage_claim_vocabulary.py`) | **385 passed, 2 failed, 7 skipped** (database not configured) |

The two failures are those earlier slices disclosed:
`test_the_public_import_graph_reaches_no_rejected_module` (local `jeepney`
missing) and the vocabulary test on the approval procedure's "nothing is saved"
line. Neither was investigated further. The wider Route 3 S2.1 failure recorded
in the previous handback is outside these selections and was not rerun. These are
focused runs, not the canonical suites. Nothing ran on `oracle-test`.
`git diff --check`: see §6.

## 6. Boundaries and next action

No commit, push, CLI, caller, `oracle-test` or host contact, real `/proc` read,
observation, provisioning, source acquisition, approval record, A-2 or AUTH
grant, SA-2 build or install, service action, `run_pass_a`, rehearsal, staging or
production access. No deployment, migration or recovery effect. The v40 pins were
not recomputed; no file under `tools/phase_5_0_evidence/` was edited.
`git diff --check` was clean after the last edit; it does not cover untracked
files.

**Still required, and not designed:** a real-host attestation of TM-1 to TM-8,
with its own authority. **The operational gate stays closed.**

**Next:** no review finding is open for this slice (§3b). The attestation design,
the `layout-observed` rewording (§4) and the items §4 leaves undecided remain
open; none is started or authorized by this record.
