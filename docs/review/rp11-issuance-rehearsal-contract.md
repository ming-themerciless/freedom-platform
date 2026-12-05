# RP-11 issuance rehearsal contract — REVIEW ONLY

**Contract version:** `rp11-issuance-rehearsal/2` · **Drafter:** Claude,
2026-11-30 · **For:** Codex review

What a later `oracle-test` rehearsal of
[candidate §§4–6](rp11-single-host-layout-issuance-candidate.md#4-issuance-order)
must do and show. **It authorizes nothing and nothing has been rehearsed.** The
machine-readable form is `tools/rp11_issuance_contract.py` (`CASES`,
`rehearsal_problems`); a test requires this page to name every case, condition
and bundle file. Where they differ, the module holds the exact call strings and
the difference is a defect.

## 1. Preconditions

All of these, none granted here:

1. Written authority for the rehearsal, and separately authorized provisioning of
   the [candidate §2](rp11-single-host-layout-issuance-candidate.md#2-layout)
   directories and lock.
2. The checkout-parent steps of
   [candidate §2.1](rp11-single-host-layout-issuance-candidate.md#21-checkout-parent-selected-disposition-owner-recorded-2026-11-29)
   completed or returned to the owner.
3. The disposable host only (`uname -n` is `Test`).
4. **Synthetic bytes only:** a synthetic bundle and record under synthetic
   activation ids. No real approval, grant or authorization record is created,
   and the synthetic current record is revoked or removed at the end.
5. **A reviewed executor.** None exists. No stock command is relied on for the
   mutations: `install`, `mv` and `sync` behavior varies between implementations
   and has not been checked on that host. This contract therefore states system
   calls, not shell commands.
6. `strace` present and able to trace. Not verified.
7. `rp11-source` present, acquired under its own separate authority: the
   `layout-observed` judgement requires it. (Impact verification, item 2, does
   not.) This contract authorizes no acquisition.
8. **Mount residuals handled for this table**
   ([candidate §2.1](rp11-single-host-layout-issuance-candidate.md#21-checkout-parent-selected-disposition-owner-recorded-2026-11-29)).
   The owner decided on 2026-11-30 that only `unsupported` findings may be
   accepted, under a written
   [trust-model record](rp11-mount-residual-trust-model.md); the
   [implementation](rp11-residual-acceptance-handback.md#3b-codex-final-re-review)
   passed Codex final re-review with no unresolved finding.
   **No residual is cleared**: accepting is less than clearing. A real-host
   attestation of that record is also required. Its bytes and bindings have inert,
   unwired drafts (pre-issue record and
   [activation marker](rp11-activation-marker-handback.md#6a-codex-final-review),
   source-reviewed with no unresolved finding); **no procedure makes one and none exists**, so the
   judgements refuse and `layout-observed` cannot be satisfied today.
   `layout-observed` is a step name: no layout has been observed.
9. **Confirmation before activation** (owner, 2026-11-30). The cases of this
   contract end with a swap of the current record and have no confirmation or
   marker case. They must be revised and reviewed before any rehearsal of a
   release
   ([open items](rp11-activation-marker-handback.md#4-open-before-any-wiring)).
   The unwired
   [marker publication precursor](rp11-marker-publication-handback.md#5a-codex-final-review)
   is source-reviewed as an inert precursor only; it is not an accepted executor
   of this contract and is no case of it.

## 2. Tracing and normalization

```text
/usr/bin/strace -f -y -o <trace-file> -e trace=%file,%desc -- <executor>
```

A sync failure is injected by adding `-e inject=fsync:error=EIO:when=<n>` before
`--`.

A trace is normalized to the contract's tokens as follows:

* listed: every call that creates, writes, renames, removes, protects, syncs or
  locks, and the three refused opens of §6. Other reads are omitted;
* consecutive writes to one descriptor are one `write(file)`, and only if all
  bytes were written;
* descriptors and directories become `root` (bundle root), `keeper`, `staging`,
  `file` and `lock`; the activation id becomes `<id>`;
* `renameat2` with flags 0 is written `renameat`;
* **any other mutating call is listed as traced**, including a path-based
  `mkdir`, `rename`, `unlink`, `chmod` or `chown`, or any `link`, `symlink` or
  `truncate`. The case then does not match.

`<new>` below is `O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC, 0600`. A **new
file** `N` in directory `D` is exactly:

```text
openat(D, N, <new>)  write(file)  fchown(file, 0, 0)  fchmod(file, 0444)  fsync(file)
```

## 3. Release, in step order

| Case | Calls, in order | Outcome | Conditions that must be observed |
|---|---|---|---|
| `predecessor-recorded` | none | ok | current-digest-and-id-recorded-or-absent; used-activation-ids-listed |
| `bundle-directory-staged` | `mkdirat(root, .staging-<id>, 0700)`; `fchown(staging, 0, 0)` | ok | staging-is-new |
| `bundle-file:<name>`, one per file | new file `<name>` in `staging` | ok | copied-not-linked-or-moved; file-0-0-0444-one-link |
| `bundle-synced` | `fsync(staging)` | ok | |
| `bundle-named` | `fchmod(staging, 0755)`; `fsync(staging)`; `renameat2(root, .staging-<id>, root, <id>, RENAME_NOREPLACE)`; `fsync(root)` | ok | final-name-is-staged-inode; staging-name-absent |
| `bundle-verified` | none | ok | listing-is-exactly-fifteen; digests-equal-independent-pins |
| `attempt-started` | none | ok | attempt-id-new-random-32-hex; attempt-start-recorded-not-before-record-issue; earlier-attempts-stated-ended-before-this-start |
| `publication-reviewed` (before the lock) | none | ok | review-made-in-this-attempt; review-returned-before-lock; review-max-lifetime-15-minutes |
| `layout-observed` | none | ok | observation-not-refused; no-policy-host-problem; no-open-mount-residual-finding; unsupported-mount-residuals-accepted-for-this-table-in-this-attempt |
| `lock-acquired` | `flock(lock, LOCK_EX\|LOCK_NB)` | ok | lock-is-empty-regular-0-0-0600-one-link; lock-name-still-bound-after-flock; acquisition-time-recorded |
| `predecessor-unchanged` | none | ok | current-equals-predecessor |
| `owner-approved` | none | ok | attending-owner-answered-after-lock; approved-digest-is-reviewed-record |
| `record-staged` | new file `.current-approval.json.issue` in `keeper` | ok | current-unchanged |
| `publication-reverified` | none | ok | staged-bytes-read-from-keeper; bundle-identity-from-new-complete-listing; require-reviewed-publication-returned; compared-under-this-lock; review-evidence-states-this-attempt-id; record-unexpired |
| `record-swapped` | `renameat(keeper, .current-approval.json.issue, keeper, current-approval.json)` | ok | current-is-staged-inode; staged-name-absent |
| `keeper-synced` | `fsync(keeper)` | ok | |
| `read-back` | none | ok | current-digest-is-approved; current-0-0-0444-one-link; staged-name-absent; bundle-identity-equals-review; lock-held-since-acquisition |
| `lock-released` | `flock(lock, LOCK_UN)` | ok | released-after-read-back |

The fifteen names: `pass-a.json`, `machine-a2.json`, `a1.md`, `a6.md`,
`acquisition-authorization.md`, `acquisition-result.md`, `written-a2.md`,
`a5.md`, `execution-authorization.md`, `pin-envelope.json`, `a3-snapshot.json`,
`a3-view-handover.json`, `a3-view-disposable-server.json`, `a3-view-status.json`,
`a3-view-plan-section-20.json`.

**One attempt.** `attempt-started` fixes a new random 32-hex id and its start
before the review, and states every earlier, ended attempt of this issue with its
end. The order is record issue ≤ attempt start ≤ review ≤ lock ≤ owner's
approval ≤ comparison ≤ now < expiry. After any stop, lost lock or interruption,
a retry begins again at `attempt-started`: new id, new mount residual evidence,
new full semantic review, new lock, new approval and new comparison. A review
from another attempt is refused even for identical bytes. The id is stated by the
issuer; an earlier attempt that is not stated is not detected.

**Mounts.** `layout-observed` reads the complete mount table, every field. The
table cannot show `other-mount-namespaces`, `unlisted-or-later-mounts`,
`id-mapping-report` or `stacked-or-exported-views`, and nothing clears them.
Separate evidence for that same table, made in this attempt before the lock, must
find none `open`, and its `unsupported` findings must be accepted under the
trust-model record. Missing or refused evidence refuses, and so does the missing
host attestation.

**Review before the lock, comparison under it.** `publication-reviewed` runs
`review_proposed_publication` on the exact proposed record bytes and the
final-path bundle, with a maximum lifetime of 15 minutes, **before the lock is
taken**. It is accepted only through the comparison. After staging, under the
lock,
`publication-reverified` reads the staged bytes back from the keeper, takes a
**new** observation and builds the bundle identity from its complete listing
(`bundle_identity`), then calls `require_reviewed_publication` with the approved
digest, those bytes and that identity. The review's own identity is never passed
back. A refusal means no swap. Returning is not permission to swap, and a startup
still reads the current record afresh and decides again.

**Lock file.** Before and after `flock`, the open lock descriptor and the name
`.lock` must be the same empty regular file, `0:0 0600`, one link. A rebound name
means two issuers could each hold "the lock": stop.

## 4. Refusals, failures and interruption

| Case | Calls | Outcome | Conditions |
|---|---|---|---|
| `refuse-existing-staging-directory` | `mkdirat(root, .staging-<id>, 0700)` | EEXIST | existing-directory-unchanged |
| `refuse-existing-bundle-name` (existing **empty** directory) | the `renameat2 … RENAME_NOREPLACE` call | EEXIST | existing-empty-directory-unchanged; staging-kept |
| `refuse-existing-record-staging-name` | `openat(keeper, .current-approval.json.issue, <new>)` | EEXIST | leftover-unchanged; current-unchanged |
| `refuse-symlink-record-staging-name` | the same | EEXIST | link-target-unchanged; current-unchanged |
| `refuse-held-lock` | `flock(lock, LOCK_EX\|LOCK_NB)` | EAGAIN | no-keeper-change |
| `refuse-changed-staged-record` | none | refused | comparison-refused-staged; current-unchanged; no-swap |
| `refuse-changed-bundle` | none | refused | comparison-refused-bundle; current-unchanged; no-swap |
| `refuse-expired-record` | none | refused | current-unchanged; no-swap |
| `file-sync-failure` (injected) | new file `.current-approval.json.issue` | EIO | current-unchanged; no-swap |
| `keeper-sync-failure` (injected) | the swap `renameat`; `fsync(keeper)` | EIO | release-not-confirmed; then-revoked-and-confirmed |
| `killed-after-record-staged` | new file `.current-approval.json.issue` | killed | current-unchanged; leftover-present; lock-free-after-exit |
| `killed-after-swap` | the swap `renameat` | killed | current-is-new-record; lock-free-after-exit; then-revoked-and-confirmed |
| `remove-unpublished-record-staging` (under the lock) | `unlinkat(keeper, .current-approval.json.issue)`; `fsync(keeper)` | ok | current-unchanged; lock-held |
| `remove-failed-bundle-staging` (a complete staging) | `unlinkat(staging, <name>)` for the fifteen in order; `unlinkat(root, .staging-<id>, AT_REMOVEDIR)` | ok | current-unchanged; staging-absent |

A `.staging-<id>` or a named bundle is never merged into, overwritten or repaired.
A named bundle that failed verification is kept for inspection or removed by
separate decision; the next issue uses a new activation id.

## 5. Revocation

Every case holds `flock(lock, LOCK_EX)` (blocking, never `LOCK_NB`) and, where it
changes the keeper, syncs it and reads back before `flock(lock, LOCK_UN)`.
**Replacement** means: new file `.current-approval.json.revoke` holding the same
record with state `revoked`;
`renameat(keeper, .current-approval.json.revoke, keeper, current-approval.json)`;
`fsync(keeper)`.

| Case | Between lock and unlock | Outcome | Conditions |
|---|---|---|---|
| `revoke-by-replacement` | replacement | ok | current-names-target-as-revoked; read-back-before-release |
| `revoke-by-removal` | `unlinkat(keeper, current-approval.json)`; `fsync(keeper)` | ok | current-absent; read-back-before-release |
| `revoke-already-absent` | `fsync(keeper)` | ok | current-absent; read-back-before-release |
| `revoke-with-leftover-issue-file` | replacement | ok | current-names-target-as-revoked; issue-leftover-unchanged |
| `revoke-with-leftover-revoke-file` | `unlinkat(keeper, .current-approval.json.revoke)`; replacement | ok | current-names-target-as-revoked; read-back-before-release |
| `revoke-other-activation` | no change | refused | current-unchanged |
| `revoke-unidentified-record` | no change | refused | current-unchanged |
| `revoke-waits-for-issuer` (only the two `flock` calls are listed) | lock held by another process; `LOCK_UN` after the proof | ok | no-keeper-change-while-held-elsewhere; acquired-after-release; released-after-proof |

If staging the revoked record fails, removal is the other already allowed form for
the **matching** target; it is not a new policy.
[§6 of the candidate](rp11-single-host-layout-issuance-candidate.md#6-revocation-corruption-and-restore)
governs which record may be touched.

## 6. As the `capture` identity

Each must fail with `EACCES`, with condition `ran-as-capture`:

| Case | Call |
|---|---|
| `capture-cannot-open-lock` | `openat(keeper, .lock, O_RDONLY)` |
| `capture-cannot-write-record` | `openat(keeper, current-approval.json, O_WRONLY)` |
| `capture-cannot-create-in-keeper` | `openat(keeper, probe, <new>)` |
| `capture-cannot-create-in-bundle-root` | `mkdirat(root, probe, 0700)` |

This shows nothing about root or another `sudo` user.

## 7. Evidence and stop rule

For **every** case collect: the outcome, the normalized calls, the conditions
observed, and the SHA-256 of the retained raw trace (including for cases with no
mutating call). Also retain the observer's facts before and after.

`rehearsal_problems` fails closed: a missing, duplicate or unknown case, a
different outcome or call sequence, an unobserved or unknown condition, a bad
digest, another contract version or another host name is a problem. **Any problem
stops the rehearsal:** preserve the state, revoke the synthetic record, repair
nothing in place and report.

## 8. What this does not establish

* An empty result means the **statements** match. The judge reads no trace, and a
  person normalizes and states it. Review the raw traces.
* A returned `fsync` is not shown to survive power loss. No crash or restore drill
  is included; restore stays the attended rule of candidate §6.
* The temp-tree tests (`tests/test_rp11_issuance_contract.py`) exercise these call
  semantics on whatever filesystem holds `tmp_path`, as an unprivileged user, with
  the test user in place of `0, 0` and an injected sync failure. They are not a
  rehearsal and are no evidence about `oracle-test`. The `capture` cases, the
  `strace` form and the `killed` cases are not exercised by them.
