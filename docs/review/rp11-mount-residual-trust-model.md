# RP-11 mount residual trust model

**Record version:** `rp11-mount-residual-trust-model/2` · **Drafter:** Claude,
2026-11-30 · **Direction:** owner, 2026-11-30
([mount residual handback §5](rp11-mount-residual-handback.md#5-decision-needed),
option 1)

Version 2 corrects TM-1, TM-2, TM-5 and one row of §4 after Codex review R1 of
version 1.

`tools/rp11_residual_acceptance.py` pins the SHA-256 of this file. Any edit is a
different record: the pin, and normally the version, must change, and acceptance
records made under the old bytes are refused. Review status is recorded in the
handback, not here.

**This states assumptions, not observations.** No host was read to write it.
Nothing here says that any host meets any assumption. It authorizes nothing.

## 1. Rule

* A residual finding may be accepted only when it is `unsupported`, and only for
  the limitations listed in §4.
* Every `open` finding is an unconditional stop. This record cannot accept,
  narrow or override one.
* A finding with a limitation not listed in §4 is not accepted.
* Acceptance is not clearance. `unsupported` still means the negative was not
  established.

## 2. What is protected

The integrity of what is read at the checkout parent and its chain, the approval
keeper and the bundle root: no identity outside the trusted set can change those
bytes, ownership or names, or put others in their place. Confidentiality of
those objects is not claimed.

## 3. Assumptions

Each needs a real-host attestation (§6). None is attested.

**TM-1, trusted principals.** `root` and every root-equivalent identity are
trusted completely. `ubuntu`, and any identity with unrestricted `sudo`, is
root-equivalent, so every process running as one is inside the trust boundary,
including an automated or agent session. A **protected mount namespace** is one
owned by the initial user namespace, or one owned by any other user namespace
that gives something in it more access to a protected object than it has outside
it (as a privileged service can arrange). Only these principals may mount,
unmount, move or remount in a protected mount namespace, enter a protected mount
namespace other than by being started in it, create an id-mapped mount of these
filesystems, or export or serve them with more than the access an unprivileged
reader has. This model gives no protection against any of them. A mount
namespace owned by a user namespace made without privilege is not protected,
relying on TM-5: these reservations on mounting and entering do not apply to it.

**TM-2, no other route to privilege.** No other identity holds, in the initial
user namespace and by any route (ambient, file or unit-granted), any Linux
capability except `CAP_NET_BIND_SERVICE`. Every other capability is prohibited,
including any a later kernel adds. Among them is `CAP_SETFCAP`: its holder can
place arbitrary file capabilities on an executable it owns, and so obtain the
others by running it. Capabilities held only inside a user namespace made without
privilege are the subject of TM-5, not of this assumption. No other identity
belongs to a group that gives block-device or root-equivalent access (such as
`disk`, `docker`, `lxd`, `incus` or `libvirt`); has a `sudo` or polkit rule that
mounts, controls units or runs chosen code as root; or can write anything root
executes. No set-user-id or privileged helper (including `mount` user entries,
`fusermount3` and disk services) lets its caller gain a prohibited capability,
place something at a protected object or make a writable view of one. Whether any
real host meets this is not known. A host on which another identity needs another
capability does not meet it, and widening the exception is a new version of this
record.

**TM-3, service identities.** `capture`, the application, worker, bot and web
service identities, the database service identity and every other identity not
covered by TM-1 meet TM-2. At most they read the protected objects.

**TM-4, privileged services.** No service running with privilege exports or
re-serves these filesystems writably: network file sharing (NFS, SMB, 9p,
virtiofs), loop or user-space filesystems backed by them, container or sandbox
binds of them, or a snapshot or backup agent that exposes or restores them. The
hypervisor, provider and hardware under the host are outside the model: they are
trusted and can change anything unseen.

**TM-5, unprivileged user namespaces.** The model does not require them to be
disabled. It relies on this kernel behaviour: a user namespace made without
privilege gives no capability over a filesystem owned by the initial user
namespace and cannot id-map it; nothing mounted, unmounted or moved in a mount
namespace it owns changes what a protected mount namespace shows; and a mount
view made there gives no write access the creating identity did not already
have. A process holding the required capabilities in the owning user namespace
may mount in, and enter, a mount namespace owned there, and by doing so gains no
write access to a protected object that it did not already have. Such a mount
namespace is therefore not protected in TM-1's sense. This has not been verified
on any kernel here. **A kernel defect that breaks it is not covered**, and user
namespaces have exposed such defects before. The attestation must record whether
they are enabled, any restriction on them and the kernel patch level.

**TM-6, collector position.** The snapshot is collected by `root` in the initial
user, PID and mount namespaces, from the real process tree, with no process
hiding.

**TM-7, timing and quiescence.** From the start of collection until the release
read-back, no trusted principal or privileged service mounts or unmounts,
creates a namespace that holds a view of a protected object, starts an export,
or runs provisioning, synchronization, package, unit or restore work. The
attending issuer is responsible for this. If it may have been broken, or the host
restarted, stop and begin a new attempt: **the code detects neither**. The
snapshot is not atomic. In a judgement that otherwise passes, the attempt starts
after the record's issue and the record lives at most 15 minutes, so the
snapshot is less than 15 minutes old at the swap. **Nothing after the release is
covered.** A later startup does not collect or judge these residuals again. The
checkout-parent impact judgement has no lock or record, so **the code puts no
limit on the age of its snapshot**; this assumption then runs until the change it
precedes has been made.

**TM-8, retained evidence.** The snapshot and acceptance bytes are kept where
only trusted principals can read or write them (`root:root`, files `0400` in a
`0700` directory), written once, never committed to the repository or sent off
the host. The snapshot holds other namespaces' mount tables, whose sources and
options can name remote hosts, shares or users. Reports carry digests only. A
digest shows that bytes are consistent, **not who collected them**: authenticity
rests on the collector and the storage being trusted. The location, writer and
retention period are not decided, and nothing saves these bytes today.

## 4. Accepted limitations

Only these. The codes are those the findings state.

| Residual | Limitation | Accepted because of |
|---|---|---|
| `other-mount-namespaces` | `processless-namespace-not-enumerable` | TM-1, TM-2, TM-5 |
| `other-mount-namespaces` | `pid-namespace-bounded` | TM-6 |
| `other-mount-namespaces` | `later-namespace-not-seen` | TM-5, TM-7 |
| `unlisted-or-later-mounts` | `future-mounts-not-observable` | TM-1, TM-4, TM-5, TM-7 |
| `unlisted-or-later-mounts` | `non-descriptor-references-not-inspected` | TM-1, TM-2, TM-5 |
| `id-mapping-report` | `marking-support-not-established` | TM-1, TM-2, TM-5 |
| `id-mapping-report` | `mapping-not-reported` | TM-1, TM-2, TM-5 |
| `stacked-or-exported-views` | `userspace-services-not-enumerable` | TM-2, TM-3, TM-4 |
| `stacked-or-exported-views` | `loop-backing-and-export-tables-not-read` | TM-1, TM-2, TM-4 |

Accepting this record also accepts these blind spots of the collector, which
have no code of their own:

* a task whose root is a bind of the same directory elsewhere is not told apart
  from an ordinary copy;
* a different mount stacked over a judged path in another view is not reported;
* a descriptor that vanishes in the reader's own process is ignored;
* kernel formats, privileges needed, size and duration have not been tried
  against a real process tree.

## 5. Not covered

Anything a trusted principal does; kernel, filesystem or hardware defects;
anything below the operating system; changes after the release; an unstated
restore; and a fabricated snapshot.

## 6. Real-host attestation: still required

Accepting limitations under this record does not show that a host meets TM-1 to
TM-8. A later attestation of the real host must do that, under its own
authority. **Its content, procedure, author and binding to an attempt are not
defined, and none exists.** Until one is designed, reviewed and made, the
issuance and impact judgements refuse with `mount-residual-host-unattested`,
whatever else is supplied, and the operational gate stays closed.
