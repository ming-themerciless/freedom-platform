# RP-11 set-bound reconciliation and marker revocation — implementation contract

2026-12-07 · Author: Claude · Baseline `37a48cd` · Documentation only · Committed at `0ace57d` ·
**Codex implementation-contract review findings remediated and Peter's OQ-1 to
OQ-10 decisions recorded (§11); awaiting independent re-review. Not accepted**

**This contract authorizes no code, execution, rehearsal, host contact, operational
or production act.** It turns the approved design decisions D1–D10
([proposal §2](rp11-marker-revocation-set-bound-recovery-proposal.md#2-decisions-d1-to-d10))
into something implementable as inert, unwired, synthetically tested slices. It
stays within the retry and manual-recovery policy
([publication contract §5.7](rp11-held-lock-evidence-publication-contract.md#57-owner-approved-retry-and-manual-recovery-policy--2026-12-07))
and relaxes nothing there. Current-approval revocation
([rehearsal contract §5](rp11-issuance-rehearsal-contract.md#5-revocation)) is a
different thing and is unchanged.

Where this contract and D1–D10 disagree, D1–D10 win and the disagreement is a defect.
§11 records Peter's decisions on OQ-1 to OQ-10, the prerequisites of any real use and
what is still **not** decided.

## 1. Scope

| Delivered by the slices of §10 | Not delivered |
|---|---|
| Record formats, their storage location and a pure classifier | Any caller, command line, startup hook, service, bot or web route |
| Set-bound reconciliation (no content edits) | Automatic or startup recovery, retry |
| Marker revocation and finishing of an unfinished revocation | Disposal; freeing a candidate name that has no marker |
| Trust-model successor and its pin | Operator naming, authentication, host-identity collection |
| | Any change to publication behavior, the 30-second window or a blocker |

## 2. Invariants

Each is testable; §10 names the tests.

* **I-1 One lock.** The keeper's `.lock` is the only lock. Reconciliation takes
  `LOCK_EX|LOCK_NB`; revocation takes `LOCK_EX` and waits (D9). No second lock, no
  `LOCK_SH`, no `LOCK_UN`: the lock is released by closing its descriptor, **last**.
  The record store has no lock of its own; every read or write of it happens under
  the keeper lock.
* **I-2 Nothing is destroyed.** No unlink, rmdir, truncate, replacing rename or
  rewrite of any marker, candidate, set, record, staging directory or temporary
  file. The only name changes are the no-replace moves of §7 and the no-replace
  linking of new records.
* **I-3 Intent before withdrawal.** The marker is not moved unless the intent record
  is linked, its directory synced and the record read back (D8).
* **I-4 Withdrawal before completion.** A completion record is written only after the
  moves are synced and read back.
* **I-5 Exact bytes.** Revocation moves only a marker, and only a candidate, whose
  SHA-256 and size the authorization states (D1, D10).
* **I-6 Descriptor continuity.** What is judged is what was read through held
  descriptors, what is synced is those descriptors, and the second reading uses the
  same descriptors. A name is accepted only while it still leads to that inode.
* **I-7 Uncertainty blocks.** Anything unreadable, malformed, unexpected, unbounded,
  changed or unreported is never read as "absent", "no record" or "inactive".
* **I-8 No record revives anything.** No record, absence of a record or put-back
  makes a revoked activation adoptable.
* **I-9 Authority is separate from privilege.** Effective uid 0 is required and is
  never authorization. Revocation needs a fresh owner authorization for one act (D6).
* **I-10 Blockers stand.** Every result carries every standing blocker, including
  `HOST_UNATTESTED`. No outcome removes one.
* **I-11 Point in time.** Adoption is not a lease; nothing is claimed after the
  descriptors close.

## 3. Binding

The caller selects a set only by `activation_id` and `attempt_id` (D4). No argument
selects a path, name, policy, uid, mode, cap, mount table, syscall layer or
relaxation. The publisher policy is built from `publication_policy_values(actors)`.

| Subject | Must equal | Source |
|---|---|---|
| Marker's `activation_id` and `attempt_id` | the stated identifiers | operator statement |
| Set directory name | `set_name(activation_id, attempt_id)` | derived |
| Set `marker.json`, `candidate.json` | keeper bytes, exactly | held descriptors, under the lock |
| Retained host | current `HostIdentity` | injected, **synthetic only**; real use needs a reviewed local host observation (OQ-10) |
| Retained attestor, confirmer, owner | `ActorAllowlists` | deployment; listed, not authenticated |
| Retained mount table | live table, as parsed facts (D3) | fixed `MOUNT_TABLE` |
| Candidate and approval expiry | later than now | injected clock |
| Core files, manifest, facts, approval | each other and the marker | unchanged `retained_activation_problems` |

Accepted consequences (proposal §3.1): after a reboot, a mount change or an expiry a
marker is never adopted; it ends in manual recovery and then revocation.

**Also a consequence:** the marker binds the trust-model version and digest. The
successor of §10 slice 1 therefore makes any marker made under `/10` unadoptable.
Revocation checks the marker's form, activation and attempt, **not** its trust-model
fields, so such a marker stays revocable. No real marker exists today.

## 4. Revocation record store (D7)

### 4.1 Location

Selected, not provisioned, reversible while unprovisioned:

* `REVOCATION_ROOT = "/var/lib/fb-rp11-activation-revocation"`, a sibling of the
  keeper and evidence root, `root:root` `0700`; record files `root:root` `0400`, one
  link, no POSIX ACL; ancestors as for the evidence root.
* Flat directory. No subdirectory, no persisted index.
* Judged before use by the same rules as the evidence root (chain, ownership, mode,
  ACL, mount alias, shadow, any mount at or inside it). Its standing blockers are
  `revocation-root-mount-residual-unevidenced`,
  `revocation-record-authorship-unauthenticated`,
  `revocation-history-unproven` and `HOST_UNATTESTED`.
* **A missing or non-conforming store is not an empty store** (I-7). Nothing creates
  it. An existing, conforming, empty store means "no records", which
  `revocation-history-unproven` qualifies: root can remove records unseen.

### 4.2 Names and bounds

```text
<activation_id>.<act_id>.intent.json
<activation_id>.<act_id>.completion.json
```

`act_id` is 32 lowercase hex, stated in the authorization, unique across the whole
store. Any other entry, hidden names included, makes the store **uncertain**.

Caps (reversible): `MAX_RECORD_ENTRIES = 128`, `MAX_RECORD = 8192` bytes. The listing
stops at entry 129 and is then uncertain. The cap also keeps held descriptors well
inside the default limit of 1024. **The 128-entry cap is approved for synthetic use
only** (OQ-3). Admission and the capacity limit on finishing are §7.6.

### 4.3 Schemas

Canonical bytes (`application.rp11.canonical`), exact key sets, no `null`; absence is
the string `"absent"`. Instants use the microsecond UTC spelling already used by the
approval. Integers are exact `int`, never `bool`.

**Authorization** (`rp11-marker-revocation-authorization/1`), supplied to the call
and embedded whole in the intent:

| Field | Rule |
|---|---|
| `schema`, `scope` | fixed; scope is exactly `revoke-this-marker` |
| `act_id` | 32 hex, unused |
| `activation_id`, `attempt_id` | existing forms |
| `marker_sha256`, `marker_size` | 64 hex; 1 to 8192 |
| `candidate_sha256`, `candidate_size` | 64 hex; 1 to `MAX_CANDIDATE` |
| `reason` | closed set, approved for version 1 (OQ-5): `no-longer-needed`, `expired`, `reconciliation-failed`, `put-back`, `suspected-compromise` |
| `owner` | `{identity, role}`, listed in `ActorAllowlists.owners` |
| `authorized_utc`, `expires_utc` | `authorized <= now < expires`; `expires - authorized` at most 900 s; judged after the lock wait and again before each move (OQ-4) |
| `finishes` | `"absent"`, or `{act_id, intent_sha256}` of the unfinished intent |

The candidate digest governs only whether the candidate is moved. It is not required
to equal what the marker states.

**Object observation**, one of:

* `{"state": "absent"}`
* `{"state": "file", "sha256", "size", "dev", "ino", "mode", "uid", "gid", "nlink"}`
* `{"state": "unreadable", "kind", "dev", "ino"}`, `kind` one of `symlink`,
  `not-regular`, `oversize`, `empty`, `read-failed`, `unknown`; `dev` and `ino` are
  `"absent"` if even `lstat` failed.

**Intent** (`rp11-marker-revocation-intent/1`):

| Field | Meaning |
|---|---|
| `schema`, `authorization` | the object above |
| `operator_stated` | one bounded text; **compared with nothing**, so synthetic only (OQ-6) |
| `intended_utc` | clock reading, within the authorization window |
| `marker_name`, `marker` | where the marker was read (public or an earlier retained name); a `file` observation |
| `candidate` | observation of the public candidate name |
| `marker_retained_name` | `revoked.<act_id>.activation-marker.json` |
| `candidate_retained_name` | `revoked.<act_id>.approval-candidate.json` |
| `set_status` | `metadata-conforms`, `absent` or `unverified`; **never gates** |

**Completion** (`rp11-marker-revocation-completion/1`):

| Field | Meaning |
|---|---|
| `schema`, `activation_id`, `act_id` | equal the name and the intent |
| `intent_sha256`, `intent_size` | of the intent's exact bytes |
| `marker_retained_name` | where the marker actually is |
| `marker` | `file` observation at that name after the move |
| `candidate_outcome` | `candidate-retained`, `candidate-absent`, `candidate-unresolved` |
| `candidate_retained_name` | a name only for `candidate-retained`, else `"absent"` |
| `candidate` | observation matching the outcome |
| `read_back_utc` | not earlier than `intended_utc` |

### 4.4 Held reader, pure classifier and indexed lookup

There is no stored index, because it would need replacement. Two parts have separate
duties, and neither does the other's.

**Held store reader** (slice 2; all the I/O). It sees names, metadata and objects. It
judges the store (§4.1), makes one **complete bounded listing**, checks every name
against §4.2, and for each entry requires **before opening** a regular file, not a
symlink, `root:root` `0400`, one link and a size from 1 to `MAX_RECORD`. It opens and
holds each, requires the opened object to be the one examined, requires no POSIX ACL,
reads exactly its size, `fsync`s each and then the store, lists again, and rereads
bytes, metadata, ACL and name-to-inode through the same descriptors.

It ends in exactly one of:

* `RecordsHeld`: the `(name, bytes)` pairs of every entry, with the descriptors; or
* `RecordsRefused(code)`: **no pairs, no partial index and no classifier call**. The
  fixed codes are `store-missing`, `store-nonconforming`, `entry-name`,
  `entry-count`, `entry-type`, `entry-owner`, `entry-mode`, `entry-links`,
  `entry-acl`, `entry-size`, `entry-unreadable` (a failed open, stat, ACL query, read
  or sync of the store or an entry) and `entry-changed`.

**Pure classifier** (slice 1). It takes only a tuple of `(name, bytes)` pairs. It sees
no metadata and **judges nothing about ownership, mode, links, ACL, file type or
readability**; from pairs alone it cannot know that a record was ever protected. It
returns:

* **uncertain**: any name outside §4.2, a repeated name or more than
  `MAX_RECORD_ENTRIES` pairs; any empty, oversize, non-canonical or ill-formed record;
  a name that disagrees with its content; a completion without its intent or with a
  different intent digest or size; fields inconsistent with each other or the outcome;
  a repeated `act_id`; a `finishes` that names no intent, a different digest, a
  different activation, different marker or candidate digests, an intent that has its
  own completion, or an intent already named by another `finishes`; or a cycle.
* otherwise an index by `act_id`, `activation_id` and marker digest and, per intent:
  **completed** (its own completion, or that of a later intent whose `finishes` chain
  reaches it) or **unfinished**.
* `unresolved_candidate`: any completion with `candidate-unresolved`. Its observation
  may carry the authorized digest and size when owner, group, mode or link count do
  not conform (§7.4); that is not an inconsistency.
* `revoked`: activation ids and marker digests of completed intents, with
  `revoked_utc` = the latest `read_back_utc` per activation.

**Composition.** `RecordsRefused` and classifier **uncertain** are one outcome,
**records uncertain**. Reconciliation reports
`SetBoundManualRecovery(reason="records-uncertain")`, with the fixed code in
`problems`. Revocation reports `RevocationRefused(reason="records-uncertain")` before
its intent `linkat`, and `RevocationRecoveryRequired` after it. No index,
`revoked_utc` or "no records" is derived from either. The one exception to the code:
a difference found by the later reread of §5.1 step 11 is reported as `changed`,
equally manual recovery.

**Verified completion** means classified completed **from the `RecordsHeld` pairs of
the current operation**. Only that supplies `revoked_utc` to `retention_ends`; a
classification of pairs from anywhere else supplies none, and neither does an intent.
Anything unfinished or uncertain keeps the `manual-recovery` hold.

## 5. Set-bound reconciliation (D2, D3, D4)

New module. `reconcile_activation_marker`, the loader, both reviews and both judges
keep their public behavior. No caller may ever be wired to the unbound
`reconcile_activation_marker`.

```text
reconcile_activation_with_set(
    *, activation_id: str, attempt_id: str, host: HostIdentity,
    actors: ActorAllowlists, clock: Callable[[], datetime],
    monotonic: Callable[[], float],
) -> SetBoundAdopted | SetBoundInactive | SetBoundManualRecovery
```

**No content edits.** Nothing is written, created, renamed, removed, or re-owned or
re-moded. `fsync` is the one durable act. The syscall facade refuses every writing
open, `O_TMPFILE` included, as the existing reconciliation's does.

### 5.1 Order

| # | Step | Descriptors |
|---|---|---|
| 1 | Check argument types and identifier forms; no system call | none |
| 2 | Require effective uid 0 (`mutation_authority_problems("reconciliation")`) | none |
| 3 | Walk to the keeper; take `LOCK_EX\|LOCK_NB` | keeper chain, lock (held to the end) |
| 4 | Evidence-root judgement must equal its blockers exactly | observer's own, closed |
| 5 | Open and judge the record store; read, sync and classify all records (§4.4). Stop on uncertain, unfinished or unresolved candidate, **whether or not a marker is public** | store chain, every record (held) |
| 6 | Look at the marker name. Absent: look at the candidate name, `fsync` the keeper, check keeper, lock, records and marker absence again, look at the candidate again; report `SetBoundInactive` | none new |
| 7 | Open marker and candidate once and hold them; apply the publisher's protected-file rules; parse the marker; require the stated identifiers; refuse put-back | marker, candidate (held) |
| 8 | Hold the selected set under the loader's rules and read it (§5.2) | evidence chain, set directory, 17 files (held) |
| 9 | Judge those bytes with `retained_activation_problems` at a clock reading; **first mount comparison** (§5.2): the seam's first live table, encoded, equals the retained `mount-table.json` bytes | — |
| 10 | `fsync` in this order: marker, candidate, keeper, 17 set files, set directory, evidence root | same descriptors |
| 11 | Reread through the same descriptors: bytes and metadata identical; each name still leads to its inode; relist and reread records; check keeper and lock; judge again at a **new** clock reading (`verified_utc`) | same descriptors |
| 12 | The set seam's final file, listing and directory rechecks; then, **last**, the second live table: raw bytes equal to the first, **and the final mount comparison** with the retained bytes (§5.2) | same descriptors |
| 13 | Close everything, lock last. Any close failure is manual recovery | — |

### 5.2 The one additive seam and the mount comparison

`load_evidence_set` closes everything before returning, so it cannot serve. Add to
`rp11_evidence_set` one **private** function that runs the existing `_examine`
sequence and calls a continuation while the root, set directory and file descriptors
are still held, after the loader's size and policy requirements and double read.
Steps 9 to 11 of §5.1 run inside that continuation. The permitted internal changes
are passing it the directory descriptors, which `_examine` does not do today, and
adding the final comparison below after `_examine`'s last table reading.
`observe_evidence_set`, `load_evidence_set` and both reviews are unchanged in
signature, order, results and refusals.

`retained_activation_problems` takes no live table: it judges with the retained one.
The live comparison is therefore this composition's own duty. It is made twice,
against the exact bytes of the set's `mount-table.json` read through its held
descriptor (**R**).

1. **First reading T1.** `_examine` reads `MOUNT_TABLE` before it opens the set and
   parses it into the facts it hands the continuation. At step 9 the canonical
   encoding of those facts must equal R byte for byte. The encoding is the one the
   publisher stores, held in one place or proven byte-equal by test.
2. **Final reading T2.** After every sync, reread and recheck, as the last
   observation: T2's raw bytes equal T1's, as today, **and** T2, parsed and encoded
   afresh, equals R as reread at step 11. T2 equal to T1 is not by itself accepted as
   the comparison with R.

The **stable observation** is T1 and T2 byte-identical, with the judgement, every
sync and every reread of set, marker, candidate and records between them. A failed
first comparison is `judgement-refused` with `evidence-mount-table-changed`. A failed
T2 reading, T2 differing from T1 or a failed final comparison is `changed`. Adoption
is decided only after step 12 returns.

**Limits.** Two readings are not a watch: a mount added and removed between them, or
added after T2, is not seen. Against R, parsed facts are compared (D3), so a raw
difference the parser discards is not seen there; T1 against T2 compares raw bytes.
The table is this process's mount namespace, and that `MOUNT_TABLE` shows the real
one is an assumption. The evidence-root (step 4) and store judgements read their own
tables, which are not tied to T1 or T2. Marker, candidate and records are not reread
after step 11; only the advisory lock keeps cooperating writers out during step 12.

### 5.3 Results

`SetBoundAdopted`: `marker_sha256`, `marker_size`, `candidate_sha256`,
`set_identity`, `candidate_expires_utc`, `verified_utc`, `standing_blockers`.

`SetBoundInactive`: `checked_utc`, `candidate_name_occupied`, `standing_blockers`.

`SetBoundManualRecovery`: `reason`, `stage`, `error` (errno name), `problems` (fixed
codes), `standing_blockers`. No path, content, mount text or exception text.

The function never raises for a state; every exception, interruption included,
becomes manual recovery. **No result at all is treated as manual recovery.**

| Observed (first match) | Result / `reason` | Fresh attempt (§5.7 policy) |
|---|---|---|
| Lock contention, failed gate, any unexpected error | manual recovery | blocked |
| `RecordsRefused`, or classifier uncertain (§4.4) | `records-uncertain` | blocked |
| Unfinished intent, marker public or absent | `revocation-unfinished` | blocked |
| Verified completion with `candidate-unresolved` | `candidate-unresolved` | blocked |
| Marker and candidate names absent, checked twice | inactive | only under §5.7's other rows, with Peter's authorization |
| Marker absent, candidate name occupied (any object) | inactive, `candidate_name_occupied` | blocked |
| Public marker's activation or digest is revoked | `put-back` | blocked |
| Marker unreadable, malformed or unprotected | `marker-refused` | blocked |
| Selector differs from marker | `selector-mismatch` | blocked |
| **Candidate absent** beside a marker | `candidate-missing` | blocked |
| **Candidate differs** from marker or set | `judgement-refused`, with the judge's codes (such as `evidence-candidate-mismatch`) | blocked |
| Set absent, staging only, missing or extra file, wrong metadata | `set-refused` | blocked |
| Host, boot, mount, allowlist, expiry, manifest or approval fault | `judgement-refused` | blocked |
| Change between reads, failed sync or close | `changed`, `syscall-failed`, `close-failed` | blocked |
| Everything in §3 and §5.1 holds | adopted | blocked |

No row moves, deletes, repairs or replaces anything. **Limit:** one selected set is
examined. Other sets, staging directories and marker temporary files are not listed,
so §5.7's "absence of artifacts verified" stays the operator's documented
reconciliation, and unverified absence counts as uncertain.

## 6. Revocation interface

```text
revoke_activation_marker(
    *, authorization: bytes, operator_stated: str, actors: ActorAllowlists,
    clock: Callable[[], datetime], monotonic: Callable[[], float],
) -> RevocationCompleted | RevocationAlreadyCompleted
     | RevocationRefused | RevocationRecoveryRequired
```

**Not preconditions:** an intact or present set, a passing reconciliation, a present
or matching candidate, an unexpired candidate, an unchanged boot or mount table or a
passing evidence-root judgement. The record store judgement **is** a precondition
(D8), and so is the marker's protection (OQ-7): the publisher's owner, group, mode and
link count. A marker with the authorized bytes but any of these wrong is preserved
where it is and escalated; the ordinary workflow does not move it. The publisher's
rules judge no ACL on the marker or candidate, and OQ-7 adds none.

## 7. Revocation procedure

### 7.1 Writing one record

No named partial record may ever result:

1. open an unnamed file in the store (`O_TMPFILE|O_WRONLY`, `0400`);
2. write every byte (bounded calls); set and check owner and mode; `fsync` it;
3. `linkat` it to its record name. `linkat` never replaces. No fallback;
4. `fsync` the store;
5. open the name, require the same inode, one link and the exact bytes.

Descriptors are held until the end of the act. If the filesystem lacks support, the
record cannot be written and I-3 applies.

### 7.2 Order

| # | Step |
|---|---|
| 1 | Check types and the authorization's canonical form; no system call |
| 2 | Require effective uid 0 (`mutation_authority_problems("revocation")`) |
| 3 | Walk to the keeper; take `LOCK_EX`, waiting. **After** acquiring, check the chain and that `.lock` still names the held inode |
| 4 | Open, judge, read, sync and classify the store. Apply replay (§8) and the acts permitted (below). Apply capacity admission (§7.6) |
| 5 | First clock reading **after the wait**; judge owner listing and authorization window |
| 6 | Locate and hold the marker (§7.3). Require regular file, the publisher's owner, group, mode and link count (OQ-7), authorized digest and size, marker form, authorized activation and attempt. Else change nothing (D10) |
| 7 | Observe the candidate name (never open a non-regular object); hold it if it is a readable regular file. Observe `set_status` |
| 8 | Require both chosen retained names absent. `fsync` marker, held candidate and keeper |
| 9 | Write the **intent** (§7.1) |
| 10 | Recheck lock, keeper, marker name, inode and protection, retained name absent, authorization unexpired at a new clock reading |
| 11 | `renameat2(RENAME_NOREPLACE)` marker to its retained name; `fsync` keeper. **This is the withdrawal** |
| 12 | Settle the candidate (§7.4) |
| 13 | Read back (§7.5) |
| 14 | Write the **completion** (§7.1) |
| 15 | Close everything, lock last |

**Acts permitted.** With no uncertainty and no unfinished intent: an act with
`finishes = "absent"`. With an unfinished intent: only an act whose `finishes` names
the **latest** intent of that chain. With an uncertain store: none. Requiring a
finishing act for the *same* activation follows proposal §5.2. Ordinary revocation
also stops, changing nothing, for *another* activation's marker while an intent is
unfinished, and for every act on an uncertain store; the operator escalates to Peter
(OQ-1). Attended recovery from either state is separate, and this contract neither
defines nor authorizes it. **Accepted cost:** an unwanted marker can stay public
until then.

A rename changes `ctime`. "Same file" after a move means: same inode on the keeper's
device, same mode, owner, group, link count, size, `mtime_ns` and bytes.

### 7.3 Locating the marker, including finishing

* Public name holds the authorized marker: move it (step 11) to this act's name. This
  includes a put-back.
* `finishes` present and the public name is absent: exactly one retained name recorded
  along the chain must hold a file with the authorized digest and size, the recorded
  inode, on the keeper's device. Step 11 then only `fsync`s the keeper, and the
  completion names that retained name.
* Public name holds anything else, or the marker is in neither place: change nothing.
  The hold stays and goes to Peter.
* No `finishes` and no public marker: refused. This workflow starts from a marker.
* The marker, public or retained, or a retained candidate recorded along the chain,
  lacks the publisher's owner, group, mode or link count: change nothing, preserve and
  escalate (OQ-7).

### 7.4 The candidate

| Public candidate name | Action | Outcome |
|---|---|---|
| Regular file, authorized digest and size, publisher's owner, group, mode and link count | recheck, including authorization unexpired at a new clock reading; move without replacing, `fsync` keeper | `candidate-retained` |
| Absent, and (finishing only) the authorized candidate is at a retained name recorded along the chain, same inode | `fsync` keeper | `candidate-retained`, that name |
| Absent otherwise | none | `candidate-absent` |
| **Anything else**: other bytes, wrong owner, group, mode or link count, non-regular, unreadable, oversize | **leave it** | `candidate-unresolved`, with the observation |

`candidate-unresolved` still withdraws the marker and still blocks every fresh
attempt. The hold stays until a separately authorized act has identified and preserved
the object; clearing the filename is not enough (OQ-2). That act and how it releases
the hold are not defined here, so these slices release nothing. `candidate-absent` is
reported to Peter and is part of §5.7's reconciliation.

OQ-7 was put about the marker. Applying the same protection rule to the candidate is
this contract's stricter choice, for review.

If the authorization has expired at the candidate recheck, the candidate is not moved
and no completion is written: `RevocationRecoveryRequired`, and the intent stays
unfinished.

### 7.5 Read-back before completion

Public marker absent; retained marker the same file. Then: retained candidate, the
public name absent and the retained file the same; absent, still absent; unresolved,
the same observation, unmoved. Check keeper and lock; take `read_back_utc`. A failed
or contradicting read-back writes **no** completion.

The read-back does not re-judge the authorization window: after the last move (step 11,
or the candidate move of step 12) the act only records what happened.

### 7.6 Capacity: admission, reservation and the case it cannot finish

Every act, finishing included, writes its **own** intent before it moves anything and
its own completion after (I-3, I-4). No act reuses an earlier intent, writes a
completion alone or skips the intent to save a slot.

With `n` entries present:

| Act | Admitted only if | Why |
|---|---|---|
| Fresh (`finishes = "absent"`) | `n + 4 <= 128` | its two records, plus two held back for **one** finishing act should it stop |
| Finishing | `n + 2 <= 128` | its own two records |

Otherwise `RevocationRefused(reason="capacity")` with nothing changed. The two held
back are an admission rule, not files: no placeholder is created. Replay (§8) writes
nothing and needs no room. Under the acts permitted (§7.2) at most one chain is
unfinished, because no fresh act starts while one exists, so one reservation is not
shared while every writer is this code. A fresh act interrupted once therefore always
leaves **room** for one finishing act; room is not success, which §7.3 still governs.

**The reservation is bounded: it does not cover any number of interruptions.** The
exact case at the cap:

| Step | Entries after | State |
|---|---|---|
| Store holds 124 records of completed acts | 124 | |
| Fresh act A admitted (`124 + 4 = 128`); stops after its intent is durable | 125 | A unfinished; marker public |
| Finishing act B admitted (`125 + 2 = 127`) and completes | 127 | A and B settled |
| *or* B stops after its intent | 126 | chain A, B unfinished |
| Then finishing act C admitted (`126 + 2 = 128`) and completes | 128 | settled; store full |
| *or* C stops after its intent | **127** | chain A, B, C unfinished |
| Finishing act D needs `127 + 2 = 129` | 127 | refused: **no act can finish** |

In the last row one slot is free, enough for an intent but not for its completion, so
nothing is written. The chain stays unfinished: all adoption and every fresh attempt
stay blocked, the marker stays **wherever the chain left it, possibly still public**,
and this workflow cannot then withdraw it. Separately, a store holding 125 or more
entries admits no fresh act at all, so a marker published then has no defined exit
(publication does not yet read the store, OQ-8).

No larger reservation closes this, because any finite one is exhausted by enough
interruptions, and records are never disposed of (I-2). **The 128-entry cap is for
synthetic use only. Real use first needs a reviewed capacity and recovery design that
covers repeated interruption** (OQ-3). That design is not written. In these slices,
change nothing and escalate to Peter; they must test these rows.

## 8. Endings, idempotency and crashes

| Result | Means |
|---|---|
| `RevocationCompleted` | marker withdrawn, completion durable and read back; carries `candidate_outcome` |
| `RevocationAlreadyCompleted` | replay of a completed act; nothing written |
| `RevocationRefused` | the intent `linkat` was never called: **keeper and store unchanged**; a public marker stays public. The operator runs no adoption and **escalates to Peter immediately** (proposal §5.1) |
| `RevocationRecoveryRequired` | terminal: `linkat` was called. States `intent`, `marker`, `candidate`, `completion` as `unchanged` or `uncertain`. Escalate; nothing resumes |

From the moment the intent `linkat` is called, no error or interruption may end as
`RevocationRefused`. Any other escape or missing report is treated as recovery
required.

**Replay.** `act_id` is the idempotency key.

* Same authorization bytes, act completed, that marker not public: report
  `RevocationAlreadyCompleted` after syncing the records and the keeper. Expiry does
  not matter, because nothing is changed.
* Same, but that activation or digest is public again: refused, `put-back`. A new act
  with a new authorization is required.
* `act_id` known with other bytes: refused, `authorization-reused`.
* `act_id` known and unfinished: refused, `new-authorization-required`.

Finishing writes its own intent and completion; its completion settles the chain.
Reconciliation is repeatable and keeps no state.

| Stopped (process or host) | What may remain | Classified as | Next |
|---|---|---|---|
| Before the intent `linkat` | nothing | no record | marker still public; escalate if it was urgent |
| After `linkat`, before the store sync | intent or nothing | unfinished or no record | marker untouched |
| Intent durable, before the move | intent; public marker | unfinished | blocked; finishing needs a new authorization |
| After the move, before keeper sync | either name | unfinished | same |
| Marker moved, candidate not settled | retained marker | unfinished | same |
| Moves done, before completion `linkat` | retained files | unfinished | same |
| After completion `linkat`, before sync | completion or not | completed or unfinished, by what is there | reader decides after its own sync |
| After completion sync, no report | full records | completed | a later read verifies it; the operator treats the lost report as recovery required until then |

**Limit.** A successful `fsync` by a later reader does not prove durability of bytes
whose earlier `fsync` failed, and no returned `fsync` proves survival of power loss.

## 9. Authority boundaries

* Root is trusted and can ignore the advisory lock, edit records or move names
  between a check and the next call. Checks are repeated, not atomic.
* Owner and operator values are statements. Allowlists authenticate nobody.
  **Fabricated records that agree with each other pass.**
* Agents never supply, infer or replay an owner authorization for a real act. Tests
  use invented identities only.
* No ordinary reader exists. A future one must hold at least `LOCK_SH` through its
  last use and consult the records. Revocation does not stop a pass already running.
* **The publisher and orchestrator do not read revocation records.** The blocks of
  §5.3 and the rule that a revoked activation id is never reused are **policy, not
  mechanically enforced at publication**. Before real use, publication must consult
  the records under the same keeper lock and refuse (OQ-8, P-4 of §11.2).
* **Preventing rogue server activity** (Peter, 2026-12-07): authentication and
  authorization requirements, least privilege, audited operator access and the
  existing confidentiality and production boundaries are preserved. Nothing here or
  in §11 relaxes privacy.
* Use on any real host needs every prerequisite of §11.2. No rehearsal, operational
  or production authority is granted.

## 10. Slices, in dependency order

Synthetic only: temporary trees, invented bytes and identities, fakes, injected
clocks, unprivileged, with policy constants replaced at the modules that bind them.
No test touches a real root, a host or `oracle-test`. Each slice gets a Codex
read-only review before the next. Slices 1 and 2 together are proposal gate 2;
slice 3 is gate 3. No slice is assigned by this document.

Every slice also updates the exact-file scope allowlist
(`tests/web/test_p3_4_static_assets.py`), the "who imports X" guards and the affected
module docstrings, and passes `python3 .claude/hooks/test_guards.py` and
`git diff --check`. Nothing imports the newest module.

### Slice 1 — record forms, classifier, location (no I/O)

`tools/rp11_revocation_records.py`; location constants in
`rp11_marker_storage_policy`; trust-model successor `/11` and pin. `/11` adds the
store and its records to the protected objects with the blockers of §4.1, **adds no
TM assumption and changes no confirmation or set file** (approved for synthetic use,
with the standing blockers and no new confirmation, OQ-9). `/10` and older
digests reconstruct byte for byte and `/10` is refused.

Acceptance:

1. Each schema round-trips; every missing, extra, mistyped, `bool`-for-`int`,
   non-canonical, oversize or out-of-set value refuses.
2. A table covers every classifier uncertainty cause of §4.4, one case each. The
   classifier's signature admits no metadata.
3. Chains: A unfinished; B finishes A; C finishes B; completion of C settles A, B and
   C; a fork, cycle or cross-activation link is uncertain.
4. `revoked_utc` is the latest verified read-back; an intent supplies none.
5. The classifier makes no filesystem or clock call.

### Slice 2 — store reader, held-set seam, set-bound reconciliation

`tools/rp11_set_bound_reconciliation.py` and the seam of §5.2.

Acceptance:

1. One trace gives the order of §5.1; one `flock(LOCK_EX|LOCK_NB)`; lock closed
   last; a second locker is refused at every step and succeeds afterwards.
2. `fsync` targets are exactly the descriptors read, in the §5.1 order; the second
   readings use the same descriptor numbers.
3. One test per row of §5.3, including candidate absent, candidate differing from the
   marker only, from the set only, and a candidate present with no marker.
4. Records stop before the marker is opened, with the marker both public and absent.
   One test per `RecordsRefused` code, each asserting `records-uncertain` and no
   classifier call, and for faults seen before opening, no open of that entry.
5. A byte, metadata, name-to-inode, listing, record or mount change injected between
   the reads is manual recovery. For the mount table, separately: T1 not matching R;
   T2 differing from T1; and, with an injected parser or encoder, T2 not matching R.
   Each prevents adoption, and the trace shows T2 after every other read and sync.
6. Fault, `KeyboardInterrupt` and `SystemExit` at every system call and close return
   manual recovery; no descriptor stays open.
7. The facade refuses writing opens; the tree is identical before and after every case.
8. Non-root refuses before any open. Blockers appear in every result.
9. Existing loader, review, recovery and publisher tests pass unchanged apart from
   importer guards.

### Slice 3 — revocation writer

`tools/rp11_marker_revocation.py`. OQ-1 is answered (§7.2); assignment is still
separate.

Acceptance:

1. One trace gives §7.2; blocking `LOCK_EX`; the clock is read after the wait, so an
   authorization that expired while waiting refuses with nothing changed. A lifetime
   of 900 s is accepted and anything longer refused. Expiry before the marker move
   moves nothing; expiry before the candidate move leaves the candidate and writes no
   completion; both are `RevocationRecoveryRequired`.
2. Against a synthetic publisher holding the lock: the revoker waits and acts on the
   resulting state.
3. Intent failure at each call of §7.1 before `linkat` leaves keeper and store
   unchanged; at or after `linkat` is terminal; the marker never moves without a
   durable, read-back intent.
4. Each candidate outcome, each unreadable kind, an occupied retained name, a wrong
   marker digest, activation or attempt, and an unreadable marker (D10). A marker
   with the authorized bytes but wrong owner, group, mode or link count, public or
   retained, changes nothing (OQ-7); such a public candidate is left as
   `candidate-unresolved`, and such a retained candidate refuses finishing.
5. Revocation succeeds with the set absent or altered, candidate expired or missing,
   and a changed boot or mount table.
6. Interrupt at **every** system call; then run slice 2's reader and assert the row of
   §8; then finish with a new authorization and assert completion. Repeat with the
   finishing act itself interrupted.
7. Each replay case of §8; put-back refused on replay and withdrawn under new names
   by a new act.
8. Capacity (§7.6): a fresh act is admitted at 124 entries and refused at 125; a
   finishing act is admitted at 126 and refused at 127; every refusal changes
   nothing; and the table of §7.6 is replayed row by row, ending with the unfinished
   chain still classified, blocking and not uncertain.
9. AST guard: no `unlink`, `rmdir`, `truncate`, replacing rename or write to an
   existing name; no entry point; no path parameter.
10. The keeper and evidence observers and the current-approval reader behave the same
    with retained names present.
11. After a `candidate-retained` or `candidate-absent` completion, a synthetic fresh
    publication with new ids succeeds and every retained artifact is byte-identical.

Host-level kill, reboot and mount drills belong to rehearsal (proposal §7, gate 4)
and need Peter's separate authorization. That rehearsal also verifies the 900-second
maximum and the expiry checks after the lock wait and before each move (OQ-4).

## 11. Owner decisions, prerequisites and what remains open

### 11.1 Peter's decisions on OQ-1 to OQ-10 — 2026-12-07

Peter approved Codex's recommendations. These are design decisions: they accept no
contract, assign no slice and authorize no code, execution or real use.

| # | Subject | Decision | Where |
|---|---|---|---|
| OQ-1 | Uncertain store, or another activation's unfinished intent | Ordinary revocation stops and escalates. Attended recovery is separate | §7.2 |
| OQ-2 | `candidate-unresolved` hold | Kept until a separately authorized act identifies and preserves the object. Clearing the filename is insufficient | §7.4; P-1 |
| OQ-3 | 128-entry cap | Synthetic only. Real use needs a reviewed capacity and recovery design covering repeated interruption | §4.2, §7.6; P-2 |
| OQ-4 | Authorization lifetime | At most 900 s, checked after the lock and before a move, verified in rehearsal | §4.3, §7.2, §7.4, §10 |
| OQ-5 | Reason codes | The five codes of §4.3 are approved for version 1 | §4.3 |
| OQ-6 | Operator | Attended operator, named separately; the operator is authenticated and the authorization is verifiable and bound to the person and the act | §9; P-3 |
| OQ-7 | Wrong owner, mode or link count | Preserve and escalate; the ordinary workflow does not move it | §6, §7.2–§7.4 |
| OQ-8 | Publication and the records | Before real use, publication consults them under the same lock and refuses a revoked id or an unresolved hold, separately reviewed | §9; P-4 |
| OQ-9 | `/11` | Its protections and standing blockers are approved for synthetic use, with no new confirmation | §10 slice 1 |
| OQ-10 | Current host identity | Real use needs a reviewed local host observation. Injection is synthetic only | §3; P-5 |

### 11.2 Prerequisites before any real use

None exists today, and the slices of §10 deliver none. Meeting them grants no
authority.

| # | Must exist, reviewed | From |
|---|---|---|
| P-1 | A separately authorized procedure that identifies and preserves an unresolved candidate, and states how that releases the hold | OQ-2 |
| P-2 | A capacity and recovery design covering repeated interruption, a chain that can no longer finish and a public marker in a store too full for a fresh act | OQ-3 |
| P-3 | The attended operator named by Peter; authentication of that operator; an authorization that can be verified and is bound to the person and the single act. The `/1` authorization and `operator_stated` provide neither | OQ-6 |
| P-4 | Publication consulting the records under the same keeper lock and refusing a revoked activation id, an unfinished intent, an unresolved candidate or uncertain records (I-7) | OQ-8 |
| P-5 | A local observation of the current host identity, with no caller-supplied value | OQ-10 |
| P-6 | Least privilege and audited operator access for the attended command, within the existing confidentiality and production boundaries | Peter, 2026-12-07 |
| P-7 | Rehearsal, including the OQ-4 checks, under Peter's separate authorization; then provisioning and separate operational and production authority | OQ-4; D5; proposal §7 |

### 11.3 Still not decided

* The operator's name; the authentication and verification mechanisms of P-3; and
  authentication of attestor and confirmer.
* The attended recovery of OQ-1 and the designs of P-1, P-2, P-4, P-5 and P-6.
* Freeing a candidate name that has no marker, disposal, who calls orchestration,
  collection of confirmation and approval, the 30-second window, and rehearsal,
  operational and production authority.

**Reversible choices made here**, for review: module names, store path, name grammar,
caps, the `O_TMPFILE`/`linkat` record write, schema field names, the retained-name
form and the private held-set seam.
