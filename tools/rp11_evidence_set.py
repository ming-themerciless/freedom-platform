"""RP-11 Pass A: observe one selected activation evidence set, judge its metadata
and, as separate operations, load its bytes, and review one loaded bundle either
before publication or by the retained-activation judgement.

**Review precursor. Not wired, not covered, not authority.** Its only importer is
the equally unwired held-lock orchestrator, ``rp11_evidence_publication``, which calls
its pre-publication review once and which nothing imports. It has no command line,
caller or startup hook, and no validator, disposal, recovery or revocation path uses
it. It writes, creates, renames,
removes, changes, locks and executes nothing. **No evidence root, set or
approval exists**, no host was observed to write it, and it removes no refusal.

What is selected, and by whom
    The caller selects a set by one ``activation_id`` and ``attempt_id``, nothing
    else; the reviews take further stated values, none of which selects. The
    root is ``rp11_marker_storage_policy.EVIDENCE_ROOT``, the set directory is the
    one directly below it named by the policy's ``set_name``, the file names and
    size caps are its ``SET_FILES``, and the mount table is ``MOUNT_TABLE``. No
    argument selects a root, path, name, owner, mode, limit or relaxation.

Public operations
    ``observe_evidence_set`` reads **metadata only**. ``load_evidence_set`` is a
    separate, explicit request for the bytes of the same set. Neither calls the
    other, no argument turns one into the other, and both take the two
    identifiers and nothing else. ``review_evidence_set_pre_publication`` and
    ``review_evidence_set_retained_activation`` are two more: each calls the load
    and gives the result to one existing pure semantic judgement. Neither of the
    first two calls either review, and neither review calls the other.

What the observation reads, and what it never reads
    Metadata only. Of ``/``, each ancestor, the root and the set directory: type,
    mode, owner, group, device, inode and POSIX ACL presence from attribute
    **names**. Of the set directory: its complete direct listing, names only. Of
    each of the listed files: the same metadata, link count and size. And the
    mount table, complete. **The observation reads no evidence content**: no set
    file is read or hashed, no manifest or record is parsed and no attribute value
    is read. The evidence root is not listed, so **no other set is looked up or
    opened**. Each set file is opened read-only, without following a link, to bind
    its identity and to see ACL presence; the observation reads nothing from that
    descriptor.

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

The content load
    ``load_evidence_set`` is **one observation of its own**, made as above over
    descriptors it holds itself; no earlier observation or judgement is taken from
    the caller or reused. After every file is held and the listing has been read
    again, and before any byte of any file is read:

    * every file's size, as its held descriptor showed it, is above zero and
      within its ``SET_FILES`` cap, or the load is refused (``size``);
    * the facts just observed are judged by ``evidence_set_problems``, and
      anything but a result equal to ``BLOCKERS`` is refused (``policy``). No byte
      is read from a set whose chain, mounts, directory or files fall short of the
      fixed filesystem policy. The refusal carries no problem code; a caller that
      wants them observes and judges separately.

    Then each held descriptor, never a name, is read at explicit offsets: never
    asking for more than one byte beyond the observed size, and refused unless
    exactly that many bytes come before the end (``changed``). All files are read,
    then all are read again and each second reading must be identical to the
    first. Only then follow the same file, listing and directory rechecks and,
    **last**, the second mount-table reading. So the bytes come from the
    descriptors whose identity and size passed the judgement and were seen
    unchanged afterwards.

    The result is one ``rp11_marker_storage_policy.EvidenceFile`` for each name of
    ``SET_FILES``, in sorted-name order: the form of the file bundle the pure
    semantic judgements there take. **The load calls no semantic validator**:
    it parses, hashes and compares nothing with a manifest, record or approval.
    There is no partial result: a refusal, any other exception or interruption,
    and a failure to close any descriptor this operation holds each yield none.
    Every held descriptor is closed once, and an interruption raised by a close is
    raised again only after the others have been closed.

    **Loaded bytes are not verified bytes.** The load shows nothing about who wrote
    them, that they were never changed or replaced, that they are retained, that
    any host is attested, or that anything may be published or done. It removes no
    blocker. The returned values hold the content, which can name remote hosts,
    shares or users, and their ``repr`` shows it; keeping it where TM-8 allows, and
    out of logs and reports, is the caller's obligation.

The pre-publication semantic review
    ``review_evidence_set_pre_publication`` composes two reviewed operations and
    adds no rule. In this order, each exactly once:

    1. ``load_evidence_set`` for the two identifiers. Its refusals and every other
       exception pass through unchanged; then nothing else is called;
    2. the directory name is ``set_name`` of the same two identifiers. No caller
       states it;
    3. ``clock`` is read, **after** the load, as the policy requires of ``now``;
    4. ``rp11_marker_storage_policy.pre_publication_problems`` is given **the very
       tuple the load returned**, neither copied nor rebuilt, that name, that
       instant and the caller's ``candidate``, ``marker``, ``lock``, ``host``,
       ``mounts``, ``actors`` and ``effective_uid``, unaltered and unchecked here.

    No argument supplies files, a bundle or an earlier result. The answer is a
    ``PrePublicationSetReview``: the derived name, that same tuple and exactly the
    problems the policy returned. **A refusal to observe is an exception
    (``ObservationRefused``); a semantic refusal is a returned review with
    problems.** Neither is turned into the other.

    * A non-empty result need not mean the bytes were judged: the policy returns
      ``writer-unauthorized`` or ``evidence-request`` without looking at them. The
      set has been loaded by then; the stated uid does not guard the load.
    * An empty result means only that **those loaded bytes** are consistent with
      each other and with the stated values at the instant read. **It publishes
      nothing and grants no authority.** It removes none of ``BLOCKERS``
      (``standing_blockers``): it authenticates no author, identity or approval,
      and shows no write-once history, retention, confirmation, other set,
      real-host state or attestation.
    * ``candidate``, ``marker``, ``lock``, ``mounts``, ``host``, ``actors`` and
      the uid are the caller's statements, and ``clock`` is the caller's. No keeper
      path is read, no lock is taken or checked, and ``mounts`` is not tied to the
      table the load read. The review keeps none of them, nor the instant.
    * A ``PrePublicationSetReview`` checks its own exact types and shape when it
      is built. **Shape is not origin**: a well-formed one can be built by hand,
      and the files may differ on disk at once. A later composition needs its own
      review and must not treat one as proof of either.

The retained-activation semantic review
    ``review_evidence_set_retained_activation`` composes the same load with the
    other judgement and adds no rule. In this order, each exactly once:

    1. ``load_evidence_set`` for the two identifiers. Its refusals and every other
       exception pass through unchanged; then nothing else is called;
    2. the directory name is ``set_name`` of the same two identifiers;
    3. ``clock`` is read, **after** the load;
    4. ``rp11_marker_storage_policy.retained_activation_problems`` is given **the
       very tuple the load returned**, that name, that instant and the caller's
       ``candidate``, ``marker``, ``host``, ``actors`` and ``effective_uid``,
       unaltered and unchecked here.

    It takes **no lock acquisition and no mount table**, because that judgement
    takes neither: it judges the table the set retains, applies no publication
    window and cannot show that any lock was held. The answer is a
    ``RetainedActivationSetReview``, of the same shape as the other review's and a
    distinct type. As there, a refusal to observe is an exception and a semantic
    refusal is a returned review with problems, ``writer-unauthorized`` and
    ``evidence-request`` need not mean the bytes were judged, and **shape is not
    origin**.

    This is a read-only precursor of a later semantic review and **performs no
    adoption or recovery act**. An empty result means only that **those loaded
    bytes** are consistent with each other and with the stated values, and
    unexpired at the instant read. **It adopts, recovers and publishes nothing and
    grants no authority.** It removes none of ``BLOCKERS``: it authenticates
    nobody and shows no authorship, write-once history, retention, confirmation,
    other set, real-host state or attestation, no held lock, no earlier
    publication and no eligibility for recovery. ``candidate`` and ``marker`` are
    the caller's statements of the keeper's: no keeper path is read.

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
    * ``evidence-set-content-unverified``: this judgement reads no byte, and the
      load verifies none: no digest, manifest, record or approval is checked
      against anything. Each separate review checks one loaded bundle for
      consistency with stated values; that removes this blocker from neither the
      judgement nor the load, and nothing here is wired to rely on a review.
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
    The digest-pinned trust model is version 10. Version 4 was written before this
    module and said that no observer or judge covers a set object, which this
    module made untrue; version 5 stated what is observed and judged here. Version
    5 said that no loader exists and no file content is read, which the content
    load made untrue; version 6 stated it. Version 6 said that the load has no
    caller, which the pre-publication review made untrue; version 7 stated it.
    Version 7 said that this review is the load's only caller, which the
    retained-activation review made untrue; version 8 states it. Version 8 said that
    no writer exists, which the unwired ``rp11_evidence_set_writer`` made untrue;
    version 9 states it. Version 9 said that the review and the writer have no
    caller, which the unwired ``rp11_evidence_publication`` made untrue; version 10
    states it. Versions 4 to 9 are refused where the pin is read. This module reads
    no pin and does not use that writer.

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

    The load takes **no lock**, so it excludes no writer; a later caller that must
    read under the keeper lock has to hold it. It reads no effective uid. Two
    identical readings are not an atomic snapshot: a same-length rewrite that
    leaves every compared field identical and is made between a file being held and
    its first reading, or is undone between examinations, is not seen. Nothing is
    held after the return, so the files may differ at once. Reading may update an
    access time, which is not compared. Up to the sum of the caps is held in
    memory, and one file more during the second reading. A failure to close a
    mount table descriptor is not reported by the shared reader. An asynchronous
    interruption between a successful open and its being recorded, or inside a
    close before the descriptor is released, can leave that descriptor open.
"""

