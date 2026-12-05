# RP-11 activation marker publication precursor — handback

2026-11-30 · Implementer: Claude · **Codex final review: no unresolved
implementation or safety finding** (§5a) · inert and unwired · uncommitted.

**Nothing is published, activated or enforced.** The writer has run only against
fakes and temporary synthetic directories. No real candidate, marker, evidence or
publication directory exists. `mount-residual-host-unattested` still refuses every
issue, release and impact judgement. Startup and the current approval code are
unchanged. No gate closes.

## 1. Delivered

* `tools/rp11_marker_publication.py` (new). No command line, caller or startup
  hook; imported by nothing. Its module text is the contract: procedure, **lock
  contract**, deadline, outcomes, **crash points C1 to C6** and what is not solved.
* **Policy is an input with no default:** directory; lock, candidate and marker
  names; owner uid and gid; directory, file and lock modes; ancestor uids and
  sticky ancestors; writer uids; attestor and confirmer `(identity, role)`
  pairs; retention. None is chosen.
* **One lock, one invocation.** Open the directory from `/` following no link;
  lock the existing lock file (`LOCK_EX|LOCK_NB`); refuse an existing marker;
  read the candidate; take its read-back instant from the injected clock; call
  `confirm`; judge with `activation_problems`; write one private temporary file
  in one call, set and check owner and mode, `fsync`; recheck; read clocks, judge
  and check the deadline last; `renameat2(RENAME_NOREPLACE)`; `fsync` the
  directory; reopen and compare the marker; judge and check the deadline again;
  close the lock last.
* **Deadline:** 30 seconds from the marker's stated observation end, a constant.
  Wall and monotonic clocks must not go back and must agree within 1 second since
  the read-back.
* **Outcomes:** `PublicationCompleted`; `PublicationRefused` (no public marker
  from this invocation; `temp_retained` reports a possible leftover);
  `RecoveryRequired` (terminal; the public marker is never removed or replaced).
  Whether the rename happened is decided from the directory, not the exception.
  **Any other escape, or no report, must be treated as recovery required.**
* A temporary file is removed only while its name holds the inode this invocation
  created.
* Supporting changes: docstrings of the marker and attestation modules (new
  importer), the marker module's importer test, and a one-file scope declaration
  with its narrowness test. No judgement logic changed.

## 2. Choices to check

Reversible technical choices made here.

* **`confirm` is called inside the lock.** The marker states the candidate
  read-back instant, and the writer must create that instant, so the marker cannot
  exist before the read-back. The writer builds no marker or evidence. Cost: the
  lock is held for the whole confirmation, **with no time limit**, so a revoker
  following the contract cannot act until it ends.
* **30 s deadline and 1 s clock tolerance.** No measurement supports either.
* A **dedicated, pre-existing lock file**, not a lock on the directory. Lock,
  candidate and marker share **one directory**; candidate and marker share one
  mode.
* A partial write is refused, not continued. No `EINTR` is retried by this code.
* Any failure to create the temporary file, other than "it exists", reports
  `temp_retained`, even where the kernel cannot have made one.
* Interruptions, including `KeyboardInterrupt` and `SystemExit`, become
  `PublicationRefused` or `RecoveryRequired` with the original as the cause. A
  later caller must not swallow them as ordinary exceptions.
* The attestor and confirmer may be the same if the policy lists them so.
* `retention` is checked for form and **not enforced**.
* The writer repeats the protected-directory walk instead of changing the
  reviewed read-only loader, so that every call can be fault-injected.

## 3. Blockers retained

**Policy, undecided:** final directory and file names; owner uid, gid and modes;
writer identities; attestor and confirmer identities and whether they may be
equal; retention and disposal, including leftover temporary files.

**Design, open before any wiring:**

* **A reader cannot tell a completed marker from one left by `RecoveryRequired`,
  a killed writer or a late rename.** If it is otherwise valid and unexpired, a
  startup reading the marker alone would have no reason to refuse it. Recovery,
  quarantine and revocation are not designed.
* The observation-to-publication interval is **bounded inside this procedure
  only**. A stall between the last check and the rename is detected afterwards at
  best. The observation end is stated, not measured. Nothing is enforced until a
  startup requires the marker and takes the lock.
* **No reader is wired to take the same lock.** The shared lock contract binds
  future readers only.
* How this lock relates to the keeper's issue and revocation lock: no order is
  defined.
* Nothing writes the candidate; nothing collects the confirmation; evidence bytes
  are not kept (TM-8), so a confirmer still has no sound basis to record
  `held-as-of-observation`.
