"""RP-11 Pass A: write one activation evidence set once, to private staging, and name
it without replacing. A storage mechanism, and nothing else.

**Review precursor. Not wired, not covered, not authority.** Its only importer is the
equally unwired held-lock orchestrator, ``rp11_evidence_publication``, which calls it
once under the keeper's one lock and which nothing imports. It has no command line,
caller or startup hook, no service and no import from any production path. **It must
not be run against the selected evidence root or any host path**; its tests use only fakes and temporary synthetic trees, and no real
evidence root, set, approval, identity or host is created or read by them. It removes
no refusal, and none of the evidence set blockers of ``rp11_evidence_set``.

**It may write syntactically valid but semantically invalid bytes.** It checks no
meaning: it does not parse, hash against a manifest, compare, judge or even look at
what the 17 files say, and it calls neither semantic judgement of
``rp11_marker_storage_policy``, the observer, the loader, either review, the marker
publisher or any recovery path. It generates no approval, manifest, evidence,
candidate or marker byte. A set it names is *stored*, not *valid*, *approved*,
*authored*, *retained* or *confirmed*.

Selection: nothing but two identifiers and one tuple
    ``write_evidence_set`` takes ``activation_id``, ``attempt_id`` and ``files``, an
    already assembled tuple of exactly one ``EvidenceFile`` for each name of
    ``rp11_marker_storage_policy.SET_FILES``, **in sorted-name order** (the form
    ``rp11_evidence_set.load_evidence_set`` returns). The root, the final set
    name (``set_name``), the file names and size caps, the owner, group and modes
    (``root:root``, directories ``0700``, files ``0400``) and the no-replace rule
    are the policy's. **No argument selects a root, path, name, file-name set, cap,
    owner, mode, relaxation or overwrite, or states a uid, a clock or a syscall
    layer.** The syscall layer is the module's ``Syscalls``, which a test replaces at
    the module; the effective uid is the one that layer reports, never an argument.

The lock is not here
    **This writer does not take or verify the keeper's ``LOCK_EX``.** Its one caller,
    the unwired ``rp11_evidence_publication``, holds the single keeper lock (through the
    publisher) for the whole of the call; any other caller must too,
    and must give the owner, set write and named-set read the 30-second window that
    the pre-publication judgement requires. Nothing here shows that any lock is or
    was held, and nothing excludes another writer.

The procedure
    1. Refuse before any system call: identifiers the policy's ``set_name`` does not
       accept, and anything but an exact tuple of 17 exactly typed files, each name
       once and in sorted order, each non-empty and within its cap.
    2. Read the effective uid from the syscall layer and require the selected
       authority, ``mutation_authority_problems("filesystem-mutation")``.
    3. Open ``/`` and each component of the root one at a time, relative to the
       verified parent, following no link. Every ancestor: a directory owned by an
       allowed uid, not group- or world-writable (the policy's sticky list is the
       only exception), with no POSIX ACL. The root: ``root:root`` ``0700`` exactly
       and no ACL. **Mounts are not judged** (see the limits).
    4. Refuse if anything is at the final name, a dangling link included.
    5. ``mkdir`` a private staging directory directly under the root, named
       ``.staging-`` and 32 random hex digits from the syscall layer, mode ``0700``,
       exclusively. Open it without following, require it to be empty, own it as
       the policy says and set and check ``0700``.
    6. For each file, in sorted order: create it exclusively and without following a
       link, with mode ``0400``; write every byte (a short write is continued, a
       write of no progress or of a call count above ``MAX_WRITE_CALLS`` refuses);
       set and check owner and mode; ``fsync`` it; check regular type, one link, the
       exact size and no ACL; check that its name still leads to it; close it.
    7. Require the exact listing of the staging directory and that it is still
       ``root:root`` ``0700``, then ``fsync`` it.
    8. Check again, before the name exists: the complete listing, and for each file
       its name, every compared metadata field and its bytes read again, then the
       listing again, the staging directory by descriptor and by name, every
       directory of the chain and, last, that nothing is at the set name.
    9. ``renameat2(RENAME_NOREPLACE)`` of the staging name to the set name. **There
       is no fallback.** Then ``fsync`` the root.
    10. Reopen the named set relative to the root and check its identity, listing,
        every file's metadata and bytes against the input tuple, ``fsync`` it, check
        that the staging name is gone, and check the chain again.
    11. Close every descriptor once, the root last.

Outcomes (``write_evidence_set``)
    ``EvidenceSetWritten`` is returned: the set was named and read back **in this
    invocation**. ``WriteRefused``: the rename was never called, so **this
    invocation made no named set**; one made by another may be there.
    ``RecoveryRequired``: terminal. **From the moment the rename is called, every
    error and interruption ends here**, whether or not the rename took effect, a
    refused no-replace race included: a named set may exist, durable or not, and
    **must never be deleted, replaced or retried blindly.** Nothing is read to
    argue that ending down to a refusal. **Any other escape, or no report, must be
    treated as** ``RecoveryRequired``: an interruption while a failure is being
    handled is not caught.

    ``staging_retained`` says a private staging directory may remain, and
    ``staging_name`` is its random name (no content). Nothing here deletes, empties,
    reuses or reads a leftover, and the syscall layer has **no** unlink, removal,
    link, truncate, rename-over or replace call. **Every ordinary failure leaves
    what it made.** A failure carries only fixed codes, the stage, an errno name and
    those two facts: no content, path or underlying exception text, and it has no
    cause or context.

Crash points (the process or host stops; the keeper lock, if held, is not released
by this module)
    ===  ============================  ===========================================
    #    stopped after                 what may remain
    ===  ============================  ===========================================
    W1   steps 1 to 4                  no change
    W2   staging directory made        private empty staging directory
    W3   a file created or written     private staging directory, partial file
    W4   all files, before the rename  private complete staging directory
    W5   rename, before root sync      the named set; after a host crash either it,
                                       or only the staging name, or neither
    W6   root sync, readback           the named set, durable, never read back
    ===  ============================  ===========================================

    The public name never holds a partial set: it appears only by the rename of a
    directory whose every file was complete, synced and checked. **A leftover
    staging directory is never read, reused or removed by a later invocation.**

Accepted limits, said plainly
    * A completed write proves **this invocation's storage mechanics** only. It shows
      no authorship, no write-once history before or after the call, no retention,
      no confirmation, nothing about any other set, no real-host state, and no
      attestation: ``HOST_UNATTESTED`` stands.
    * The checks are descriptor-held and repeated, not an atomic snapshot. A trusted
      principal (root, or the owner of a directory) can change a name between the
      last check and the rename; the readback then reports ``RecoveryRequired``.
    * ``fsync`` is trusted to mean durable. ACLs are looked for by attribute name;
      capabilities, security modules, file attributes and non-POSIX ACLs are not
      inspected. **Mounts and aliases are not judged**: the root is not checked
      against the mount table here, so the selected root's mount judgement, which
      ``rp11_evidence_root`` states, is still required before any wiring. Files on
      the root's device are required, which shows no more than that.
    * The input holds up to the sum of the caps in memory, and the readbacks read
      each file again. The effective uid is read from the layer once, so a later
      change of uid is not seen.
    * Nothing here provisions, creates the root, disposes of, recovers or revokes
      anything, authenticates any identity, or decides who may call it.
"""

