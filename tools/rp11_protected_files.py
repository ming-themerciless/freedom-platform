"""RP-11 Pass A protected input loading: fixed roles, descriptor-relative, read-only.

**Review precursor. Not wired, not covered, not authority.** It is outside the
review manifest's covered package and outside the SA-2 build closure. Its only
importers are the equally unwired input composition and current-approval adapter
beside it. Reading a file here says nothing about who wrote it or whether it
grants anything.

What is fixed and what is supplied
    The file names and size caps are fixed per ``Role``. The directory, owner,
    group, modes and the ancestor policy are a ``ProtectedLayout`` with no
    default. Nothing is taken from the environment, from a document or from a
    search: no directory is listed. **No production layout or policy is chosen
    here**; that needs its own review.

What is checked
    * Every directory is opened from ``/`` one component at a time, relative to
      the verified parent descriptor, never following a link. Its entry is
      examined before it is opened and must be the object then opened.
    * Every ancestor must be a directory owned by a listed uid and not group- or
      world-writable. The one exception is a root path listed by name in
      ``sticky_ancestors``, which must also carry the sticky bit.
    * The record directory must have the exact owner, group and mode.
    * A leaf must be a regular file with one link, the exact owner, group and
      mode, and a size from 1 to the role's cap. At most ``size + 1`` bytes are
      read, and they must equal a digest the caller already holds: **no input
      role is read without an expected digest**.
    * Identity, type, ownership, mode, link count, size, modification and change
      time are compared before and after the read, on the descriptor and on the
      bound name. ``recheck`` repeats that for every leaf and directory before
      the caller may use what was read. Access time is ignored. Ancestors are
      compared by identity, type, ownership and mode only, because unrelated
      entries change their times.

The one unpinned read
    ``CurrentApprovalDirectory.read_current`` reads the administrator's current
    approval record, which is where the expected digests start and so has none of
    its own. Its protection is the layout's ownership and modes alone. The name
    and cap are fixed here; the method takes no name, role or path, so it reads
    nothing else. Its descriptor stays open until the directory is closed, and
    ``recheck`` reads it again.

It writes, creates, renames, removes, locks and executes nothing.
"""

from __future__ import annotations

import hashlib
import os
import stat
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType

_DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
_FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
_CHUNK = 65_536
_HEX = frozenset("0123456789abcdef")


class Role(Enum):
    """Every input there is. The first nine are named as the records they hold."""

    PASS_CONFIG = "pass_config"
    MACHINE_A2 = "machine_a2"
    A1 = "a1"
    A6_RECORD = "a6_record"
    ACQUISITION_AUTH = "acquisition_auth"
    ACQUISITION_RESULT = "acquisition_result"
    WRITTEN_A2 = "written_a2"
    A5 = "a5"
    EXECUTION_AUTH = "execution_auth"
    PIN_ENVELOPE = "pin_envelope"
    A3_SNAPSHOT = "a3_snapshot"
    VIEW_HANDOVER = "view_handover"
    VIEW_DISPOSABLE_SERVER = "view_disposable_server"
    VIEW_STATUS = "view_status"
    VIEW_PLAN_SECTION_20 = "view_plan_section_20"


FILE_NAMES = MappingProxyType({
    Role.PASS_CONFIG: "pass-a.json",
    Role.MACHINE_A2: "machine-a2.json",
    Role.A1: "a1.md",
    Role.A6_RECORD: "a6.md",
    Role.ACQUISITION_AUTH: "acquisition-authorization.md",
    Role.ACQUISITION_RESULT: "acquisition-result.md",
    Role.WRITTEN_A2: "written-a2.md",
    Role.A5: "a5.md",
    Role.EXECUTION_AUTH: "execution-authorization.md",
    Role.PIN_ENVELOPE: "pin-envelope.json",
    Role.A3_SNAPSHOT: "a3-snapshot.json",
    Role.VIEW_HANDOVER: "a3-view-handover.json",
    Role.VIEW_DISPOSABLE_SERVER: "a3-view-disposable-server.json",
    Role.VIEW_STATUS: "a3-view-status.json",
    Role.VIEW_PLAN_SECTION_20: "a3-view-plan-section-20.json",
})

