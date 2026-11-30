# RP-11 current approval: keeping, revoking and restoring

**Status, 2026-11-28: procedure for a component that is not deployed.** The code
that reads the record (`tools/rp11_current_approval.py`) is inert and unwired. No
record, directory or grant exists. This page installs nothing and authorizes no
start, pass or host act.

Owner direction (single server): one administrator-controlled, protected current
approval record, read afresh immediately before startup. There is no remote
authority or certificate, and no automatic detection of a whole-machine rollback.

## 1. Production contract

The adapter takes the layout as an explicit argument and has no default path. The
reviewed production candidate is below. These are **deployment layout checks** on
the existing server, not new infrastructure:

| Item | Requirement |
|---|---|
| Directory | an independently protected location of its own; not the pass input directory, inside it or around it; outside the source checkout and capture roots |
| Owner and mode | `root:root`; directory `0755`; `current-approval.json` `0444` |
| Ancestors | owned by uid 0, not group- or world-writable; no sticky exception |
| Write policy | the administrator only. The pass identity (`capture`), agents and whoever supplies pass input records can read it at most |
| Aliases | no bind mount or other alias makes it, or any part of it, reachable as or from the input directory, checkout or capture roots |
| Contents | no secret or player data |

The keeper and input directories may both be owned by root; distinct owners are
not required.

The code checks ownership, modes, links, type and non-overlap against whatever
layout the caller supplies. Non-overlap is a comparison of path text, so it does
**not** detect bind-mount aliases. Nor does the code check that the layout is the
reviewed one, who is effectively able to write it, ACLs, mounts or file
attributes. The deployment must verify those, including that no alias exists.

**Anyone who can write this directory can approve a start.** A root compromise is
outside what this protects against.

## 2. The record

One canonical JSON line (sorted keys, no spaces, final newline), at most 4096
bytes, with exactly:

| Key | Value |
|---|---|
| `schema` | `rp11-current-approval/1` |
| `state` | `active`; `revoked`, `superseded`, `narrowed` and anything else refuse |
| `generation` | integer; must agree with the pass inputs it names. It is not compared with earlier approvals |
| `envelope_id`, `envelope_sha256` | the one current pin envelope |
| `activation_id` | the one run |
| `operator` | who will start it |
| `pinned_commit` | the 40-character implementation commit it runs |
| `issued_utc`, `expires_utc` | `YYYY-MM-DDTHH:MM:SSZ` |

**Maximum lifetime: 15 minutes** (owner decision, recorded 2026-11-29).
`expires_utc - issued_utc` must be at most 15 minutes.

* **It is a start-by deadline, checked at startup.** A start is refused unless
  `issued_utc <= now < expires_utc` at the instant it is judged.
* **Expiry does not stop a pass that is already running.**
* **The record need not stay unexpired for the whole pass** (approximately 42.5
  minutes, a 2548 s bound). This decision adds no such requirement.
* It changes no other window. The pass-config window, which the written A-2 and
  the execution authorization must repeat, is separate: preflight still requires
  the whole pass to end inside it. The A-3 snapshot's own expiry is unchanged.
* The 15 minutes run from `issued_utc`, which is fixed before the owner is asked
  (§3). The owner's answer, the swap, the read-back and the startup checks all
  fall inside it. An expired record is not extended or re-dated; issue again.

The maximum lifetime is a required argument to the adapter, which has no default
and no ceiling of its own. The inert issuance checker
(`tools/rp11_issuance_policy.py`) refuses an issue or release whose record lived
longer than 15 minutes; it judges statements and starts nothing.
**No startup code enforces 15 minutes.** No start path or other caller exists.
Any later wiring or publication review must supply 15 minutes and never more.

## 3. Issuing and revoking

A concrete layout and publish-last order for the disposable host is a
[review candidate](../review/rp11-single-host-layout-issuance-candidate.md)
(2026-11-29, not accepted, nothing provisioned).

Issue and revocation use the **same one local lock**, with one attended issuer.
No lock is provisioned yet.

* **Issue:** put the pass inputs in place first. Take the lock, **then** ask the
  attending owner to approve publishing the record with this exact digest. Prepare
  the file with its final owner and mode, rename it over the old one in the same
  directory, sync and read back, all under that one acquisition. An answer given
  before the lock is not used, nothing is saved to resume, and every retry asks
  again.
* **Revoke:** under the lock, read the activation id. For the requested
  activation, replace the record with the same record with `state` `revoked`, or
  remove it. A different or unidentified record requires an attended decision
  to revoke the keeper as a whole before removing it.
* **Confirm:** sync the directory and read back before releasing the lock. Either
  the record is absent (no activation is published; any later issue needs a new
  attended approval), or it names **exactly the activation id you meant to revoke**
  with an inactive state. An inactive record naming another id confirms nothing
  about yours. Audit notes are optional; nothing depends on them.
* A revocation acts on the next read. It does not stop a pass that has already
  passed its last recheck or is running. While an issuer holds the lock the
  revocation waits; if it may swap, a start can read the new record until the
  revocation lands.

## 4. After any restore (attended, mandatory)

A restore of a disk, VM image, backup or snapshot, or a rebuild from one, can
bring back an approval that was since revoked, together with the inputs it names.
**The code cannot detect this and will accept an unexpired restored approval.**
This procedure is the only control. The short maximum lifetime of §2 does not
replace it: it is judged against the restored system's own clock.

Before starts are enabled on the restored system:

1. Keep starts disabled. Do not run anything that starts a pass.
2. Invalidate the inherited local approval: remove the restored current record,
   or replace it with a `revoked` one, and confirm by reading it back. Do not
   reuse any approval, envelope, execution authorization or machine A-2 file
   restored with the system.
3. Obtain **fresh** authorization from the owner, with a new activation id and an
   internally consistent bundle (records, envelope and current record that agree
   with each other). Do not just re-date a restored one.
4. Install the new inputs, then the new current record (§3).
5. Only then enable starts.

Wiring a start path needs this procedure to be part of its deployment and restore
runbooks. No mechanism to disable or enable starts exists today, because nothing
can start.
