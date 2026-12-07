"""RP-11 Pass A: observe the selected evidence root's metadata and judge containment.

**Review precursor. Not wired, not covered, not authority.** Its importers are the
equally unwired set observer, ``rp11_evidence_set``, which calls its judgement, and
the equally unwired held-lock orchestrator, ``rp11_evidence_publication``, which calls
its observation and judgement twice before it writes; nothing imports either. It has
no command line, caller or startup hook, and no recovery path uses it; that module's
unwired content load reaches its judgement. It writes, creates, renames, removes, changes, locks and
executes nothing. **No evidence root, set or approval exists**, no host was
observed to write it, and it removes no refusal.

What is read, and what is never read
    Of the directory named by an ``EvidenceRootRequest``, and of ``/`` and each
    ancestor: type, owner, group, mode, device, inode and the **names** of its
    extended attributes (for access or default POSIX ACL presence). And the
    mount table named by the request, complete. **No evidence content**: the root
    and its ancestors are not listed, nothing below the root is looked up, opened
    or read, and no attribute value is read. So set names, set directories, set
    files and their metadata are not observed or judged here.

How it is read, and how a change is looked for
    The mechanics are the issuance observer's. Directories are opened from ``/``
    one component at a time, relative to the verified parent descriptor, never
    following a link, and held open; facts come from the held descriptor. Then
    every held directory is examined again by descriptor and by name, ACL presence
    included. The root is compared by all its metadata, so an entry added to or
    removed from it during the call shows without being listed; an ancestor by
    identity, type, mode, owner and group. The mount table is read to its end
    **twice**, each time through a descriptor bound to the entry first examined:
    the first before the first directory is opened, the second as **the last
    observation of all**, after the directory recheck and immediately before the
    descriptors are closed. The two readings must be identical bytes, and the
    facts returned carry the first, so a mount added at any moment between them
    shows in the second. A second reading that cannot be made is refused as a
    change of the table.

    A missing, inaccessible, linked or non-directory path, unlistable attribute
    names, an unusable mount table and anything seen to differ are **refused**
    (``ObservationRefused``), with no partial result. On a host that meets the
    selected ``root:root`` ``0700`` only root can open the root; any other caller
    is refused as ``inaccessible``. No effective uid is read or checked here.

Judgement
    ``evidence_root_problems`` is pure and judges stated facts against the one
    selected path, ``rp11_marker_storage_policy.EVIDENCE_ROOT``, which is not a
    parameter:

    * first, the shape: exactly one fact each for ``/``, every ancestor and the
      root, in that order. The count is checked before any element is examined.
      A missing, repeated, extra, substituted or reordered fact, even one
      identical to another, is refused (``evidence-root-facts-not-chain``) and
      **nothing is judged**: the result is that code and ``BLOCKERS``;
    * each is a directory, free of POSIX ACLs, no two the same object
      (``alias``);
    * the root is ``root:root`` ``0700`` with no special bit;
    * each ancestor is owned by uid 0 and not group- or world-writable, with no
      sticky exception;
    * on the root's chain and subtree, the mount table shows no second path to
      the same objects (``mount-alias``), no stacked or shadowed mount, no
      ``idmapped`` mount, no filesystem type outside the issuance policy's
      ``OWNERSHIP_FAITHFUL_TYPES``, and no device that disagrees with the facts
      (``mount-device``). These are the issuance policy's own mount judgements;
    * as for the keeper and bundle root (C-6), any mount at or inside the root is
      refused, whatever it is.

It never returns empty
    ``BLOCKERS`` is appended to every result and is not a parameter.

    * ``evidence-root-mount-residual-unevidenced``: the digest-pinned mount
      residual trust model (version 10) names the evidence root and its sets as
      protected objects, which is an assumption and **no evidence**. The residual
      collector's subjects do not include them, no residual evidence is collected
      or accepted for them, and none is read here. What a mount table cannot show
      (``MOUNT_RESIDUALS``) is therefore neither established nor accepted for
      this path.
    * ``evidence-set-objects-unobserved``: this module looks up, opens and judges
      no set directory and no set file, so nothing here shows the type, owner,
      mode, POSIX ACL, link count, exact names or write-once state the record's
      TM-8 states. Only ``rp11_evidence_set``, for one selected set, replaces it
      with narrower blockers, and only in its own result.
    * ``HOST_UNATTESTED``: no attestation of any host exists.

    The first two replace ``evidence-root-mount-protection-missing``, which version
    4 of the record answers only as to what it protects.

    A result equal to ``BLOCKERS`` means only that the **supplied facts** showed
    no other problem. It is not clearance, permission to provision, write, read
    or recover evidence, or a statement about any host.

Limits
    Not an atomic snapshot: a change made and fully undone between two
    examinations, or after the last one, is not seen; nothing is held after the
    call. The second table reading is the last examination, so **nothing after it
    is seen**, and each directory is last examined before it: a change to a
    directory made after its recheck, including while the table is read, is not
    seen unless it is a mount still present at the second reading. Mounts are
    those of this process's mount namespace. That the mount
    table path names the real table, and that the requested directory is on any
    particular host, are the caller's statements. Capabilities, security modules,
    file attributes and non-POSIX ACLs are not looked at.
"""

from __future__ import annotations

import stat