from __future__ import annotations

import ctypes
import errno
import os
import re
import secrets
import stat
from dataclasses import dataclass

from .rp11_marker_storage_policy import (
    ANCESTOR_UIDS,
    EVIDENCE_DIRECTORY_MODE,
    EVIDENCE_FILE_MODE,
    EVIDENCE_ROOT,
    OWNER_GID,
    OWNER_UID,
    SET_FILES,
    STICKY_ANCESTORS,
    EvidenceFile,
    PolicyRefused,
    mutation_authority_problems,
    set_name,
)

#: A bound on calls for one file's write and for one file's read, so that a layer
#: that makes one byte of progress per call cannot hold the writer for ever.
MAX_WRITE_CALLS = 1_024
MAX_READ_CALLS = 1_024

_CHUNK = 1 << 20
_DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
_READ_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
_NEW_FLAGS = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
_RENAME_NOREPLACE = 1
_ACL_PREFIX = "system.posix_acl_"
_STAGING_PREFIX = ".staging-"
_TOKEN = re.compile(r"[0-9a-f]{32}")
#: The one order of the files, and of every listing's expectation.
_NAMES: tuple[str, ...] = tuple(sorted(SET_FILES))


class Syscalls:
    """Every operating-system call of the procedure, and nothing else. There is no
    call that removes, links, truncates or replaces anything."""

    def geteuid(self) -> int:
        return os.geteuid()

    def token(self) -> str:
        """32 new random hex digits, for the private staging name."""
        return secrets.token_hex(16)

    def open(self, name: str, flags: int, mode: int = 0o600, *, dir_fd: int | None = None) -> int:
        return os.open(name, flags, mode, dir_fd=dir_fd)

    def mkdir(self, name: str, mode: int, *, dir_fd: int) -> None:
        os.mkdir(name, mode, dir_fd=dir_fd)

    def stat(self, name: str, *, dir_fd: int) -> os.stat_result:
        return os.stat(name, dir_fd=dir_fd, follow_symlinks=False)

    def fstat(self, fd: int) -> os.stat_result:
        return os.fstat(fd)

    def listxattr(self, fd: int) -> list[str]:
        return os.listxattr(fd)

    def listdir(self, fd: int, limit: int) -> tuple[str, ...]:
        """At most ``limit`` names of the held directory, in no order."""
        names: list[str] = []
        with os.scandir(fd) as entries:
            for entry in entries:
                names.append(entry.name)
                if len(names) >= limit:
                    break
        return tuple(names)

    def write(self, fd: int, data: object) -> int:
        return os.write(fd, data)

    def pread(self, fd: int, size: int, offset: int) -> bytes:
        return os.pread(fd, size, offset)

    def fchown(self, fd: int, uid: int, gid: int) -> None:
        os.fchown(fd, uid, gid)

    def fchmod(self, fd: int, mode: int) -> None:
        os.fchmod(fd, mode)

    def fsync(self, fd: int) -> None:
        os.fsync(fd)

    def rename_noreplace(self, dir_fd: int, source: str, target: str) -> None:
        """``renameat2(RENAME_NOREPLACE)`` inside one directory. No fallback."""
        renameat2 = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
        if renameat2 is None:
            raise OSError(errno.ENOSYS, "renameat2 is unavailable")
        if renameat2(
            dir_fd, os.fsencode(source), dir_fd, os.fsencode(target), _RENAME_NOREPLACE
        ) != 0:
            number = ctypes.get_errno()
            raise OSError(number, os.strerror(number))

    def close(self, fd: int) -> None:
        os.close(fd)