#: Bytes. Records and the config use the preflight's own bound; the small
#: structured inputs get less.
SIZE_CAPS = MappingProxyType({
    role: (
        16_384
        if role in (Role.PIN_ENVELOPE, Role.A3_SNAPSHOT) or role.name.startswith("VIEW_")
        else 65_536
    )
    for role in Role
})

#: The administrator's current approval. Not a ``Role``: it is never one of the
#: pass inputs and lives in its own directory.
CURRENT_APPROVAL_NAME = "current-approval.json"
CURRENT_APPROVAL_CAP = 4_096
CURRENT_APPROVAL = "current_approval"

#: The ``record`` named when the fault is in a directory rather than a leaf.
DIRECTORY = "directory"


class ProtectedReadRefused(ValueError):
    """An input could not be read as protected. ``reason`` is a fixed code and
    ``record`` a role value, ``current_approval`` or ``directory``; neither carries
    a path or content."""

    REASONS = frozenset({
        "layout", "missing", "inaccessible", "symlink", "type", "owner", "mode", "links",
        "size", "digest", "changed", "repeated", "closed",
    })

    def __init__(self, reason: str, record: str) -> None:
        if reason not in self.REASONS:
            raise ValueError("unknown read refusal")
        self.reason = reason
        self.record = record
        super().__init__(f"{reason}: {record}")


def _require(condition: bool, reason: str, record: str) -> None:
    if not condition:
        raise ProtectedReadRefused(reason, record)


@dataclass(frozen=True, slots=True, kw_only=True)
class ProtectedLayout:
    """Where the inputs are and what protection they must have. No defaults."""

    #: Absolute and normalized. Every ``Role`` file is directly inside it.
    directory: str
    owner_uid: int
    owner_gid: int
    #: Exact permission bits of the record directory and of every leaf.
    directory_mode: int
    file_mode: int
    #: The uids that may own any directory above the record directory.
    ancestor_uids: frozenset[int]
    #: Absolute paths of ancestors allowed to be group/world-writable because they
    #: are sticky. Normally empty.
    sticky_ancestors: frozenset[str]

    def __post_init__(self) -> None:
        path = self.directory
        _require(
            type(path) is str and path.startswith("/") and "\0" not in path
            and all(part not in ("", ".", "..") for part in path[1:].split("/")),
            "layout", DIRECTORY,
        )
        for value in (self.owner_uid, self.owner_gid):
            _require(type(value) is int and value >= 0, "layout", DIRECTORY)
        for mode in (self.directory_mode, self.file_mode):
            _require(
                type(mode) is int and 0 <= mode <= 0o777 and not mode & 0o022,
                "layout", DIRECTORY,
            )
        _require(
            type(self.ancestor_uids) is frozenset
            and all(type(u) is int and u >= 0 for u in self.ancestor_uids),
            "layout", DIRECTORY,
        )
        _require(
            type(self.sticky_ancestors) is frozenset
            and all(type(p) is str and p.startswith("/") for p in self.sticky_ancestors),
            "layout", DIRECTORY,
        )


def _binding(info: os.stat_result) -> tuple[int, ...]:
    """What must stay the same about an ancestor."""
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)


