"""RP-11 Pass A: observe one selected activation evidence set's metadata and judge it.

**Review precursor. Not wired, not covered, not authority.** Nothing imports this
module. It has no command line, caller or startup hook, and no writer, loader,
validator, disposal, recovery or revocation path uses it. It writes, creates,
renames, removes, changes, locks and executes nothing. **No evidence root, set or
approval exists**, no host was observed to write it, and it removes no refusal.

What is selected, and by whom
    The caller states one ``activation_id`` and ``attempt_id``, nothing else. The
    root is ``rp11_marker_storage_policy.EVIDENCE_ROOT``, the set directory is the
    one directly below it named by the policy's ``set_name``, the file names and
    size caps are its ``SET_FILES``, and the mount table is ``MOUNT_TABLE``. No
    argument selects a root, path, name, owner, mode, limit or relaxation.

What is read, and what is never read
    Metadata only. Of ``/``, each ancestor, the root and the set directory: type,
    mode, owner, group, device, inode and POSIX ACL presence from attribute
    **names**. Of the set directory: its complete direct listing, names only. Of
    each of the listed files: the same metadata, link count and size. And the
    mount table, complete. **No evidence content is read**: no set file is read
    or hashed, no manifest or record is parsed and no attribute value is read.
    The evidence root is not listed, so **no other set is looked up or opened**.
    Each set file is opened read-only, without following a link, only to bind its
    identity and to see ACL presence; nothing is read from that descriptor.

How it is read, and how a change is looked for
    The mechanics are the issuance observer's. The mount table is read to its end
    twice and the two readings must be identical bytes: the first before anything
    else is opened, the second as **the last observation of all**, after every
    file, listing and directory recheck below, immediately before the descriptors
    are closed. The mount facts returned are those of the first reading, so a
    mount added at any moment between the two shows in the second.
    Directories are opened from ``/`` one component at a time, relative to the
    verified parent descriptor, never following a link. The listing stops at the
    first name outside ``SET_FILES``, so it is bounded and **an unknown entry,
    hidden and temporary names included, is never examined, opened or reported by
    name**. Each expected entry is examined, refused if it is not a regular file,
    opened relative to the set's descriptor and **held open** until the end. Last,
    every file is examined again by descriptor and by name, ACL presence and all
    compared metadata included, the listing is read again, and every directory
    binding is examined again; the root and the set directory by all their
    metadata. Only then is the mount table read the second time. Every
    descriptor is closed on every path.

    A missing, extra, repeated, linked, non-regular, inaccessible or unlistable
    object, an unusable or oversize mount table and anything seen to differ are
    **refused** (``ObservationRefused``), with no partial result. Owner, mode, ACL
    presence, link count and size are reported for the judgement. On a host that
    meets the selection only root can open the root; any other caller is refused.
    No effective uid is read or checked here.

Judgement
    ``evidence_set_problems`` is pure and judges stated facts against the one set
    the two identifiers name:

    * the root, its ancestors and the mount table are judged by the unchanged
      ``rp11_evidence_root.evidence_root_problems``, any mount at or inside the
      root included. More than ``MAX_TABLE_MOUNTS`` mounts, or more mount text than a
      table of ``MOUNT_TABLE_LIMIT`` bytes can state, are refused first;
    * the shape: one directory fact at the exact set path, and exactly one fact
      per name of ``SET_FILES`` in sorted order. The count is checked before any
      element is examined. Anything else is refused and **the set is not
      judged**; no supplied path or name is echoed;
    * the set directory is a directory, ``root:root`` ``0700`` with no special
      bit and no POSIX ACL;
    * each file is a regular file, ``root:root`` ``0400`` with no special bit, no
      POSIX ACL, exactly one hard link and a size above zero and within its
      ``SET_FILES`` cap;
    * no two of the chain, the set directory and the files are the same object,
      and the set directory and its files are on the root's device.

It never returns empty, and the root-only path is not relaxed
    ``BLOCKERS`` ends every result. ``SET_UNOBSERVED``, the root-only judgement's
    ``evidence-set-objects-unobserved``, is absent **only** from a result in which
    facts of this module's types passed every check above; every result with any
    problem keeps it. The pure judge cannot tell observed facts from invented
    ones. ``rp11_evidence_root`` still returns it always.

    * ``evidence-root-mount-residual-unevidenced``: the pinned trust model protects
      these objects, which is an assumption and **no evidence**; no residual
      evidence is collected, accepted or read for them.
    * ``evidence-set-write-once-history-unproven``: current metadata shows nothing
      of how or when the set was written, or that it was never changed or
      replaced. Nothing shows immutability.
    * ``evidence-set-authorship-unauthenticated``: nothing shows who wrote it.
    * ``evidence-set-content-unverified``: no byte is read, so no digest, manifest,
      record or approval is checked against anything.
    * ``evidence-set-retention-unproven``: nothing shows the set will be, or has
      been, kept as selected.
    * ``evidence-set-confirmation-uncovered``: TM-8 says no confirmation covers a
      named set directory or its files, and this observation is none.
    * ``evidence-other-sets-unobserved``: one set's facts say nothing about any
      other retained set.
    * ``HOST_UNATTESTED``: no attestation of any host exists. Facts, observed from
      a synthetic tree or invented, are **neither host observation nor
      attestation**.

    A result equal to ``BLOCKERS`` means only that the **supplied facts** showed
    no other problem. It is not clearance, permission to provision, write, read,
    recover or dispose of evidence, or a statement about any host.

Pinned record
    The digest-pinned trust model is version 5. Version 4 was written before this
    module and said that no observer or judge covers a set object, which this
    module made untrue; version 5 states what is observed and judged here, and
    version 4 is refused where the pin is read. This module reads no pin.

Limits
    Not an atomic snapshot: a change made and fully undone between two
    examinations, or after the last one, is not seen, and nothing is held after
    the call. The last one is the second mount-table reading, which compares the
    table only: a mount added after it, or added and removed before it, is not
    seen, and neither is a file, listing or directory change made after that
    object's own final recheck. A change that leaves every compared field identical (timestamps are
    only as fine as the filesystem's) is not seen. Mounts are those of this
    process's mount namespace. That ``MOUNT_TABLE`` shows the real table is an
    assumption about the running system. Capabilities, security modules, file
    attributes and non-POSIX ACLs are not looked at. Directory link counts are
    not judged.
"""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass

from .rp11_evidence_root import BLOCKERS as _ROOT_BLOCKERS
from .rp11_evidence_root import evidence_root_problems
from .rp11_issuance_observer import (
    _FILE_FLAGS,
    _close,
    _entry,
    _fstat,
    _Held,
    _metadata,
    _mounts,
    _open,
    _posix_acl,
    _read_mount_table,
    _recheck_directories,
    _require,
    _walk,
    MOUNT_TABLE_LIMIT,
    ObservationRefused,
)
from .rp11_issuance_policy import HOST_UNATTESTED, DirectoryFacts, HostFacts, MountFacts
from .rp11_marker_storage_policy import (
    EVIDENCE_DIRECTORY_MODE,
    EVIDENCE_FILE_MODE,
    EVIDENCE_ROOT,
    MAX_TABLE_MOUNTS,
    OWNER_GID,
    OWNER_UID,
    SET_FILES,
    PolicyRefused,
    set_name,
)

#: The reading process's own table. Fixed: no argument names another.
MOUNT_TABLE = "/proc/self/mountinfo"

_ROOT_SUBJECT = "evidence-root"
_SET_SUBJECT = "evidence-set"
_FILE_SUBJECT = "evidence-set-file"
#: The one order of a listing's facts.
_NAMES: tuple[str, ...] = tuple(sorted(SET_FILES))
#: The root judge's refusals of facts it cannot judge at all.
_ROOT_UNJUDGED = frozenset({"evidence-root-facts-malformed", "evidence-root-facts-not-chain"})