from __future__ import annotations

import os
import stat
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from .rp11_evidence_root import BLOCKERS as _ROOT_BLOCKERS
from .rp11_evidence_root import evidence_root_problems
from .rp11_issuance_observer import (
    _CHUNK,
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
    ActorAllowlists,
    EvidenceFile,
    HostIdentity,
    LockAcquisition,
    PolicyRefused,
    pre_publication_problems,
    retained_activation_problems,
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
    """Open one listed regular file and take its metadata. Nothing is read here."""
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


#: What is done with the held files, after they are listed again and before any
#: recheck. It returns nothing; whatever it raises ends the observation.
_WhileHeld = Callable[[EvidenceSetFacts, tuple[_HeldEntry, ...]], None]


def _nothing_more(_facts: EvidenceSetFacts, _entries: tuple[_HeldEntry, ...]) -> None:
    """The metadata observation does nothing with the held files."""


def _examine(
    activation_id: str, attempt_id: str, fds: list[int], while_held: _WhileHeld
) -> EvidenceSetFacts:
    """The one sequence of both public operations. Every descriptor it keeps open
    is appended to ``fds``, which the caller closes whatever happens. The facts
    are returned only after the last recheck."""
    try:
        name = set_name(activation_id, attempt_id)
    except PolicyRefused:
        raise ObservationRefused("request", "request") from None
    directory = f"{EVIDENCE_ROOT}/{name}"
    # Compared by all metadata, so an entry added or removed during the call shows.
    exact = frozenset((EVIDENCE_ROOT, directory))
    held: dict[str, _Held] = {}

    table = _read_mount_table(MOUNT_TABLE)
    mounts = _mounts(table)
    _require(len(mounts) <= MAX_TABLE_MOUNTS, "unbounded", "mount-table")
    _walk(held, fds, EVIDENCE_ROOT, _ROOT_SUBJECT, exact)
    _walk(held, fds, directory, _SET_SUBJECT, exact)
    set_fd = held[directory].fd

    _list_set(set_fd)
    entries = tuple(_hold_entry(set_fd, one, fds) for one in _NAMES)
    _relist_set(set_fd)

    facts = EvidenceSetFacts(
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
    while_held(facts, entries)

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
    return facts


def observe_evidence_set(*, activation_id: str, attempt_id: str) -> EvidenceSetFacts:
    """The metadata of the one set these identifiers name, of the chain to it and
    the complete mount table, or ``ObservationRefused``. Facts only; no content is
    read; no partial result, nothing cached or retried."""
    fds: list[int] = []
    try:
        return _examine(activation_id, attempt_id, fds, _nothing_more)
    finally:
        while fds:
            _close(fds.pop())


# --- content -----------------------------------------------------------------------------


def _read_content(fd: int, size: int) -> bytes:
    """Exactly ``size`` bytes from the start of the held file, followed by its end.
    Never asks for more than one byte beyond ``size``. The offset is explicit."""
    chunks: list[bytes] = []
    offset = 0
    while offset <= size:
        try:
            chunk = os.pread(fd, min(size + 1 - offset, _CHUNK), offset)
        except OSError:
            raise ObservationRefused("inaccessible", _FILE_SUBJECT) from None
        if not chunk:
            break
        chunks.append(chunk)
        offset += len(chunk)
    _require(offset == size, "changed", _FILE_SUBJECT)  # shorter or longer
    return b"".join(chunks)


def _release(fds: list[int]) -> bool:
    """Close every descriptor once, never retried. ``False`` if any close failed.
    Anything else raised by a close is raised again after the rest are closed."""
    complete = True
    interrupted: BaseException | None = None
    while fds:
        try:
            os.close(fds.pop())
        except OSError:
            complete = False
        except BaseException as exc:
            interrupted = interrupted or exc
    if interrupted is not None:
        raise interrupted
    return complete


def load_evidence_set(*, activation_id: str, attempt_id: str) -> tuple[EvidenceFile, ...]:
    """The bytes of every file of the one set these identifiers name, in
    sorted-name order, or an exception and nothing. Its own observation: sizes and
    the filesystem policy are required before any byte is read, and the bytes are
    returned only if every recheck after reading passes and every held descriptor
    closes. **Nothing is said about what the bytes state**, who wrote them or
    whether anything may be done with them."""
    content: list[bytes] = []

    def take(facts: EvidenceSetFacts, entries: tuple[_HeldEntry, ...]) -> None:
        # Every size first: nothing is read from a set with one unusable size.
        for item in entries:
            _require(
                0 < item.facts.size <= SET_FILES[item.facts.name], "size", _FILE_SUBJECT
            )
        problems = evidence_set_problems(
            facts, activation_id=activation_id, attempt_id=attempt_id
        )
        _require(problems == BLOCKERS, "policy", _SET_SUBJECT)
        content.extend(_read_content(item.fd, item.facts.size) for item in entries)
        for item, first in zip(entries, content, strict=True):
            _require(
                _read_content(item.fd, item.facts.size) == first, "changed", _FILE_SUBJECT
            )

    fds: list[int] = []
    try:
        _examine(activation_id, attempt_id, fds, take)
    finally:
        released = _release(fds)
    _require(released, "inaccessible", _SET_SUBJECT)
    return tuple(
        EvidenceFile(name=name, raw=raw) for name, raw in zip(_NAMES, content, strict=True)
    )


# --- semantic reviews of one loaded bundle -----------------------------------------------


def _is_set_name(value: object) -> bool:
    """Exactly a name the policy's ``set_name`` makes."""
    if type(value) is not str:
        return False
    activation_id, _, attempt_id = value.partition(".")
    try:
        return set_name(activation_id, attempt_id) == value
    except PolicyRefused:
        return False


def _is_loaded_bundle(files: object) -> bool:
    """The exact form ``load_evidence_set`` returns. The count is checked before
    any element is examined, and types before any value is compared."""
    return (
        type(files) is tuple and len(files) == len(_NAMES)
        and all(
            type(one) is EvidenceFile and type(one.name) is str and type(one.raw) is bytes
            for one in files
        )
        and tuple(one.name for one in files) == _NAMES
        and all(0 < len(one.raw) <= SET_FILES[one.name] for one in files)
    )


def _are_codes(problems: object) -> bool:
    return type(problems) is tuple and all(type(one) is str and one != "" for one in problems)


@dataclass(frozen=True, slots=True, kw_only=True)
class PrePublicationSetReview:
    """The name of one set, one bundle and the problems stated for it. Anything
    but those exact types and the loader's shape is refused (``PolicyRefused``).
    **It claims no origin**: building one shows neither that anything was loaded
    nor that anything was judged. Empty ``problems`` publish nothing and grant no
    authority."""

    directory_name: str
    #: The bundle's bytes themselves, kept out of ``repr``.
    files: tuple[EvidenceFile, ...] = field(repr=False)
    problems: tuple[str, ...]

    def __post_init__(self) -> None:
        if not (
            _is_set_name(self.directory_name) and _is_loaded_bundle(self.files)
            and _are_codes(self.problems)
        ):
            raise PolicyRefused("set-review")

    @property
    def standing_blockers(self) -> tuple[str, ...]:
        """``BLOCKERS``, whatever ``problems`` holds. No review removes one."""
        return BLOCKERS


def review_evidence_set_pre_publication(
    *,
    activation_id: str,
    attempt_id: str,
    candidate: bytes | None,
    marker: bytes | None,
    lock: LockAcquisition,
    host: HostIdentity,
    mounts: tuple[MountFacts, ...],
    actors: ActorAllowlists,
    effective_uid: int,
    clock: Callable[[], datetime],
) -> PrePublicationSetReview:
    """Load the one set these identifiers name, once, and judge exactly what was
    loaded by the unchanged ``pre_publication_problems``, once, at the instant
    ``clock`` gives after the load. A refusal to observe, and any other exception,
    passes through and yields no review. **Empty problems publish nothing, grant no
    authority and remove no blocker.**"""
    files = load_evidence_set(activation_id=activation_id, attempt_id=attempt_id)
    directory_name = set_name(activation_id, attempt_id)
    problems = pre_publication_problems(
        files,
        directory_name=directory_name,
        candidate=candidate,
        marker=marker,
        lock=lock,
        host=host,
        mounts=mounts,
        actors=actors,
        effective_uid=effective_uid,
        now=clock(),
    )
    return PrePublicationSetReview(
        directory_name=directory_name, files=files, problems=problems
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class RetainedActivationSetReview:
    """The name of one set, one bundle and the retained-activation problems stated
    for it. Anything but those exact types and the loader's shape is refused
    (``PolicyRefused``). **It claims no origin**: building one shows neither that
    anything was loaded nor that anything was judged. Empty ``problems`` adopt,
    recover and publish nothing and grant no authority."""

    directory_name: str
    #: The bundle's bytes themselves, kept out of ``repr``.
    files: tuple[EvidenceFile, ...] = field(repr=False)
    problems: tuple[str, ...]

    def __post_init__(self) -> None:
        if not (
            _is_set_name(self.directory_name) and _is_loaded_bundle(self.files)
            and _are_codes(self.problems)
        ):
            raise PolicyRefused("retained-set-review")

    @property
    def standing_blockers(self) -> tuple[str, ...]:
        """``BLOCKERS``, whatever ``problems`` holds. No review removes one."""
        return BLOCKERS


def review_evidence_set_retained_activation(
    *,
    activation_id: str,
    attempt_id: str,
    candidate: bytes | None,
    marker: bytes | None,
    host: HostIdentity,
    actors: ActorAllowlists,
    effective_uid: int,
    clock: Callable[[], datetime],
) -> RetainedActivationSetReview:
    """Load the one set these identifiers name, once, and judge exactly what was
    loaded by the unchanged ``retained_activation_problems``, once, at the instant
    ``clock`` gives after the load. A refusal to observe, and any other exception,
    passes through and yields no review. **Empty problems adopt, recover and
    publish nothing, grant no authority and remove no blocker.**"""
    files = load_evidence_set(activation_id=activation_id, attempt_id=attempt_id)
    directory_name = set_name(activation_id, attempt_id)
    problems = retained_activation_problems(
        files,
        directory_name=directory_name,
        candidate=candidate,
        marker=marker,
        host=host,
        actors=actors,
        effective_uid=effective_uid,
        now=clock(),
    )
    return RetainedActivationSetReview(
        directory_name=directory_name, files=files, problems=problems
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
    "PrePublicationSetReview",
    "RetainedActivationSetReview",
    "SetEntryFacts",
    "evidence_set_problems",
    "load_evidence_set",
    "observe_evidence_set",
    "review_evidence_set_pre_publication",
    "review_evidence_set_retained_activation",
]