class _WriteError(Exception):
    """``reason`` is a fixed code, ``stage`` the step, ``error`` an errno name,
    ``staging_retained`` whether a private staging directory may remain and
    ``staging_name`` its random name. None carries a path or content, and an
    instance has no cause or context."""

    def __init__(
        self, reason: str, *, stage: str, error: str = "", staging_retained: bool = False,
        staging_name: str = "",
    ) -> None:
        self.reason = reason
        self.stage = stage
        self.error = error
        self.staging_retained = staging_retained
        self.staging_name = staging_name
        super().__init__(f"{reason} at {stage}")


class WriteRefused(_WriteError):
    """The rename was never called: this invocation made no named set. A staging
    directory may remain."""


class RecoveryRequired(_WriteError):
    """**Terminal.** The rename was called, so a named set may exist. It is never
    deleted, replaced or retried."""


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidenceSetWritten:
    """That this invocation named the set and read it back. **Storage only**: it
    claims nothing about what the files say, who wrote them or any host."""

    directory_name: str
    file_count: int
    total_bytes: int


class _Stop(Exception):
    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise _Stop(reason)


def _binding(info: os.stat_result) -> tuple[int, ...]:
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)


def _view(info: os.stat_result) -> tuple[int, ...]:
    """What a rename leaves unchanged in a directory: not its change time."""
    return (*_binding(info), info.st_nlink, info.st_size, info.st_mtime_ns)


def _metadata(info: os.stat_result) -> tuple[int, ...]:
    return (*_view(info), info.st_ctime_ns)


