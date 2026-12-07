"""RP-11 Pass A: read the filesystem facts the issuance policy judges.

**Review precursor. Not wired, not covered, not authority.** Its only importers are
the equally unwired ``rp11_mount_residual``, which uses its mount table parser,
``rp11_evidence_root``, which uses its directory and mount table reading, and
``rp11_evidence_set``, which uses those and its entry examination and which
nothing imports, and the held-lock orchestrator, ``rp11_evidence_publication``, which
uses its mount table reading and which nothing imports. It has no command line and no
caller. It writes, creates, renames,
removes, changes, locks and executes nothing. No real directory, record or
approval exists.

What a result means
    Facts as read during one call, for ``rp11_issuance_policy`` to judge. It is
    not a judgement, not permission and not a start input. Nothing is held after
    the call returns, so the facts may be stale at once.

What is supplied
    The layout, activation id, checkout parent, reserved paths and mount table
    path are an ``ObservationRequest`` with no default. The two directory paths,
    the bundle path built from them, the checkout parent and the reserved paths
    are the only places read. The two directories listed are that activation's
    bundle and the checkout parent. In the keeper only the current and staged
    record names are looked up. Nothing is searched for, and nothing is taken
    from the environment or from a document.

Checkout parent
    Its chain is reported as directory facts, and each of its direct entries, of
    any type, as ``lstat`` shows it. No entry is descended into or read. A
    directory or regular file is opened without following a link only to compare
    identity and see ACL presence; for anything else ``posix_acl`` is ``None``.
    These are observed facts. What was selected for the parent is the policy's
    constant and is not consulted here.

    ``observe_checkout_parent`` reads the same facts alone, with no keeper or
    bundle, for the observation that must precede any provisioning or change.
    It does not require the checkout, which may not have been acquired: absence
    is shown by its not being in the complete listing, and it appearing or
    disappearing during the call is refused as a change. A listed checkout that
    is not a real directory is refused. ``observe_issuance`` reads the reserved
    paths it is given and refuses any that is missing.

Refused or reported
    **Refused**, with no partial result, when a fact cannot be stated truthfully
    or reading it would mean reading something unintended: a missing or
    inaccessible directory, bundle or mount table; a symbolic link; a wrong
    object type; a hard-linked or oversize file; a bundle entry outside the
    fifteen names; a checkout parent with more than ``MAX_ENTRIES`` entries or an
    unopenable directory or file entry; a mount table that is too long or cannot
    be parsed; attribute names that cannot be listed; or anything seen to differ
    during the call.

    **Reported** for the policy to judge: owner, group, mode, POSIX ACL presence
    (access or default), directory identity (so an alias between observed paths
    shows as one ``(dev, ino)`` twice), every field of every mount table line, an
    absent bundle file and an empty one. An absent current or staged record is
    ``None``.

How a change is looked for
    Directories are opened from ``/`` one component at a time, relative to the
    verified parent descriptor, never following a link, and held open. The files
    are read twice and the two readings compared. Then every file is opened again
    without following a link and compared by descriptor and name, ACL presence
    included, the checkout parent is listed again, and every directory binding is
    examined again. The mount table is read twice, each time through a descriptor
    bound to the entry first examined and with its name rechecked after the read:
    the first after the directories are held (``observe_issuance``: after every
    walk; ``observe_checkout_parent``: after the parent's walk), before anything is
    listed or read, and the second as **the last observation of all**, after every
    file recheck, listing, relisting and directory recheck and immediately before
    the descriptors are closed. The readings must be identical bytes, and the facts
    returned carry the first, so a mount added at any moment between them shows in
    the second. A second reading that cannot be made is refused as a change of the
    table.

Limits
    Not an atomic snapshot: a change made and fully undone between two
    examinations, or one that leaves the compared metadata and bytes identical,
    is not seen. The second table reading is the last examination, so **nothing
    after it is seen**, and every file, listing and directory is last examined
    before it: a change to one of them made after its final recheck, including
    while the table is read, is not seen unless it is a mount still present at the
    second reading. A mount gone again before the first reading is not seen in it.
    Mounts are those of this process's mount namespace, as of the
    reads; the rest of what a table cannot show is the policy's
    ``MOUNT_RESIDUALS``. The mount table path's parent directories are followed
    (``/proc/self`` is a link), and that it names the real table is the caller's
    statement. Capabilities, security modules, file attributes and non-POSIX ACLs
    are not looked at.

    Not observed at all: the lock, the owner's approval, byte verification, the
    predecessor's activation id (no record is parsed), earlier activation ids and
    any restore.
"""

