# CANDIDATE — REVIEW ONLY — RP-11 single-host disposable-test layout and issuance

**Drafter:** Claude · **Date:** 2026-11-29 · **For:** Codex review

Scope: the disposable feasibility host `oracle-test` only. It creates, installs
and authorizes **nothing**. No directory, lock, record, bundle or grant exists.
No host was contacted; host facts below are repository records, not new
observations. It adds no service, ledger, key or certificate.

Related: [current approval procedure](../operations/rp11-current-approval-procedure.md) ·
[handback](rp11-issuance-policy-handback.md) · pure verifier
`tools/rp11_issuance_policy.py` (inert, unwired) ·
[rehearsal contract](rp11-issuance-rehearsal-contract.md) ·
[pre-rehearsal handback](rp11-prerehearsal-contract-handback.md).

## 1. Already decided, and what is only proposed here

| Already decided or reviewed (not reopened) | Source |
|---|---|
| One administrator-controlled protected current record, read fresh before startup | owner, 2026-11-28 |
| Revocation by editing, replacing or removing it; exact run and version binding | owner, procedure §3 |
| Attended invalidation and fresh approval after any restore; no rollback detection, remote authority or certificate | owner, procedure §4 |
| Single host, local record; no remote authority, certificates or external ledger; the approval source is the attending owner | owner, issuance R2, 2026-11-29 |
| `root:root`, directory `0755`, record `0444`; ancestors uid 0, not group/world-writable, no sticky exception; keeper apart from inputs, checkout and capture roots; no alias | procedure §1, reviewed candidate |
| Capture parent `/var/lib/fb-rp11` is `root:capture` `0770`; checkout `/opt/freedom-blades/rp11-source` | G4, plan data |
| Current approval lives at most 15 minutes: a start-by deadline checked at startup. Expiry stops no running pass; the record need not outlast the pass (§4) | owner, recorded 2026-11-29; [procedure §2](../operations/rp11-current-approval-procedure.md#2-the-record) |
| Selected disposition: on `oracle-test`, `/opt/freedom-blades` is to be `root:root` `0755`. **Not host state**; conditions in §2.1 | owner, recorded 2026-11-29 |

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
| C-9 | Each attempt has a new id and start, and its own full semantic review, made **before** the lock and bound to that id. The reviewed-publication comparison is made **under** the lock, after the predecessor recheck, the owner's approval and staging, immediately before the swap; the review is accepted only within its attempt and through that comparison. A retry starts a new attempt and does both again |
| C-10 | **Withdrawn** (Codex review, 2026-11-30): it refused every mount at `/opt` or at or below `/opt/freedom-blades`, which no owner decision asks for. C-11 replaces it. C-6 is unchanged |
| C-11 | The complete mount table, every field, is judged on the chains and subtrees of the checkout parent, keeper and bundle root, and what it cannot show needs explicit residual evidence, without which the judgements refuse (§2.1) |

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
  `oracle-test` (2026-11-24). As recorded, `ubuntu` can therefore rename or
  replace the source checkout's directory entry, even if the checkout's own
  ownership is tighter. The protected directories avoid that tree. The selected
  disposition for the parent is §2.1.
* `ubuntu` has unrestricted sudo on that host. "Administrator only" is an
  authority boundary there, not a privilege boundary.
* `/var/lib` as `root:root 755` is a 2026-11-24 record. It must be observed
  again.

### 2.1 Checkout parent: selected disposition (owner, recorded 2026-11-29)

For this reviewed `oracle-test` layout, **`/opt/freedom-blades` is to be
`root:root`, mode `0755`**, so that the `ubuntu` account cannot rename or replace
the `rp11-source` directory entry.

**This is a selected disposition, not a statement about the host.** The last
record is `ubuntu:ubuntu 755`; nothing has been observed since or changed. It
applies to `oracle-test` only and changes no other host's layout, including the
one in the
[filesystem-layout migration](../operations/filesystem-layout-migration.md).

It remains subject to all of:

1. **Fresh host observation** of `/`, `/opt`, `/opt/freedom-blades` and its
   entries: owners, modes, POSIX ACLs and mounts.
2. **Impact verification** for existing workflows.
3. **Rehearsal** on `oracle-test` under its own authority.
4. **Separately authorized provisioning.**

**Stop rule.** If rehearsal shows the parent cannot be made root-controlled
without disruption, **stop and return to the owner for a new decision.** Do not
select another checkout path, owner or mode silently. No alternate is approved.

Impact items to verify. They come from repository records and are not findings
about the host; the list is not claimed complete:

| Workflow | Question |
|---|---|
| Workspace sync into `platform/` ([disposable server §3.2](../operations/disposable-test-server.md)) | does `platform` exist with its own writable ownership, so that nothing is created in the parent? |
| Virtualenv rebuild of `runtime/venv-web` (§3.5, removes and recreates it) | is `runtime` itself writable by `ubuntu`? |
| Host reset or first setup | which entries must root create, since `ubuntu` no longer can? |
| Exact-source acquisition, re-acquisition or replacement of `rp11-source` | does any step create, rename or remove the entry itself rather than write inside it? |
| Any other entry, tool, test or harness under the parent | what creates, renames or removes a direct child? |

The disposition protects the **directory entry**. It does not by itself settle
the ownership, mode or contents of anything inside `rp11-source`, which must be
observed too. `ubuntu` keeps unrestricted sudo, so this remains an authority
boundary and not a privilege boundary.

#### Observation and judgement (inert; nothing observed)

The selected state is the constant `SELECTED_CHECKOUT_PARENT`. No judgement takes
it as a parameter, so no caller can supply an alternate. Observed facts are a
separate thing and **will differ** until provisioning has happened.

| Path | The verifier requires of the observed facts |
|---|---|
| `/`, `/opt` | a directory, uid 0, not group- or world-writable, no POSIX ACL |
| `/opt/freedom-blades` | a directory, `0:0`, mode exactly `0755`, no POSIX ACL |
| `/opt/freedom-blades/rp11-source` | **for an issue:** observed, a real directory, listed in the parent, the same object by both readings. Its owner, mode and contents are **not** judged. **For impact verification:** present or absent (below) |
| direct entries | listing observed; no directory entry is another observed directory under a second name |
| mounts | the complete mount table, judged as below, **and** the residual evidence. No mount is refused merely for being at or below `/opt` |

The observer's `checkout_parent` argument reports that chain (type, uid, gid,
mode, ACL presence, `(dev, ino)`) and every direct entry of any type, bounded,
unread and without following a link. `observe_checkout_parent` collects the same
**before anything is provisioned or acquired**, when no keeper or bundle exists
and `rp11-source` **may be absent**. Absence is shown by the name not being in the
complete listing; an entry appearing or disappearing during the call is refused
as a change, and a listed link or other non-directory is refused. The
issue-time observation still requires the checkout. Neither has a default path or
a caller, and neither has been run on any host. An ancestor's gid is reported,
not judged. File attributes and capabilities are not seen.