class _Write:
    """One invocation. Used once."""

    def __init__(
        self, syscalls: Syscalls, activation_id: object, attempt_id: object, files: object
    ) -> None:
        self._sys = syscalls
        self._ids = (activation_id, attempt_id)
        self._input = files
        self._stage = "request"
        self._name = ""
        self._staging = ""
        self._files: dict[str, bytes] = {}
        #: Every descriptor still open, as keys in the order opened.
        self._fds: dict[int, None] = {}
        self._chain: list[tuple[str, int, tuple[int, ...]]] = []
        self._root_fd: int | None = None
        self._dev = 0
        self._stage_fd: int | None = None
        self._stage_binding: tuple[int, ...] = ()
        self._stage_meta: tuple[int, ...] = ()
        self._stage_view: tuple[int, ...] = ()
        self._records: dict[str, tuple[int, ...]] = {}
        #: Set before the staging call, cleared if that call proved the name was taken.
        self._staging_made = False
        #: Set before the rename is called, and after it returned.
        self._rename_attempted = False
        self._renamed = False
        self._root_synced = False

    # --- the two endings ----------------------------------------------------------

    def run(self) -> EvidenceSetWritten:
        try:
            result = self._write()
            self._stage = "close"
            _require(self._close_all(), "close-failed")
            return result
        except BaseException as exc:
            failure = self._failure(exc)
        # Raised outside the handler, so it has no cause or context to print.
        raise failure

    def _failure(self, exc: BaseException) -> _WriteError:
        if isinstance(exc, _Stop):
            reason, error = exc.reason, ""
        elif isinstance(exc, OSError):
            reason = "interrupted" if isinstance(exc, InterruptedError) else "syscall-failed"
            error = errno.errorcode.get(exc.errno, "unknown")
        elif isinstance(exc, Exception):
            reason, error = "unexpected", ""
        else:
            reason, error = "interrupted", ""
        # Once the rename was called, nothing argues the ending down to a refusal.
        if self._rename_attempted and not self._renamed and error == "EEXIST":
            reason = "target-exists"
        remains = self._staging_made and not (self._renamed and self._root_synced)
        stage = self._stage
        name = self._staging if self._staging_made else ""
        self._close_all()
        kind = RecoveryRequired if self._rename_attempted else WriteRefused
        return kind(
            reason, stage=stage, error=error, staging_retained=remains, staging_name=name
        )

    # --- descriptors ----------------------------------------------------------------

    def _open(self, name: str, flags: int, mode: int = 0o600, *, dir_fd: int | None) -> int:
        fd = self._sys.open(name, flags, mode, dir_fd=dir_fd)
        self._fds[fd] = None
        return fd

    def _close(self, fd: int) -> None:
        """One ``close``, never retried: the descriptor is forgotten first."""
        del self._fds[fd]
        self._sys.close(fd)

    def _close_all(self) -> bool:
        """Every held descriptor once: files and set directories, then the ancestors,
        and the root, the controlling descriptor, last."""
        chain = {fd for _name, fd, _binding_ in self._chain}
        root = self._root_fd
        order = [fd for fd in reversed(self._fds) if fd not in chain]
        order += [fd for fd in reversed(self._fds) if fd in chain and fd != root]
        order += [fd for fd in self._fds if fd == root]
        clean = True
        for fd in order:
            try:
                self._close(fd)
            except BaseException:
                clean = False
        return clean

    def _entry(self, name: str, dir_fd: int, reason: str) -> os.stat_result:
        try:
            return self._sys.stat(name, dir_fd=dir_fd)
        except FileNotFoundError:
            raise _Stop(reason) from None

    def _acl(self, fd: int) -> bool:
        """Whether an access or default ACL is present. Unlistable is an error, not
        "absent"."""
        names = self._sys.listxattr(fd)
        return any(isinstance(one, str) and one.startswith(_ACL_PREFIX) for one in names)

    # --- the procedure ----------------------------------------------------------------

    def _write(self) -> EvidenceSetWritten:
        self._validate()
        self._stage = "authority"
        uid = self._sys.geteuid()
        _require(
            not mutation_authority_problems("filesystem-mutation", effective_uid=uid),
            "writer-unauthorized",
        )
        token = self._sys.token()
        _require(type(token) is str and _TOKEN.fullmatch(token) is not None, "token")
        self._staging = f"{_STAGING_PREFIX}{token}"

        self._stage = "directory"
        self._open_chain()
        self._stage = "target"
        self._require_no_target()
        self._stage = "staging"
        self._create_staging()
        self._stage = "file"
        for name in _NAMES:
            self._write_file(name)
        self._stage = "staging-check"
        self._require_listing(self._stage_fd)
        _require(
            _binding(self._sys.fstat(self._stage_fd)) == self._stage_binding, "staging-changed"
        )
        self._stage = "staging-sync"
        self._sys.fsync(self._stage_fd)
        info = self._sys.fstat(self._stage_fd)
        _require(_binding(info) == self._stage_binding, "staging-changed")
        self._stage_meta = _metadata(info)
        self._stage_view = _view(info)
        self._stage = "recheck"
        self._recheck_staging()

        self._stage = "rename"
        self._rename_attempted = True
        self._sys.rename_noreplace(self._root_fd, self._staging, self._name)
        self._renamed = True
        self._stage = "root-sync"
        self._sys.fsync(self._root_fd)
        self._root_synced = True
        self._stage = "readback"
        self._read_back()
        return EvidenceSetWritten(
            directory_name=self._name,
            file_count=len(_NAMES),
            total_bytes=sum(len(raw) for raw in self._files.values()),
        )

    def _validate(self) -> None:
        """Everything that can be refused without a system call."""
        activation_id, attempt_id = self._ids
        try:
            self._name = set_name(activation_id, attempt_id)
        except PolicyRefused:
            raise _Stop("request") from None
        files = self._input
        _require(type(files) is tuple, "files-malformed")
        # The count is checked before any element is examined.
        _require(len(files) >= len(_NAMES), "files-missing")
        _require(len(files) <= len(_NAMES), "files-extra")
        held: dict[str, bytes] = {}
        for one in files:
            _require(type(one) is EvidenceFile, "files-malformed")
            name, raw = one.name, one.raw
            _require(type(name) is str and type(raw) is bytes, "files-malformed")
            _require(name in SET_FILES, "files-unexpected")
            _require(name not in held, "files-repeated")
            _require(0 < len(raw) <= SET_FILES[name], "files-size")
            held[name] = raw
        _require(tuple(held) == _NAMES, "files-order")
        self._files = held

    def _open_chain(self) -> None:
        root = EVIDENCE_ROOT
        _require(
            type(root) is str and root.startswith("/") and "\0" not in root
            and all(part not in ("", ".", "..") for part in root[1:].split("/")),
            "root-path",
        )
        names = root[1:].split("/")
        fd = self._open("/", _DIR_FLAGS, dir_fd=None)
        self._admit("/", "/", fd, self._sys.fstat(fd), last=False)
        path = ""
        for index, name in enumerate(names):
            path = f"{path}/{name}"
            parent = fd
            entry = self._entry(name, parent, "directory-missing")
            _require(not stat.S_ISLNK(entry.st_mode), "directory-symlink")
            _require(stat.S_ISDIR(entry.st_mode), "directory-type")
            fd = self._open(name, _DIR_FLAGS, dir_fd=parent)
            opened = self._sys.fstat(fd)
            _require(_binding(opened) == _binding(entry), "directory-changed")
            self._admit(name, path, fd, opened, last=index == len(names) - 1)
        self._root_fd = fd

    def _admit(
        self, name: str, path: str, fd: int, info: os.stat_result, *, last: bool
    ) -> None:
        _require(stat.S_ISDIR(info.st_mode), "directory-type")
        if last:
            _require((info.st_uid, info.st_gid) == (OWNER_UID, OWNER_GID), "root-owner")
            # Exactly, special bits included.
            _require(info.st_mode == stat.S_IFDIR | EVIDENCE_DIRECTORY_MODE, "root-mode")
            self._dev = info.st_dev
        else:
            mode = stat.S_IMODE(info.st_mode)
            _require(info.st_uid in ANCESTOR_UIDS, "directory-owner")
            _require(
                not mode & 0o022
                or (path in STICKY_ANCESTORS and bool(mode & stat.S_ISVTX)),
                "directory-mode",
            )
        _require(not self._acl(fd), "directory-acl")
        self._chain.append((name, fd, _binding(info)))

    def _check_chain(self) -> None:
        """Every directory of the chain is what it was, and each name still leads to
        it."""
        for index, (name, fd, expected) in enumerate(self._chain):
            _require(_binding(self._sys.fstat(fd)) == expected, "directory-changed")
            _require(not self._acl(fd), "directory-acl")
            if index:
                parent = self._chain[index - 1][1]
                entry = self._entry(name, parent, "directory-changed")
                _require(_binding(entry) == expected, "directory-changed")

    def _require_no_target(self) -> None:
        try:
            self._sys.stat(self._name, dir_fd=self._root_fd)
        except FileNotFoundError:
            return
        raise _Stop("target-exists")

    def _create_staging(self) -> None:
        root = self._root_fd
        self._staging_made = True
        try:
            self._sys.mkdir(self._staging, EVIDENCE_DIRECTORY_MODE, dir_fd=root)
        except FileExistsError:
            # Not this invocation's: it made nothing.
            self._staging_made = False
            raise _Stop("staging-exists") from None
        entry = self._entry(self._staging, root, "staging-missing")
        _require(not stat.S_ISLNK(entry.st_mode), "staging-type")
        _require(stat.S_ISDIR(entry.st_mode), "staging-type")
        fd = self._open(self._staging, _DIR_FLAGS, dir_fd=root)
        self._stage_fd = fd
        opened = self._sys.fstat(fd)
        _require(_binding(opened) == _binding(entry), "staging-changed")
        _require(opened.st_dev == self._dev, "staging-device")
        _require(self._sys.listdir(fd, 1) == (), "staging-not-empty")
        _require(not self._acl(fd), "staging-acl")
        self._sys.fchown(fd, OWNER_UID, OWNER_GID)
        self._sys.fchmod(fd, EVIDENCE_DIRECTORY_MODE)
        info = self._sys.fstat(fd)
        _require(
            info.st_mode == stat.S_IFDIR | EVIDENCE_DIRECTORY_MODE
            and (info.st_uid, info.st_gid) == (OWNER_UID, OWNER_GID)
            and info.st_dev == self._dev,
            "staging-metadata",
        )
        named = self._entry(self._staging, root, "staging-missing")
        _require(_binding(named) == _binding(info), "staging-changed")
        self._stage_binding = _binding(info)

    def _write_file(self, name: str) -> None:
        raw = self._files[name]
        stage = self._stage_fd
        fd = self._open(name, _NEW_FLAGS, EVIDENCE_FILE_MODE, dir_fd=stage)
        created = self._sys.fstat(fd)
        _require(
            stat.S_ISREG(created.st_mode) and created.st_nlink == 1 and created.st_size == 0
            and created.st_dev == self._dev,
            "file-new",
        )
        self._write_all(fd, raw)
        self._sys.fchown(fd, OWNER_UID, OWNER_GID)
        self._sys.fchmod(fd, EVIDENCE_FILE_MODE)
        self._sys.fsync(fd)
        info = self._sys.fstat(fd)
        self._require_file(info, len(raw))
        _require(not self._acl(fd), "file-acl")
        entry = self._entry(name, stage, "file-missing")
        _require(_metadata(entry) == _metadata(info), "file-changed")
        self._records[name] = _metadata(info)
        self._close(fd)

    def _write_all(self, fd: int, raw: bytes) -> None:
        """Every byte, or a refusal. A short write is continued; each call must make
        progress and the number of calls is bounded."""
        view = memoryview(raw)
        offset = 0
        calls = 0
        while offset < len(raw):
            _require(calls < MAX_WRITE_CALLS, "write-stalled")
            calls += 1
            written = self._sys.write(fd, view[offset:])
            _require(
                type(written) is int and 0 < written <= len(raw) - offset, "write-progress"
            )
            offset += written

    def _require_file(self, info: os.stat_result, size: int) -> None:
        _require(not stat.S_ISLNK(info.st_mode), "file-symlink")
        _require(stat.S_ISREG(info.st_mode), "file-type")
        _require((info.st_uid, info.st_gid) == (OWNER_UID, OWNER_GID), "file-owner")
        _require(stat.S_IMODE(info.st_mode) == EVIDENCE_FILE_MODE, "file-mode")
        _require(info.st_nlink == 1, "file-links")
        _require(info.st_size == size, "file-size")
        _require(info.st_dev == self._dev, "file-device")

    def _read(self, fd: int, size: int) -> bytes:
        """Exactly ``size`` bytes from the start, followed by the end. Never asks for
        more than one byte beyond ``size``."""
        chunks: list[bytes] = []
        offset = 0
        calls = 0
        while offset <= size:
            _require(calls < MAX_READ_CALLS, "read-stalled")
            calls += 1
            want = min(size + 1 - offset, _CHUNK)
            chunk = self._sys.pread(fd, want, offset)
            _require(type(chunk) is bytes and len(chunk) <= want, "read-malformed")
            if not chunk:
                break
            chunks.append(chunk)
            offset += len(chunk)
        _require(offset == size, "content-changed")
        return b"".join(chunks)

    def _require_listing(self, directory_fd: int) -> None:
        names = self._sys.listdir(directory_fd, len(_NAMES) + 1)
        _require(type(names) is tuple and sorted(names) == list(_NAMES), "listing")

    def _verify_files(self, directory_fd: int) -> None:
        """The complete listing, then each file by name and by a fresh descriptor:
        metadata as written, no ACL and the input's exact bytes, then the listing
        again."""
        self._require_listing(directory_fd)
        for name in _NAMES:
            record = self._records[name]
            raw = self._files[name]
            entry = self._entry(name, directory_fd, "file-missing")
            _require(not stat.S_ISLNK(entry.st_mode), "file-symlink")
            _require(stat.S_ISREG(entry.st_mode), "file-type")
            _require(_metadata(entry) == record, "file-changed")
            fd = self._open(name, _READ_FLAGS, dir_fd=directory_fd)
            _require(_metadata(self._sys.fstat(fd)) == record, "file-changed")
            _require(not self._acl(fd), "file-acl")
            _require(self._read(fd, len(raw)) == raw, "content-mismatch")
            _require(_metadata(self._sys.fstat(fd)) == record, "file-changed")
            again = self._entry(name, directory_fd, "file-missing")
            _require(_metadata(again) == record, "file-changed")
            self._close(fd)
        self._require_listing(directory_fd)

    def _recheck_staging(self) -> None:
        """Everything is checked again, before the set name exists."""
        stage = self._stage_fd
        self._verify_files(stage)
        _require(_metadata(self._sys.fstat(stage)) == self._stage_meta, "staging-changed")
        _require(not self._acl(stage), "staging-acl")
        entry = self._entry(self._staging, self._root_fd, "staging-missing")
        _require(_metadata(entry) == self._stage_meta, "staging-changed")
        self._check_chain()
        # Keep this last before the rename.
        self._require_no_target()

    def _read_back(self) -> None:
        """The named set, reopened relative to the root, against the input."""
        root = self._root_fd
        entry = self._entry(self._name, root, "set-missing")
        _require(not stat.S_ISLNK(entry.st_mode), "set-symlink")
        _require(stat.S_ISDIR(entry.st_mode), "set-type")
        _require(_view(entry) == self._stage_view, "set-changed")
        fd = self._open(self._name, _DIR_FLAGS, dir_fd=root)
        opened = self._sys.fstat(fd)
        _require(_view(opened) == self._stage_view, "set-changed")
        _require(not self._acl(fd), "set-acl")
        held = _metadata(opened)
        self._verify_files(fd)
        self._sys.fsync(fd)
        _require(_metadata(self._sys.fstat(fd)) == held, "set-changed")
        _require(_metadata(self._entry(self._name, root, "set-missing")) == held, "set-changed")
        try:
            self._sys.stat(self._staging, dir_fd=root)
        except FileNotFoundError:
            pass
        else:
            raise _Stop("staging-remains")
        self._check_chain()


def write_evidence_set(
    *, activation_id: str, attempt_id: str, files: tuple[EvidenceFile, ...]
) -> EvidenceSetWritten:
    """Write the one set these identifiers name, from exactly these 17 files, or raise
    ``WriteRefused`` or ``RecoveryRequired``. **Storage only**: the bytes are not
    judged, and the keeper lock is not taken or checked. No argument has a default
    and no other argument exists."""
    return _Write(Syscalls(), activation_id, attempt_id, files).run()


__all__ = [
    "MAX_READ_CALLS",
    "MAX_WRITE_CALLS",
    "EvidenceSetWritten",
    "RecoveryRequired",
    "Syscalls",
    "WriteRefused",
    "write_evidence_set",
]