def _metadata(info: os.stat_result) -> tuple[int, ...]:
    """What must stay the same about a leaf and the record directory."""
    return (*_binding(info), info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _close(fd: int) -> None:
    """One ``close``, never retried: after a failure the number may be reused."""
    try:
        os.close(fd)
    except OSError:
        pass


def _failed(exc: OSError, record: str) -> ProtectedReadRefused:
    reason = "missing" if isinstance(exc, FileNotFoundError) else "inaccessible"
    return ProtectedReadRefused(reason, record)


class ProtectedDirectory:
    """One verified directory chain, held open while its leaves are read.

    Use as a context manager. ``read`` each role at most once, then ``recheck``
    before using any of the bytes."""

    def __init__(self, layout: ProtectedLayout) -> None:
        _require(type(layout) is ProtectedLayout, "layout", DIRECTORY)
        self._layout = layout
        self._names = tuple(layout.directory[1:].split("/"))
        self._fds: list[int] = []
        self._bindings: list[tuple[int, ...]] = []
        #: Record name to (file name, metadata when read).
        self._leaves: dict[str, tuple[str, tuple[int, ...]]] = {}

    def __enter__(self) -> ProtectedDirectory:
        _require(not self._fds, "repeated", DIRECTORY)
        try:
            self._open_chain()
        except OSError as exc:
            self.close()
            raise _failed(exc, DIRECTORY) from None
        except BaseException:
            self.close()
            raise
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def close(self) -> None:
        """Close every held descriptor exactly once."""
        while self._fds:
            _close(self._fds.pop())

    def _open_chain(self) -> None:
        self._fds.append(os.open("/", _DIR_FLAGS))
        self._bindings.clear()
        self._admit(os.fstat(self._fds[-1]), "/", last=False)
        path = ""
        for index, name in enumerate(self._names):
            path = f"{path}/{name}"
            parent = self._fds[-1]
            entry = os.stat(name, dir_fd=parent, follow_symlinks=False)
            _require(not stat.S_ISLNK(entry.st_mode), "symlink", DIRECTORY)
            _require(stat.S_ISDIR(entry.st_mode), "type", DIRECTORY)
            self._fds.append(os.open(name, _DIR_FLAGS, dir_fd=parent))
            opened = os.fstat(self._fds[-1])
            _require(_binding(opened) == _binding(entry), "changed", DIRECTORY)
            self._admit(opened, path, last=index == len(self._names) - 1)

    def _admit(self, info: os.stat_result, path: str, *, last: bool) -> None:
        layout = self._layout
        mode = stat.S_IMODE(info.st_mode)
        _require(stat.S_ISDIR(info.st_mode), "type", DIRECTORY)
        if last:
            _require(
                (info.st_uid, info.st_gid) == (layout.owner_uid, layout.owner_gid),
                "owner", DIRECTORY,
            )
            _require(mode == layout.directory_mode, "mode", DIRECTORY)
            self._bindings.append(_metadata(info))
        else:
            _require(info.st_uid in layout.ancestor_uids, "owner", DIRECTORY)
            _require(
                not mode & 0o022 or (path in layout.sticky_ancestors and bool(mode & stat.S_ISVTX)),
                "mode", DIRECTORY,
            )
            self._bindings.append(_binding(info))

    def read(self, role: Role, *, sha256: str) -> bytes:
        """The bytes of ``role``'s file, which must have the digest ``sha256``."""
        _require(type(role) is Role, "layout", DIRECTORY)
        record = role.value
        _require(bool(self._fds), "closed", record)
        _require(record not in self._leaves, "repeated", record)
        _require(
            type(sha256) is str and len(sha256) == 64 and set(sha256) <= _HEX, "digest", record
        )
        try:
            fd, data, metadata = self._open_leaf(FILE_NAMES[role], SIZE_CAPS[role], record)
        except OSError as exc:
            raise _failed(exc, record) from None
        _close(fd)
        _require(hashlib.sha256(data).hexdigest() == sha256, "digest", record)
        self._leaves[record] = (FILE_NAMES[role], metadata)
        return data

    def _open_leaf(self, name: str, cap: int, record: str) -> tuple[int, bytes, tuple[int, ...]]:
        """The verified leaf, still open: the caller closes it. Closed here on failure."""
        layout = self._layout
        directory = self._fds[-1]
        entry = os.stat(name, dir_fd=directory, follow_symlinks=False)
        # Refused before any open: opening a FIFO or device is not a read.
        _require(not stat.S_ISLNK(entry.st_mode), "symlink", record)
        _require(stat.S_ISREG(entry.st_mode), "type", record)
        fd = os.open(name, _FILE_FLAGS, dir_fd=directory)
        try:
            opened = os.fstat(fd)
            before = _metadata(opened)
            _require(before == _metadata(entry), "changed", record)
            _require(
                (opened.st_uid, opened.st_gid) == (layout.owner_uid, layout.owner_gid),
                "owner", record,
            )
            _require(stat.S_IMODE(opened.st_mode) == layout.file_mode, "mode", record)
            _require(opened.st_nlink == 1, "links", record)
            _require(0 < opened.st_size <= cap, "size", record)
            chunks: list[bytes] = []
            remaining = opened.st_size + 1
            while remaining > 0:
                chunk = os.read(fd, min(remaining, _CHUNK))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            data = b"".join(chunks)
            _require(len(data) == opened.st_size, "changed", record)
            _require(_metadata(os.fstat(fd)) == before, "changed", record)
            self._require_bound(name, before, record)
        except BaseException:
            _close(fd)
            raise
        return fd, data, before

    def _require_bound(self, name: str, expected: tuple[int, ...], record: str) -> None:
        try:
            entry = os.stat(name, dir_fd=self._fds[-1], follow_symlinks=False)
        except OSError:
            raise ProtectedReadRefused("changed", record) from None
        _require(_metadata(entry) == expected, "changed", record)

    def recheck(self) -> None:
        """Every leaf read and every directory binding is still what it was."""
        _require(bool(self._fds), "closed", DIRECTORY)
        for record, (name, metadata) in self._leaves.items():
            self._require_bound(name, metadata, record)
        last = len(self._fds) - 1
        try:
            for index, fd in enumerate(self._fds):
                describe = _metadata if index == last else _binding
                expected = self._bindings[index]
                _require(describe(os.fstat(fd)) == expected, "changed", DIRECTORY)
                if index:
                    entry = os.stat(
                        self._names[index - 1], dir_fd=self._fds[index - 1], follow_symlinks=False
                    )
                    _require(describe(entry) == expected, "changed", DIRECTORY)
        except OSError:
            raise ProtectedReadRefused("changed", DIRECTORY) from None


class CurrentApprovalDirectory(ProtectedDirectory):
    """The directory holding the one current approval record, and that record.

    Use as a context manager. ``read_current`` once, then ``recheck`` before
    relying on anything derived from the bytes."""

    def __init__(self, layout: ProtectedLayout) -> None:
        super().__init__(layout)
        self._held: int | None = None
        self._data = b""

    def read_current(self) -> bytes:
        """The bytes of the current approval record. **Takes no argument by design.**"""
        record = CURRENT_APPROVAL
        _require(bool(self._fds), "closed", record)
        _require(self._held is None, "repeated", record)
        try:
            fd, data, metadata = self._open_leaf(
                CURRENT_APPROVAL_NAME, CURRENT_APPROVAL_CAP, record
            )
        except OSError as exc:
            raise _failed(exc, record) from None
        self._held, self._data = fd, data
        self._leaves[record] = (CURRENT_APPROVAL_NAME, metadata)
        return data

    def recheck(self) -> None:
        """The held record still has the same bytes, and its name and directories
        are still bound to it."""
        record = CURRENT_APPROVAL
        if self._held is not None:
            _name, metadata = self._leaves[record]
            try:
                again = os.pread(self._held, len(self._data) + 1, 0)
                held = _metadata(os.fstat(self._held))
            except OSError:
                raise ProtectedReadRefused("changed", record) from None
            _require(again == self._data and held == metadata, "changed", record)
        super().recheck()

    def close(self) -> None:
        if self._held is not None:
            fd, self._held = self._held, None
            _close(fd)
        super().close()


__all__ = [
    "CURRENT_APPROVAL",
    "CURRENT_APPROVAL_CAP",
    "CURRENT_APPROVAL_NAME",
    "CurrentApprovalDirectory",
    "DIRECTORY",
    "FILE_NAMES",
    "SIZE_CAPS",
    "ProtectedDirectory",
    "ProtectedLayout",
    "ProtectedReadRefused",
    "Role",
]