* Startup wiring; semantic candidate review; owner approval binding; candidate
  cleanup and retry; rehearsal contract and procedure revision
  ([marker handback §4](rp11-activation-marker-handback.md#4-open-before-any-wiring)).

## 4. Limits

* Faults are injected at the writer's own call boundary. The crash tests kill a
  child process; **no power loss or host crash was tested**, and `fsync` is
  trusted.
* File ownership refusals are tested with faked `stat` results.
* `renameat2` ran only on the local temporary filesystem, not on the target host
  or filesystem.
* ACLs, mounts, capabilities and security modules are not inspected.
* Attestor and confirmer identities are stated and compared with the policy, not
  authenticated.
* Root and the directory owner are trusted; the lock is advisory.

## 5. Verification

Claude, locally as an unprivileged user, `TEST_DATABASE_URL` unset, invented bytes
and temporary directories only; the tests read their own `/proc/self/fd`.
Interpreter
`/opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -rs -p no:cacheprovider`.

| Check | Result |
|---|---|
| `test_rp11_marker_publication.py` | **261 passed**, 0 failed, 0 skipped (also five further repeats, each 261 passed) |
| that module with `test_rp11_activation_marker.py`, `test_rp11_host_attestation_contract.py`, `test_rp11_residual_acceptance.py`, `test_rp11_issuance_policy.py`, `test_rp11_mount_residual.py`, `test_rp11_issuance_contract.py`, `test_rp11_publication_review.py` | **2,443 passed**, 0 failed, 0 skipped |
| `tests/web/test_p3_4_static_assets.py`, `test_filesystem_layout.py`, `test_rp11_a3_projection.py`, the observer's one containment test, the two scope scans in `test_rp11_cleanup.py` | **370 passed**, 0 failed, 0 skipped |
| `test_rejected_scope_absent.py`, `test_storage_claim_vocabulary.py` | **388 passed, 2 failed, 7 skipped** (`TEST_DATABASE_URL` not configured) |
| `test_route3_release_record.py` (reads the edited documents) | **346 passed, 1 failed, 3 skipped** (disposable-host-only cases) |

`git diff --check` was clean. The three failures are those the earlier slices
disclosed: local `jeepney` missing; the "nothing is saved" wording at line 90 of
the approval procedure; and
`test_the_read_only_verifications_also_run_the_whole_gate[S2.1]`. Their cause was
not investigated further and no baseline-tree run was made.

Not run: `test_rp11_current_approval.py` and the rest of
`test_rp11_issuance_observer.py` (they read the test process's real `/proc`);
the other RP-11 modules; the canonical suites; anything on `oracle-test`.

## 5a. Codex final review

Disposition: **no unresolved implementation or safety finding.**

Source review accepts:

* the protected no-follow directory walk and lock binding;
* the candidate read under the exclusive lock;
* confirmation, judgement and deadline before the no-replace rename;
* exact write, metadata and `fsync` of a private temporary file;
* directory `fsync` and public read-back;
* conservative pre- and post-publication outcomes;
* removal of the writer's own temporary file only, with the public marker
  preserved; and
* the shared lock contract for future readers.

| Codex independent run | Result |
|---|---|
| writer module | **261 passed** in 2.99s |
| eight focused modules | **2,443 passed** in 10.96s |
| static, filesystem, A-3, observer containment and two cleanup scope scans | **370 passed** in 2.05s |
| broader guards | **388 passed, 7 skipped** (expected database skips), **2 failed** (already disclosed, unrelated) in 5.73s |

The runs precede the documentation-only update that records them.

After that update Claude ran `git diff --check` (clean) and the test modules that
read the edited documents, with the two broader guard modules, locally with
`TEST_DATABASE_URL` unset and `TMPDIR` under `/dev/shm`: **1,191 passed, 3
failed, 10 skipped** in 87.25s. The failures are the three §5 names. Skips: seven
for the unconfigured database and three disposable-host-only cases. An earlier
attempt hit the local `/tmp` quota and is not counted.

**This resolves none of the §3 blockers or §4 limits.** Most prominently: a
completed marker cannot be told from one left by `RecoveryRequired` or a crash;
startup, recovery and revocation are not designed; the final check-to-rename gap
is open; no reader takes the same lock; and keeper lock ordering is undefined.

## 6. Boundaries and next action

No commit or push; no host or `oracle-test` contact; no real keeper or current
path, approval or evidence; no provisioning, source acquisition, AUTH or A-2,
SA-2 build or install, service action, activation, rehearsal, `run_pass_a`,
staging or production. No migration or data change. Rollback is removing the new
module, its test and handback and reverting the supporting edits; the earlier
uncommitted work is separate.

**Next:** no review remains open for this slice. The review accepts an inert
precursor only. Any wiring needs the §3 items decided or designed first; this
record authorizes none of it.

## 7. Update 2026-12-01 — owner decisions

* **Its lock is the keeper's issue and revocation lock.** One pre-existing lock
  file; no second lock and no lock order. This resolves the §3 blocker "how this
  lock relates to the keeper's lock".
* **The final check-to-rename scheduling gap is accepted** under the trusted-writer
  model. It is not closed; an untrusted writer, root or the directory owner can
  still ignore the advisory lock.
* A reader now exists as an unwired precursor,
  [`rp11_marker_recovery`](rp11-marker-recovery-handback.md); it takes the same
  lock exclusively, revalidates, syncs and rereads before adopting, and reports
  manual recovery for anything else. The publisher's directory, lock and read
  code moved unchanged into a shared `_Session`; its tests pass unmodified apart
  from one importer guard.
* **Unchanged blockers:** no reader is wired to startup; policy, storage, writer,
  retention and identity decisions; evidence storage; semantic candidate and
  owner-approval binding; revocation and the manual procedure.
