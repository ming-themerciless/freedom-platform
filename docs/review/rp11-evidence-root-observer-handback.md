# RP-11 evidence root observer and containment judgement — handback

2026-12-03 · Implementer: Claude · **Codex R1 remediated; re-review complete
with no unresolved finding within this inert slice (§8). No gate acceptance is claimed.** Inert and unwired · uncommitted.

*Later change, 2026-12-03:* the [trust-model version 4 slice](rp11-trust-model-v4-handback.md)
supersedes this record's statements that the pinned trust model does not protect the
evidence root, and replaces `evidence-root-mount-protection-missing` with two
blockers. The rest, and the review disposition for the bytes reviewed then, stand as
recorded; that review did not cover version 4.

*Later change, 2026-12-04:* the [evidence set observer slice](rp11-evidence-set-observer-handback.md)
adds an unwired observer and judge of one selected set, which is now this module's
one importer. The root-only judgement is unchanged.

*Later change, 2026-12-05:* the [late mount-table ordering slice](rp11-observer-late-mount-recheck-handback.md)
moves the second table reading after the directory recheck, as the last observation.
Statements below that the table is read "before the first directory is opened and
once after the last" and that the directories are rechecked "last" describe the
earlier order; the slice supersedes them. Codex final re-review of it is complete
and the slice is accepted for its inert, unwired, ordering-only scope; see
[§6 of that handback](rp11-observer-late-mount-recheck-handback.md#6-codex-final-re-review-and-disposition-2026-12-05).
No gate is closed.

**Nothing is provisioned, written, published or contacted.** The selected
`/var/lib/fb-rp11-activation-evidence` was not opened and no real mount table was
given to the new observer. `oracle-test` was not used. No gate closes.

## 1. Behavior delivered

New module `tools/rp11_evidence_root.py`; nothing imports it.

* `observe_evidence_root(evidence_root=…, mount_table=…)`, no defaults. It reads
  the complete mount table, walks `/`, each ancestor and the root (relative,
  no-follow opens, descriptors held), reads the table again and requires identical
  bytes, then rechecks every directory by descriptor and name. Facts per
  directory: type and mode, owner, group, device, inode, POSIX ACL presence from
  attribute **names**. The root is compared by all metadata, ancestors by identity,
  type, mode and owner. Anything missing, linked, wrong-typed, inaccessible,
  unlistable, unparsable, oversize or seen to change refuses with no partial result.
* **No evidence content:** nothing is listed, and nothing below the root is looked
  up, opened or read.
* `evidence_root_problems(facts)`, pure, against the one selected path
  (`EVIDENCE_ROOT` of the storage policy; not a parameter). First the shape: exactly
  one fact per step of the chain, in order from `/`, the count checked before any
  element is examined; otherwise only `evidence-root-facts-not-chain` and the
  blockers, with nothing judged (§7). Then: all directories, ACL-free, no repeated
  object; root `root:root` `0700` without special
  bits; ancestors uid 0, not group- or world-writable, no sticky exception; the
  issuance policy's existing mount judgements on the chain and subtree (aliases,
  stacked or shadowed, `idmapped`, filesystem type outside `ext4`/`xfs`, device
  mismatch, absent or inconsistent table); and **any mount at or inside the root**.
* **Never empty.** `BLOCKERS` is always appended:
  `evidence-root-mount-protection-missing` and `mount-residual-host-unattested`.

## 2. Choices to check

* Any mount at or inside the root is refused, mirroring C-6 for the keeper and
  bundle root. The storage selections do not say this; it is the conservative,
  reversible reading.
* One new module holds both the I/O and the pure judge. It reuses the issuance
  observer's private walk, mount table and recheck helpers and the policy's private
  mount judgement, so that there is no second implementation.
* The root is not listed, so aliases are judged from the chain's `(dev, ino)` and
  the mount table only. Other protected directories are not observed here.
* The root selection is applied to the judge, not to the observer, which takes a
  path so that synthetic trees can be read.

## 3. Blockers and limits retained

* **The pinned trust model does not protect the evidence root.** Its bytes and pin
  are unchanged (a test holds the pin and that the root is not named). No residual
  evidence covers the path; `MOUNT_RESIDUALS` are neither established nor accepted
  for it. Closing this needs a new reviewed record version and pin, not done here.
* `HOST_UNATTESTED` is unchanged and also appended here.
* **Not observed:** set directories and set files, their owner, modes (`0700`,
  `0400`), ACLs and link counts. A future writer, loader or recovery needs that too.
* The storage policy handback's "no observer covers the evidence root" is superseded
  only for the root and its ancestors, by this unwired precursor (re-review
  complete, §8). Trust-model protection and set directory and file observation remain
  blockers.
  **Writer, loader, recovery and startup wiring remain absent and not authorized.**
* On a host meeting the selection only root can open the root. No effective uid is
  read. Not tried as root, against a real root-owned tree or a real mount table.
* Not an atomic snapshot: a change made and undone between examinations, or after
  the last, is not seen. Mounts are the reading process's namespace. Capabilities,
  security modules, file attributes and non-POSIX ACLs are not looked at.

## 4. Files changed

* Added: `tools/rp11_evidence_root.py`, `tests/test_rp11_evidence_root.py`, this file.
* `tools/rp11_issuance_observer.py`: one added refusal subject `evidence-root`;
  importer sentence. No behavior of its two observations changed.
* Importer docstring sentences only: `tools/rp11_issuance_policy.py`,
  `rp11_marker_storage_policy.py`, `rp11_activation_marker.py`.
