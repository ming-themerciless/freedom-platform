# RP-11 marker revocation and set-bound activation recovery — proposal

**D1–D10 RECOMMENDATIONS APPROVED BY PETER AS DESIGN DECISIONS ONLY
(2026-12-07). Nothing here is implemented or authorized for code, execution,
rehearsal, operational or production use. This is not a reviewed implementation
contract.**

2026-12-07 · Author: Claude · Baseline `37a48cd` · Documentation only · Approved
after Codex review · Committed at `0ace57d`

The approval covers the *Recommendation* column of §2. §3 to §7 remain draft
detail: design input to the
[implementation contract](rp11-set-bound-reconciliation-revocation-contract.md),
which is drafted and under independent review, not accepted.

It addresses decision 2 of
[contract §10](rp11-held-lock-evidence-publication-contract.md#10-standing-limits-and-open-owner-decisions)
and touches decisions 3 to 5. It changes no code, test, contract, trust model,
policy value or blocker. It operates within the approved retry and manual-recovery
policy ([contract §5.7](rp11-held-lock-evidence-publication-contract.md#57-owner-approved-retry-and-manual-recovery-policy--2026-12-07))
and does not relax it.

## 1. What exists, and the gaps

| Precursor (all inert) | What it does | What it does not do |
|---|---|---|
| `reconcile_activation_marker` | Under the keeper lock, read-only: judges marker and candidate, syncs, rereads; adopted, inactive or manual recovery | Reads no evidence set; judges against caller-supplied inputs |
| `review_evidence_set_retained_activation` | Loads one selected set and judges it against supplied marker and candidate bytes, host, allowlists, uid and clock | Takes no lock; compares no live mount table; adopts nothing |
| `publish_activation_with_evidence` | Names the set, then publishes the marker, under one lock | Recovers, revokes and retries nothing |
| `retention_ends`, `disposal_problems` | Take a revocation instant and a hold | Nothing records either; disposal always refuses |

Two gaps follow.

* **A public marker is a dead end.** §5.7 blocks every attempt while it exists. It
  is never deleted or replaced, so even an expired or successfully used marker
  blocks all later attempts until a withdrawal workflow exists. The storage policy
  also leaves open how the fixed candidate name is freed.
* **Recovery is not bound to evidence.** A marker can be adopted today although its
  set is missing or differs.

**Not the same thing:** revocation of the *current approval record* already has its
own contract ([rehearsal contract §5](rp11-issuance-rehearsal-contract.md#5-revocation)).
This proposal concerns the *activation marker* only and changes nothing there.

## 2. Decisions D1 to D10

**Peter approved every recommendation below on 2026-12-07, as design decisions
only.** The alternatives were not chosen. "You" in this document means Peter.

* **D2** applies solely to the same activation, set-bound. It confirms that §5.7's
  ban on adopting prior artifacts applies to fresh attempts, and that preservation
  for fresh attempts is unchanged.
* **D8** records intent first; if that fails, revocation does not happen and the
  operator escalates to Peter immediately (§5.1).

**Prerequisite choices still open:**

* **Who the designated operator is.** D5 settles that Peter names one person and
  the form of the command; nobody is named yet.
* **Authentication** of owner, operator, attestor and confirmer (§6).
* **Rehearsal, operational and production authority**, each separate and none
  granted.

There is no automatic recovery and no execution.

| # | Question | Recommendation | Alternative and its cost |
|---|---|---|---|
| D1 | How is a marker withdrawn? | **Move** the marker, and the candidate only if it is the authorized one, to unique retained names without replacing (§5) | A revocation record beside an unmoved marker: every reader must honor it, and the fixed names stay occupied. Expiry only: the dead end stays. Deletion is not offered; it breaks preservation |
| D2 | May recovery still adopt a valid marker, as decided 2026-12-01? | Yes, for **that same activation only**, and only if set-bound (§3). This narrows the 2026-12-01 rule. §5.7's ban on adopting prior artifacts is read as applying to fresh attempts (confirmed 2026-12-07) | Report only: a published, valid marker is never used after an interruption and must be revoked |
| D3 | Must the live mount table equal the set's retained table? | Yes | Retained table only: a later mount change goes unnoticed by recovery |
| D4 | How is the set selected? | The operator states activation id and attempt id; both must equal the marker's. No set is listed or discovered | Derive both from the marker: less typing, no independent statement |
| D5 | Who is the "designated operator" of §5.7, and what may call these? | You name one person; an attended local command run as root. No startup hook, service, bot, web route or agent | Startup-triggered recovery: needs its own design and review |
| D6 | What is your authorization of a revocation? | A fresh record for one act, binding the exact digests (§5) | A standing or verbal authorization: not bound to what was moved |
| D7 | Where do revocation records live? | A new root-only, write-once protected location, apart from the immutable sets. Needs a trust-model successor | Operator notes outside the system: recovery cannot check them |
| D8 | If the intent record cannot be written, may revocation proceed? | No: record first, and accept the degraded state of §5.1, in which an urgently unwanted marker **stays public** until further attended action. This departs from the current-approval rule that nothing stands in the way of revoking | Revoke first, record after: an audit storage failure does not delay withdrawal, but may leave an unaudited change that recovery cannot check |
| D9 | Lock mode for revocation | Wait for the lock, as current-approval revocation does | Non-blocking: simpler, but revocation can be refused while an issuer runs |
| D10 | A marker that is unreadable or not the one authorized | Leave it. Moving it needs a separate attended decision about the keeper as a whole, with its own authorization naming the observed digest | Allow the ordinary workflow to move whatever is there: may withdraw the wrong activation |

Authentication of owner, operator, attestor and confirmer stays undecided (§6).

## 3. Set-bound reconciliation, no content edits, under one keeper lock

**Read-only here means no content edits:** nothing is written, created, renamed or
removed, and no owner, mode or ACL is changed. `fsync` is a durability operation,
not an edit, but it is a durable act: it can commit another writer's pending data.

A new inert composition; the public behavior of the existing publisher,
reconciliation, loader and judges stays unchanged. `load_evidence_set`, and so
`review_evidence_set_retained_activation`, closes every descriptor before
returning and cannot supply this. The composition needs an additive, separately
reviewed held-descriptor read and calls the unchanged
`retained_activation_problems` on its bytes. It takes the one `.lock` with
`LOCK_EX|LOCK_NB`, takes no second lock, and releases it only by closing it last.

1. Require effective uid 0 (the retained judgement's `reconciliation` authority;
   the existing reconciliation checks no uid).
2. Walk to the keeper and take the lock. Contention is manual recovery.
3. Require the evidence-root judgement to equal its standing blockers exactly, as
   the publication gates do. Equality clears nothing.
4. Read **all** revocation records (D7; a complete, bounded listing of that location
   only), sync them and their directory through the descriptors read, and classify
   them (§5.2). Any intent-only hold or uncertain record stops here, **whether the
   marker name is present or absent**.
5. Look at the marker name. If absent, look at the candidate name, sync the keeper,
   check both names again and report as in §4; load nothing as authority.
6. Open marker and candidate once each and keep the descriptors. Require the stated
   activation and attempt (D4) and no completion record for this activation.
7. Open the selected set's files, its directory and the evidence root, keep the
   descriptors, apply the loader's filesystem rules and read through them.
8. Judge those bytes; require the live mount table to equal the retained one (D3).
9. `fsync` those same descriptors: marker, candidate, keeper, every set file, set
   directory and evidence root. The loader syncs nothing, and a crash can leave a
   named set not yet durable.
10. Read again **through the same descriptors** (same bytes and metadata). Check
    that each name, looked up relative to its held directory, still leads to the
    same inode; recheck lock, records and mount table; judge at a new clock reading.
11. Close everything. A failed close is manual recovery.

The result carries fixed codes and digests, including the computed `set_identity`,
the instant, and every standing blocker. The operation records nothing itself; the
operator records the result. The sync and the reading belong to those descriptors;
nothing is claimed about anything opened by path afterwards, including by a later
reader.

### 3.1 What is bound to what

| Subject | Must equal | Source of the current value |
|---|---|---|
| Set directory name | `set_name(activation, attempt)` | operator and marker (D4) |
| Set `marker.json`, `candidate.json` | the keeper's bytes, exactly | read under this lock through held descriptors |
| Retained host: nodename, machine and boot digests | current host | caller-supplied; **how it is obtained is undecided** |
| Retained attestor, confirmer, owner | current allowlists | deployment; listed, not authenticated |
| Retained mount table | live table (D3) | read by the operation |
| Candidate and approval expiry | later than now | injected clock |
| Core manifest, evidence, facts, approval | each other and the marker | the unchanged judges |

**Consequences to accept knowingly.** The retained judgement refuses a changed boot
digest, so **after any reboot a marker is never adopted**. After candidate or
approval expiry it is never adopted either. Both end in manual recovery and then
revocation. The 30-second publication window is not re-judged, as today. Nothing
shows that the original lock was held or who wrote the bytes.

## 4. Fail-closed outcomes

Only the first row is adoption, and it is point-in-time, not a lease. Record states
are defined in §5.2.

| Observed | Outcome | Fresh attempt (§5.7) |
|---|---|---|
| Marker present, everything in §3 holds | consistent; adoptable under D2 | blocked |
| Marker present; set missing, staging only, extra or missing file, wrong owner, mode, ACL or link count | manual recovery | blocked |
| Marker or candidate differs from the set; selector differs from marker | manual recovery | blocked |
| Candidate missing, malformed, or anything expired | manual recovery | blocked |
| Host, boot, mount table or allowlist mismatch | manual recovery | blocked |
| **Intent-only hold**, marker present or absent | manual recovery; revocation unresolved | blocked |
| **Verified completion** with `candidate-unresolved` | withdrawn, never adoptable; manual recovery for the candidate | blocked |
| **Put-back:** a completed activation's marker is public again | manual recovery; revives nothing | blocked |
| Revocation record unreadable, malformed, unmatched or beyond the listing bound | manual recovery; revocation status uncertain | blocked |
| Lock contention, unreadable object, clock fault, change between reads, failed sync or close, interruption, any unexpected error, **no result at all** | manual recovery; marker status uncertain | blocked |
| Marker absent, candidate name occupied, no record above | inactive; nothing adopted | blocked: a fresh candidate needs that name and nothing may replace it |
| Marker and candidate names absent, checked twice under the lock, no record above | inactive; nothing adopted | only under §5.7's other rows, with your authorization |

No row deletes, moves, repairs or replaces anything.

**Gap:** this operation examines one selected set. It cannot verify "absence of
artifacts", list staging directories or find private marker temporary files, all of
which §5.7 relies on. Until a separately reviewed read-only listing exists, that is
the operator's documented reconciliation, and an unverified absence counts as
uncertain.

## 5. Revocation: a separate, audited, owner-authorized workflow

Never a branch of publication, reconciliation or retry. Follows D1 and D6 to D10 as
approved.

**Authorization.** Fresh, from you, for one act: scope `revoke-this-marker`
(the publication approval grants publishing only and never this), activation and
attempt, marker and candidate SHA-256 and size, a fixed reason code, instant and
short expiry. It permits moving those bytes and no others. Effective uid 0 is
required and is not authorization.

**Not preconditions:** an intact or even present evidence set, a passing
reconciliation, a present or matching candidate, an unexpired candidate or an
unchanged boot. Revocation only reduces authority and must work for the states that
fail §4, within the limits of D8 and D10.

Order, under the one keeper lock:

1. Read the records and the marker; require the authorized digest and activation.
   Otherwise change nothing (D10). Finishing an earlier act is the one variation
   (§5.2).
2. Write the **intent record** once, without replacing, and sync it: authorization,
   observed digests and metadata of both names (or absence), the chosen retained
   names, set status as observed, operator, instant.
3. Move the marker to its retained name with `RENAME_NOREPLACE`; sync the keeper.
   This is the withdrawal.
4. Settle the candidate name as exactly one of:

   | Candidate name holds | Action | Recorded outcome |
   |---|---|---|
   | a regular file with the authorized digest and size | move it likewise; sync the keeper | `candidate-retained` |
   | nothing | none; no retained candidate is claimed | `candidate-absent` |
   | anything else, including an unreadable object | **leave it; this workflow has no authority over it** | `candidate-unresolved`, with what could be observed |

5. Read back. Always: public marker absent, retained marker the same bytes and
   inode. Then by outcome. `candidate-retained`: public candidate absent, retained
   file the same bytes and inode. `candidate-absent`: name still absent.
   `candidate-unresolved`: the same object still there, unmoved. A failed or
   contradicting read-back writes no completion.
6. Write the **completion record** once and sync it: the intent's digest, the
   candidate outcome and the read-back instant. Close, lock last.

So a marker withdrawal can be completed and audited with any of the three outcomes.
**`candidate-unresolved` still blocks every fresh attempt.** Moving or otherwise
settling those bytes needs a separate attended decision that this proposal does not
define; clearing the name by hand does not release the hold. `candidate-absent`
leaves the name free, but the disappearance is reported to you and is part of the
reconciliation §5.7 requires before any authorization.

Not covered: a candidate left at the fixed name with no marker, for example after a
clean refusal. This workflow starts from a marker; how that name is freed stays
open.

| Ending or crash point | State | Next |
|---|---|---|
| Stopped before anything of the intent was stored | keeper unchanged, no record | blocked while the marker is public; see §5.1 |
| Intent stored in whole or part, no verified completion | **intent-only hold**, or uncertain if partial | **all attempts and adoption blocked**; reconcile read-only; finishing needs a new authorization; nothing resumes automatically |
| Verified completion, `candidate-unresolved` | withdrawn; candidate held | blocked |
| Verified completion, `candidate-retained` or `candidate-absent` | revoked as of the read-back | a fresh attempt still needs your separate authorization, new attempt id, candidate, confirmation and approval |

### 5.1 Degraded state: the intent record cannot be written

Under D8 as approved, revocation then **does not happen** and the marker stays
public. If nothing of the intent reached storage, no check in §3 can know that
revocation was wanted, and the marker may still be judged consistent. **Candidate or
approval expiry is no safety guarantee here:** it only makes a later judgement
refuse. It withdraws nothing, stops no pass already running, may come too late for
the reason for revoking, and relies on the clock.

The operator stops, runs no adoption, notes the failure outside the system (which
recovery cannot check) and **escalates to you immediately**. You decide what happens
next: restore the audit storage and run this workflow, or take a separate attended
action that this proposal does not define or authorize. If a partial record
remains, it blocks as an uncertain record.

If only the completion record cannot be written, the marker is already withdrawn
and the intent-only hold stands; escalate the same way.

### 5.2 Record states

| State | Means |
|---|---|
| **Intent-only hold** | An intent with no verified completion. The marker may be public, retained or neither: absence of the public marker resolves nothing |
| **Verified completion** | Intent and completion are both well formed and bound to each other, and the reader has synced them through the descriptors it read. Marker absence alone never counts |
| **Put-back** | A verified completion exists, yet that activation's id or marker digest is public again |

A completion without its intent, or any record that cannot be judged, is
**uncertain** and blocks like an intent-only hold. No cancellation of an intent is
proposed.

**Finishing** needs a new authorization naming the unresolved intent, and writes its
own intent and completion; that completion also settles the earlier intent. If the
public marker is already gone, step 1 instead requires the retained marker at the
name, digest and inode the earlier intent recorded, and step 3 only syncs the
keeper. If the marker is in neither place, change nothing: the hold stays and goes
to you. In step 4, an authorized candidate already at its recorded retained name,
same inode, with the public name absent, is `candidate-retained`. A partial record
cannot be named or finished this way; it stays blocked and goes to you. A put-back
marker is withdrawn again only by a new authorized act under new retained names.

**Preservation.** Nothing is deleted, overwritten or reused: marker, candidate, set,
staging directories, temporary files and all records stay. A revoked activation id
is never used again, and putting a retained marker back revives nothing (§3 step 6).
Only a verified completion supplies `revoked_utc` (its read-back instant, the latest
if there are several) for the 90-day retention minimum; an intent supplies none.
While any state is uncertain or held, the `manual-recovery` hold applies. Disposal
stays undefined.

**Limit.** Revocation acts on the next read. It does not stop a pass already running
on an earlier adoption. No ordinary reader exists; any future one must hold at least
`LOCK_SH` through its last use and check for revocation.

## 6. Callers and authentication

* Today nothing calls any of this, and this proposal wires nothing.
* No caller may be wired to the **unbound** `reconcile_activation_marker`;
  adoption would go through §3.
* The only proposed future caller is D5's attended command. Agents never supply,
  infer or replay an owner authorization.
* Allowlists list identities and authenticate nobody, and have no operator role.
  `evidence-set-authorship-unauthenticated` and every other blocker, including
  `HOST_UNATTESTED`, stay. **Use on a real host needs the authentication decision
  first;** this proposal does not make it.

## 7. Gates, in order

None is opened by approving D1 to D10.

1. **Decisions D1 to D10** (approved 2026-12-07), then Codex read-only review of the
   resulting implementation contract. **This review is the current gate; the
   [contract](rp11-set-bound-reconciliation-revocation-contract.md) is drafted and
   not accepted.**
2. **Inert set-bound reconciliation**, with the record formats, their location, the
   trust-model successor and the read side of §5.2, because §3 cannot report
   adoptable or inactive without them. Synthetic tests only, no caller; Codex review.
3. **Inert revocation** (the write side), with a check that keeper and evidence
   observers tolerate the new retained names; Codex review.
4. **Rehearsal** on the disposable host with synthetic data, only on your explicit
   authorization. At least: each row of §4; crash or kill at every revocation step;
   lock contention against a live publisher; reboot; changed mount table; missing or
   altered set; each candidate outcome; intent-only hold with the marker public and
   absent; failed intent and completion writes; put-back of a revoked marker;
   non-root refusal; a following fresh attempt that leaves every retained artifact
   byte-identical. Any mismatch stops it, preserves the state and repairs nothing. A
   returned `fsync` is still not proof against power loss.
5. **Production use:** separate attended authorization, after authentication,
   callers, the operator procedure and rehearsal results are accepted.

Out of scope: disposal, automatic or startup recovery, retry, the 30-second window,
approval collection, provisioning and every operational act.
