# RP-11 mount residual trust model

**Record version:** `rp11-mount-residual-trust-model/10` · **Drafter:** Claude,
2026-11-30; version 4, 2026-12-03; version 5, 2026-12-04; versions 6 and 7,
2026-12-05; versions 8 to 10, 2026-12-06 · **Direction:** owner, 2026-11-30
([mount residual handback §5](rp11-mount-residual-handback.md#5-decision-needed),
option 1) and 2026-12-03 ([version 4 handback](rp11-trust-model-v4-handback.md));
version 5 corrects statements of implementation state only, on Codex review R1 of
2026-12-04 ([evidence set observer handback](rp11-evidence-set-observer-handback.md));
version 6 changes statements of implementation state only, for the evidence set
content load ([content loader handback](rp11-evidence-set-loader-handback.md));
version 7 changes statements of implementation state only, for the pre-publication
semantic review of one loaded set
([set review handback](rp11-evidence-set-prepublication-review-handback.md));
version 8 changes statements of implementation state only, for the
retained-activation semantic review of one loaded set
([retained set review handback](rp11-evidence-set-retained-review-handback.md));
version 9 changes statements of implementation state only, for the write-once
evidence set writer precursor
([evidence set writer handback](rp11-evidence-set-writer-handback.md));
version 10 changes statements of implementation state only, for the inert held-lock
evidence publication orchestrator
([contract](rp11-held-lock-evidence-publication-contract.md))

Version 2 corrects TM-1, TM-2, TM-5 and one row of §4 after Codex review R1 of
version 1. Version 3 follows the owner's decision of 2026-11-30 that a release may
not rest on undertakings for TM-7 and TM-8 alone and that confirmation is a
prerequisite to activation: it moves the end of TM-7, bounds TM-8, and aligns §5
and §6. TM-1 to TM-6 and §4 are unchanged. Version 4 follows the owner's decision
of 2026-12-03: it adds the selected activation evidence root and its evidence sets
to what is protected (§2), aligns TM-8 with the selected storage-and-authority
policy, and aligns §6. TM-1 to TM-7, the table and blind spots of §4 and §5 are
unchanged; the words *protected object* in them now include the objects added.
Codex review R1 of version 4, before any acceptance of it, found that TM-8
excluded a POSIX ACL on the set files only; it now excludes one on the evidence
root and every set directory too. The version stayed 4 and the pin changed then.

Version 5 follows the inert evidence set observer and its judgement
(`tools/rp11_evidence_set.py`), which were written after version 4 was pinned and
which that version therefore could not describe: its §2 and TM-8 stated that
nothing observes a set directory or a set file or judges the requirements of TM-8
on one. Version 5
changes only the sentences of §2 and TM-8 that state what is observed or judged,
and one clause of TM-8 on what is observed. TM-1 to TM-7, the table and blind
spots of §4, §5 and §6 are byte-identical to version 4, and so are every
assumption and requirement of TM-8, every protection and storage rule, every
refusal and every blocker. The change claims no host observation, no evidence
content, no history, authorship, retention or confirmation of any set, no other
set, no residual evidence and no gate. The pin changes and the pinned version 4 is
refused.

Version 6 follows the inert content load added to the same module after version 5
was pinned, which that version therefore said did not exist. It changes only one
added sentence of §2 and the first clause of the closing statement of TM-8 on what
exists. TM-1 to TM-7, the table and blind spots of §4, §5 and §6 are
byte-identical to version 5, and so are every assumption and requirement of TM-8,
every protection and storage rule, every refusal and every blocker. The change
claims no host observation, no verification of any evidence content, no history,
authorship, retention or confirmation of any set, no other set, no residual
evidence and no gate. The pin changes and the pinned version 5 is refused.

Version 7 follows the inert pre-publication semantic review added to the same
module after version 6 was pinned, which calls the content load that version said
had no caller. It changes only one clause of §2 on that load and adds one sentence
of §2 on the review. TM-1 to TM-8, the table and blind spots of §4, §5 and §6 are
byte-identical to version 6, and so are every protection and storage rule, every
refusal and every blocker. The change claims no host observation, no
authentication of any identity or approval, no history, authorship, retention or
confirmation of any set, no other set, no residual evidence and no gate. The pin
changes and the pinned version 6 is refused.

Version 8 follows the inert retained-activation semantic review added to the same
module after version 7 was pinned, which also calls the content load whose only
caller that version said was the pre-publication review. It changes only one
clause of §2 on that load and adds one sentence of §2 on the new review. TM-1 to
TM-8, the table and blind spots of §4, §5 and §6 are byte-identical to version 7,
and so are every protection and storage rule, every refusal and every blocker. The
change claims no host observation, no authentication of any identity or approval,
no history, authorship, retention or confirmation of any set, no other set, no
held lock, no publication, no recovery eligibility, no residual evidence and no
gate. The pin changes and the pinned version 7 is refused.

Version 9 follows the inert write-once evidence set writer precursor
(`tools/rp11_evidence_set_writer.py`), which exists after version 8 was pinned and
which that version therefore said did not exist. It changes only one added sentence
of §2 and the first clause of the closing statement of TM-8 on what exists, which is
an assumption of implementation state and is not byte-identical to version 8. TM-1
to TM-7, the table and blind spots of §4, §5 and §6 and the rest of TM-8 are
byte-identical to version 8. Only wording of implementation state changes: every
protection, storage rule, requirement, refusal, blocker and gate is unchanged in
substance. The change claims no host observation, no authentication of any
identity or approval, no real set written, no history, authorship, retention or
confirmation of any set, no other set, no held lock, no publication, no residual
evidence and no gate. The pin changes and the pinned version 8 is refused.

Version 10 follows the inert held-lock evidence publication orchestrator
(`tools/rp11_evidence_publication.py`), which exists after version 9 was pinned and
which that version therefore said the writer and the pre-publication review had no
caller for. It changes only the statements of §2 that the pre-publication review and
the writer have no caller, and adds one sentence of §2 on the orchestrator, which is
an assumption of implementation state and is not byte-identical to version 9. TM-1
to TM-8, the table and blind spots of §4, §5 and §6 are byte-identical to version 9.
Only wording of implementation state changes: every protection, storage rule,
requirement, refusal, blocker and gate is unchanged in substance. The change claims
no host observation, no authentication of any identity or approval, no real set
written, no history, authorship, retention or confirmation of any set, no other set,
no held lock, no publication, no residual evidence and no gate. The pin changes and
the pinned version 9 is refused.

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
keeper and the bundle root, at the activation evidence root
`/var/lib/fb-rp11-activation-evidence` and its chain, and of every evidence set
below that root, that is each set directory and each of its files (TM-8): no
identity outside the trusted set can change those bytes, ownership or names, or
put others in their place. Each of these is a **protected object**. This section
claims no confidentiality for any of them; the limit on who reads retained
evidence is TM-8's.

**The evidence objects are selected, not observed.** None is provisioned. The
collector of mount residuals does not take the evidence root or anything below it
as a subject, so **no finding, acceptance or limitation of §4 covers them**. Two
read-only observers of them exist, inert and unwired. The root observer reads the
metadata of the root and its ancestors and the mount table. The evidence set
observer reads, for **one** set that a caller selects by activation and attempt,
the metadata of that set directory and of each file in it (type, mode, owner,
group, device, inode, whether a POSIX access or default ACL is present, and for
files the link count and size), the names listed in the set directory and the
mount table. **It reads no file content, looks up no other set and has observed no
real host.** A pure judgement of its facts always ends with blockers: nothing
shows when or how a set was written, who wrote it, that it is unchanged or
retained, or that any confirmation covers it. A separate content load, inert and
unwired in the same module as the evidence set observer, returns the bytes of the
files of one selected set whose metadata passes that judgement; **it verifies
nothing they say, removes no blocker and has read no real host, and its only callers
are the two reviews stated next.** A pre-publication semantic review, inert and unwired
in the same module, loads one selected set once and gives exactly the loaded files
to the pure pre-publication judgement of `tools/rp11_marker_storage_policy.py`
with values its caller states; **a result without a problem means only that those
bytes are consistent with each other and with those values at the instant judged: it
authenticates nobody, shows no history, retention, confirmation or host claim,
publishes nothing, removes no blocker, has one caller, the inert orchestrator of
this section, and has read no real host.**
A retained-activation semantic review, inert and unwired in the same module, loads
one selected set once and gives exactly the loaded files to the pure
retained-activation judgement of the same policy with values its caller states;
**a result without a problem means only that those bytes are consistent with each
other and with those values, and unexpired at the instant judged: it authenticates
nobody, shows no history, retention, confirmation, host claim, held lock, earlier
publication or recovery eligibility, adopts, recovers and publishes nothing,
removes no blocker, has no caller and has read no real host.**
A write-once storage writer precursor, inert and unwired in its own module
`tools/rp11_evidence_set_writer.py`, writes the 17 files of one selected set to a
private staging directory and names it without replacing; **it checks no meaning of
what it writes and may write syntactically valid but semantically invalid bytes, it
takes no lock, removes no blocker, has one caller, the inert orchestrator of this
section, has written no real set and has read no real host, and a completed write
shows only that invocation's storage mechanics: not authorship, write-once history,
retention, confirmation, any other set or any host claim.**
An inert, unwired held-lock orchestrator in its own module
`tools/rp11_evidence_publication.py` calls the writer and the pre-publication review
under the keeper's one lock before it publishes a marker; **it is called by nothing,
has run only against fakes and temporary synthetic trees, removes no blocker,
authenticates nobody, has written and published nothing real, and a completed result
shows only that invocation's storage and publication mechanics.** Protecting an object in this record shows nothing about it.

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

**TM-7, timing and quiescence.** From the start of collection until the end of
the confirmation observation, no trusted principal or privileged service mounts
or unmounts, creates a namespace that holds a view of a protected object, starts
an export, or runs provisioning, synchronization, package, unit or restore work.
The confirmation observation is the one the activation marker states: it is made
after the candidate approval has been read back and is the last observation before
the marker is published. The attending issuer is responsible for this. If it may
have been broken, or the host restarted, stop and begin a new attempt: **the code
detects neither** during that interval. The snapshot is not atomic. In a judgement
that otherwise passes, the attempt starts after the record's issue and the record
lives at most 15 minutes, so the snapshot is less than 15 minutes old at the
instant judged. **The activation act is the trusted, atomic publication of the
activation marker.** This assumption does not cover that act, the time between the
end of the observation and it, or anything after it: the act relies on TM-1 and
nothing attests it. **Nothing after the confirmation observation is covered.** A
swap or read-back that no activation marker follows activates nothing under this
record. A later startup does not collect or judge these residuals again. The
checkout-parent impact judgement has no lock, record or marker, so **the code puts
no limit on the age of its snapshot**; this assumption then runs until the change
it precedes has been made.

**TM-8, retained evidence.** The snapshot and acceptance bytes are kept where
only trusted principals can read or write them (`root:root`, files `0400` in a
`0700` directory), written once, never committed to the repository or sent off
the host. The snapshot holds other namespaces' mount tables, whose sources and
options can name remote hosts, shares or users. Reports carry digests only. A
digest shows that bytes are consistent, **not who collected them**: authenticity
rests on the collector and the storage being trusted. TM-3 states the most that
identities outside TM-1 do with a protected object; of the retained evidence they
read nothing.

The selected storage and authority are those `tools/rp11_marker_storage_policy.py`
states, repeated here, with these further requirements of 2026-12-03: no POSIX
access or default ACL on the evidence root or on any set directory, and each set
file a regular file with no POSIX ACL and exactly one hard link. A mode does not
exclude an ACL that lets another identity in. The unwired observers of §2 and
their judges cover, as those facts show them: the presence of such an ACL on the
evidence root and, for the one selected set, on its directory and each of its
files; the exact names in that directory; the type, owner and mode of that
directory and those files; and the link count of those files. They cover nothing
else of TM-8: not who wrote a set, that
it was written once and never changed or replaced, what it holds, that it is
retained, or any set other than the one selected, and **neither has observed a
real host**. No hard-link count is stated for a directory.

* the evidence root is `/var/lib/fb-rp11-activation-evidence`, a `root:root` `0700`
  directory with no POSIX access or default ACL;
* each evidence set is one directory directly below it, named
  `<activation id>.<attempt id>`, `root:root` `0700`, with no POSIX access or
  default ACL;
* a set directory holds exactly these files and nothing else:
  `candidate.json`, `marker.json`, `activation-facts.json`,
  `pre-issue-attestation.json`, `evidence-tm-1.bin`, `evidence-tm-2.bin`,
  `evidence-tm-3.bin`, `evidence-tm-4.bin`, `evidence-tm-5.bin`,
  `evidence-tm-6.bin`, `evidence-tm-7.bin`, `evidence-tm-8.bin`,
  `mount-table.json`, `mount-snapshot.json`, `mount-acceptance.json`,
  `core-manifest.json` and `owner-approval.json`;
* each of these is a regular file, `root:root` `0400`, with no POSIX ACL and
  exactly one hard link;
* each set is **immutable and written once**: it is written to a private staging
  directory, synced and named without replacing, and a correction never changes a
  named set. A name outside the list, a staging directory or a private temporary
  file is no part of a set and is never authority. This is a rule on the trusted
  writer: no file attribute enforces it or is assumed, and a mode does not stop
  `root`;
* writing, revocation, reconciliation, manual recovery and any later disposal are
  selected for effective uid 0 only, which is not approval;
* a set is kept at least 90 days after the later of candidate expiry and explicit
  revocation, a manual-recovery or incident hold forbids disposal, and no deletion
  or disposal procedure exists.

**The only writer is the unwired write-once writer precursor of §2 and the only
loader is the unwired content load of §2; none of these objects is provisioned,
none has been observed on a real host, no real set has been written, and nothing
saves these bytes today.** This assumption is confirmed only as of the
confirmation observation, for bytes already kept then. In the selected order the
snapshot and acceptance are kept under the evidence root by then and the named
set is written afterwards, so **no confirmation covers a named set directory or
its files**. No record states anything about its own storage, so it is never shown
for the activation marker.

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
anything below the operating system; changes after the confirmation observation,
including during the publication of the marker; an unstated restore; and a
fabricated snapshot.

## 6. Real-host attestation: still required

Accepting limitations under this record does not show that a host meets TM-1 to
TM-8. A later attestation of the real host must do that, under its own
authority. Inert, unwired drafts state the bytes and bindings of a pre-issue
record, which can only undertake TM-7 and TM-8, and of the activation marker that
confirms them. **No procedure, collector, author or writer is defined, the
evidence storage of TM-8 is selected and not provisioned, and no attestation or
marker exists.** Until one is designed, reviewed, wired and made, the issuance and
impact judgements refuse with `mount-residual-host-unattested`, whatever else is
supplied, and the operational gate stays closed.