* Narrow guards: the importer lists in `tests/test_rp11_issuance_observer.py`,
  `test_rp11_issuance_policy.py` and `test_rp11_marker_storage_policy.py` each admit
  exactly the new module (two tests renamed to match);
  `tests/web/test_p3_4_static_assets.py` gains a one-file allowlist and its
  narrowness test.
* Current-state documents: implementation plan §20, active delivery plan, status,
  handover, change log. §20 and the active delivery plan still said the storage
  policy re-review was pending; both now record its completed disposition.

## 5. Verification

Figures are for the tree after the R1 remediation (§7). Local, unprivileged, `TEST_DATABASE_URL` unset, synthetic trees, tables and facts.
Interpreter `/opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -p no:cacheprovider`.

| Check | Result |
|---|---|
| `test_rp11_evidence_root.py` | **200 passed**, 0 skipped |
| it with issuance observer, issuance policy, marker storage policy, publication, recovery, activation marker, host attestation, residual acceptance, mount residual, issuance contract, publication review | **3,648 passed**, 0 failed, 0 skipped |
| static assets, filesystem layout, A-3 projection, cleanup, current approval | **690 passed** |
| entry, entry artifact, Pass A expectations, inputs, plan, preflight, SA-2 review, systemd unit control, snapshot parser | **1,395 passed, 2 skipped** (needs real root; no root-owned `env` executable) |
| broader guards: rejected scope, storage vocabulary, Route 3 release record, static assets, filesystem layout | **873 passed, 10 skipped, 3 failed** |
| `python3 .claude/hooks/test_guards.py` | all 40 cases passed |

The rows overlap. The three failures are the ones earlier slices disclosed; they
were not compared with a baseline tree here: local `jeepney` missing
(`test_the_public_import_graph_reaches_no_rejected_module`); the "nothing is saved"
wording at `docs/operations/rp11-current-approval-procedure.md` line 90; and
`test_the_read_only_verifications_also_run_the_whole_gate[S2.1]` (earlier recorded
as local `libc6` drift). The 10 skips are the unconfigured database and
disposable-host-only cases. `tests/test_fixtures.py` was tried once and does not
import locally (`discord` missing); it is not counted. An earlier run of the new
module skipped its 2 real-ACL cases because the test named a uid unmapped in this
sandbox; the test now names its own uid and both pass. Not run: the canonical
suites, anything on `oracle-test`.

## 6. Effects and next action

No migration, deployment or recovery effect. Rollback: remove the three added files
and revert the edits in §4. No commit or push.

**Next:** no review is outstanding for this slice (§8). A review authorizes no wiring, provisioning or host act and closes no gate.

## 7. Codex R1 and remediation (2026-12-03)

Two findings, both important, as relayed in the remediation assignment.

| Finding | Remediation |
|---|---|
| **R1-1 (fail-closed).** `evidence_root_problems` accepted an identical duplicate `DirectoryFacts` and any order while claiming the facts are exactly the chain, so the `directories` tuple was unbounded | One shape check precedes all judgement: exact types, then the count against the selected chain **before any element is examined**, then each path equal to its chain step in order. Missing, repeated, extra, substituted or reordered facts give only `evidence-root-facts-not-chain` plus `BLOCKERS`; no path is echoed and neither the chain nor the mount judgement runs. The now unreachable `evidence-root-unexpected-fact`, `conflicting:` and `unobserved:` results are removed from this module. `BLOCKERS` is still always appended |
| **R1-2 (documentation).** Implementation plan §20, the active delivery plan and status kept "no observer covers the evidence root" with no local supersession | The sentence is marked there, and in the handover, as recorded 2026-12-02 and superseded **for the root and ancestors only** by this unwired precursor. Trust-model protection (`evidence-root-mount-protection-missing`) and set directory and file observation stay blockers. The dated storage policy handback is not rewritten |

Regression tests added: an identical duplicate of each fact (adjacent and
appended), every other ordering of the four facts, each missing fact, same-count
substitutions, conflicting and stray extras without name echo, empty and
10,000-element tuples, and proof that no semantic judge runs on a wrong shape. Run
against the unfixed module, the revised test file gave **54 failed, 146 passed**.

Not changed: the observer, the mount table tuple's size (the observer bounds the
table it reads; the pure judge takes the tuple as stated), the pinned trust model
and its pin.

## 8. Codex R1 re-review and final disposition

Recorded 2026-12-03 from the results supplied to the implementer.

**Final disposition: no unresolved implementation, safety or documentation finding
within this inert, unwired slice.**

Codex's independent runs on the post-R1 tree, preceding this documentation-only
update: local, unprivileged, `TEST_DATABASE_URL` unset.

| Check (Codex) | Result |
|---|---|
| expanded 12-module semantic selection | **3,648 passed** in 19.68s |
| scope selection | **690 passed** in 2.09s |
| `.claude/hooks/test_guards.py` | all 40 passed |
| `git diff --check` | clean |
| documentation-sensitive rejected-scope and storage-vocabulary selection | **391 passed, 7 skipped, 2 failed** in 6.00s |

The two failures are exactly the disclosed unrelated ones: local `jeepney` missing,
and the approval procedure's line 90 wording.

Codex did **not** independently rerun the Route 3 broad guard. The broader **873
passed, 10 skipped, 3 failed** in §5 is Claude's run and is not independent evidence.

**Retained blockers:** trust-model protection of the evidence root is missing
(`evidence-root-mount-protection-missing`); set directories and set files are
unobserved; `HOST_UNATTESTED` remains; there is no writer, loader, recovery or
startup wiring. The pinned trust model and its pin are unchanged. All gates remain,
no host was contacted and the work is uncommitted.