**Mounts and aliases.** The observer reports every field of every
`/proc/self/mountinfo` line: mount and parent ids, device, root, mount point,
per-mount and super options, optional fields, filesystem type and source. On the
chains and subtrees of the checkout parent, keeper and bundle root the verifier
refuses:

* a mount that exposes any of them under a second path (`mount-alias`), or whose
  root cannot be resolved to a path (`mount-ambiguous`);
* stacked or shadowed mounts;
* an `idmapped` mount;
* a filesystem type other than `ext4` or `xfs` (`OWNERSHIP_FAITHFUL_TYPES`, a
  reviewable choice), **including that of `/`**;
* an observed device that disagrees with the table;
* a missing, malformed, incomplete or inconsistent table;
* as before, two observed paths or entries that are one `(dev, ino)`, and under
  C-6 any mount at or inside the keeper or bundle root.

A separate filesystem of an accepted type, seen at one path only, passes.

**Residuals: the table cannot prove the negative.** `MOUNT_RESIDUALS` names what
it cannot show:

| Residual | Not shown by the table |
|---|---|
| `other-mount-namespaces` | an alias or id-mapped mount in another namespace |
| `unlisted-or-later-mounts` | a detached mount still held open; a mount made or propagated after the read |
| `id-mapping-report` | that this kernel marks id-mapped mounts, and what any mapping is |
| `stacked-or-exported-views` | another filesystem or service backed by these objects (overlay, loop or FUSE backing, network export) |

