# CANDIDATE — REVIEW ONLY — RP-11 single-host disposable-test layout and issuance

**Drafter:** Claude · **Date:** 2026-11-29 · **For:** Codex review

Scope: the disposable feasibility host `oracle-test` only. It creates, installs
and authorizes **nothing**. No directory, lock, record, bundle or grant exists.
No host was contacted; host facts below are repository records, not new
observations. It adds no service, ledger, key or certificate.

Related: [current approval procedure](../operations/rp11-current-approval-procedure.md) ·
[handback](rp11-issuance-policy-handback.md) · pure verifier
`tools/rp11_issuance_policy.py` (inert, unwired).

## 1. Already decided, and what is only proposed here

| Already decided or reviewed (not reopened) | Source |
|---|---|
| One administrator-controlled protected current record, read fresh before startup | owner, 2026-11-28 |
| Revocation by editing, replacing or removing it; exact run and version binding | owner, procedure §3 |
| Attended invalidation and fresh approval after any restore; no rollback detection, remote authority or certificate | owner, procedure §4 |
| Single host, local record; no remote authority, certificates or external ledger; the approval source is the attending owner | owner, issuance R2, 2026-11-29 |
| `root:root`, directory `0755`, record `0444`; ancestors uid 0, not group/world-writable, no sticky exception; keeper apart from inputs, checkout and capture roots; no alias | procedure §1, reviewed candidate |
| Capture parent `/var/lib/fb-rp11` is `root:capture` `0770`; checkout `/opt/freedom-blades/rp11-source` | G4, plan data |

**Candidate controls proposed here (each open to review):**

| # | Control |
|---|---|
| C-1 | The two paths of §2 |
| C-2 | One bundle directory per activation, named by the activation id, never modified after naming |
| C-3 | Every issue uses a new activation id, **including a correction or renewal of an unused one**. The owner requirement is a new one only after an actual attempt or a restore; extending it to unused ones is a candidate |
| C-4 | The release order of §4; the record swap is the only commit point |
| C-5 | A root-only lock file, the one lock for issue and revocation |
| C-6 | A bundle holds exactly the fifteen files; no POSIX ACL anywhere on either chain; no mount at or inside either directory |
| C-7 | An unconfirmed swap is answered by revocation, never by repair |
| C-8 | The approval to publish is asked of the attending owner only after the lock is taken, for the exact record digest, and again on every retry (§4, §5). Replaces R1's upstream cancellation, which assumed a remote authority |

None of these is a new owner requirement.

## 2. Layout

```text
/                                   root:root, not group/world-writable
/var, /var/lib                      root:root 0755
/var/lib/fb-rp11-approval/          root:root 0755   KEEPER
    current-approval.json           root:root 0444   the one commit point
    .lock                           root:root 0600   empty; provisioned once
/var/lib/fb-rp11-inputs/            root:root 0755   BUNDLE ROOT
    <activation_id>/                root:root 0755   immutable once named
        pass-a.json … (15 files)    root:root 0444
/var/lib/fb-rp11/                   root:capture 0770   capture parent (existing contract)
    capture-a, capture-b            capture 0700
```

**Why not near the capture parent.** The loader refuses any group- or
world-writable ancestor, and `/var/lib/fb-rp11` is group-writable by `capture`:
that group could rename a keeper below it away and put its own in place,
whatever the keeper's own mode. The two directories are therefore **siblings**
of the capture parent. They share a name prefix with it and are not inside it.

**Separation.** Neither directory is, contains or lies inside: the capture
parent (and so both roots), the evidence run root `/var/lib/fb-evidence-p5-0`,
`/opt/freedom-blades` (checkout and runtime), `/var/lib/freedom-blades`, the
role store, run tree, `/etc` directory and installed artifact of
`freedom-blades-rp11`, `/tmp` or `/var/tmp`. `/etc/freedom-blades-rp11` is not
usable: the H-1 baseline requires it to be absent.

**Loader layouts** (existing `ProtectedLayout`, no code change): owner `0:0`,
`directory_mode 0755`, `file_mode 0444`, `ancestor_uids {0}`,
`sticky_ancestors` empty. `directory` is the keeper, or
`<bundle root>/<activation_id>`. A later composition takes the activation id
from the intended run and must apply the activation grammar
(`rp11-act-<UTC>-<8 hex>`) **before** building that path. It searches for
nothing and follows no pointer file.

**Observations the review should weigh.**

* The repository records `/opt/freedom-blades` as `ubuntu:ubuntu 755` on
  `oracle-test` (2026-11-24). `ubuntu` can therefore rename or replace the source
  checkout's directory entry, even if the checkout's own ownership is tighter.
  The protected directories avoid that tree. What it means for the **checkout**
  is outside this slice and is not resolved here.
* `ubuntu` has unrestricted sudo on that host. "Administrator only" is an
  authority boundary there, not a privilege boundary.
