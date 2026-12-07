# RP-11 held-lock evidence publication — contract for the next inert slice

2026-12-06 · Author: Claude · Baseline: clean `4d390c9` (the accepted writer slice is in it)
· **Contract only. No code, test, trust-model byte, pin or operational document was
changed.** Revision R1 (2026-12-06, documentation only) remediated Codex R1-1 (outcome
adapter), R1-2 (callback subject type) and R1-3 (retry authority). Revision R2
(2026-12-06, documentation only) remediates Codex R2-1 (one exact implementation of the
four public types, §7), R2-2 (the closed reason and stage vocabularies, with the
publisher's reasons enumerated and drift-tested, §7.4) and R2-3 (which calls are guarded
and which keep the base publisher's own ending, §5.1.1). Revision R3 (2026-12-06,
documentation only) remediates Codex R3: rules 1 to 4 derived `set_state` "from writer",
which for a refused writer is `staging-retained` (and could pair `none` with
`may-exist`), both of which `EvidencePublicationRecoveryRequired` rejects, so test 15
was unsatisfiable. One conservative terminal normalization is pinned (§5.2): a terminal
error reports `staging-retained` as `uncertain` and `none` beside `may-exist` as
`uncertain`. Awaiting Codex read-only re-review. Nothing operational is authorized or was done: no host contact,
real root, record or identity, source acquisition, provisioning, A-2/AUTH, SA-2 build or
install, service activation, `run_pass_a`, rehearsal, staging or production.