**Owner decision, 2026-11-30 (inert implementation; Codex final re-review left no
unresolved finding;
[handback §3b](rp11-residual-acceptance-handback.md#3b-codex-final-re-review)).** A finding may be accepted
only when `unsupported`, under the written
[trust-model record](rp11-mount-residual-trust-model.md); every `open` finding
stops. `MountResidualEvidence` is the retained snapshot and acceptance bytes with
their digests. The findings are recomputed for the exact table and attempt, and
no clearance can be stated. For an issue, collection and acceptance fall within
the current attempt and before the lock. Missing or refused evidence refuses
(`mount-residual-*`). **A real-host attestation of the record's assumptions is
also required; none exists and no procedure makes one, so every issue, release
and impact judgement refuses (`mount-residual-host-unattested`).** Its bytes and
bindings have inert, unwired drafts: a
[pre-issue record](rp11-host-attestation-contract-handback.md), which can only
undertake TM-7 and TM-8, and an
[activation marker](rp11-activation-marker-handback.md#6a-codex-final-review)
that confirms them (Codex final review: no unresolved finding). No policy or
startup judgement reads either. **Owner decision,
2026-11-30:** a release may not rest on the undertakings alone; confirmation is a
prerequisite to activation. The issue sequence of §4 and the current approval
code do not yet carry that rule, so **§4 is not a usable release procedure**. No
residual is cleared, and a passing result would not by itself clear the
checkout parent.

**Bounded evidence, which clears nothing (2026-11-30; inert precursor passed
Codex final review).**
The inert, unwired `tools/rp11_mount_residual.py` reads a stated process tree and
retains canonical bytes bound to the exact table, the attempt and its timing, the
reader's mount namespace and the tasks and views inspected. Each residual is
`open` (something seen, or something not inspected) or `unsupported` (nothing
seen, and the negative cannot be established). It never reports `clear`.
**No procedure that clears a residual exists, and none has read any host.** Why each negative is out
of reach: [handback](rp11-mount-residual-handback.md#3-why-nothing-is-cleared).

#### Impact verification inputs

`impact_problems(facts, findings, mount_residual=…, attempt=…, now=…)` judges the mounts as
above, requires the residual evidence for the observed table (it has no attempt,
so only table equality and a time not in the future are checked), and requires
one finding for each item, each with a verifier, the SHA-256 of its evidence, the time, and the direct
entries it accounts for. The facts are those observed **before** the change.
`platform` and `runtime` must exist as real directories. `rp11-source` may be a
real directory or **absent**; nothing is acquired to run this gate. The
`source-acquisition` finding states which of the two it was made for (it must
match the observed facts) and that it evaluated `first-acquisition`,
`re-acquisition` and `replacement`, in either state. The only
outcomes are `no-disruption` and `disrupts`; `disrupts` yields
`stop-return-to-owner`. A workflow that needs a changed command, account, path or
ownership is `disrupts`: **no adaptation or alternate is approved here.** Root
creating direct children at setup is what the selection implies, and is listed
rather than counted as a change.

| Item | Inputs to collect | `no-disruption` only if |
|---|---|---|
| `platform-sync` | observed facts of `platform`; the exact [§3.2](../operations/disposable-test-server.md#32-synchronizing-code-to-the-disposable-server) `rsync`; the receiving account | the sync succeeds writing only inside `platform`; no direct child is created, renamed or removed |
| `runtime-recreation` | observed facts of `runtime` and `runtime/venv-web`; the exact [§3.5](../operations/disposable-test-server.md#35-updating-python-dependencies) command; its account | `venv-web` is removed and recreated inside `runtime`, which that account can write; `runtime` itself is untouched |
| `host-reset-setup` | [§4](../operations/disposable-test-server.md#4-resetting-the-disposable-environment) and every first-setup step; the complete listing | every direct child is accounted for, with the root step that creates it. The repository documents read here hold no complete first-setup procedure; it must be written down first |
| `source-acquisition` | the exact argv for first acquisition, re-acquisition and replacement of `rp11-source`; account; whether the entry is present or absent and, if present, its observed facts and what it holds. **The exact argv was not found in the records searched** and must be supplied. Evaluating them acquires no source | **creation** (needed when absent, and again after a reset): no non-root account has to create the entry. A step that only writes inside a directory a listed root setup step creates, with no changed command, account, path or ownership, qualifies; a non-root clone to a not-yet-existing path is `disrupts`. **Re-acquisition and replacement:** every command writes only inside the existing directory; none creates, renames, removes or swaps the entry, so a replace by rename is `disrupts` |
| `other-direct-children` | each other entry in the listing, and what creates, renames or removes it. Repository records name `coordinator` and `sheet-writer` (Phase 5.0 laboratory targets) and `reference` and `workspace` (filesystem-layout migration); whether any exists on `oracle-test` is unknown | no such tool, test or harness needs to create, rename or remove a direct child as a non-root account |

An empty result means the statements are complete and none reports disruption. It
is not permission to change the parent.

## 3. Provisioning (once, separately authorized, not part of issuance)

Create both directories and the empty `.lock` with the owners and modes above;
confirm no ACL, default ACL, mount or existing entry. Any other state stops;
nothing is "fixed up" under this procedure.

The lock is a **file readable only by root** on purpose. `flock` needs only a
readable descriptor, so a lock on the world-readable keeper directory could be
held by `capture` or any local user to delay a revocation.

## 4. Issuance order

One attended administrator, as root. Step names are those the verifier checks.
**Never run, and incomplete:** it activates by swapping the current record, with
no confirmation before it. Under the owner's decision of 2026-11-30 it must gain
an inactive candidate, its read-back, the confirmation and the marker publication
([open items](rp11-activation-marker-handback.md#4-open-before-any-wiring)).
The exact system calls, their order and flags, the refusal and
interruption cases and the evidence each needs are the
[rehearsal contract](rp11-issuance-rehearsal-contract.md). No shell command is
relied on, and no executor exists.

| # | Step | Action | If it fails or is interrupted |
|---|---|---|---|
| 1 | `predecessor-recorded` | note the current record's digest and activation id, or that there is none; list used activation ids | nothing changed |
| 2 | `bundle-staged` | new `<root>/.staging-<id>` `0700`; **copy** each of the fifteen files by exclusive creation, `0:0 0444`, synced. Never move or link them in from another place | old approval unaffected; remove the staging directory |
| 3 | `bundle-synced` | sync the staging directory | as above |
| 4 | `bundle-named` | set `0755`, sync the staging directory, rename to `<root>/<id>` with **`RENAME_NOREPLACE`**, sync the bundle root | an existing name, even an empty directory, stops; never merge or overwrite |
| 5 | `bundle-verified` | compare the bytes **at the final path** with digests pinned independently of them | mismatch: never published; keep or remove it, do not edit it; new activation id |
| 6 | `attempt-started` | new random 32-hex attempt id and its start time, not before the record's issue; state every earlier attempt of this issue and when it ended | reused id, or an earlier attempt not ended: stop |
| 7 | `publication-reviewed` | **before the lock, in this attempt:** `review_proposed_publication` on the exact proposed record bytes and the final-path bundle, maximum lifetime 15 minutes; keep the `PublicationReview` | any refusal: **stop**; nothing is locked |
| 8 | `layout-observed` (a step name; no layout has been observed) | observe afresh both chains, the checkout parent and its entries (§2.1), the reserved paths, ACLs and complete mount table; obtain the residual evidence for that table and the acceptance of its `unsupported` findings | stop; an `open` finding, missing or refused evidence, or the missing host attestation refuses |
| 9 | `lock-acquired` | non-blocking exclusive `flock` on `<keeper>/.lock`; confirm the name is still that file; note the time | held or rebound: stop |
| 10 | `predecessor-unchanged` | current record is still exactly as in step 1 | revoked or replaced meanwhile: **stop**, do not publish |
| 11 | `owner-approved` | ask the attending owner, now, to publish: activation id, envelope digest, the record digest **the review reported**, its issue and expiry times; note the time of the answer | refused, absent or unclear: **stop** and release |
| 12 | `record-staged` | create `<keeper>/.current-approval.json.issue` **exclusively**, `0444`, with those bytes; sync it | a leftover means an interrupted issue: stop, inspect, remove under the lock |
| 13 | `publication-reverified` | read the staged bytes back; take a **new** complete listing of the final path and build the identity from it; `require_reviewed_publication` with the approved digest, those bytes and that identity. It must return | refusal, or no new listing: **do not swap**; remove the staged file, release |
| 14 | `record-swapped` | rename it over `current-approval.json` | either the old or the new record is there; go to read-back |
| 15 | `keeper-synced` | sync the keeper directory | **unconfirmed: revoke** (§6) |
| 16 | `read-back` | digest, owner, mode, one link; no leftover; bundle identity again | **unconfirmed: revoke** |

The lock of step 9 is held without interruption through step 16, and only then
released. If it was lost, the release is unconfirmed. A failure at steps 1–13
leaves the previous record, and its own untouched bundle, as they were: if that
older approval **must not** be used, revoke it first rather than relying on a
later swap.

The bundle may be prepared before the lock; no start can use it until the swap
makes a current record name it. Nothing after step 14 changes bytes a start reads.

**The comparison grants nothing.** `require_reviewed_publication` returning says
only that the approved digest, the staged bytes and the rebuilt identity are what
was reviewed. It is not permission to swap or to start. A startup still reads the
current record afresh and decides for itself, at its own instant.

**Timing.** The record, with its `issued_utc` and `expires_utc`, exists before the
attempt begins: record issue ≤ attempt start ≤ review ≤ lock acquisition ≤
approval ≤ comparison ≤ now < expiry. The residual evidence falls between attempt
start and lock acquisition. The review precedes the lock, so that it neither delays a
revocation nor spends the window while the lock is held; it is accepted **only**
through the comparison under the lock. The approval and the comparison are never
older than the acquisition. Neither is stored, queued or resumed.

`expires_utc − issued_utc` is at most **15 minutes** (owner, recorded
2026-11-29). The pure issuance and release judgements enforce it from the
record's own instants (`MAX_APPROVAL_LIFETIME`). Steps 6–16 and the later start
must fit between `issued_utc` and `expires_utc`; whether they do comfortably is a
rehearsal question. Expiry is a
start-by deadline only: it stops no running pass, and the approximately
42.5-minute pass need not end before it. The separate pass-config window must
still contain the whole pass
([procedure §2](../operations/rp11-current-approval-procedure.md#2-the-record)).

**Three different acts**, none replacing another:

| Act | What it covers | When |
|---|---|---|
| A-1 review (its record is `a1.md` in the bundle) | independent acceptance of the exact prompt/contract bytes and clean commit | earlier |
| Byte verification (step 5) | the installed files equal independently pinned digests; judges nothing about their content | before the lock |
| Semantic review (step 7) | the record and bundle meet the startup rules; grants nothing | before the lock, in the attempt |
| Reviewed-publication comparison (step 13) | the staged bytes and the final-path bundle are still those reviewed; grants nothing | under the lock |
| Owner approval to publish (step 11) | the attending owner, for the exact record digest | under the lock |

The issuer does not give the approval. It installs bytes the owner approved.
This procedure installs no machine A-2 in the role store and no pass config in
the run tree; those belong to the separately gated activation procedure, and
their bytes must have the same digests as the bundle's.

## 5. Concurrency, timing and readers

* **One attended issuer, one lock.** A second one stops at step 9. The exclusive
  staging name and step 10 are further checks.
* **Revocation during an issue:** the revoker takes the same lock, so its keeper
  change falls before the issuer takes it or after the issuer releases it. The
  revoker waits for the lock (it does not give up as `flock -n` would).
* **Owner changes their mind before the swap:** the owner is attending and says
  so; the issuer does not swap, removes the staged file and releases.
* **Revocation after the swap, while the issuer still holds the lock:** it lands
  after release. A start can read the new record in between.
* **Revocation before the issuer takes the lock, with no record:** step 10 still
  passes. Nothing is published unless the owner, asked afresh at step 11, approves.
  No cancellation record is needed or kept.
* **Retry** (after any stop, lost lock or interruption): start a new attempt at
  step 6 with a new id; obtain residual evidence again, review again in full, take
  the lock anew, ask the owner again and compare again. Nothing earlier is reused,
  even for identical bytes. The verifier refuses an earlier attempt's review,
  approval, comparison or residual evidence as stated; its limits are in §7.
* **The wait for the owner** happens under the lock and delays a revocation. If no
  answer comes, stop and release.
* **Hung lock holder:** end that process, then revoke. Do not bypass the lock
  while it can still resume.
* **The lock is advisory.** A root writer that ignores it is not stopped.
* **A reader that detects a keeper change during its checked read** refuses
  `changed`. Between changes a reader may see the old record before step 14
  or the new record after it. Retrying is a new, deliberate act.
* **A reader during steps 2–5** is not disturbed: ancestors are compared by
  identity, owner and mode, and published bundles are not touched.
* A revocation after a start's last recheck is not seen by that start.

## 6. Revocation, corruption and restore

The calls, flags, order and evidence for revocation are
[rehearsal contract §5](rp11-issuance-rehearsal-contract.md#5-revocation). A
leftover `.revoke` file is removed under the lock before staging; it is never
current.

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
chain, object-identity aliases, the stated mount table and residual evidence
(§2.1), the attempt boundary, completeness, protection and
digests of the bundle and record, byte verification, the owner approval (source,
under the lock, not before this acquisition, record issued before it, unexpired),
step order, lock (through confirmation), unchanged predecessor, activation reuse,
declared restores and revocation read-back of the exact id. Release judges the
pre-swap statements again. Empty means "the statements are consistent". It is
**not** permission, and **not** evidence about a host. It cannot tell a true
statement that the owner was asked, or when, from a false one.

Publication and release also require stated **semantic-review evidence**
(`PublicationReviewEvidence`) and refuse it when missing, malformed, out of order,
expired or different from the approval, the bundle or the activation, or when the
comparison is not under the lock or is older than this acquisition. A review made
after the acquisition is out of order. The evidence must name the current attempt
id and the review must not predate that attempt's start
(`publication-review-earlier-attempt`), even for identical bytes; a retry must use
a new id and start no earlier than any stated earlier attempt ended. The id is the
issuer's statement, not part of the adapter's `PublicationReview`: **a false one,
or an earlier attempt that is not stated, is not detected.** They refuse a record that lived longer than 15 minutes, and an
issue instant stated differently from the reviewed record's. This is a start-by
judgement: it asks nothing about a running pass and stops none. They require the
observed checkout parent and its listing to be the selected state (§2.1).
`impact_problems` judges the completeness of the impact statements.

Bundle sync, bundle naming and the keeper sync after an issue rest on step labels
alone here; the calls behind them are what
[the rehearsal contract](rp11-issuance-rehearsal-contract.md) requires evidence
of. The bundle digests judged at release are whatever the caller supplies; a
second observation is not distinguished from the first. In particular **a review's
own identity passed back as the rebuilt one cannot be detected.**

It does not:

* observe anything. A separate inert, unwired reader,
  `tools/rp11_issuance_observer.py`, can collect the filesystem facts; it is not
  operationally wired and has observed no deployment host. Its independent
  review passed after remediation
  ([handback](rp11-issuance-observer-handback.md)); the 2026-11-30 checkout-parent
  additions and their remediation passed Codex R2 final re-review
  ([handback §5a](rp11-prerehearsal-contract-handback.md));
* parse the record or the bundle documents. The separately reviewed, inert
  `review_proposed_publication` now runs the startup semantic binding and A-3
  rules for an unpublished record and returns the exact record digest plus the
  fixed-name digests of all fifteen bundle files. It does not make that record
  current, approve publication or replace the startup check;
* make startup enforce 15 minutes: the approval adapter enforces only the maximum
  its caller supplies, and no start path exists;
* see capabilities, security modules or file attributes, or establish any of the
  mount residuals of §2.1 itself, or check where a residual statement came from;
* detect a restore nobody states.

**A later operational gate still requires real, fresh observation on the host**,
followed by the loader's own reading of the real bytes. Synthetic facts never
substitute for either.

## 8. Open before any provisioning

1. Review C-1 … C-9 and C-11 for deployment. The local checker review is recorded
   in the [handback](rp11-issuance-policy-handback.md). Codex's R2 final
   re-review of the pre-rehearsal slice left no unresolved implementation or
   safety finding
   ([handback §5a](rp11-prerehearsal-contract-handback.md)); that is not a
   deployment acceptance. **Open:** the four mount
   residuals of §2.1. The owner decided on 2026-11-30 how `unsupported` findings
   may be accepted; the
   [implementation and trust-model record](rp11-residual-acceptance-handback.md)
   passed Codex final re-review with no unresolved finding. The real-host
   attestation had an inert
   [contract](rp11-host-attestation-contract-handback.md#5a-codex-final-re-review)
   that passed Codex final re-review with no unresolved finding, and has since
   been changed by the activation marker slice below; no procedure,
   wiring or attestation exists. Decided by the owner (2026-11-30): undertakings
   alone do not support a release, and without confirmation nothing is activated.
   The inert [activation marker contract](rp11-activation-marker-handback.md#6a-codex-final-review)
   passed Codex final review with no unresolved finding. **Open:** its retained
   blockers, wiring items and the undecided choices listed there.
2. ~~Choose the maximum approval lifetime.~~ Decided: 15 minutes, a start-by
   deadline (§1, §4), enforced by the inert issuance and release judgements.
   **Open:** no startup code enforces it; later wiring must supply it.
3. ~~A reviewed pre-swap semantic check of a staged bundle (§7).~~ Complete as
   an inert precursor: [handback](rp11-prepublication-review-handback.md).
4. A reviewed way to observe the facts, and a rehearsal of §4–§6 on
   `oracle-test` under its own authority. The inert observer is reviewed
   ([handback](rp11-issuance-observer-handback.md)); no deployment fact has been
   collected and the rehearsal has not been done. The rehearsal still needs a
   reviewed executor and its
   [preconditions](rp11-issuance-rehearsal-contract.md#1-preconditions).
5. ~~Disposition of the checkout parent's ownership.~~ Selected: `root:root`
   `0755` (§2.1). **Open:** fresh observation, impact verification, rehearsal and
   separately authorized provisioning; the stop rule of §2.1 applies. The inputs
   are listed in §2.1; the first-setup steps and the exact acquisition argv still
   have to be written down.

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