* `/var/lib` as `root:root 755` is a 2026-11-24 record. It must be observed
  again.

## 3. Provisioning (once, separately authorized, not part of issuance)

Create both directories and the empty `.lock` with the owners and modes above;
confirm no ACL, default ACL, mount or existing entry. Any other state stops;
nothing is "fixed up" under this procedure.

The lock is a **file readable only by root** on purpose. `flock` needs only a
readable descriptor, so a lock on the world-readable keeper directory could be
held by `capture` or any local user to delay a revocation.

## 4. Issuance order

One attended administrator, as root. Step names are those the verifier checks.
Commands are **sketches, never run**; their exact behavior (including the
installed coreutils' no-replace and `sync` semantics) needs a rehearsal.

| # | Step | Action | If it fails or is interrupted |
|---|---|---|---|
| 1 | `predecessor-recorded` | note the current record's digest and activation id, or that there is none; list used activation ids | nothing changed |
| 2 | `bundle-staged` | `mkdir -m 0700 <root>/.staging-<id>`; **copy** each of the fifteen files with final owner and mode (`install -o root -g root -m 0444`). Never move or link them in from another place | old approval unaffected; remove the staging directory |
| 3 | `bundle-synced` | `sync` each file, then the staging directory | as above |
| 4 | `bundle-named` | `chmod 0755`, rename to `<root>/<id>` **without replacing anything**, `sync` the bundle root | an existing name stops; never merge or overwrite |
| 5 | `bundle-verified` | compare the bytes **at the final path** with digests pinned independently of them | mismatch: never published; keep or remove it, do not edit it; new activation id |
| 6 | `layout-observed` | observe afresh both chains, the reserved paths, ACLs and mount table | stop |
| 7 | `lock-acquired` | `flock -n` on `<keeper>/.lock`; note the time | held: stop |
| 8 | `predecessor-unchanged` | current record is still exactly as in step 1 | revoked or replaced meanwhile: **stop**, do not publish |
| 9 | `owner-approved` | ask the attending owner, now, to publish: activation id, envelope digest, the exact record digest, its issue and expiry times; note the time of the answer | refused, absent or unclear: **stop** and release |
| 10 | `record-staged` | create `<keeper>/.current-approval.json.issue` **exclusively**, `0444`, with those bytes; `sync`; check its digest against step 9 | a leftover means an interrupted issue: stop, inspect, remove under the lock |
| 11 | `record-swapped` | rename it over `current-approval.json` | either the old or the new record is there; go to read-back |
| 12 | `keeper-synced` | `sync` the keeper directory | **unconfirmed: revoke** (§6) |
| 13 | `read-back` | digest, owner, mode, one link; no leftover; bundle digests again | **unconfirmed: revoke** |

The lock of step 7 is held without interruption through step 13, and only then
released. If it was lost, the release is unconfirmed. A failure at steps 1–10
leaves the previous record, and its own untouched bundle, as they were: if that
older approval **must not** be used, revoke it first rather than relying on a
later swap.

The bundle may be prepared before the lock; no start can use it until the swap
makes a current record name it. Nothing after step 11 changes bytes a start reads.

**Timing.** The record, with its `issued_utc` and `expires_utc`, exists before the
owner approves its digest: lock acquired ≤ approval, record issue ≤ approval ≤ now
< expiry. The approval is not stored, queued or resumed.

**Three different acts**, none replacing another:

| Act | What it covers | When |
|---|---|---|
| A-1 review (its record is `a1.md` in the bundle) | independent acceptance of the exact prompt/contract bytes and clean commit | earlier |
| Byte verification (step 5) | the installed files equal independently pinned digests; judges nothing about their content | before the lock |
| Owner approval to publish (step 9) | the attending owner, for the exact record digest | under the lock |

The issuer does not give the approval. It installs bytes the owner approved.
This procedure installs no machine A-2 in the role store and no pass config in
the run tree; those belong to the separately gated activation procedure, and
their bytes must have the same digests as the bundle's.

## 5. Concurrency, timing and readers

* **One attended issuer, one lock.** A second one stops at step 7. The exclusive
  staging name and step 8 are further checks.
* **Revocation during an issue:** the revoker takes the same lock, so its keeper
  change falls before the issuer takes it or after the issuer releases it. The
  revoker waits for the lock (it does not give up as `flock -n` would).
* **Owner changes their mind before the swap:** the owner is attending and says
  so; the issuer does not swap, removes the staged file and releases.
* **Revocation after the swap, while the issuer still holds the lock:** it lands
  after release. A start can read the new record in between.
* **Revocation before the issuer takes the lock, with no record:** step 8 still
  passes. Nothing is published unless the owner, asked afresh at step 9, approves.
  No cancellation record is needed or kept.
* **Retry** (after any stop, lost lock or interruption): take the lock anew and ask
  the owner again. An earlier answer is not reused, even for identical bytes.
* **The wait for the owner** happens under the lock and delays a revocation. If no
  answer comes, stop and release.
* **Hung lock holder:** end that process, then revoke. Do not bypass the lock
  while it can still resume.
* **The lock is advisory.** A root writer that ignores it is not stopped.
* **A reader that detects a keeper change during its checked read** refuses
  `changed`. Between changes a reader may see the old record before step 11
  or the new record after it. Retrying is a new, deliberate act.
* **A reader during steps 2–5** is not disturbed: ancestors are compared by
  identity, owner and mode, and published bundles are not touched.
* A revocation after a start's last recheck is not seen by that start.

## 6. Revocation, corruption and restore

**Revoke:** note the exact activation id to be revoked, take the same lock, and
read the current record. If it names the target, remove it or rename over it the
same record with state `revoked`. Use `.current-approval.json.revoke` for staging
so a leftover issue file never blocks this. If the current record is already
absent, proceed to sync and read-back. If it names another activation or its
identity cannot be established, leave it in place. Removing it requires an
attended decision to revoke the keeper as a whole. Sync the keeper and read
back presence, activation id and state under the lock. Revocation requires
neither bundle verification nor a layout finding.

**Confirmed**, as of that read-back, means synced and read back under that one
lock, and either:

* the record is **absent**: no activation is published, and any later issue needs
  the lock and a fresh attended approval; or
* the record names **exactly the requested activation id** with a known inactive
  state.

An inactive record naming a different id does **not** confirm the request: stop
and tell the owner. Removing it would give the first form, and also withdraws that
other activation. A malformed or unknown record may refuse a start but confirms
nothing.

**Corruption.** A changed, missing or extra-linked file makes the loader refuse.
Do not repair in place: revoke, preserve the bundle for inspection, and issue
again under a new activation id. (An unexpected extra file is ignored by the
loader; the verifier and C-6 refuse it at issue.)

**Restore or rebuild** (attended; nothing detects it): keep starts disabled;
revoke or remove the restored record; list every activation id in restored
records and bundle directories and reuse none; do not reuse any restored
approval, envelope, execution authorization or machine A-2; issue by §4, with the
owner's approval given after the restore; only then enable starts.

**Retention.** Old bundle directories are not removed by issuance. Removal is a
separate decision and nothing here needs it.

## 7. What the pure verifier does and does not establish

`publication_problems`, `release_problems` and `revocation_problems` judge
**stated** facts: candidate consistency, separation, owners and modes on every
chain, object-identity aliases, stated mounts, completeness, protection and
digests of the bundle and record, byte verification, the owner approval (source,
under the lock, not before this acquisition, record issued before it, unexpired),
step order, lock (through confirmation), unchanged predecessor, activation reuse,
declared restores and revocation read-back of the exact id. Release judges the
pre-swap statements again. Empty means "the statements are consistent". It is
**not** permission, and **not** evidence about a host. It cannot tell a true
statement that the owner was asked, or when, from a false one.

Bundle sync, bundle naming and the keeper sync after an issue rest on step labels
alone. The bundle digests judged at release are whatever the caller supplies; a
second observation is not distinguished from the first.

It does not:

* observe anything; no fact collector exists, and one needs its own review;
* parse the record or the bundle documents. That the record's fields match its
  bundle is found by the loader at start, and **no tool runs the semantic
  binding and A-3 checks before the swap**: doing so through the existing
  composition would require asserting an unpublished anchor as current;
* judge the maximum approval lifetime (no value is chosen);
* see capabilities, security modules, file attributes, or an alias outside the
  observed paths and mount table;
* detect a restore nobody states.

**A later operational gate still requires real, fresh observation on the host**,
followed by the loader's own reading of the real bytes. Synthetic facts never
substitute for either.

## 8. Open before any provisioning

1. Review C-1 … C-8 for deployment. The local checker review is recorded in
   the [handback](rp11-issuance-policy-handback.md).
2. Choose the maximum approval lifetime.
3. A reviewed pre-swap semantic check of a staged bundle (§7).
4. A reviewed way to observe the facts, and a rehearsal of §4–§6 on
   `oracle-test` under its own authority.
5. Disposition of the checkout parent's ownership (§2).

### Pre-publication review input

Use the exact proposed record bytes and the independently verified bundle at
its final path. The check needs to parse the record and match the intended
operator, activation and commit. It must check the record's envelope binding,
all pinned inputs, the immutable plan and the four A-3 views with the same
semantic rules used at startup. Its result should identify the bytes checked,
so issuance can compare them with the approved digest and staged file under
the lock. The result is limited to publication review. The startup path must
still read the protected keeper afresh and make its own decision.

Review cases include a valid but unpublished bundle, mismatched record and
envelope, a mismatched operator or commit, a stale view, and changed bytes
between semantic review and staging. Each can be exercised with synthetic
records before any host rehearsal.