from __future__ import annotations

import errno
import hashlib
import os
import re
import stat
from dataclasses import dataclass

from .rp11_issuance_policy import (
    _ACTIVATION,
    _chain,
    _normalized,
    BUNDLE_FILES,
    CURRENT_CAP,
    CURRENT_NAME,
    STAGED_NAME,
    BundleFacts,
    DirectoryFacts,
    FileFacts,
    HostFacts,
    IssuanceLayout,
    MountFacts,
)

_DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
_FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
_CHUNK = 65_536
_ACL_PREFIX = "system.posix_acl_"
#: ``open`` errors that mean the entry just examined is no longer there as it was.
_MOVED = (errno.ENOENT, errno.ELOOP, errno.ENOTDIR)
#: A mount point's escapes: one byte as three octal digits.
_ESCAPE = re.compile(rb"\\([0-3][0-7]{2})")

#: Bytes of mount table read before refusing.
MOUNT_TABLE_LIMIT = 1 << 20
#: Bounds on what a request may name.
MAX_RESERVED = 16
#: Direct entries of the checkout parent listed before refusing.
MAX_ENTRIES = 64
MAX_PATH = 4_096
MAX_DEPTH = 32


class ObservationRefused(ValueError):
    """The facts could not be read. ``reason`` and ``subject`` are fixed codes
    (``subject`` may be one of the fifteen bundle file names); neither carries a
    supplied path, a name found on disk or any content."""

    REASONS = frozenset({
        "request", "missing", "inaccessible", "symlink", "type", "links", "size",
        "extra-entry", "unbounded", "ambiguous", "changed",
        # The evidence set content load only: observed facts fall short of policy.
        "policy",
    })
    SUBJECTS = frozenset({
        "request", "keeper", "bundle-root", "bundle", "reserved", "mount-table",
        "checkout-parent", "checkout-entry", "evidence-root",
        "evidence-set", "evidence-set-file",
        "current-record", "staged-record", *BUNDLE_FILES,
    })

    def __init__(self, reason: str, subject: str) -> None:
        if reason not in self.REASONS or subject not in self.SUBJECTS:
            raise ValueError("unknown observation refusal")
        self.reason = reason
        self.subject = subject
        super().__init__(f"{reason}: {subject}")


def _require(condition: bool, reason: str, subject: str) -> None:
    if not condition:
        raise ObservationRefused(reason, subject)


def _require_path(path: object) -> None:
    """A named path is exact and bounded."""
    _require(_normalized(path), "request", "request")
    _require(len(path) <= MAX_PATH and path.count("/") <= MAX_DEPTH, "unbounded", "request")


@dataclass(frozen=True, slots=True, kw_only=True)
class ObservationRequest:
    """Exactly what to read. No defaults."""

    #: Its ``keeper`` and ``bundle_root`` are the paths read. Its owner and mode
    #: fields are for the policy and are not applied here.
    layout: IssuanceLayout
    activation_id: str
    #: The directory whose chain and direct entries are wanted.
    checkout_parent: str
    #: The existing reserved paths whose identity is wanted.
    reserved: tuple[str, ...]
    #: In a deployment ``/proc/self/mountinfo``.
    mount_table: str

    def __post_init__(self) -> None:
        _require(type(self.layout) is IssuanceLayout, "request", "request")
        # No path is built from an unchecked name.
        _require(
            type(self.activation_id) is str
            and _ACTIVATION.fullmatch(self.activation_id) is not None,
            "request", "request",
        )
        _require(type(self.reserved) is tuple and bool(self.reserved), "request", "request")
        _require(len(self.reserved) <= MAX_RESERVED, "unbounded", "request")
        for path in (
            self.layout.keeper, self.layout.bundle_root, self.checkout_parent,
            self.mount_table, *self.reserved,
        ):
            _require_path(path)
        _require(len(set(self.reserved)) == len(self.reserved), "request", "request")

    @property
    def bundle_directory(self) -> str:
        return f"{self.layout.bundle_root}/{self.activation_id}"