from .rp11_issuance_observer import (
    _close,
    _Held,
    _mounts,
    _read_mount_table,
    _recheck_directories,
    _require,
    _require_path,
    _walk,
    ObservationRefused,
)
from .rp11_issuance_policy import (
    _chain,
    _is_table,
    _mount_problems,
    _under,
    _unique,
    HOST_UNATTESTED,
    DirectoryFacts,
    HostFacts,
)
from .rp11_marker_storage_policy import (
    ANCESTOR_UIDS,
    EVIDENCE_DIRECTORY_MODE,
    EVIDENCE_ROOT,
    OWNER_GID,
    OWNER_UID,
    STICKY_ANCESTORS,
)

_SUBJECT = "evidence-root"

#: In every result of ``evidence_root_problems``. Removing any is a reviewed
#: change that must put the missing evidence, observation or attestation in its
#: place. A changed record or pin alone removes none.
BLOCKERS: tuple[str, ...] = (
    "evidence-root-mount-residual-unevidenced",
    "evidence-set-objects-unobserved",
    *HOST_UNATTESTED,
)


def observe_evidence_root(*, evidence_root: str, mount_table: str) -> HostFacts:
    """The metadata of ``/``, each ancestor and ``evidence_root``, and the complete
    mount table (in a deployment ``/proc/self/mountinfo``), or
    ``ObservationRefused``. Facts only, ordered from ``/``; ``parent_entries`` is
    ``None`` because nothing is listed. No argument has a default."""
    _require_path(evidence_root)
    _require_path(mount_table)
    held: dict[str, _Held] = {}
    fds: list[int] = []
    try:
        table = _read_mount_table(mount_table)
        mounts = _mounts(table)
        _walk(held, fds, evidence_root, _SUBJECT, frozenset((evidence_root,)))
        _recheck_directories(held)

        # Keep this last: the facts returned carry the first reading's mounts, so the
        # second must follow every other examination, immediately before the
        # descriptors are closed. A mount added at any earlier moment is then in this
        # table. A refusal of the reading itself is a change, never a pass.
        try:
            table_again = _read_mount_table(mount_table)
        except ObservationRefused as exc:
            raise ObservationRefused("changed", exc.subject) from None
        _require(table_again == table, "changed", "mount-table")
    finally:
        while fds:
            _close(fds.pop())
    return HostFacts(
        directories=tuple(item.facts for item in held.values()),
        mounts=mounts,
        parent_entries=None,
    )


def _shape_refusal(facts: object) -> str | None:
    """Why the facts cannot be judged at all, or ``None``. Exact types before any
    value is compared; the number of directory facts before any of them is
    examined; then one fact per step of the chain, in order. A listing is not part
    of these facts."""
    malformed = "evidence-root-facts-malformed"
    not_chain = "evidence-root-facts-not-chain"
    if not (
        type(facts) is HostFacts
        and facts.parent_entries is None
        and type(facts.directories) is tuple
    ):
        return malformed
    chain = _chain(EVIDENCE_ROOT)
    if len(facts.directories) != len(chain):
        return not_chain
    if not all(
        type(item) is DirectoryFacts and type(item.path) is str
        and all(
            type(value) is int and value >= 0
            for value in (item.mode, item.uid, item.gid, item.dev, item.ino)
        )
        for item in facts.directories
    ):
        return malformed
    if tuple(item.path for item in facts.directories) != chain:
        return not_chain  # no supplied path is echoed
    return None


def _chain_problems(directories: tuple[DirectoryFacts, ...]) -> list[str]:
    """``directories`` has passed ``_shape_refusal``: it is the chain, in order."""
    problems: list[str] = []
    identities: set[tuple[int, int]] = set()
    for item in directories:
        path = item.path
        if (item.dev, item.ino) in identities:
            problems.append(f"alias:{path}")
        identities.add((item.dev, item.ino))
        mode = stat.S_IMODE(item.mode)
        if not stat.S_ISDIR(item.mode):  # includes a symbolic link, seen by lstat
            problems.append(f"type:{path}")
        if item.posix_acl is not False:
            problems.append(f"acl:{path}")
        if path == EVIDENCE_ROOT:
            if (item.uid, item.gid) != (OWNER_UID, OWNER_GID):
                problems.append(f"owner:{path}")
            if mode != EVIDENCE_DIRECTORY_MODE:
                problems.append(f"mode:{path}")
        else:
            if item.uid not in ANCESTOR_UIDS:
                problems.append(f"owner:{path}")
            sticky = path in STICKY_ANCESTORS and mode & stat.S_ISVTX
            if mode & 0o022 and not sticky:
                problems.append(f"writable-ancestor:{path}")
    return problems


def evidence_root_problems(facts: HostFacts) -> tuple[str, ...]:
    """Every way the stated facts fall short of a contained evidence root, followed
    always by ``BLOCKERS``. **Never empty**, and no argument selects another path,
    owner or mode or removes a blocker."""
    refusal = _shape_refusal(facts)
    if refusal is not None:
        return (refusal, *BLOCKERS)
    problems = _chain_problems(facts.directories)
    problems += _mount_problems(facts, (EVIDENCE_ROOT,))
    if _is_table(facts.mounts):
        problems += [
            f"mount:{mount.point}"
            for mount in facts.mounts
            if _under(mount.point, EVIDENCE_ROOT)
        ]
    return (*_unique(problems), *BLOCKERS)


__all__ = [
    "BLOCKERS",
    "evidence_root_problems",
    "observe_evidence_root",
]