This is a security and data-integrity prerequisite, not a proof package. It settles
one question: **how the already reviewed parts are composed under one keeper lock**,
so that the next slice can be written without choosing anything of consequence.
Authority for the order is `rp11_marker_storage_policy` ("Order a later writer is to
follow") and the 30-second window there; this document adds no rule to either.

## 1. The decision

One new inert, unwired module, `tools/rp11_evidence_publication.py`, with **one**
public function and **four** public types (`ApprovalSubject`,
`EvidencePublicationCompleted`, `EvidencePublicationRefused`,
`EvidencePublicationRecoveryRequired`; §7). It is the **first and only caller** of the
writer, the pre-publication review, the evidence-root observer and
`publication_policy_values`, none of which has a caller today.

* **The publisher stays the sole owner of the lock.** The new module defines a
  private subclass of `rp11_marker_publication._Publication`, built only from
  `PublicationPolicy(**publication_policy_values(actors))`. It takes, checks and
  releases the lock through the publisher's own `_take_lock` and `_close_all`; no
  other code opens `.lock`. **No second lock, no lock order, no unlock before the
  last close.** There is no `LOCK_UN`: the lock is released by closing its descriptor,
  last (§5.4).
* **The publisher gains two private no-op hooks and nothing else**:
  `_on_locked(temp_nonce)` after `_require_no_marker()`, given the already checked
  first draw so that step 3 can refuse an equal acquisition id
  (`acquisition-refused`) before gate #1 or any mutation, and `_on_judged(read_back, confirmation,
  observed_to)` after the first judgement and the parse of `observed_to_utc`, both
  called from `_publish`. `publish_activation_marker` never overrides them, so its
  behavior, order, errors and bytes are unchanged. No new import, no parameter, no
  phase split. **Everything else is in the new module's subclass**, which overrides the
  two hooks and `_close_all` (to record, then return the base's result unchanged), and
  wraps `run()` from outside (§5.1). `run`, `_fail` and `_publish` of the base are not
  edited.
* **No selection by any caller.** The public function has no parameter for a policy,
  directory, path, file name, owner, mode, uid, syscall layer, root or relaxation.
  The writer and the loader already read their constants from the policy; tests
  replace module globals, as the writer's tests do, never an argument. The syscall
  layer is the publisher module's attribute `Syscalls`, looked up at call time.

```text
publish_activation_with_evidence(
    *, request: PublicationRequest, actors: ActorAllowlists,
    confirm: Callable[[CandidateReadBack], Confirmation],
    approve: Callable[[ApprovalSubject], bytes],
    clock: Callable[[], datetime], monotonic: Callable[[], float],
    nonce: Callable[[], str],
) -> EvidencePublicationCompleted
```

`request` is the publisher's unchanged `PublicationRequest`; `actors` the unchanged
`ActorAllowlists`; `confirm`, `clock`, `monotonic` and `nonce` are the publisher's,
with its semantics; `approve` is new and is **trusted code like `confirm`** (§3). All
seven are keyword-only and have no default. `type(request) is PublicationRequest`
and `type(actors) is ActorAllowlists` are required, and each callback must be
`callable`; anything else is `EvidencePublicationRefused` (`request`) before any
system call. A `PolicyRefused` from `publication_policy_values` or a
`PublicationRefused` from `PublicationPolicy` is `EvidencePublicationRefused`
(`policy`).

## 2. The procedure, in order, one unbroken `LOCK_EX`

Each step runs once. A refusal at a step ends the call (§5); nothing is retried.

| # | Step | Owner of the act |
|---|---|---|
| 1 | Policy identities and writer uid (root only), attempt id and nonce form | publisher, unchanged |
| 2 | Keeper directory walk; **the one `flock(LOCK_EX\|LOCK_NB)`**; marker name absent | publisher, unchanged |
| 3 | `_on_locked`: read the effective uid once from the syscall layer (must be in `writer_uids`); read the session clock once as **`acquired_utc`**; draw `nonce()` again as the **acquisition id** (32 hex, different from the temp nonce); **evidence-root gate #1** (§4) | new |
| 4 | Candidate read, stable, its read-back clock | publisher, unchanged |
| 5 | `confirm(read_back)`; judge with `activation_problems`; parse `observed_to_utc` (**T0**) | publisher, unchanged |
| 6 | `_on_judged`: assemble the 15 core files and the manifest (§3) | new |
| 7 | `approve(subject)` returns the owner approval bytes | new, callback |
| 8 | Read the live mount table; **judge the 17 assembled files in memory** with the unchanged `pre_publication_problems` at a clock read; empty required | new |
| 9 | **Evidence-root gate #2**, the last step before any mutation | new |
| 10 | `write_evidence_set` (unchanged): staging, sync, **`RENAME_NOREPLACE` #1**, root sync, read-back | writer, unchanged |
| 11 | Read the live mount table again, then `review_evidence_set_pre_publication` (unchanged): **re-load by name, then the clock, then `pre_publication_problems`**; require no problems and `review.files` equal to the assembled tuple | new, calling reviewed code |
| 12 | Publisher resumes: marker temp, recheck, judge in time, **`RENAME_NOREPLACE` #2**, directory sync, read-back, judge in time | publisher, unchanged |
| 13 | Close every descriptor, the lock last | publisher, unchanged |

* **Why judge in memory at step 8.** Nothing may be deleted (§6), so a set that the
  pure judgement would refuse must never be named. Step 8 stops an assembly or
  approval defect before the first mutation. Step 11 is the authoritative judgement
  and is not skipped because step 8 passed.
* **Clock after reload.** The review's `clock` is the session's `_now` (wrapped only to
  keep the value it returns, which becomes `reviewed_utc`), so it is
  monotonic-consistent with every earlier reading. `now` is read after the load
  returns, as the policy requires, and nothing else reads the clock between the
  writer's return and the load.
* **Live mount table.** Read through the observer's own reader from
  `rp11_evidence_set.MOUNT_TABLE` (fixed, not a parameter), immediately before steps
  8 and 11, and passed as `mounts`. The set retains the table of `request.mounts`, so
  the policy's `evidence-mount-table-changed` is a real comparison. It is not tied to
  the table the load reads; the load's own root and mount judgement is the second
  line, and that gap is stated, not closed.
* **The 30-second window is unchanged and is the only deadline.** From T0 to the
  review's clock read, to the publisher's last pre-rename judgement and to its
  post-verification judgement, at most `MAX_OBSERVATION_TO_PUBLICATION` (30 s, the
  publisher's constant; the policy's copy is held equal by an existing test). The
  owner's answer, the set write, the reload and the marker publication all fit
  inside it. **This module adds no deadline, extends none and measures none.** Whether
  an attending owner can answer inside it is a rehearsal measurement; if it cannot,
  stop and return the number to the owner. Nothing here widens the window.
* **Authority.** The effective uid is read from the publisher's syscall layer, by the
  publisher at step 1 and once more at step 3, and passed as `effective_uid`; it is
  never an argument. The writer reads its own.

## 3. The 17 files, exactly

The tuple is `EvidenceFile`s in sorted-name order, each name once, each within its
`SET_FILES` cap. Anything missing, repeated, extra, mistyped or oversize, including
the approval `approve` returns, refuses before any mutation.

| File(s) | Bytes come from |
|---|---|
| `candidate.json` | `read_back.raw`, the bytes read under the lock |
| `marker.json` | `confirmation.marker` |
| `pre-issue-attestation.json` | `request.pre_issue.raw` |
| `evidence-tm-1.bin` … `-tm-6.bin` | `request.pre_issue_evidence`, one per assumption |
| `evidence-tm-7.bin`, `-tm-8.bin` | `confirmation.evidence`, one per assumption |
| `mount-table.json` | canonical bytes of `request.mounts` (inverse of the policy's parser) |
| `mount-snapshot.json`, `mount-acceptance.json` | `request.mount_residual.snapshot`, `.acceptance` |
| `activation-facts.json` | canonical: activation id, attempt id and start, `request.host`, attestor, confirmer, lock `{name: ".lock", acquisition_id, acquired_utc}`, candidate read-back instant |
| `core-manifest.json` | the policy's own `_manifest` over the 15 core files (imported, not copied, so the written manifest is the one the judge rebuilds) |
| `owner-approval.json` | **returned by `approve`**, unparsed by this module |

* Instants use the contract's microsecond spelling; the lock block in the facts is
  what the approval's lock block must equal.
* `approve(subject)` receives exactly one **`ApprovalSubject`** (§7.1), a frozen,
  public, digest-only value built after the manifest and before the callback: the
  owner is shown digests of the exact bytes that will be stored. **The module forges no
  approval and parses none**; the in-memory and reloaded judgements are what refuse a
  wrong owner, lock, digest, time or lifetime. `approve` is trusted code. **No
  owner, attestor or confirmer is authenticated** (blocker
  `evidence-set-authorship-unauthenticated` stands).
* The module holds the bytes of a whole set in memory, as the writer and loader do.

## 4. Evidence-root judgement before mutation

Gate #1 (step 3, before `confirm` so an unprovisioned root wastes no observation) and
gate #2 (step 9) are the same private helper:
`observe_evidence_root(evidence_root=EVIDENCE_ROOT, mount_table=MOUNT_TABLE)` then
`evidence_root_problems(facts)`.

* **The result must equal `rp11_evidence_root.BLOCKERS` exactly** (tuple equality). A
  missing blocker, an extra problem, an observation refusal or any exception refuses.
  **Equality is not clearance:** no blocker is removed, filtered or reworded, and the
  completed result states `standing_blockers = rp11_evidence_set.BLOCKERS` verbatim,
  `HOST_UNATTESTED` included.
* A refusal carries only a fixed code (`evidence-root-refused`, `-unobserved`). It
  copies no problem text, because mount points and aliases can name remote hosts,
  shares or users (TM-8).
* The load's own metadata and mount judgement (step 11) is not replaced by either
  gate. A mount that appears after gate #2 shows only at the load, after the set is
  named; that is a typed refusal with the set retained (§5).

## 5. The outcome adapter, and the endings it produces

**The problem it solves.** The publisher's `run` catches `BaseException` and `_fail`
turns every exception into `PublicationRefused` when the marker rename has not been
called, chaining it with `from`. A writer `RecoveryRequired` (or an untyped escape
inside the writer call) raised from `_on_judged` would therefore arrive as a
`PublicationRefused` and **downgrade a terminal ending**. The hooks alone cannot
prevent that; the new module therefore **intercepts and records the outcome of every
collaborator call that its own code makes inside the hooks (§5.1.1), lets the base
publisher close the descriptors and decide the marker's publication state, and only
then maps, outside every handler, from the record and the base's report.** Calls that
the base publisher itself makes (`confirm`, the clocks, `nonce`, the syscall layer and
its own validation) are **not** intercepted: their ending stays the base's `run` and
`_fail`, and the mapping reads it as the base's report (§5.1.1, §5.3 rule 5).

### 5.1 Mechanism

* **Private subclass `_Orchestrated(_Publication)`, one instance and one private
  mutable `_Record` per call, used once.** It overrides `_on_locked`, `_on_judged` and
  `_close_all` and nothing else. `_close_all` calls the base, stores `not clean` in
  `record.close_failed` (an `or`, so a later success does not clear it) and returns
  the base's value unchanged.
* **Each collaborator call made by new-module code is made through one private
  wrapper** (§5.1.1 says which calls those are, and which are not), `_guarded(call, fn)`:
  it sets `record.call = call` (a name from the closed list of §5.2), calls `fn` inside
  one `try`, and on **any** `BaseException` stores a fixed code in the record,
  **inside** the handler and nothing else from the exception: no text, no type name, no
  `repr`, no traceback, no errno beyond the writer's own fixed `error` field. It then
  clears `record.call` and, **after leaving the handler**, raises the private
  `_Handoff(Exception)` with no attributes, so the handoff has no cause or context.
  Fixed codes are `unexpected` for an `Exception`, `interrupted` for any other
  `BaseException`, or the code of this module's own `_Fault` (a validation failure it
  raised itself).
* **The base then does what it always does**: `_fail(_Handoff)` takes the standard
  path (reason `unexpected`), removes its own proven temporary file (none exists yet:
  `_temp_name` is `None` before step 12), closes every descriptor, the lock's last, and
  raises `PublicationRefused ... from _Handoff`. **That report is never trusted for the
  set** (§5.3); it is trusted only for what the publisher alone can know: whether
  rename #2 was called and whether a temporary marker file may remain.
* **The outer wrapper `_run`**, around `pub.run()`:

  ```text
  try:           result = pub.run()
  except PublicationRefused as e:  base = ("refused", copy_fixed_fields(e))
  except RecoveryRequired  as e:   base = ("terminal", copy_fixed_fields(e))
  except BaseException:            base = ("untyped",)
  else:                            base = ("completed", result)
  # here, outside every handler:   map(record, base) -> return or raise
  ```

  `copy_fixed_fields` copies `reason`, `stage`, `error`, `problems`, `temp_retained`
  into plain values after a type, closed-set and pattern check (§7.4). The exception objects are
  not referenced afterwards: no local of any frame in a raised orchestration error's
  traceback is a `BaseException`. **A caught exception whose fields fail the check is
  `untyped`.** The standalone publisher is unchanged: it keeps raising `from exc`.
* **Mapping is a pure function** of `(record, base)`. It runs after the lock descriptor
  is closed and performs no filesystem call, no clock read and no collaborator call.
* **The orchestration errors are raised outside any handler**, with no cause and no
  context.

### 5.1.1 Which calls are guarded and which keep the base's ending

**The rule is by call site, not by callee.** A call is guarded if and only if the
statement that makes it is in **new-module code**: the bodies of `_on_locked` and
`_on_judged`, the private helpers they call, and the one closure handed to the review
as its `clock`. Every such call goes through `_guarded` (§5.1) and sets `record.call`;
that includes the calls whose callee the base owns (`Syscalls.geteuid`, `_now`,
`_nonce`), because the call site is the new module's. A hook body contains **no
statement outside `_guarded`**: the entry counter and the re-entry check run inside the
hook's first guarded call (`acquisition` for `_on_locked`, `assembly` for `_on_judged`),
so the only thing a hook can raise is `_Handoff`. A `_Stop` that the base's `_now`
raises inside a guarded call (a clock anomaly at the acquisition read or the review's
clock) is an `Exception` to the wrapper and is recorded as `unexpected`, with `stage`
naming the call; it is not re-spelled `clock-anomaly`.

| Guarded: made by new-module code (`record.call`) | Set |
|---|---|
| root gate #1 (`observe_evidence_root`, `evidence_root_problems`) | `gate-1` |
| effective-uid read, the `acquired_utc` clock read, the acquisition-id `nonce()` draw | `acquisition` |
| assembly of the 15 core files, the manifest, the 17 files, the subject | `assembly` |
| `approve(subject)` | `approval` |
| the live mount-table read, `pre_publication_problems` with its clock read | `mount-table`, `memory-judgement` |
| root gate #2 | `gate-2` |
| `write_evidence_set` | `write` |
| the live mount-table read, the load and `review_evidence_set_pre_publication`, including the review's `clock` closure | `mount-table`, `review` |

| **Base-owned**: made by `_publish`, `run` or `_fail`, **not guarded, not recorded** | Ending |
|---|---|
| steps 1, 2, 4, 5 and 12 of §2 as the base performs them: the effective-uid and listed-identity checks, the attempt id, the **first `nonce()` draw** and its form check, the directory walk, the lock open and `flock`, `_require_no_marker`, the candidate read, the **read-back clock reading**, `confirm`, the judgement with `activation_problems`, the marker parse, temporary-file creation, write, owner, mode and sync, every re-check, the final `_judge_in_time` (**clock and monotonic**), rename #2, the directory sync, the read-back and the post-verification judgement | the base's `run` and `_fail`, **unchanged** |
| the success-path `_close_all` and the `close-failed` check | the base's `run` and `_fail`, unchanged |

* **Nothing the base owns is wrapped.** `confirm`, `clock`, `monotonic` and `nonce`
  reach the base constructor as the caller's own objects and the syscall layer as the
  publisher module's `Syscalls()` looked up at call time; the subclass replaces none of
  `_confirm`, `_clock`, `_monotonic`, `_nonce`, `_sys`, `_now`, `run`, `_fail` or
  `_publish`. The only closure the module passes anywhere is the review's `clock`; it has
  no `try`, stores the `datetime` that `_now` returned (that is `reviewed_utc`) and
  lets everything else pass unchanged. It is called by the review, inside the guarded
  `review` call. The standalone `publish_activation_marker` is therefore unaffected.
* **The override of `_close_all`** calls the base and records a boolean; it contains no
  collaborator call and cannot raise, so it needs no guard.
* **What a failing base-owned call does.** It is caught by the base's `run`, handled by
  `_fail` exactly as in the standalone publisher (reason from the exception class,
  `from exc`), and reported as `PublicationRefused` or `RecoveryRequired`. `record.call`
  is `None` throughout and `record.hook_failure` is unset. The mapping then reads only
  the base's report and `writer`:

  | Failing base-owned call | `writer` | Base ending | Mapped (§5.3) | `set_state` / `marker_state` |
  |---|---|---|---|---|
  | steps 1–2, before `_on_locked` runs | `not-called` | `PublicationRefused` | rule 5: refusal with the publisher's reason, stage, error, problems | `none` / `none`, `marker_temp_retained` false |
  | steps 4–5, after `_on_locked` ran: read-back clock, `confirm` (`Exception` is `confirmation-failed`, any other `BaseException` is `interrupted`), judgement | `not-called` | `PublicationRefused` | rule 5 | `none` / `none`, false |
  | step 12 before rename #2 is called: temporary file, re-checks, final judgement clock | `returned` | `PublicationRefused`, the base's `temp_retained` | rule 5 | `named` / `none`, `marker_temp_retained` as the base reports |
  | rename #2 called, the marker not provably private; or failure after it returned, through the post-verification judgement and the success-path close | `returned` | `RecoveryRequired` | rule 3 | `named` / `may-exist` |
  | rename #2 called but the temporary file is provably still ours and private | `returned` | `PublicationRefused` (`marker-exists` on `EEXIST`) | rule 5 | `named` / `none`, as the base reports |
  | a second interruption inside the base's own `_fail`: no report | any | none (`untyped`) | rule 1 | from `writer`, terminal-normalized (§5.2) / `may-exist` if rename #2 was attempted |

  Because a base-owned call can fail only while `writer` is `not-called` or `returned`
  (the writer is `open` only inside the guarded `write` call), rule 2 never applies to a
  base-owned failure. Each row is tested with an `Exception` and with each of
  `KeyboardInterrupt` and `SystemExit` (§9 test 19); the publisher's reasons that these
  produce are those of §7.4 and nothing is added or translated.

### 5.2 The record and the writer state machine

`record.call` is one of `gate-1`, `acquisition`, `assembly`, `approval`,
`memory-judgement`, `gate-2`, `mount-table`, `write`, `review`, or `None`. It is
`None` whenever base-owned code runs (§5.1.1), so it never names a base-owned call. It
is bookkeeping for the stage code, never a state authority.

`record.writer` is the **only** state the set's fate is read from:

| `writer` | Entered by | Left by |
|---|---|---|
| `not-called` | construction | the statement **immediately before** the `write_evidence_set(...)` call expression sets `open` |
| `open` | that statement | an explicit transition below; **nothing else clears it, not an exception, an interrupt, a malformed report or the base's report** |
| `refused` | the writer raised exactly `WriteRefused` whose five fixed fields pass the check (§7.4); the five are copied | terminal |
| `terminal` | the writer raised exactly `RecoveryRequired` whose fixed fields pass the check; reason, stage, error are copied | terminal |
| `returned` | the writer returned exactly `EvidenceSetWritten` whose `directory_name` equals `set_name(...)`, `file_count` is 17 and `total_bytes` equals the assembled total; set by the statement immediately **after** that check | terminal |

* **A writer that returns anything else, raises any other class, or raises a typed
  error with malformed fields, leaves `writer == open`.** So does an interrupt that
  arrives between the setting of `open` and the call, inside the call, or between its
  return and the check. This is deliberately conservative: it can call a set
  `uncertain` that never existed, never the reverse.
* `record.reviewed` is set only after step 11 passed in full (no problems, `review.files`
  equal to the assembled tuple, `reviewed_utc` stored). `record.hook_failure` is
  `None` or `(code, stage, error, detail, problems)`; the first one set wins and none is
  overwritten. A typed `WriteRefused` sets it too (`write-refused`, stage `write`, the
  writer's `error`, `detail` the writer's `reason@stage`, and the writer's staging
  name and flag kept beside it); a `_Fault` of the in-memory judgement or the review
  sets it with the policy's problem codes. `record.entered` counts each hook once; a
  second entry raises `_Fault` (`hook-reentered`).
* **`set_state` is derived from `writer` only, in two steps.** *Base value* (the
  refusal vocabulary): `not-called` → `none`; `refused` → `staging-retained` if the
  writer's `staging_retained` is true, else `none`; `open` or `terminal` → `uncertain`;
  `returned` → `named`. *Terminal normalization* (one pure function of the base value
  and the `marker_state` the same ending reports, used by **every** rule that raises
  `EvidencePublicationRecoveryRequired`, rules 1 to 4, and by no other): a terminal
  error never carries `staging-retained` (§7.3) and never pairs `none` with
  `may-exist`, so `staging-retained` is reported as **`uncertain`**, and `none` is
  reported as **`uncertain`** when `marker_state` is `may-exist`; `named`, `uncertain`
  and `none` with `marker_state` `none` are unchanged. This is conservative: it only
  ever widens what the caller must assume may exist, never narrows it. The staging name
  is not carried on a terminal error (it has no such attribute); a staging directory
  that existed is left exactly as it is and is covered by `uncertain`. Rule 5, a
  refusal, uses the base value unchanged.

### 5.3 The mapping, in order; the first rule that matches decides

| # | `base` and record | Raised or returned | `set_state` | `marker_state` |
|---|---|---|---|---|
| 1 | `untyped` (a `BaseException` escaped `pub.run()`: the publisher's own "no report at all") | `EvidencePublicationRecoveryRequired`, reason `untyped-escape` | from `writer`, terminal-normalized (§5.2) | `may-exist` if `pub._rename_attempted`, else `none` |
| 2 | `writer` is `open` or `terminal`, **whatever `base` is, `PublicationRefused` included** | `EvidencePublicationRecoveryRequired`; reason `write-terminal` (typed) or `write-untyped` (open) | `uncertain` | `may-exist` if `base` is `terminal` or `completed`, else `none` |
| 3 | `base` is `terminal` (rename #2 called and not provably private, a late deadline after it, or a close failure after a verified marker) | `EvidencePublicationRecoveryRequired`, the publisher's reason, stage, error and problems | from `writer`, terminal-normalized (§5.2) | `may-exist` |
| 4 | `base` is `completed` | `EvidencePublicationCompleted` **only if** `writer == returned`, `reviewed`, both hooks entered once, no `hook_failure`, `close_failed` false and the result constructs (§7.2); otherwise `EvidencePublicationRecoveryRequired`, reason `orchestration-inconsistent` | `named` (completed) or from `writer`, terminal-normalized (§5.2) | `may-exist` |
| 5 | `base` is `refused` | `EvidencePublicationRefused`. If `hook_failure` is set, its code and stage and the problems recorded with it; else the publisher's reason, stage, error and problems, **which is the whole case of a failing base-owned call** (§5.1.1) | from `writer` | `none`; `marker_temp_retained` is the base's `temp_retained` |

* **Rule 2 precedes every rule that could read the base's `PublicationRefused`.** A
  writer `RecoveryRequired` raised inside `_on_judged` and reported by the base as
  `PublicationRefused(unexpected)` is `EvidencePublicationRecoveryRequired`
  (`write-terminal`, `uncertain`), never a refusal, even though the base chained it.
* **Simultaneous uncertainty.** Rules 1 to 4 each state both facts, so no ending hides
  one behind the other. A terminal ending always names **both** states: the type says
  stop, `set_state` says what the set may be, `marker_state` what the marker may be.
  Precedence of the *type* is: terminal beats refusal, always. Precedence of each
  *state* is `uncertain` over `named` over `staging-retained` over `none` for the set
  and `may-exist` over `none` for the marker; on a terminal ending `staging-retained` is
  not expressible and is reported as `uncertain`, and `none` with `may-exist` is raised
  to `uncertain` (§5.2). Every rule that raises the terminal type therefore yields a
  value the constructor accepts, for every input the mapper can be given. By the sequence of the procedure `writer`
  is already settled when rename #2 can be called, so rule 2 with `base == terminal`
  cannot arise from a real run; it is mapped nonetheless and is tested on the pure
  mapper with every combination of its inputs.
* **A refusal means this invocation made no public marker.** A named set without a
  marker activates nothing: reconciliation reports it `MarkerInactive`.

### 5.4 Close and unlock

* There is no unlock call. The lock is released when its descriptor, closed last,
  is closed. Orchestrator code does no `close`, `flock` or `LOCK_UN` of its own, and
  nothing of the module acts after the base's `_close_all`.
* **A close failure on the success path** is the publisher's existing ending,
  `RecoveryRequired(close-failed)` (rename #2 was called), and is rule 3: terminal,
  `marker_state` `may-exist`, `set_state` `named`. It does not turn a verified marker
  into a refusal.
* **A close failure on a failure path** is not reported by the publisher (its
  `_fail` discards the result). The `_close_all` override records it, so the error
  carries `lock_close_failed` `True`. It **never changes the type, the reason or either
  state**: it adds the fact only. No ending claims the lock was released, and none says
  it was not.
* The descriptors the writer and the loader open are theirs to close. Neither touches
  the publisher's lock descriptor, which only the base's `_close_all` closes.

### 5.5 Endings, summarized

Raised outside any handler, with no cause or context, carrying fixed codes, a stage and
an errno name only; no path, content, mount text or underlying exception text.

| Ending | Type | Marker | Set (`set_state`) |
|---|---|---|---|
| Any refusal before rename #1 is called: authority, assembly, root gate, `confirm` or `approve` failure, in-memory judgement, a deadline | `EvidencePublicationRefused` | none | `none` |
| Writer `WriteRefused` | `EvidencePublicationRefused` | none | `staging-retained` if the writer reports a staging directory (random name only), else `none` |
| Writer `RecoveryRequired` (rename #1 called: error, `EEXIST` race, root sync, read-back mismatch) **or any untyped escape or malformed report while the writer call is open** | `EvidencePublicationRecoveryRequired`, `marker_state` `none` | none attempted | `uncertain` |
| Writer returned, then the reload, the judgement, the live table, the 30 s window, the equality of the reloaded and assembled bytes, or anything else before rename #2 fails | `EvidencePublicationRefused` | none | `named` |
| Publisher `PublicationRefused` (rename #2 never called, or provably private) | `EvidencePublicationRefused`, `marker_temp_retained` | none | `named` |
| Publisher `RecoveryRequired` (rename #2 called, including a late deadline after it, and a close failure after verification) | `EvidencePublicationRecoveryRequired`, `marker_state` `may-exist` | **may exist** | `named` |
| Both verified | `EvidencePublicationCompleted` | published, read back | `named` |

The `set_state` column of every row that raises the terminal type is the value **after**
the terminal normalization of §5.2: a retained staging directory is never named on a
terminal ending and appears there as `uncertain`.

### 5.6 Terminal means stop; no retry authority

* **Terminal means stop.** The set or marker may exist, durable or not. It is never
  deleted, replaced, adopted or retried by this code, and a caller must treat a
  missing report as `RecoveryRequired`. **This slice implements no manual-recovery
  procedure**; the owner's policy is §5.7.
* **This slice stops and retains. It grants no retry authority.** A `named` set that
  led to no marker, a `staging-retained` directory, a retained marker temporary
  file, an `uncertain` set and every terminal ending are all left exactly as they are.
  **Any later attempt is governed by the owner's policy of §5.7.** Nothing in the
  module or in a result tells a caller that a new attempt id, a new approval or
  anything else makes a further call allowed. The module makes no second attempt, has no
  retry or new-attempt function, and enforces none of §5.7. One mechanical
  second-call fact: the
  writer refuses a name that exists (`target-exists`), so a call with the same
  identifiers never touches a retained set.

### 5.7 Owner-approved retry and manual-recovery policy — 2026-12-07

Peter approved this policy. **It decides policy only:** it authorizes no execution,
production act, host contact, or code or test change, and nothing implements or
enforces it.

**No automatic retry.** The most restrictive matching row applies.

| State after an attempt | What is required before any fresh attempt |
|---|---|
| Clean refusal, absence of artifacts verified | The cause is fixed; Peter alone may authorize. |
| Retained staging directory, named set or private marker temporary file | Preserve it. The designated operator records a read-only reconciliation and verifies the public marker is absent. Peter may authorize only if the artifacts can remain in place without interference. |
| Terminal ending, missing report, unconfirmed lock closure or possible marker | Stop, preserve, and reconcile read-only under the keeper lock. |
| Public marker exists, or its status is uncertain | **All attempts are blocked.** |

Every later fresh attempt requires Peter's authorization after documented
reconciliation, and a new attempt ID, fresh candidate, fresh confirmation and fresh
owner approval. Prior artifacts are retained: none is deleted, overwritten, adopted
or reused. Marker revocation and set-bound recovery remain separately gated.

## 6. Crash and interruption states

The process or host stops; the kernel releases the lock; nothing resumes and nothing
is finished by a later invocation. Writer W1–W6 and publisher C1–C6 are unchanged.

| Stopped | What may remain |
|---|---|
| steps 1–9 | nothing (the lock is gone) |
| writer W2–W4 | private `.staging-<hex>`, empty or partial |
| W5–W6 | the named set, durable or not; after a host crash it, only the staging name, or neither; no marker |
| after the read-back, before step 12 | the named set, no marker |
| C2–C3 | the named set and a private marker temp file |
| C4–C6 | the named set and a public marker, possibly unverified; a startup revalidates it under the lock, as `rp11_marker_recovery` contracts |

**No deletion, no retry.** This module makes no filesystem call of its own: it has no
`unlink`, `rmdir`, `rename`, `link`, `truncate`, `chmod`, `chown`, `mkdir` or `open`,
and calls writer, loader, review and publisher at most once each. The one removal in
the stack is the publisher's existing, inode-proven removal of its **own** private
temporary marker file; it is unchanged and not extended. A leftover staging directory
or temporary file is never read, reused or removed.

`reconcile_activation_marker` is unchanged and **does not read the set**. Binding
recovery to a named set (with `review_evidence_set_retained_activation`) is a later,
separate slice.

## 7. Public API pins

**Unchanged** (signatures, behavior, outcomes, errors, exports): everything exported
by `rp11_marker_publication` (`publish_activation_marker`, `PublicationPolicy`,
`PublicationRequest`, `Confirmation`, `PublicationCompleted`, `PublicationRefused`,
`RecoveryRequired`, `Syscalls`, both constants), `rp11_marker_recovery`,
`rp11_evidence_set_writer` (`write_evidence_set`, its types and `Syscalls`),
`rp11_evidence_set` (observe, load, both reviews and their types, `BLOCKERS`,
`MOUNT_TABLE`), `rp11_evidence_root`, and `rp11_marker_storage_policy`, whose
`pre_publication_problems`, `publication_policy_values`, `set_name`, `SET_FILES` and
every constant are used as they are. The private `_Session` members shared with
recovery stay the same objects. The base publisher's `run`, `_fail`, `_publish` and its
public errors are not edited; **a standalone `publish_activation_marker` still raises
`PublicationRefused` for a failure it judges before rename and `RecoveryRequired` after
it, with the same fields and `from exc`.**

**New:** the module above; two private no-op hooks in `_Publication`.
**Changed text only:** the "nothing imports" statements and importer guards named in
§9, and trust model `/10` (§9). `rp11_marker_storage_policy` gets no new code and no
builder: the facts and mount-table encoders are private to the new module and are
proved by round trip against the unchanged judge.

**Exports.** `__all__` of the new module is exactly, sorted: `ApprovalSubject`,
`EvidencePublicationCompleted`, `EvidencePublicationRecoveryRequired`,
`EvidencePublicationRefused`, `publish_activation_with_evidence`. Everything else,
including `_Orchestrated`, `_Record`, `_Handoff`, `_Fault` and every helper, is
private. No existing public type fits the callback subject: `Attempt`,
`LockAcquisition` and `CandidateReadBack` each hold part of it, none holds the
digests, and the policy has only constants for the approval.

### 7.0 One exact implementation of the four types

**The four types are not all dataclasses, and none is described by "frozen dataclass"
alone.** Two are value types and two are exceptions; each pair has one pinned
mechanism, and the tests of §9 (13, 16, 17) assert it. For all four: no field or
attribute has a default; only exact types are accepted (`type(x) is T`; `bool` is never
an `int`); a violation raises `rp11_marker_storage_policy.PolicyRefused` whose message is
the type's fixed name (`ApprovalSubject`, `EvidencePublicationCompleted`,
`EvidencePublicationRefused`, `EvidencePublicationRecoveryRequired`) and nothing else; and
a failed construction returns no instance.

**`ApprovalSubject` and `EvidencePublicationCompleted`** are declared
`@dataclass(frozen=True, slots=True, kw_only=True)` with the other options at their
defaults (`eq=True`, `repr=True`, `order=False`, `init=True`), exactly as the publisher's
and the writer's result types are.

* *Construction:* keyword-only; a positional argument or a missing or extra keyword is a
  `TypeError`. Validation is `__post_init__`, which only reads (it assigns nothing, and no
  method uses zero-argument `super()`, so the slotted class rebuild is safe).
  `dataclasses.replace` re-runs it.
* *Mutability:* assignment to or deletion of any attribute raises
  `dataclasses.FrozenInstanceError` (an `AttributeError`). `object.__setattr__` bypasses
  it, as for every frozen dataclass; this is not a security boundary.
* *`__slots__` and `vars`:* `__slots__` is exactly the field names, in declaration order.
  There is **no `__dict__`**: `vars(x)` raises `TypeError` and `hasattr(x, "__dict__")`
  is false.
* *Equality and hash:* the dataclass-generated field-wise `__eq__` (equal only to the
  same exact class) and the generated `__hash__` over every field; all fields are
  hashable (`str`, `int`, `datetime`). `standing_blockers` is a property, not a field,
  so it takes no part in either, in `repr` or in `replace`.
* *`repr`, `str`:* the dataclass default, `ClassName(field=value, ...)` over the fields of
  §7.1 and §7.2 only.

**`EvidencePublicationRefused` and `EvidencePublicationRecoveryRequired`** are custom
slotted, attribute-immutable `Exception` classes (exactly as the *Mutability* bullet
below bounds that), **not** dataclasses: a dataclass cannot give
`args`, `str` and a stable raise-time identity. Both derive from one private
`_EvidencePublicationError(Exception)` that declares the common backing slots
(`_reason`, `_stage`, `_error`, `_detail`, `_problems`, `_set_state`,
`_lock_close_failed`); `EvidencePublicationRefused` adds `_staging_name` and
`_marker_temp_retained`, `EvidencePublicationRecoveryRequired` adds `_marker_state`. No
other attribute is stored anywhere.

* *Construction:* `__init__(self, *, reason, stage, error, detail, problems, set_state,
  lock_close_failed, ...)` with the further keywords of §7.3 for its type, all
  keyword-only, none defaulted. It validates every field and the cross-field rules of
  §7.3 **before any write**. It then calls `Exception.__init__(self,
  f"{reason} at {stage}")` once and writes each backing slot once with
  `object.__setattr__`. `args` is therefore exactly `(f"{reason} at {stage}",)`.
* *Reading:* one read-only `property` per attribute of §7.3, no setter, no deleter, each
  returning the backing slot. `problems` is a `tuple[str, ...]`; nothing returned is
  mutable.
* *Mutability:* `__setattr__` and `__delattr__` are overridden and raise
  `AttributeError` for **every** name except `__traceback__`, `__cause__`, `__context__`
  and `__suppress_context__`, which they pass to the base implementation: `contextlib`,
  `traceback` and the interpreter assign those from Python, and a refusal would replace
  this error with an `AttributeError` and lose the terminal ending. They carry no field.
  So no attribute, backing slot, `args`, `__dict__` or `__notes__` can be assigned or
  deleted by ordinary attribute syntax, and `add_note` raises `AttributeError`.
  **The claim is exactly this and no more.** `object.__setattr__` bypasses it, as for a
  frozen dataclass, and so does direct mutation of the inherited dictionary
  (`vars(exc)['x'] = 1`, then `exc.x` exists): `BaseException` instances always carry a
  `__dict__` that `__slots__` cannot remove, and this module does not hide, proxy or
  replace it (an overriding `__dict__` property would be a lie about storage that the
  interpreter's own attribute lookup ignores). Both are the same
  not-a-security-boundary. "Immutable" for these errors therefore means **attribute-
  immutable by ordinary syntax, with every promised value fixed**, not tamper-proof.
* *`__slots__` and `vars`:* the backing slots are the only storage of the fields. The
  inherited `__dict__` **exists and is empty as constructed**, and this module never
  writes to it: `vars(exc) == {}` after construction, after every permitted assignment
  and after `raise`/`except`, and no field name or backing name is ever a key. A key
  injected from outside is **inert for every promised behavior**: each field, `args`,
  `str`, `repr`, equality and hash read slots, properties or inherited identity methods,
  which are data descriptors or type-level and so shadow any instance key of the same
  name. The only effect is that the injected name itself becomes readable.
* *Equality and hash:* **identity**, inherited unchanged (`object.__eq__`,
  `object.__hash__`). Two errors with equal fields are not equal: an error is an event,
  not a value. Neither `__eq__` nor `__hash__` is defined here.
* *`repr`, `str`:* the inherited forms. `str(exc) == f"{reason} at {stage}"` and
  `repr(exc) == f"{type(exc).__name__}({str(exc)!r})"`; nothing else is shown.
* *Copy and pickle:* `__reduce__` raises `TypeError`, so `copy.copy`, `copy.deepcopy`
  and `pickle.dumps` refuse; the keyword-only constructor could not rebuild an instance
  from `args` anyway.
* *Chain:* an instance as constructed and as raised by this module has `__cause__ is
  None`, `__context__ is None` and `__suppress_context__` false; this module raises it
  outside every handler (§5.1).

### 7.1 `ApprovalSubject` (what `approve` receives)

The facts the owner approves, **digests only: no evidence byte, candidate or marker
content, host, nodename, attestor, confirmer or owner identity, path or mount text**.
The module builds exactly one, from the assembled bytes, and passes it to `approve`
once.

| Field | Type | Validation |
|---|---|---|
| `activation_id` | `str` | the policy's activation id form (`rp11-act-…`), equal to `request.activation_id` |
| `attempt_id` | `str` | 32 lowercase hex, equal to the attempt's |
| `attempt_started_utc` | `datetime` | exact `datetime`, `utcoffset() == 0`, equal to the attempt's |
| `lock_name` | `str` | exactly `".lock"` |
| `lock_acquisition_id` | `str` | 32 lowercase hex, not equal to the temp nonce |
| `lock_acquired_utc` | `datetime` | exact `datetime`, UTC; `attempt_started_utc <= lock_acquired_utc` |
| `candidate_sha256`, `marker_sha256`, `core_manifest_sha256` | `str` | 64 lowercase hex, each the SHA-256 of the exact bytes of its file in the tuple |
| `candidate_size`, `marker_size`, `core_manifest_size` | `int` | `0 <` size `<=` the file's `SET_FILES` cap, equal to its length |

* **`repr` and `str` are the dataclass default**: they show those fields only. It holds
  no field that could carry a secret or content, which a test asserts by field
  name and type, and by absence of every assembled byte string in `repr`.
* **The module never hands `approve` a byte of any file.** The owner's act is on digests
  and sizes; **what the owner is shown to make that act meaningful is a later,
  separately gated decision** (§10).
* A failed construction (the module's own bug) is a refusal, `assembly-refused`, before
  `approve` is called. `approve` receives `type(subject) is ApprovalSubject` always.
* Its fields equal the approval's fields of the same names, so a correct approval
  repeats them; `approved_utc` and `expires_utc` are the owner's and are not in the
  subject.

### 7.2 `EvidencePublicationCompleted` (the only success)

Storage and publication mechanics of one invocation, **not evidence about any host,
author or earlier set.**

| Field | Type | Meaning and validation |
|---|---|---|
| `activation_id` | `str` | activation id form |
| `attempt_id` | `str` | 32 lowercase hex |
| `directory_name` | `str` | equals `set_name(activation_id, attempt_id)` |
| `set_state` | `str` | exactly `"named"` |
| `file_count` | `int` | exactly 17 |
| `total_bytes` | `int` | the assembled total, `> 0` |
| `marker_sha256`, `candidate_sha256` | `str` | 64 lowercase hex; from the publisher's result |
| `marker_size` | `int` | `> 0`; from the publisher's result |
| `candidate_read_utc`, `observed_to_utc`, `reviewed_utc`, `verified_utc` | `datetime` | exact `datetime`, UTC; `candidate_read_utc <= observed_to_utc <= reviewed_utc <= verified_utc`; `reviewed_utc - observed_to_utc` and `verified_utc - observed_to_utc` each `<= MAX_OBSERVATION_TO_PUBLICATION`. `reviewed_utc` is the clock reading the review took after the reload; the other three are the publisher's own |

* A property `standing_blockers -> tuple[str, ...]` returns `rp11_evidence_set.BLOCKERS`
  whatever the fields hold, `HOST_UNATTESTED` included. It is not a field and no
  construction removes a blocker.
* `repr` shows these fields only: no set bytes, path or mount text.
* An instance that fails validation is not returned (§5.3 rule 4).

### 7.3 The two errors

Both derive from one private `_EvidencePublicationError(Exception)` and are built exactly
as §7.0 pins: keyword-only construction validated before any write, read-only
properties over private backing slots, a guarded `__setattr__` and `__delattr__`,
identity equality and hash, and `args` the single string `f"{reason} at {stage}"`, so
`str` and `repr` carry nothing else. They are **not** subclasses of the publisher's, the
writer's or any sibling's error, so no existing `except` can catch one by accident. They
hold only the attributes below, and an instance has `__cause__ is None`,
`__context__ is None` and `__suppress_context__` false as this module raises it.
Construction with an invalid value raises `PolicyRefused` of the type's fixed name.

`EvidencePublicationRefused` — **this invocation made no public marker.** A named set,
a staging directory or a marker temporary file may be left; none is touched.

| Attribute | Type | Meaning and validation |
|---|---|---|
| `reason` | `str` | a member of the closed set of §7.4 (module-generated or publisher-reported) |
| `stage` | `str` | a member of the closed set of §7.4 |
| `error` | `str` | an errno name (`[A-Z][A-Z0-9]{0,31}`), the literal `unknown` (what the publisher and the writer report for an unmapped errno), or `""` |
| `detail` | `str` | the writer's already-checked `reason@stage` (each part `[a-z][a-z0-9-]{0,63}`), or `""` |
| `problems` | `tuple[str, ...]` | codes of a judgement, at most 64, each matching `[a-z][a-z0-9-]{0,63}` (pattern only, §7.4); else `()` |
| `set_state` | `str` | `none`, `staging-retained` or `named` |
| `staging_name` | `str` | `""`, or exactly `.staging-` plus 32 lowercase hex, only when `set_state` is `staging-retained` |
| `marker_temp_retained` | `bool` | the publisher's `temp_retained` |
| `lock_close_failed` | `bool` | §5.4 |

`EvidencePublicationRecoveryRequired` — **terminal.** A named set and a public marker
may exist, durable or not; **do not delete, replace or retry** (§5.6, §5.7).

| Attribute | Type | Meaning and validation |
|---|---|---|
| `reason`, `stage`, `error`, `detail`, `problems`, `lock_close_failed` | as above | as above |
| `set_state` | `str` | `none`, `named` or `uncertain` |
| `marker_state` | `str` | `none` (no rename #2 attempted) or `may-exist` |

Cross-field validation: `staging_name` only with `staging-retained`;
`EvidencePublicationRecoveryRequired` never carries `staging-retained`, and never
`set_state == none` with `marker_state == may-exist`. A writer that refused is a
refusal (rule 5) unless a later terminal fact applies (rules 1 to 4); the terminal
mapper then reports a retained staging directory as `uncertain` and an impossible
`none` beside `may-exist` as `uncertain`, by the single normalization of §5.2. The
mapper never constructs a terminal error that this validation would reject.

### 7.4 Fixed vocabularies and what is copied

**Three namespaces, stated by what each one actually is.** The `reason` and `stage` of
the two errors are each a member of one **closed, exact** set, the union of the first two
below; the third is **delegated and pattern-checked only, and is not claimed closed.**

* **A. Module-generated (closed).** *Reasons, 22:* `request`, `policy`,
  `writer-unauthorized`, `evidence-root-refused`, `evidence-root-unobserved`,
  `acquisition-refused`, `assembly-refused`, `approval-failed`, `approval-malformed`,
  `judgement-refused`, `mount-table-unobserved`, `write-refused`, `write-terminal`,
  `write-untyped`, `review-failed`, `review-problems`, `review-mismatch`,
  `hook-reentered`, `orchestration-inconsistent`, `untyped-escape`, `unexpected`,
  `interrupted`. *Stages, 11:* `request`, `gate-1`, `acquisition`, `assembly`,
  `approval`, `memory-judgement`, `gate-2`, `mount-table`, `write`, `review`,
  `unreported`.
* **B. Publisher-reported (closed, enumerated here, drift-tested).** The base
  publisher's own reasons and stages, **every one the current source can report**,
  pinned as an exact accepted set in the new module (`_PUBLISHER_REASONS`,
  `_PUBLISHER_STAGES`, `frozenset`s of literals). A publisher report is accepted only if
  its reason and its stage are members; otherwise the whole report is `untyped` (rule 1),
  never copied. *Stages, 12:* `request`, `directory`, `lock`, `candidate`,
  `confirmation`, `judgement`, `temporary`, `recheck`, `publish`, `directory-sync`,
  `read-back`, `unlock`. *Reasons, 54:*
  * 17 fixed: `request`, `writer-unauthorized`, `attestor-unauthorized`,
    `confirmer-unauthorized`, `nonce`, `clock-anomaly`, `confirmation-failed`,
    `confirmation-malformed`, `judgement-refused`, `short-write`, `deadline-exceeded`,
    `close-failed`, `marker-exists`, `lock-contended`, `syscall-failed`, `interrupted`,
    `unexpected`;
  * 5 directory: `directory-symlink`, `directory-type`, `directory-changed`,
    `directory-owner`, `directory-mode`;
  * 32 file: `{what}-{aspect}` for each `what` in `lock`, `candidate`, `temporary`,
    `marker` and each `aspect` in `symlink`, `type`, `owner`, `mode`, `links`,
    `missing`, `changed`, `size`.

  `request`, `writer-unauthorized`, `judgement-refused`, `unexpected` and `interrupted`
  also occur in A: one spelling, one meaning, so the union has 22 + 54 − 5 = **71**
  reasons and 11 + 12 − 1 = **22** stages (`request` is in both). `policy` is the
  module's own: the publisher's `PublicationPolicy` refusal never reaches the mapping,
  because the policy is built before a run (§1). **Drift is a test failure, not a
  runtime surprise** (§9 test 17): an AST scan of
  `tools/rp11_marker_publication.py` collects every string reaching a reason (the second
  argument of `_require`, the first of `_Stop`, `PublicationRefused` and
  `RecoveryRequired`, and each `reason =` assignment in `_fail`), every f-string
  template (`{what}-<aspect>`, expanded, per function, over the `what` literals passed to
  that function at its call sites, and `{what}-unauthorized` over `attestor`,
  `confirmer`) and every
  `self._stage = "…"`. The scan must equal the pinned sets in **both directions**, and a
  reason argument that is neither a string literal nor one of those two templates fails
  the test, so a new form cannot pass unseen.
* **C. Delegated, pattern-checked only (not closed).** Not enumerated by this module and
  not claimed closed: `error` (an errno name matching `[A-Z][A-Z0-9]{0,31}`, or the
  literal `unknown`, which both the publisher and the writer report for an unmapped
  errno), each **problem code** of a judgement (`[a-z][a-z0-9-]{0,63}`; the codes belong
  to `activation_problems`, `pre_publication_problems` and the evidence-root judgement),
  at most 64 of them, and the writer's `reason` and `stage`, which this module reads only
  to build `detail` (each `[a-z][a-z0-9-]{0,63}`). **A failing item is never copied:** a
  problem code that fails the pattern is replaced by the code `invalid-code`, which
  itself passes it; a failing `error`, or a typed writer report whose reason, stage or
  `error` fails, makes that whole report untyped (the writer stays `open`, §5.2), and a
  publisher report with a failing `error` is `untyped` (§5.1). More than 64 problem codes
  are cut to the first 64.
* `detail` is `reason@stage` of the writer's typed error after the check of C, or `""`
  for a publisher- or module-originated ending. It never carries text of an exception.
* **Where each is enforced.** The error constructors (§7.0) validate their own
  `reason` and `stage` against A ∪ B and `error`, `problems` and `detail` against C, so a
  value outside them cannot be constructed by anyone, this module included. The copying
  in `copy_fixed_fields` and the mapper apply the same checks first, so a failing
  collaborator report becomes `untyped` rather than a `PolicyRefused` raised from inside
  the mapping.

## 8. Smallest first code slice, with a real consumer

**One slice**: the orchestrator, its two publisher hooks, its tests and the guard
updates. It is the smallest because each smaller cut has no consumer: the hooks
alone, or the encoders alone, would be speculative seams, and a refactor with no
caller proves nothing the existing suite does not. Here the real consumers are the
five unwired precursors above, which gain their first caller. **Out of scope:**
any CLI, startup hook, service or wiring; approval or confirmation collection;
provisioning or creating the root; authentication; disposal, recovery, revocation or
a manual-recovery or retry procedure; set-bound reconciliation; any change to the 30 s
window, to a policy value or to a blocker; the real `root:root` path.

## 9. Required synthetic tests and scope guards

All synthetic: temporary trees, invented bytes, fakes; unprivileged, with the policy
constants replaced at the modules that bind them (the writer's and set tests'
existing approach). No test touches the real root, a host or `oracle-test`.

**Tests** (module `tests/test_rp11_evidence_publication.py`):

1. **Order.** One trace across every fake gives exactly the order of §2, each act
   once, both renames `NOREPLACE`; the review clock read comes after the load and
   nothing reads the clock between the writer's return and the load.
2. **One lock.** `.lock` opened once, one `flock(LOCK_EX|LOCK_NB)`, no `LOCK_UN` or
   `LOCK_SH`. A second descriptor's `LOCK_EX|LOCK_NB` is refused at `confirm`,
   `approve`, writer entry, loader entry, the review clock, and rename #2; it succeeds
   after return and after **every** refusal and terminal ending.
3. **No selection.** The exact keyword signature and annotations of §1; no policy, path,
   name, uid, syscall, root, mode or cap parameter; nothing in the module is
   overridable by a caller; `publish_activation_marker`'s signature and the existing
   publisher tests are untouched. A wrong-typed `request` or `actors`, a non-callable
   callback, a positional call or a missing keyword refuses before any system call.
4. **Root gates.** Each of mode, owner, ACL, alias, shadow or stacked mount, a mount at
   or inside the root, a missing root: refused at gate #1 with `confirm`, `approve` and
   the writer never called and nothing created. A change between the gates: the writer
   is not called and nothing is created. A judgement missing a blocker, or with one
   extra, refuses; one equal to `BLOCKERS` passes **and `standing_blockers` still
   lists every blocker**. A refusal carries no mount text.
5. **Assembly.** The 17 files equal bytes built independently in the test; names equal
   sorted `SET_FILES`; `pre_publication_problems` on them is empty (round trip). A
   missing, repeated, misplaced (TM-7 from `pre_issue_evidence`), oversize or
   non-`bytes` input refuses before the writer. Lock block in facts equals the
   subject's; instants microsecond-spelled; the acquisition id differs from the temp
   nonce.
6. **Approval.** `approve` runs once, after the manifest, with exactly one
   `ApprovalSubject` (§7.1), never when `confirm` failed; raising (`Exception` and
   `BaseException`), non-bytes or oversize refuses before the writer; a wrong owner,
   lock, digest, early, expired or over-long approval is refused in memory at step 8
   with **no set created**.
7. **Window.** With a stepping clock: exactly 30 s from T0 passes at the review and at
   the publisher's checks; 30 s plus one microsecond refuses at each, with the
   marker-absent refusal (`named` at the review, `none` in memory) and, after rename
   #2, `RecoveryRequired` with `marker_state` `may-exist`; a clock anomaly refuses.
8. **Writer endings.** Faults at each writer stage map to `staging-retained` before
   rename #1 and to `RecoveryRequired` (`uncertain`, `marker_state` `none`) after it,
   including an `EEXIST` race, a root-sync failure, a read-back mismatch, and an untyped
   `BaseException` inside the writer's failure handling. In every case no publisher
   temp exists and the marker is absent. **Each of these is run through the real base
   `_fail`, so the base's chained `PublicationRefused(unexpected)` is observed to arrive
   and to be overridden by rule 2**; none may surface as `EvidencePublicationRefused`.
9. **After the set is named.** A file changed, added or re-moded after the write, a
   mount at the root, a problem from the review, reloaded bytes unequal to the
   assembled tuple, a differing live table: each is a refusal with `named`, no marker,
   no marker temp, the set's bytes and metadata identical before and after. A second
   call by the test for the same ids is refused by the writer at `target-exists`
   without touching the set; that checks the no-replace mechanics and is **not** a
   retry (§5.6).
10. **Marker endings.** `marker-exists`, a changed candidate, a late deadline before
    rename #2 and the `EEXIST` race map to a refusal with `named` and the right
    `marker_temp_retained`; an ambiguous or failed rename #2, a failed directory sync,
    a read-back mismatch and a late post-verification deadline map to
    `RecoveryRequired` with `marker_state` `may-exist`. The completed result carries the
    17-file `named` state and `standing_blockers`.
11. **No deletion, no retry.** The module source has none of the calls of §6 and no
    second call of any collaborator; across every injected ending the entries after
    equal the entries before plus only what was created, with the publisher's own
    proven temp the single exception, identical to the standalone publisher.
12. **Publisher unchanged.** The whole existing publisher and recovery suites pass
    without edit except the importer allowlist; the hooks are no-ops unless
    overridden, are called once each at the pinned points, and `_Session`
    member identity with recovery still holds. A standalone `publish_activation_marker`
    run on the same fake inputs, with a `confirm` that raises, a rename that fails
    before and after, and a close failure, yields byte-for-byte the same errors, fields,
    `from` chains and directory contents as before the slice.
13. **Hygiene and immutability (§7.0).** No result, error, `repr` or `str` holds evidence
    bytes, a path, mount text or exception text. *Value types:* assignment and deletion
    raise `FrozenInstanceError`; `__slots__` equals the field names; `vars(x)` raises
    `TypeError`; equality is field-wise and hash equals the hash of an equal instance;
    `repr` is the dataclass default. *Errors:* assignment and deletion of every field
    name, every backing name, `args`, `__dict__`, `__notes__` and a new name raise
    `AttributeError`, and `add_note` raises; assignment of each of `__traceback__`,
    `__cause__`, `__context__` and `__suppress_context__` is accepted, and a
    `contextlib.contextmanager` or `ExitStack` that re-raises one does not turn it
    into an `AttributeError`; every field is a read-only property with no setter;
    `vars(exc) == {}` after construction, after every permitted assignment and after
    `raise`/`except` (this module writes nothing to it); **after `vars(exc)['injected'] =
    1` and after `object.__setattr__(exc, 'injected', 1)`, which are not prevented**,
    `exc.injected` exists and every field, backing slot, `args`, `str`, `repr`, equality
    and hash are unchanged, and a key named like a field, a backing name or `args` is
    shadowed (the property or slot value is still returned); `args == (f"{reason} at {stage}",)`; equality and hash are identity
    (two errors with equal fields are unequal); `str` and `repr` are the pinned forms;
    `copy.copy`, `copy.deepcopy` and `pickle.dumps` raise `TypeError`; a positional
    argument, a missing or an extra keyword is `TypeError`; every validation failure
    raises `PolicyRefused` with the type's name and leaves no instance. Errors have no
    cause or context as raised, and no frame in a raised error's traceback holds a
    `BaseException` local (§5.1).
14. **Authority.** A non-root uid refuses at step 1 before any directory open; a uid
    that changes between steps 1 and 3 refuses at step 3 (`writer-unauthorized`).
15. **Outcome adapter (§5).** (a) The pure mapper is driven over every combination of
    `base` (`completed`, `refused`, `terminal`, `untyped`), `writer` (all five states),
    `hook_failure` (none, one), `reviewed`, `close_failed` and the base's `temp_retained`,
    and returns exactly the row of §5.3 for each; the type is terminal whenever `writer`
    is `open` or `terminal` or `base` is `terminal` or `untyped`. **Every terminal
    result is constructed through the real `EvidencePublicationRecoveryRequired`
    constructor, so none may raise `PolicyRefused`:** in particular `writer` `refused`
    with `staging_retained` true and false, and `not-called`, each under rules 1, 3 and
    4 with `marker_state` `may-exist` and `none`, give `uncertain` for a retained
    staging directory, `uncertain` for `none` beside `may-exist`, and `none` only for
    `none` beside `none`; a terminal result never has `set_state` `staging-retained`.
    The normalization is also tested as the one function of §5.2 (every base value ×
    both marker states), and rule 5 is shown to leave the base value unchanged. (b) Real runs with an
    `approve`, `write_evidence_set` or review raising `Exception`, `KeyboardInterrupt`
    and `SystemExit`, and a `_Fault`, at every one of the **guarded** `record.call`
    points of §5.1.1, give the type and states of §5.5; base-owned calls are test 19. (c) An interrupt delivered by the fake between setting
    `writer = open` and the call, inside it, and between its return and the check leaves
    `uncertain`. (d) A writer that returns the wrong type, a wrong name, count or total,
    or raises a typed error with a malformed field or a non-pattern string, leaves
    `open`. (e) An interrupt inside the base `_fail` (the `_remove_own_temp` fake or a
    `close` fake) is rule 1. (f) A second hook entry raises `hook-reentered`. (g) The
    mapper makes no filesystem, clock or collaborator call (every fake counts zero after
    the lock descriptor closes).
16. **`ApprovalSubject` (§7.1).** Exact field names, types and order; every validation
    row refused when violated (wrong type, `bool` as `int`, a non-UTC or naive datetime,
    uppercase hex, size zero or over the cap, a wrong lock name, `lock_acquired_utc`
    before `attempt_started_utc`); frozen; slots; default `repr` holds no assembled
    byte string; `approve` receives `type(subject) is ApprovalSubject` and its digests
    equal the digests of the files the writer is given, and equal the fields of an
    approval a test builds independently.
17. **Public types (§7.2, §7.3).** Exact field and attribute names and types of the
    three result and error types; every cross-field rule; `__all__` equal to §7;
    `standing_blockers` equals `BLOCKERS` and cannot be altered; an error built with a
    malformed value raises `PolicyRefused`. **Vocabulary (§7.4).** (a) The module's
    reason and stage sets (A) equal the 22 and 11 listed, as exact sets. (b) The pinned
    publisher sets (B) equal the 54 reasons and 12 stages listed, and the union of A and
    B has 71 reasons and 22 stages. (c) **Drift:** an AST scan of the publisher source
    yields exactly the pinned sets in both directions (every reachable string pinned,
    every pinned string reachable), fails on a reason argument that is neither a literal
    nor a known template, and is run **on a mutated copy** of the source in a temporary
    directory with one added reason and with one added stage to show it fails; the
    publisher file itself is not edited. (d) Each of the 54 publisher reasons that a
    synthetic run can produce is produced by one and maps to an accepted refusal or
    terminal ending, with the publisher's reason and stage unchanged. (e) A reason or
    stage outside A ∪ B cannot be constructed (`PolicyRefused`), and a publisher report
    carrying one is `untyped` (rule 1), never copied. (f) An `error` of `unknown` and of
    each errno name is accepted from both the publisher and the writer; a lower-case,
    over-long or non-string `error` makes the report `untyped`. (g) A problem code
    failing its pattern becomes `invalid-code`, more than 64 are cut to 64, and a
    collaborator string failing its pattern is never copied. (h) The claim of §7.4 is
    exactly this: A ∪ B closed and exact, C pattern-only; no test or text asserts that
    problem codes or `detail` are a closed set.
18. **Retry (§5.6).** No function, parameter, field, message or docstring of the module
    states or implies that a later attempt, a new attempt id or a new approval is
    allowed; the module has no retry or new-attempt callable; no ending, including a
    refusal with `set_state` `none`, is documented as permitting one.
19. **Base-owned calls keep the base's ending (§5.1.1).** (a) *Not wrapped:* the base
    object holds the caller's own `confirm`, `clock`, `monotonic` and `nonce` (identity)
    and the publisher module's `Syscalls()` instance; `_confirm`, `_clock`,
    `_monotonic`, `_nonce`, `_sys`, `_now`, `run`, `_fail` and `_publish` are the base's
    own functions; `record.call` is `None` whenever a base-owned call runs (checked from
    inside each fake). (b) *Before the writer:* for `confirm`, `clock`, `monotonic`,
    `nonce` (a draw that raises, and a draw that returns a malformed value) and for each
    syscall the base makes before the writer (`geteuid`, `open`, `fstat`, `stat`,
    `flock`, `read`), a fake that raises an `Exception` (and, for the syscalls, an
    `OSError` with a mapped errno, an `OSError` with an unmapped errno giving `unknown`,
    and an `InterruptedError`), then `KeyboardInterrupt`, then `SystemExit`, yields
    `EvidencePublicationRefused` (never a terminal type) with `set_state` `none`,
    `marker_temp_retained` false, and the publisher's reason, stage, error and problems
    (for example `confirmation-failed`/`confirmation` for an `Exception` from `confirm`,
    `interrupted` for a `BaseException` from it); `approve`, the writer and the review
    are never called; nothing is created; the lock is free afterwards. (c) *After the
    writer returned, before rename #2:* the same faults at the temporary file's `open`,
    `write`, `fchown`, `fchmod`, `fsync`, each re-check read, and the final judgement's
    `clock` and `monotonic` yield `EvidencePublicationRefused` with `set_state`
    `named`, marker absent, and `marker_temp_retained` equal to the base's. (d) *At and
    after rename #2:* the same faults at the rename (private and not private), the
    directory sync, the read-back, the post-verification clock and the success-path
    `close` yield `EvidencePublicationRecoveryRequired` with `set_state` `named` and
    `marker_state` `may-exist`, except a rename that failed with the temporary file
    provably still ours, which is `EvidencePublicationRefused` (`marker-exists` on
    `EEXIST`) with `named`. (e) *Parity:* for every case of (b) to (d), the reason, stage,
    error, problems and `temp_retained` equal those of a **standalone**
    `publish_activation_marker` run on the same fakes. (f) *No downgrade, no upgrade:* an
    `Exception` and a `BaseException` raised by a base-owned call while `writer` is
    `returned` and `reviewed` never change `set_state` from `named`, and never produce
    `uncertain`. (g) A second interruption inside the base's own `_fail` after a
    base-owned fault is rule 1, with `marker_state` `may-exist` only if rename #2 was
    attempted. (h) *Guarded-call contrast:* the same fault classes at `approve`, the
    writer and the review (test 15) are recorded by `_guarded`, and the base's report is
    then `PublicationRefused(unexpected)` or `(interrupted)` from `_Handoff`, not from the
    caller's exception.

**Scope guards.**

* Exact-file allowlist for `tools/rp11_evidence_publication.py` in
  `tests/web/test_p3_4_static_assets.py`, with the narrow-allowlist test (no
  `_extra`, no package form), as for the writer.
* AST guard in the new test module: the exact import set; no `__main__`, `argv`,
  `environ`, `getenv`, `run_pass_a`, `time`, `utcnow`, `now`; no absolute-path
  constant; none of the §6 calls; **nothing imports the new module**; `except
  BaseException` appears only in the one `_guarded` wrapper, the one `_run` wrapper
  and the writer-call helper, by function name; no `finally` clause calls a
  collaborator; the module-level public names equal `__all__`.
* One added allowlisted importer, and no other change, in each existing "who imports
  X" guard of `test_rp11_marker_publication`, `test_rp11_evidence_set_writer`,
  `test_rp11_evidence_set`, `test_rp11_evidence_root`, `test_rp11_marker_storage_policy`
  and, where it pins importers, `test_rp11_issuance_observer`; each module's docstring
  statement is updated to match. The publisher's own import-set guard stays exact
  (the hooks add no import).
* **Trust model `/10`.** `/9` says the writer and both reviews "have no caller". The
  slice makes that untrue, so it adds a successor record that changes **only** those
  implementation-state statements, with the pin, exact-wording tests and byte-for-byte
  reconstruction of `/9` and every older digest, and refusal of `/9`, as the `/8` and
  `/9` slices did. No protection, storage rule, refusal, blocker or gate changes.
* `python3 .claude/hooks/test_guards.py` (40 of 40) and `git diff --check`.

## 10. Standing limits and open owner decisions

* **Every blocker stands, including `evidence-set-content-unverified`, and
  `HOST_UNATTESTED`.** A completed result shows one invocation's storage and
  publication mechanics, not authorship, write-once history, retention, confirmation,
  other sets or any host claim. Orchestration under a real lock on the real
  `root:root` path was never exercised; rehearsal is separately gated.
* Checks are descriptor-held and repeated, not an atomic snapshot. Root and the
  directory owners are trusted and can ignore the advisory lock. The publisher's
  accepted final-check-to-rename gap and the gap between the two live-table reads and
  the load are stated, not closed. A close failure on a failure path is detected by
  the new module's override but is not recoverable (§5.4).
* **Owner decisions and what remains open. None blocks writing this inert slice,
  which retries and recovers nothing; whatever is still open blocks any use of it
  beyond that.**
  1. **Retry and manual-recovery policy: decided 2026-12-07** (§5.7), no longer
     open. Disposal of retained artifacts is not decided by it.
  2. **Marker revocation and set-bound recovery: design decisions D1–D10 approved
     2026-12-07**
     ([proposal §2](rp11-marker-revocation-set-bound-recovery-proposal.md#2-decisions-d1-to-d10)),
     design only. The
     [implementation contract](rp11-set-bound-reconciliation-revocation-contract.md)
     is drafted and under independent review, not accepted. Still open: its
     acceptance, the designated operator's name, authentication, and separate
     rehearsal, operational and production authority. No code or execution is
     authorized.
  3. Who may call orchestration, and from what.
  4. Collection of the confirmation and of the owner approval, **and what the owner is
     shown** beyond the digests of `ApprovalSubject`.
  5. Owner, attestor and confirmer authentication.
  6. The 30-second window, if a rehearsal shows an attending owner cannot meet it
     (return the number; do not widen it).
* **Reversible technical details chosen here** (module placement, hooks, the recorder
  and mapper, two root gates, in-memory pre-write judgement, the live-table read,
  builders kept private, the four public types) are the implementer's under baseline
  v1.9 and are covered by the tests of §9.