@dataclass(frozen=True, slots=True, kw_only=True)
class CheckoutRequest:
    """Exactly what to read of the checkout parent alone. No defaults."""

    checkout_parent: str
    #: A direct child of it whose directory facts are wanted, if it exists.
    checkout: str
    mount_table: str

    def __post_init__(self) -> None:
        for path in (self.checkout_parent, self.checkout, self.mount_table):
            _require_path(path)
        _require(
            self.checkout.rsplit("/", 1)[0] == self.checkout_parent, "request", "request"
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Observation:
    """What was read. **Facts only**: no problem has been judged."""

    host: HostFacts
    bundle: BundleFacts
    current_record: FileFacts | None
    staged_record: FileFacts | None


# --- descriptor-relative reading -------------------------------------------------------


def _binding(info: os.stat_result) -> tuple[int, ...]:
    """What must stay the same about an ancestor or a reserved directory."""
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)


def _metadata(info: os.stat_result) -> tuple[int, ...]:
    """What must stay the same about a file and a protected directory."""
    return (*_binding(info), info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _close(fd: int) -> None:
    """One ``close``, never retried: after a failure the number may be reused."""
    try:
        os.close(fd)
    except OSError:
        pass


def _entry(dir_fd: int | None, name: str, subject: str) -> os.stat_result | None:
    """``lstat`` relative to ``dir_fd``; ``None`` only if there is no such entry."""
    try:
        return os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
    except FileNotFoundError:
        return None
    except OSError:
        raise ObservationRefused("inaccessible", subject) from None


def _open(dir_fd: int | None, name: str, flags: int, subject: str) -> int:
    """Open an entry that was just examined."""
    try:
        return os.open(name, flags, dir_fd=dir_fd)
    except OSError as exc:
        reason = "changed" if exc.errno in _MOVED else "inaccessible"
        raise ObservationRefused(reason, subject) from None


def _fstat(fd: int, subject: str) -> os.stat_result:
    try:
        return os.fstat(fd)
    except OSError:
        raise ObservationRefused("inaccessible", subject) from None


def _posix_acl(fd: int, subject: str) -> bool:
    """Whether an access or default ACL is present. Unlistable is not "absent"."""
    try:
        names = os.listxattr(fd)
    except OSError:
        raise ObservationRefused("ambiguous", subject) from None
    return any(name.startswith(_ACL_PREFIX) for name in names)


def _read_bounded(fd: int, limit: int, subject: str) -> bytes:
    """To end of file, but never more than ``limit + 1`` bytes."""
    chunks: list[bytes] = []
    remaining = limit + 1
    while remaining > 0:
        try:
            chunk = os.read(fd, min(remaining, _CHUNK))
        except OSError:
            raise ObservationRefused("inaccessible", subject) from None
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


# --- directories -----------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Held:
    """One directory, open, with what was seen when it was opened."""

    fd: int
    parent_fd: int | None
    name: str
    subject: str
    #: Compare all metadata (a protected directory) or only the binding.
    exact: bool
    seen: tuple[int, ...]
    facts: DirectoryFacts


def _walk(
    held: dict[str, _Held], fds: list[int], path: str, subject: str, exact: frozenset[str]
) -> None:
    """Open ``/``, every ancestor and ``path``. A directory already held is reused."""
    parent_fd: int | None = None
    for step in _chain(path):
        if step not in held:
            name = step if parent_fd is None else step.rsplit("/", 1)[1]
            entry = _entry(parent_fd, name, subject)
            _require(entry is not None, "missing", subject)
            _require(not stat.S_ISLNK(entry.st_mode), "symlink", subject)
            _require(stat.S_ISDIR(entry.st_mode), "type", subject)
            fd = _open(parent_fd, name, _DIR_FLAGS, subject)
            fds.append(fd)
            opened = _fstat(fd, subject)
            describe = _metadata if step in exact else _binding
            _require(describe(opened) == describe(entry), "changed", subject)
            held[step] = _Held(
                fd, parent_fd, name, subject, step in exact, describe(opened),
                DirectoryFacts(
                    path=step, mode=opened.st_mode, uid=opened.st_uid, gid=opened.st_gid,
                    dev=opened.st_dev, ino=opened.st_ino,
                    posix_acl=_posix_acl(fd, subject),
                ),
            )
        parent_fd = held[step].fd


def _recheck_directories(held: dict[str, _Held]) -> None:
    """Each held directory is what it was, and its name still leads to it."""
    for item in held.values():
        describe = _metadata if item.exact else _binding
        opened = _fstat(item.fd, item.subject)
        entry = _entry(item.parent_fd, item.name, item.subject)
        _require(
            entry is not None and describe(opened) == item.seen and describe(entry) == item.seen
            and _posix_acl(item.fd, item.subject) == item.facts.posix_acl,
            "changed", item.subject,
        )


# --- files -----------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _File:
    facts: FileFacts
    metadata: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class _Files:
    """One reading of the bundle and the two keeper records."""

    bundle: tuple[_File, ...]
    current: _File | None
    staged: _File | None


def _read_file(
    dir_fd: int, name: str, entry: os.stat_result, cap: int, subject: str
) -> _File:
    # All refused before any open: a FIFO or device is not a read, and a second
    # link or an oversize file is not this input.
    _require(not stat.S_ISLNK(entry.st_mode), "symlink", subject)
    _require(stat.S_ISREG(entry.st_mode), "type", subject)
    _require(entry.st_nlink == 1, "links", subject)
    _require(entry.st_size <= cap, "size", subject)
    fd = _open(dir_fd, name, _FILE_FLAGS, subject)
    try:
        opened = _fstat(fd, subject)
        before = _metadata(opened)
        _require(before == _metadata(entry), "changed", subject)
        acl = _posix_acl(fd, subject)
        data = _read_bounded(fd, opened.st_size, subject)
        _require(len(data) == opened.st_size, "changed", subject)
        _require(_metadata(_fstat(fd, subject)) == before, "changed", subject)
        again = _entry(dir_fd, name, subject)
        _require(again is not None and _metadata(again) == before, "changed", subject)
    finally:
        _close(fd)
    return _File(
        FileFacts(
            name=name, mode=opened.st_mode, uid=opened.st_uid, gid=opened.st_gid,
            nlink=opened.st_nlink, size=opened.st_size,
            sha256=hashlib.sha256(data).hexdigest(), posix_acl=acl,
        ),
        before,
    )


def _list_bundle(fd: int) -> tuple[str, ...]:
    """The complete listing. It stops at the first name outside the fixed fifteen,
    so it is bounded and no unknown entry is ever opened or reported by name."""
    names: list[str] = []
    try:
        with os.scandir(fd) as entries:
            for entry in entries:
                _require(entry.name in BUNDLE_FILES, "extra-entry", "bundle")
                _require(entry.name not in names, "ambiguous", "bundle")
                names.append(entry.name)
    except OSError:
        raise ObservationRefused("inaccessible", "bundle") from None
    return tuple(sorted(names))


def _read_record(dir_fd: int, name: str, subject: str) -> _File | None:
    entry = _entry(dir_fd, name, subject)
    return None if entry is None else _read_file(dir_fd, name, entry, CURRENT_CAP, subject)


def _collect_files(keeper_fd: int, bundle_fd: int) -> _Files:
    bundle: list[_File] = []
    for name in _list_bundle(bundle_fd):
        entry = _entry(bundle_fd, name, name)
        _require(entry is not None, "changed", name)
        bundle.append(_read_file(bundle_fd, name, entry, BUNDLE_FILES[name], name))
    return _Files(
        tuple(bundle),
        _read_record(keeper_fd, CURRENT_NAME, "current-record"),
        _read_record(keeper_fd, STAGED_NAME, "staged-record"),
    )


def _recheck_file(dir_fd: int, name: str, item: _File | None, subject: str) -> None:
    """One file is what it was when read, by its name and by an open descriptor.

    The name is examined without following a link; only an entry that still has the
    recorded metadata is opened (no-follow, non-blocking); the descriptor must have
    that metadata and the same access or default ACL presence; and the name must
    still lead to it. An absent record must still be absent."""
    entry = _entry(dir_fd, name, subject)
    if item is None:
        _require(entry is None, "changed", subject)
        return
    _require(entry is not None and _metadata(entry) == item.metadata, "changed", subject)
    fd = _open(dir_fd, name, _FILE_FLAGS, subject)
    try:
        _require(_metadata(_fstat(fd, subject)) == item.metadata, "changed", subject)
        _require(_posix_acl(fd, subject) == item.facts.posix_acl, "changed", subject)
        again = _entry(dir_fd, name, subject)
        _require(again is not None and _metadata(again) == item.metadata, "changed", subject)
    finally:
        _close(fd)


def _recheck_files(keeper_fd: int, bundle_fd: int, files: _Files) -> None:
    """Every file read, and each absent record, is still as it was."""
    for item in files.bundle:
        _recheck_file(bundle_fd, item.facts.name, item, item.facts.name)
    _recheck_file(keeper_fd, CURRENT_NAME, files.current, "current-record")
    _recheck_file(keeper_fd, STAGED_NAME, files.staged, "staged-record")


# --- checkout parent listing -----------------------------------------------------------


def _read_entry(dir_fd: int, parent: str, name: str) -> DirectoryFacts:
    """One direct entry. Nothing in it is read and no link is followed."""
    subject = "checkout-entry"
    entry = _entry(dir_fd, name, subject)
    _require(entry is not None, "changed", subject)
    acl: bool | None = None
    # A link, FIFO, socket or device is never opened.
    if stat.S_ISDIR(entry.st_mode) or stat.S_ISREG(entry.st_mode):
        flags = _DIR_FLAGS if stat.S_ISDIR(entry.st_mode) else _FILE_FLAGS
        fd = _open(dir_fd, name, flags, subject)
        try:
            _require(_binding(_fstat(fd, subject)) == _binding(entry), "changed", subject)
            acl = _posix_acl(fd, subject)
        finally:
            _close(fd)
    again = _entry(dir_fd, name, subject)
    _require(again is not None and _binding(again) == _binding(entry), "changed", subject)
    return DirectoryFacts(
        path=f"{parent}/{name}", mode=entry.st_mode, uid=entry.st_uid, gid=entry.st_gid,
        dev=entry.st_dev, ino=entry.st_ino, posix_acl=acl,
    )


def _list_parent(dir_fd: int, parent: str) -> tuple[DirectoryFacts, ...]:
    """Every direct entry, ordered by name, or a refusal. Bounded."""
    subject = "checkout-parent"
    names: list[str] = []
    try:
        with os.scandir(dir_fd) as entries:
            for entry in entries:
                _require(len(names) < MAX_ENTRIES, "unbounded", subject)
                _require(entry.name not in names, "ambiguous", subject)
                names.append(entry.name)
    except OSError:
        raise ObservationRefused("inaccessible", subject) from None
    return tuple(_read_entry(dir_fd, parent, name) for name in sorted(names))


def _relist(dir_fd: int, parent: str, entries: tuple[DirectoryFacts, ...]) -> None:
    """Whatever differs on a later listing, including a new refusal, is a change."""
    try:
        found = _list_parent(dir_fd, parent)
    except ObservationRefused as exc:
        raise ObservationRefused("changed", exc.subject) from None
    _require(found == entries, "changed", "checkout-entry")


# --- mount table -----------------------------------------------------------------------


def _read_mount_table(path: str) -> bytes:
    subject = "mount-table"
    entry = _entry(None, path, subject)
    _require(entry is not None, "missing", subject)
    _require(not stat.S_ISLNK(entry.st_mode), "symlink", subject)
    _require(stat.S_ISREG(entry.st_mode), "type", subject)
    # Identity only: a /proc file states size 0 and its times are not content.
    seen = _binding(entry)
    fd = _open(None, path, _FILE_FLAGS, subject)
    try:
        # The descriptor is the entry that was examined, not whatever the name
        # led to by the time of the open.
        _require(_binding(_fstat(fd, subject)) == seen, "changed", subject)
        # A /proc file states size 0, so it is read to its end.
        data = _read_bounded(fd, MOUNT_TABLE_LIMIT, subject)
        # After reading: the descriptor is unchanged and the name still leads to it.
        _require(_binding(_fstat(fd, subject)) == seen, "changed", subject)
        again = _entry(None, path, subject)
        _require(again is not None and _binding(again) == seen, "changed", subject)
    finally:
        _close(fd)
    _require(len(data) <= MOUNT_TABLE_LIMIT, "unbounded", subject)
    return data


def _text(field: bytes) -> str:
    return field.decode("utf-8", "surrogateescape")


def _unescaped(field: bytes) -> str:
    """A path field, with each octal escape decoded."""
    _require(b"\\" not in _ESCAPE.sub(b"", field), "ambiguous", "mount-table")
    return _text(_ESCAPE.sub(lambda m: bytes((int(m[1], 8),)), field))


def _words(field: bytes) -> tuple[str, ...]:
    """Comma-separated options, verbatim."""
    return tuple(_text(word) for word in field.split(b","))


def _mount_line(line: bytes) -> MountFacts:
    """One line of ``proc_pid_mountinfo(5)``, every field: all or a refusal."""
    subject = "mount-table"
    fields = line.split(b" ")
    # Six fixed fields, any optional ones, "-", then exactly three.
    _require(b"-" in fields[6:], "ambiguous", subject)
    dash = fields.index(b"-", 6)
    _require(len(fields) == dash + 4, "ambiguous", subject)
    mount_id, parent_id, device, root, point, options = fields[:6]
    fs_type, source, super_options = fields[dash + 1:]
    major, _colon, minor = device.partition(b":")
    _require(
        all(n.isdigit() and len(n) <= 10 for n in (mount_id, parent_id, major, minor)),
        "ambiguous", subject,
    )
    _require(all((root, options, fs_type, super_options)), "ambiguous", subject)
    try:
        dev = os.makedev(int(major), int(minor))
    except (OverflowError, ValueError):
        raise ObservationRefused("ambiguous", subject) from None
    mount_point = _unescaped(point)
    _require(mount_point == "/" or _normalized(mount_point), "ambiguous", subject)
    return MountFacts(
        mount_id=int(mount_id), parent_id=int(parent_id), dev=dev,
        # Not required to be a path: a pseudo filesystem's root need not be one.
        root=_unescaped(root), point=mount_point, options=_words(options),
        optional=tuple(_text(word) for word in fields[6:dash]),
        fs_type=_text(fs_type), source=_text(source), super_options=_words(super_options),
    )


def _mounts(raw: bytes) -> tuple[MountFacts, ...]:
    """Every line of the table, in its order: all or none."""
    subject = "mount-table"
    _require(raw.endswith(b"\n"), "ambiguous", subject)
    mounts = tuple(_mount_line(line) for line in raw[:-1].split(b"\n"))
    # A table without the root is not the complete table.
    _require(any(m.point == "/" for m in mounts), "ambiguous", subject)
    return mounts


# --- the observation -------------------------------------------------------------------


def observe_issuance(request: ObservationRequest) -> Observation:
    """Read the facts named by ``request``, or raise ``ObservationRefused``.

    There is no partial result and nothing is cached or retried."""
    _require(type(request) is ObservationRequest, "request", "request")
    layout = request.layout
    protected = (
        (layout.keeper, "keeper"),
        (layout.bundle_root, "bundle-root"),
        (request.bundle_directory, "bundle"),
    )
    parent = request.checkout_parent
    # Compared by all metadata, so an entry added or removed during the call shows.
    exact = frozenset((*(path for path, _subject in protected), parent))
    held: dict[str, _Held] = {}
    fds: list[int] = []
    try:
        for path, subject in (
            *protected, (parent, "checkout-parent"),
            *((p, "reserved") for p in request.reserved),
        ):
            _walk(held, fds, path, subject, exact)
        table = _read_mount_table(request.mount_table)
        mounts = _mounts(table)
        keeper_fd = held[layout.keeper].fd
        bundle_fd = held[request.bundle_directory].fd
        parent_fd = held[parent].fd

        entries = _list_parent(parent_fd, parent)
        files = _collect_files(keeper_fd, bundle_fd)
        # Whatever differs on the second reading, including a new refusal, is a change.
        try:
            again = _collect_files(keeper_fd, bundle_fd)
        except ObservationRefused as exc:
            raise ObservationRefused("changed", exc.subject) from None
        _require(again.bundle == files.bundle, "changed", "bundle")
        _require(again.current == files.current, "changed", "current-record")
        _require(again.staged == files.staged, "changed", "staged-record")
        _relist(parent_fd, parent, entries)

        _recheck_files(keeper_fd, bundle_fd, files)
        _relist(parent_fd, parent, entries)
        _recheck_directories(held)

        # Keep this last: the facts returned carry the first reading's mounts, so the
        # second must follow every other examination, immediately before the
        # descriptors are closed. A mount added at any earlier moment is then in this
        # table. A refusal of the reading itself is a change, never a pass.
        try:
            table_again = _read_mount_table(request.mount_table)
        except ObservationRefused as exc:
            raise ObservationRefused("changed", exc.subject) from None
        _require(table_again == table, "changed", "mount-table")
    finally:
        while fds:
            _close(fds.pop())

    # Reserved paths' ancestors were verified on the way but are not facts asked for.
    reported = {step for path in exact for step in _chain(path)} | set(request.reserved)
    return Observation(
        host=HostFacts(
            directories=tuple(item.facts for path, item in held.items() if path in reported),
            mounts=mounts,
            parent_entries=entries,
        ),
        bundle=BundleFacts(
            directory=request.bundle_directory,
            files=tuple(item.facts for item in files.bundle),
        ),
        current_record=None if files.current is None else files.current.facts,
        staged_record=None if files.staged is None else files.staged.facts,
    )


def observe_checkout_parent(request: CheckoutRequest) -> HostFacts:
    """The checkout parent's chain, the parent's complete direct entries, the mount
    table and, only if it is listed, the checkout's directory facts; or
    ``ObservationRefused``. Facts only; no partial result."""
    _require(type(request) is CheckoutRequest, "request", "request")
    parent = request.checkout_parent
    exact = frozenset((parent,))
    held: dict[str, _Held] = {}
    fds: list[int] = []
    try:
        _walk(held, fds, parent, "checkout-parent", exact)
        table = _read_mount_table(request.mount_table)
        mounts = _mounts(table)
        parent_fd = held[parent].fd
        entries = _list_parent(parent_fd, parent)
        # The complete listing says whether the checkout is there.
        if any(item.path == request.checkout for item in entries):
            try:
                _walk(held, fds, request.checkout, "reserved", exact)
            except ObservationRefused as exc:
                if exc.reason != "missing":
                    raise
                raise ObservationRefused("changed", exc.subject) from None
        _relist(parent_fd, parent, entries)
        _recheck_directories(held)

        # Keep this last: the facts returned carry the first reading's mounts, so the
        # second must follow every other examination, immediately before the
        # descriptors are closed. A mount added at any earlier moment is then in this
        # table. A refusal of the reading itself is a change, never a pass.
        try:
            table_again = _read_mount_table(request.mount_table)
        except ObservationRefused as exc:
            raise ObservationRefused("changed", exc.subject) from None
        _require(table_again == table, "changed", "mount-table")
    finally:
        while fds:
            _close(fds.pop())
    return HostFacts(
        directories=tuple(item.facts for item in held.values()),
        mounts=mounts,
        parent_entries=entries,
    )


__all__ = [
    "MAX_DEPTH",
    "MAX_ENTRIES",
    "MAX_PATH",
    "MAX_RESERVED",
    "MOUNT_TABLE_LIMIT",
    "CheckoutRequest",
    "Observation",
    "ObservationRefused",
    "ObservationRequest",
    "observe_checkout_parent",
    "observe_issuance",
]