#: In every result that does not rest on problem-free set facts.
SET_UNOBSERVED = "evidence-set-objects-unobserved"

#: Ends every result of ``evidence_set_problems``. Removing any is a reviewed
#: change that must put the missing proof in its place.
BLOCKERS: tuple[str, ...] = (
    "evidence-root-mount-residual-unevidenced",
    "evidence-set-write-once-history-unproven",
    "evidence-set-authorship-unauthenticated",
    "evidence-set-content-unverified",
    "evidence-set-retention-unproven",
    "evidence-set-confirmation-uncovered",
    "evidence-other-sets-unobserved",
    *HOST_UNATTESTED,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class SetEntryFacts:
    """One entry of a set directory as its held descriptor shows it. **No digest
    and no byte of it.**"""

    name: str
    mode: int
    uid: int
    gid: int
    dev: int
    ino: int
    nlink: int
    size: int
    posix_acl: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidenceSetFacts:
    """The metadata of one set. **Facts only**: nothing has been judged, and
    nothing shows where they came from."""

    #: ``/``, each ancestor and the evidence root, and the complete mount table.
    root: HostFacts
    directory: DirectoryFacts
    #: One for each listed name, sorted by name.
    entries: tuple[SetEntryFacts, ...]


# --- observation -------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _HeldEntry:
    """One set file, open, with what was seen when it was opened."""

    fd: int
    seen: tuple[int, ...]
    facts: SetEntryFacts


def _list_set(set_fd: int) -> None:
    """The complete listing is exactly ``SET_FILES``. It stops at the first name
    outside it, so it is bounded and no unknown entry is examined or reported."""
    found: set[str] = set()
    try:
        with os.scandir(set_fd) as entries:
            for entry in entries:
                _require(entry.name in SET_FILES, "extra-entry", _SET_SUBJECT)
                _require(entry.name not in found, "ambiguous", _SET_SUBJECT)
                found.add(entry.name)
    except OSError:
        raise ObservationRefused("inaccessible", _SET_SUBJECT) from None
    _require(len(found) == len(SET_FILES), "missing", _FILE_SUBJECT)


def _relist_set(set_fd: int) -> None:
    """Whatever a later listing refuses is a change."""
    try:
        _list_set(set_fd)
    except ObservationRefused as exc:
        raise ObservationRefused("changed", exc.subject) from None


def _hold_entry(set_fd: int, name: str, fds: list[int]) -> _HeldEntry:
    """Open one listed regular file for its metadata. Nothing is read from it."""
    entry = _entry(set_fd, name, _FILE_SUBJECT)
    _require(entry is not None, "changed", _FILE_SUBJECT)  # it was just listed
    # Both refused before any open: a FIFO, socket or device is never opened.
    _require(not stat.S_ISLNK(entry.st_mode), "symlink", _FILE_SUBJECT)
    _require(stat.S_ISREG(entry.st_mode), "type", _FILE_SUBJECT)
    fd = _open(set_fd, name, _FILE_FLAGS, _FILE_SUBJECT)
    fds.append(fd)
    opened = _fstat(fd, _FILE_SUBJECT)
    seen = _metadata(opened)
    _require(seen == _metadata(entry), "changed", _FILE_SUBJECT)
    return _HeldEntry(
        fd, seen,
        SetEntryFacts(
            name=name, mode=opened.st_mode, uid=opened.st_uid, gid=opened.st_gid,
            dev=opened.st_dev, ino=opened.st_ino, nlink=opened.st_nlink,
            size=opened.st_size, posix_acl=_posix_acl(fd, _FILE_SUBJECT),
        ),
    )


def _recheck_entry(set_fd: int, item: _HeldEntry) -> None:
    """The held file is what it was, and its name still leads to it."""
    opened = _fstat(item.fd, _FILE_SUBJECT)
    entry = _entry(set_fd, item.facts.name, _FILE_SUBJECT)
    _require(
        entry is not None and _metadata(opened) == item.seen and _metadata(entry) == item.seen
        and _posix_acl(item.fd, _FILE_SUBJECT) == item.facts.posix_acl,
        "changed", _FILE_SUBJECT,
    )


def observe_evidence_set(*, activation_id: str, attempt_id: str) -> EvidenceSetFacts:
    """The metadata of the one set these identifiers name, of the chain to it and
    the complete mount table, or ``ObservationRefused``. Facts only; no partial
    result, nothing cached or retried."""
    try:
        name = set_name(activation_id, attempt_id)
    except PolicyRefused:
        raise ObservationRefused("request", "request") from None
    directory = f"{EVIDENCE_ROOT}/{name}"
    # Compared by all metadata, so an entry added or removed during the call shows.
    exact = frozenset((EVIDENCE_ROOT, directory))
    held: dict[str, _Held] = {}
    fds: list[int] = []
    try:
        table = _read_mount_table(MOUNT_TABLE)
        mounts = _mounts(table)
        _require(len(mounts) <= MAX_TABLE_MOUNTS, "unbounded", "mount-table")
        _walk(held, fds, EVIDENCE_ROOT, _ROOT_SUBJECT, exact)
        _walk(held, fds, directory, _SET_SUBJECT, exact)
        set_fd = held[directory].fd

        _list_set(set_fd)
        entries = tuple(_hold_entry(set_fd, one, fds) for one in _NAMES)
        _relist_set(set_fd)

        for item in entries:
            _recheck_entry(set_fd, item)
        _relist_set(set_fd)
        _recheck_directories(held)

        # Keep this last: the mount facts returned are those of the first reading,
        # so the second must follow every other examination. A mount added at any
        # earlier moment is then in this table.
        try:
            table_again = _read_mount_table(MOUNT_TABLE)
        except ObservationRefused as exc:
            raise ObservationRefused("changed", exc.subject) from None
        _require(table_again == table, "changed", "mount-table")
    finally:
        while fds:
            _close(fds.pop())
    return EvidenceSetFacts(
        root=HostFacts(
            directories=tuple(
                item.facts for path, item in held.items() if path != directory
            ),
            mounts=mounts,
            parent_entries=None,
        ),
        directory=held[directory].facts,
        entries=tuple(item.facts for item in entries),
    )


# --- judgement ---------------------------------------------------------------------------


def _counts(*values: object) -> bool:
    return all(type(value) is int and value >= 0 for value in values)


def _set_shape_refusal(facts: EvidenceSetFacts, path: str) -> str | None:
    """Why the set cannot be judged at all, or ``None``. The number of entry facts
    is checked before any of them is examined. No supplied path or name is echoed."""
    malformed = "evidence-set-facts-malformed"
    directory = facts.directory
    if not (
        type(directory) is DirectoryFacts and type(directory.path) is str
        and _counts(directory.mode, directory.uid, directory.gid, directory.dev, directory.ino)
        and type(facts.entries) is tuple
    ):
        return malformed
    if directory.path != path:
        return "evidence-set-facts-not-selected"
    if len(facts.entries) != len(_NAMES):
        return "evidence-set-facts-not-listing"
    if not all(
        type(one) is SetEntryFacts and type(one.name) is str
        and _counts(one.mode, one.uid, one.gid, one.dev, one.ino, one.nlink, one.size)
        for one in facts.entries
    ):
        return malformed
    if tuple(one.name for one in facts.entries) != _NAMES:
        return "evidence-set-facts-not-listing"
    return None


def _object_problems(facts: EvidenceSetFacts) -> list[str]:
    """``facts`` has passed both shape checks."""
    chain = facts.root.directories
    directory = facts.directory
    device = chain[-1].dev
    identities = {(item.dev, item.ino) for item in chain}
    problems: list[str] = []

    def distinct(item: DirectoryFacts | SetEntryFacts) -> bool:
        identity = (item.dev, item.ino)
        new = identity not in identities
        identities.add(identity)
        return new

    for code, failed in (
        ("type", not stat.S_ISDIR(directory.mode)),
        ("acl", directory.posix_acl is not False),
        ("owner", (directory.uid, directory.gid) != (OWNER_UID, OWNER_GID)),
        ("mode", stat.S_IMODE(directory.mode) != EVIDENCE_DIRECTORY_MODE),
        ("alias", not distinct(directory)),
        ("device", directory.dev != device),
    ):
        if failed:
            problems.append(f"evidence-set-directory-{code}")
    for one in facts.entries:
        for code, failed in (
            ("type", not stat.S_ISREG(one.mode)),
            ("acl", one.posix_acl is not False),
            ("owner", (one.uid, one.gid) != (OWNER_UID, OWNER_GID)),
            ("mode", stat.S_IMODE(one.mode) != EVIDENCE_FILE_MODE),
            ("links", one.nlink != 1),
            ("size", not 0 < one.size <= SET_FILES[one.name]),
            ("alias", not distinct(one)),
            ("device", one.dev != directory.dev),
        ):
            if failed:
                problems.append(f"evidence-set-file-{code}:{one.name}")
    return problems


def _oversize_mounts(mounts: tuple) -> bool:
    """More mounts, or more text in them, than the observer can report: each
    string and option word stands for at least its length and one separator of the
    bounded table. No tuple longer than what is left is iterated. Anything of the
    wrong type is left for the root judgement to refuse."""
    if len(mounts) > MAX_TABLE_MOUNTS:
        return True
    left = MOUNT_TABLE_LIMIT
    for mount in mounts:
        if type(mount) is not MountFacts:
            continue
        for value in (
            mount.root, mount.point, mount.fs_type, mount.source,
            mount.options, mount.optional, mount.super_options,
        ):
            if type(value) is str:
                left -= len(value) + 1
            elif type(value) is tuple:
                if len(value) > left:
                    return True
                left -= sum(len(word) + 1 if type(word) is str else 1 for word in value)
            if left < 0:
                return True
    return False


def _set_problems(facts: object, path: str) -> list[str]:
    if type(facts) is not EvidenceSetFacts or type(facts.root) is not HostFacts:
        return ["evidence-set-facts-malformed"]
    mounts = facts.root.mounts
    if type(mounts) is tuple and _oversize_mounts(mounts):
        return ["evidence-set-facts-unbounded"]
    root = [p for p in evidence_root_problems(facts.root) if p not in _ROOT_BLOCKERS]
    if _ROOT_UNJUDGED.intersection(root):
        return root
    refusal = _set_shape_refusal(facts, path)
    if refusal is not None:
        return [*root, refusal]
    return [*root, *_object_problems(facts)]


def evidence_set_problems(
    facts: EvidenceSetFacts, *, activation_id: str, attempt_id: str
) -> tuple[str, ...]:
    """Every way the stated facts fall short of the one set these identifiers name,
    followed always by ``BLOCKERS``; with any problem, ``SET_UNOBSERVED`` too.
    **Never empty**, and no argument selects another path, owner, mode or limit or
    removes a blocker."""
    try:
        path = f"{EVIDENCE_ROOT}/{set_name(activation_id, attempt_id)}"
    except PolicyRefused:
        problems = ["evidence-set-request"]
    else:
        problems = _set_problems(facts, path)
    if problems:
        return (*problems, SET_UNOBSERVED, *BLOCKERS)
    return BLOCKERS


__all__ = [
    "BLOCKERS",
    "MOUNT_TABLE",
    "SET_UNOBSERVED",
    "EvidenceSetFacts",
    "SetEntryFacts",
    "evidence_set_problems",
    "observe_evidence_set",
]
