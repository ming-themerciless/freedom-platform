"""RP-11 Pass A: publish the activation marker once, atomically, under one lock.

**Review precursor. Not wired, not covered, not authority.** Only two unwired
modules import this one: the reconciliation reader, ``rp11_marker_recovery``, for its
shared directory, lock and file mechanics (``_Session``), and the held-lock
orchestrator, ``rp11_evidence_publication``, which subclasses ``_Publication`` and
overrides its two private no-op hooks (``_on_locked``, ``_on_judged``) and
``_close_all``; nothing else does. ``publish_activation_marker`` overrides none of them. It has no command line, caller or startup hook. It has run only against
fakes and temporary synthetic directories: no real candidate, marker, evidence or
publication directory exists. It removes no refusal:
``mount-residual-host-unattested`` stays, and nothing here reads it.

Policy is supplied, never chosen
    ``PublicationPolicy`` has no default for the directory, the three file names,
    the owner, group and modes, the ancestor policy, the writer uids, the
    attestor and confirmer identities or the retention period. **All remain open
    decisions.** ``retention`` is checked for form only: nothing here enforces it,
    and nothing here ever removes a public marker. The three file names are plain
    names without a leading dot, with one exception: ``lock_name`` may be exactly
    ``.lock``, the keeper's existing lock.

The procedure (``publish_activation_marker``)
    1. Check the policy identities against the process and the request.
    2. Open the directory from ``/``, one component at a time, following no link.
    3. Open the existing lock file and take the lock. Nothing creates it.
    4. Refuse if anything is at the marker name.
    5. Read the candidate and take its read-back instant from ``clock``.
    6. Hand that ``CandidateReadBack`` to ``confirm``, which observes and returns
       the marker and confirmation evidence. The marker states the read-back
       instant, so it cannot have been made before step 5. This module builds no
       marker and no evidence.
    7. Judge it with ``activation_problems``.
    8. Create a new temporary file named for the attempt and a nonce, write it in
       one call, set and check owner and mode, and ``fsync`` it.
    9. Check the directory, lock, candidate and temporary file again, then read
       the clocks, judge again and check the deadline, **last**.
    10. ``renameat2(RENAME_NOREPLACE)``. There is no fallback.
    11. ``fsync`` the directory, reopen the public marker, compare its identity,
        metadata and bytes, check the rest again and the deadline again.
    12. Close everything, the lock descriptor last.

The lock contract (writer, reconciliation, and any future reader or revoker)
    **The lock is the keeper's issue and revocation lock** (owner decision,
    2026-12-01): one pre-existing file, no second lock and no lock order. It is
    ``flock(2)`` on the regular file ``lock_name`` in the publication directory:
    empty, one link, the policy's owner, group and ``lock_mode``, opened without
    following a link, and still bound to that name after the lock is taken. Every
    use is non-blocking; contention refuses. **A writer, revoker or reconciliation
    holds** ``LOCK_EX``. **A reader holds at least** ``LOCK_SH`` from before it
    reads the candidate or marker until its last use of what it read. A future
    startup **must** take this lock. The only such code is the unwired
    ``rp11_marker_recovery.reconcile_activation_marker``, which takes ``LOCK_EX``,
    so today the lock excludes only callers of these two procedures. It is
    advisory.

Deadline
    At most ``MAX_OBSERVATION_TO_PUBLICATION`` may lie between the marker's
    observation end and the clock reading just before the rename, and again the
    reading after the verification. A constant, not a parameter. The wall and
    monotonic clocks must not go back and must agree within ``CLOCK_TOLERANCE``
    since the read-back. **The check and the rename are two operations**: a stall
    between them is not prevented. If the later reading shows it, the result is
    ``RecoveryRequired``; the marker is already public. **The owner accepted this
    final-check-to-rename scheduling gap on 2026-12-01 under the trusted-writer
    model;** it is not closed, only accepted.

What a caller may conclude
    ``PublicationCompleted`` is returned: this marker was published, synced and
    read back. ``PublicationRefused``: this invocation made no public marker
    (one made by another may be there). ``temp_retained`` says a temporary file
    may be left. ``RecoveryRequired``: terminal. A public marker may exist,
    durable or not; **do not delete, replace or retry**. **Any other escape, or no
    report at all, must be treated as ``RecoveryRequired``**: a second
    interruption during failure handling is not caught.

Crash points (the process or host stops; the kernel releases the lock)
    ===  ==============================  =========================================
    #    stopped after                   what may remain
    ===  ==============================  =========================================
    C1   steps 1 to 7                    no change
    C2   temporary file created          private temporary file, empty or partial
    C3   temporary file synced           private complete temporary file
    C4   rename, before directory sync   public marker; after a host crash either
                                         it, or only the temporary name, or neither
    C5   directory sync                  durable public marker, never read back
    C6   read-back, before return        the same, verified but unreported
    ===  ==============================  =========================================

    A leftover temporary file is never read, reused or removed by a later
    invocation.

Not solved
    **A reader cannot tell the marker of a** ``RecoveryRequired`` **or** C4 to C6
    **ending from a completed one**: no such state is recorded. By owner decision
    (2026-12-01) a future startup does not need to: it takes this lock,
    revalidates candidate and marker in full, and adopts a valid one only after a
    directory sync and a second read, as ``rp11_marker_recovery`` contracts.
    Invalid, expired or mismatched state is manual recovery and is never deleted or
    replaced. Startup wiring, revocation and the manual procedure are not
    designed. The observation-to-publication
    interval is bounded here only for this procedure, not closed, and nothing
    enforces the bound until a startup is wired. The observation end is what the
    marker states, not a measurement. Attestor and confirmer identities are stated
    and compared with the policy, not authenticated. Evidence bytes are not kept.
    ``fsync`` is trusted to mean durable. ACLs, mounts, capabilities and security
    modules are not inspected. Root and the owner of the directory are trusted:
    they can ignore the lock, and can change a name between a check and the
    removal or rename that follows it. ``confirm`` is trusted code. The lock is
    held while it runs, with no time limit, so a revoker following the contract
    waits or is refused for as long as it does. Python itself retries an ``EINTR`` whose signal handler
    returns; an ``EINTR`` that reaches this code refuses and is not retried.
"""

from __future__ import annotations

import ctypes
import errno
import fcntl
import hashlib
import math
import os
import re
import stat
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Callable

from . import rp11_activation_marker as _marker

#: From the marker's observation end to publication. A conservative technical
#: choice, for review.
MAX_OBSERVATION_TO_PUBLICATION = timedelta(seconds=30)
#: How far wall and monotonic elapsed time may differ since the read-back.
CLOCK_TOLERANCE = timedelta(seconds=1)

_DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
_FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
_NEW_FLAGS = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
_RENAME_NOREPLACE = 1
_MAX_MARKER = 8_192

#: No leading dot, so no policy name can be a temporary name.
_LEAF = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
#: The one hidden name admitted, **for the lock only**: the keeper's existing issue
#: and revocation lock (owner selection, 2026-12-02). A temporary name starts with
#: a dot and the marker name and contains ``.publish-``, so it never equals this.
_KEEPER_LOCK = ".lock"
_HEX32 = re.compile(r"[0-9a-f]{32}")


class Syscalls:
    """Every operating-system call of the procedure, and nothing else."""

    def geteuid(self) -> int:
        return os.geteuid()

    def open(self, name: str, flags: int, mode: int = 0o600, *, dir_fd: int | None = None) -> int:
        return os.open(name, flags, mode, dir_fd=dir_fd)

    def stat(self, name: str, *, dir_fd: int) -> os.stat_result:
        return os.stat(name, dir_fd=dir_fd, follow_symlinks=False)

    def fstat(self, fd: int) -> os.stat_result:
        return os.fstat(fd)

    def read(self, fd: int, size: int) -> bytes:
        return os.read(fd, size)

    def write(self, fd: int, data: bytes) -> int:
        return os.write(fd, data)

    def fchown(self, fd: int, uid: int, gid: int) -> None:
        os.fchown(fd, uid, gid)

    def fchmod(self, fd: int, mode: int) -> None:
        os.fchmod(fd, mode)

    def fsync(self, fd: int) -> None:
        os.fsync(fd)

    def flock(self, fd: int, operation: int) -> None:
        fcntl.flock(fd, operation)

    def rename_noreplace(self, dir_fd: int, source: str, target: str) -> None:
        """``renameat2(RENAME_NOREPLACE)`` inside one directory."""
        renameat2 = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
        if renameat2 is None:
            raise OSError(errno.ENOSYS, "renameat2 is unavailable")
        if renameat2(
            dir_fd, os.fsencode(source), dir_fd, os.fsencode(target), _RENAME_NOREPLACE
        ) != 0:
            number = ctypes.get_errno()
            raise OSError(number, os.strerror(number))

    def unlink(self, name: str, *, dir_fd: int) -> None:
        os.unlink(name, dir_fd=dir_fd)

    def close(self, fd: int) -> None:
        os.close(fd)


class _PublicationError(Exception):
    """``reason`` is a fixed code, ``stage`` the step, ``error`` an errno name and
    ``problems`` the judgement's codes. None carries a path or content."""

    def __init__(
        self, reason: str, *, stage: str, error: str = "", problems: tuple[str, ...] = (),
        temp_retained: bool = False,
    ) -> None:
        self.reason = reason
        self.stage = stage
        self.error = error
        self.problems = problems
        self.temp_retained = temp_retained
        super().__init__(f"{reason} at {stage}")


class PublicationRefused(_PublicationError):
    """This invocation made no public marker."""


class RecoveryRequired(_PublicationError):
    """**Terminal.** A public marker may exist. It is left exactly as it is."""


class _Stop(Exception):
    def __init__(self, reason: str, problems: tuple[str, ...] = ()) -> None:
        self.reason = reason
        self.problems = problems
        super().__init__(reason)


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise _Stop(reason)


@dataclass(frozen=True, slots=True, kw_only=True)
class PublicationPolicy:
    """Everything undecided, supplied. No field has a default."""

    #: Absolute and normalized. Holds the lock, the candidate and the marker.
    directory: str
    lock_name: str
    candidate_name: str
    marker_name: str
    #: Of the directory and the three files.
    owner_uid: int
    owner_gid: int
    directory_mode: int
    #: Of the candidate and the marker.
    file_mode: int
    lock_mode: int
    ancestor_uids: frozenset[int]
    #: Absolute paths of ancestors allowed to be group/world-writable if sticky.
    sticky_ancestors: frozenset[str]
    #: Effective uids that may publish.
    writer_uids: frozenset[int]
    #: ``(identity, role)`` pairs.
    attestors: frozenset[tuple[str, str]]
    confirmers: frozenset[tuple[str, str]]
    #: **Not enforced.**
    retention: timedelta

    def __post_init__(self) -> None:
        def uid(value: object) -> bool:
            return type(value) is int and 0 <= value < 2**32 - 1

        def uids(value: object) -> bool:
            return type(value) is frozenset and all(uid(one) for one in value)

        def mode(value: object) -> bool:
            # Readable by the owner; no special bit, no group or world write.
            return type(value) is int and 0 <= value <= 0o755 and bool(value & 0o400) \
                and not value & 0o022

        def identities(value: object) -> bool:
            return type(value) is frozenset and bool(value) and all(
                type(one) is tuple and len(one) == 2
                and all(type(part) is str and part for part in one)
                for one in value
            )

        names = (self.lock_name, self.candidate_name, self.marker_name)
        path = self.directory
        if not (
            type(path) is str and path.startswith("/") and "\0" not in path
            and all(part not in ("", ".", "..") for part in path[1:].split("/"))
            and all(type(name) is str for name in names)
            and (self.lock_name == _KEEPER_LOCK or _LEAF.fullmatch(self.lock_name))
            and all(_LEAF.fullmatch(name) for name in names[1:])
            and len(set(names)) == 3
            and uid(self.owner_uid) and uid(self.owner_gid)
            and mode(self.directory_mode) and self.directory_mode & 0o700 == 0o700
            and mode(self.file_mode) and mode(self.lock_mode)
            and uids(self.ancestor_uids)
            and type(self.sticky_ancestors) is frozenset
            and all(type(p) is str and p.startswith("/") for p in self.sticky_ancestors)
            and uids(self.writer_uids) and bool(self.writer_uids)
            and identities(self.attestors) and identities(self.confirmers)
            and type(self.retention) is timedelta and self.retention > timedelta(0)
        ):
            raise PublicationRefused("policy", stage="policy")


@dataclass(frozen=True, slots=True, kw_only=True)
class PublicationRequest:
    """The judgement's inputs that exist before the confirmation. Their forms are
    those of ``activation_problems``, which checks them."""

    pre_issue: object
    pre_issue_evidence: object
    activation_id: str
    host: object
    attestor: object
    confirmer: object
    mount_residual: object
    mounts: object
    attempt: object


@dataclass(frozen=True, slots=True, kw_only=True)
class Confirmation:
    """What ``confirm`` returns. **It claims nothing.**"""

    marker: bytes
    evidence: tuple


@dataclass(frozen=True, slots=True, kw_only=True)
class PublicationCompleted:
    """What was published and read back. It is not evidence about any host."""

    marker_sha256: str
    marker_size: int
    candidate_sha256: str
    candidate_read_utc: datetime
    observed_to_utc: datetime
    #: The clock reading after the verification, not the instant of the rename.
    verified_utc: datetime


def _binding(info: os.stat_result) -> tuple[int, ...]:
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)


def _metadata(info: os.stat_result) -> tuple[int, ...]:
    return (*_binding(info), info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _identity(info: os.stat_result) -> tuple[int, int]:
    return (info.st_dev, info.st_ino)


class _Session:
    """The shared filesystem mechanics: the no-follow directory walk, the lock, the
    protected-file read and the clocks. **One invocation; used once.** The
    publisher and the unwired recovery reader (``rp11_marker_recovery``) both build
    on it, so the reader walks, locks and reads exactly as the publisher does."""

    def __init__(
        self, policy: PublicationPolicy, clock: Callable, monotonic: Callable,
        syscalls: Syscalls,
    ) -> None:
        self._policy = policy
        self._clock = clock
        self._monotonic = monotonic
        self._sys = syscalls
        self._stage = "request"
        #: Every descriptor still open. The lock's is closed last.
        self._fds: list[int] = []
        self._lock_fd: int | None = None
        self._chain: list[tuple[str, int, tuple[int, ...]]] = []
        self._first: tuple[datetime, float] | None = None
        self._last: tuple[datetime, float] | None = None

    def _close_all(self) -> bool:
        """One ``close`` each, never retried; the lock's last."""
        ordered = sorted(self._fds, key=lambda fd: fd == self._lock_fd)
        clean = True
        for fd in ordered:
            try:
                self._close(fd)
            except BaseException:
                clean = False
        return clean

    # --- descriptors, directory and files ------------------------------------------

    def _open(self, name: str, flags: int, mode: int = 0o600, *, dir_fd: int | None) -> int:
        fd = self._sys.open(name, flags, mode, dir_fd=dir_fd)
        self._fds.append(fd)
        return fd

    def _close(self, fd: int) -> None:
        self._fds.remove(fd)
        self._sys.close(fd)

    @property
    def _directory(self) -> int:
        return self._chain[-1][1]

    def _stat(self, name: str) -> os.stat_result:
        return self._sys.stat(name, dir_fd=self._directory)

    def _open_directory(self) -> None:
        policy = self._policy
        names = policy.directory[1:].split("/")
        fd = self._open("/", _DIR_FLAGS, dir_fd=None)
        self._admit("/", "/", fd, self._sys.fstat(fd), last=False)
        path = ""
        for index, name in enumerate(names):
            path = f"{path}/{name}"
            parent = fd
            entry = self._sys.stat(name, dir_fd=parent)
            _require(not stat.S_ISLNK(entry.st_mode), "directory-symlink")
            _require(stat.S_ISDIR(entry.st_mode), "directory-type")
            fd = self._open(name, _DIR_FLAGS, dir_fd=parent)
            opened = self._sys.fstat(fd)
            _require(_binding(opened) == _binding(entry), "directory-changed")
            self._admit(name, path, fd, opened, last=index == len(names) - 1)

    def _admit(
        self, name: str, path: str, fd: int, info: os.stat_result, *, last: bool
    ) -> None:
        policy = self._policy
        mode = stat.S_IMODE(info.st_mode)
        _require(stat.S_ISDIR(info.st_mode), "directory-type")
        if last:
            _require(
                (info.st_uid, info.st_gid) == (policy.owner_uid, policy.owner_gid),
                "directory-owner",
            )
            _require(mode == policy.directory_mode, "directory-mode")
        else:
            _require(info.st_uid in policy.ancestor_uids, "directory-owner")
            _require(
                not mode & 0o022
                or (path in policy.sticky_ancestors and bool(mode & stat.S_ISVTX)),
                "directory-mode",
            )
        self._chain.append((name, fd, _binding(info)))

    def _check_directory(self) -> None:
        for index, (name, fd, expected) in enumerate(self._chain):
            _require(_binding(self._sys.fstat(fd)) == expected, "directory-changed")
            if index:
                entry = self._sys.stat(name, dir_fd=self._chain[index - 1][1])
                _require(_binding(entry) == expected, "directory-changed")

    def _require_file(self, info: os.stat_result, mode: int, what: str) -> None:
        policy = self._policy
        _require(not stat.S_ISLNK(info.st_mode), f"{what}-symlink")
        _require(stat.S_ISREG(info.st_mode), f"{what}-type")
        _require(
            (info.st_uid, info.st_gid) == (policy.owner_uid, policy.owner_gid), f"{what}-owner"
        )
        _require(stat.S_IMODE(info.st_mode) == mode, f"{what}-mode")
        _require(info.st_nlink == 1, f"{what}-links")

    def _entry(self, name: str, what: str) -> os.stat_result:
        try:
            return self._stat(name)
        except FileNotFoundError:
            raise _Stop(f"{what}-missing") from None

    def _read_file(self, name: str, cap: int, what: str) -> tuple[bytes, tuple[int, ...]]:
        """The bytes and metadata of one protected file, stable across the read."""
        entry = self._entry(name, what)
        # Before any open: opening a FIFO or device is not a read.
        self._require_file(entry, self._policy.file_mode, what)
        fd = self._open(name, _FILE_FLAGS, dir_fd=self._directory)
        opened = self._sys.fstat(fd)
        before = _metadata(opened)
        _require(before == _metadata(entry), f"{what}-changed")
        _require(0 < opened.st_size <= cap, f"{what}-size")
        data = b""
        while len(data) <= opened.st_size:
            chunk = self._sys.read(fd, opened.st_size + 1 - len(data))
            if not chunk:
                break
            data += chunk
        _require(len(data) == opened.st_size, f"{what}-changed")
        _require(_metadata(self._sys.fstat(fd)) == before, f"{what}-changed")
        _require(_metadata(self._entry(name, what)) == before, f"{what}-changed")
        self._close(fd)
        return data, before

    def _take_lock(self) -> tuple[int, ...]:
        name = self._policy.lock_name
        entry = self._entry(name, "lock")
        self._require_file(entry, self._policy.lock_mode, "lock")
        _require(entry.st_size == 0, "lock-size")
        fd = self._open(name, _FILE_FLAGS, dir_fd=self._directory)
        self._lock_fd = fd
        _require(_metadata(self._sys.fstat(fd)) == _metadata(entry), "lock-changed")
        try:
            self._sys.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise _Stop("lock-contended") from None
        _require(_metadata(self._entry(name, "lock")) == _metadata(entry), "lock-changed")
        return _metadata(entry)

    def _check_lock(self, expected: tuple[int, ...]) -> None:
        _require(
            _metadata(self._entry(self._policy.lock_name, "lock")) == expected, "lock-changed"
        )

    def _require_listed(self, request: object) -> None:
        """The request's attestor and confirmer are listed by the policy."""
        policy = self._policy
        for who, allowed, what in (
            (getattr(request, "attestor", None), policy.attestors, "attestor"),
            (getattr(request, "confirmer", None), policy.confirmers, "confirmer"),
        ):
            pair = (getattr(who, "identity", None), getattr(who, "role", None))
            _require(
                all(type(part) is str for part in pair) and pair in allowed,
                f"{what}-unauthorized",
            )

    def _now(self) -> datetime:
        """One reading of both clocks, consistent with every earlier one."""
        try:
            wall, mono = self._clock(), self._monotonic()
            _require(
                type(wall) is datetime and wall.utcoffset() == timedelta(0)
                and type(mono) in (int, float) and math.isfinite(mono),
                "clock-anomaly",
            )
            if self._first is None:
                self._first = self._last = (wall, mono)
            _require(wall >= self._last[0] and mono >= self._last[1], "clock-anomaly")
            drift = (wall - self._first[0]) - timedelta(seconds=mono - self._first[1])
            _require(abs(drift) <= CLOCK_TOLERANCE, "clock-anomaly")
        except _Stop:
            raise
        except Exception:
            raise _Stop("clock-anomaly") from None
        self._last = (wall, mono)
        return wall


class _Publication(_Session):
    """One invocation. Used once."""

    def __init__(
        self, policy: PublicationPolicy, request: PublicationRequest,
        confirm: Callable, clock: Callable, monotonic: Callable, nonce: Callable,
        syscalls: Syscalls,
    ) -> None:
        super().__init__(policy, clock, monotonic, syscalls)
        self._request = request
        self._confirm = confirm
        self._nonce = nonce
        self._temp_name: str | None = None
        self._temp_fd: int | None = None
        #: Set before the rename is called, and after it returned.
        self._rename_attempted = False
        self._renamed = False

    # --- two private hooks, no-ops here ---------------------------------------------

    def _on_locked(self, temp_nonce: str) -> None:
        """Called once, with the lock held and the marker name absent, with the
        checked nonce of the temporary name. Does nothing;
        ``publish_activation_marker`` never overrides it."""

    def _on_judged(self, read_back, confirmation, observed_to) -> None:
        """Called once, after the first judgement and the parse of the observation
        end. Does nothing; ``publish_activation_marker`` never overrides it."""

    # --- the two endings ----------------------------------------------------------

    def run(self) -> PublicationCompleted:
        try:
            result = self._publish()
            self._stage = "unlock"
            _require(self._close_all(), "close-failed")
            return result
        except BaseException as exc:
            self._fail(exc)

    def _fail(self, exc: BaseException):
        if isinstance(exc, _Stop):
            reason, error, problems = exc.reason, "", exc.problems
        elif isinstance(exc, OSError):
            reason, problems = "syscall-failed", ()
            error = errno.errorcode.get(exc.errno, "unknown")
            if isinstance(exc, InterruptedError):
                reason = "interrupted"
        else:
            reason = "unexpected" if isinstance(exc, Exception) else "interrupted"
            error, problems = "", ()
        # Decided from what the directory shows, never from the exception.
        published = self._renamed or (self._rename_attempted and not self._provably_private())
        retained = False
        if not published:
            if self._rename_attempted and error == "EEXIST":
                reason = "marker-exists"
            retained = self._remove_own_temp()
        self._close_all()
        kind = RecoveryRequired if published else PublicationRefused
        raise kind(
            reason, stage=self._stage, error=error, problems=problems, temp_retained=retained
        ) from exc

    def _provably_private(self) -> bool:
        """Our inode is still at the temporary name and not at the public one."""
        try:
            own = _identity(self._sys.fstat(self._temp_fd))
            if _identity(self._stat(self._temp_name)) != own:
                return False
            try:
                public = _identity(self._stat(self._policy.marker_name))
            except FileNotFoundError:
                return True
            return public != own
        except BaseException:
            return False

    def _remove_own_temp(self) -> bool:
        """Remove the temporary name only if it holds the inode this invocation
        created. Returns whether a temporary file may be left."""
        if self._temp_name is None:
            return False
        if self._temp_fd is None:
            return True  # Creation did not report back: nothing proves whose it is.
        try:
            own = _identity(self._sys.fstat(self._temp_fd))
            try:
                named = self._stat(self._temp_name)
            except FileNotFoundError:
                return False
            if _identity(named) != own:
                return True
            self._sys.unlink(self._temp_name, dir_fd=self._directory)
            return False
        except BaseException:
            return True

    def _require_no_marker(self) -> None:
        try:
            self._stat(self._policy.marker_name)
        except FileNotFoundError:
            return
        raise _Stop("marker-exists")

    # --- time and judgement ---------------------------------------------------------

    def _judge(self, confirmation: Confirmation, read_back, now: datetime) -> None:
        request = self._request
        problems = _marker.activation_problems(
            confirmation.marker,
            candidate=read_back.raw,
            candidate_read_back=read_back,
            evidence=confirmation.evidence,
            pre_issue=request.pre_issue,
            pre_issue_evidence=request.pre_issue_evidence,
            activation_id=request.activation_id,
            host=request.host,
            attestor=request.attestor,
            confirmer=request.confirmer,
            mount_residual=request.mount_residual,
            mounts=request.mounts,
            attempt=request.attempt,
            now=now,
        )
        if problems != ():
            raise _Stop("judgement-refused", tuple(problems))

    def _judge_in_time(self, confirmation: Confirmation, read_back, observed_to) -> datetime:
        now = self._now()
        self._judge(confirmation, read_back, now)
        _require(now - observed_to <= MAX_OBSERVATION_TO_PUBLICATION, "deadline-exceeded")
        return now

    # --- the procedure ----------------------------------------------------------------

    def _require_identities(self) -> str:
        """The attempt id, once the writer, attestor and confirmer are listed."""
        policy, request = self._policy, self._request
        _require(self._sys.geteuid() in policy.writer_uids, "writer-unauthorized")
        self._require_listed(request)
        attempt_id = getattr(request.attempt, "attempt_id", None)
        _require(type(attempt_id) is str and _HEX32.fullmatch(attempt_id) is not None, "request")
        return attempt_id

    def _publish(self) -> PublicationCompleted:
        policy = self._policy
        attempt_id = self._require_identities()
        nonce = self._nonce()
        _require(type(nonce) is str and _HEX32.fullmatch(nonce) is not None, "nonce")

        self._stage = "directory"
        self._open_directory()
        self._stage = "lock"
        lock = self._take_lock()
        self._require_no_marker()
        self._on_locked(nonce)

        self._stage = "candidate"
        candidate, candidate_metadata = self._read_file(
            policy.candidate_name, _marker.MAX_CANDIDATE, "candidate"
        )
        read_back = _marker.CandidateReadBack(raw=candidate, read_utc=self._now())

        self._stage = "confirmation"
        try:
            confirmation = self._confirm(read_back)
        except Exception as exc:
            raise _Stop("confirmation-failed") from exc
        _require(
            type(confirmation) is Confirmation and type(confirmation.marker) is bytes,
            "confirmation-malformed",
        )

        self._stage = "judgement"
        self._judge(confirmation, read_back, self._now())
        marker = confirmation.marker
        # The judgement passed, so these are canonical bytes of a marker.
        document = _marker._parse(marker, _marker._marker_form)
        _require(document is not None and len(marker) <= _MAX_MARKER, "confirmation-malformed")
        observed_to = _marker._instant(document["observed_to_utc"])
        self._on_judged(read_back, confirmation, observed_to)

        self._stage = "temporary"
        name = f".{policy.marker_name}.publish-{attempt_id}-{nonce}"
        # Named before the call, so an interruption inside it is reported.
        self._temp_name = name
        try:
            self._temp_fd = self._open(name, _NEW_FLAGS, 0o600, dir_fd=self._directory)
        except FileExistsError:
            self._temp_name = None  # Whatever is there is not ours.
            raise
        written = self._sys.write(self._temp_fd, marker)
        _require(type(written) is int and written == len(marker), "short-write")
        self._sys.fchown(self._temp_fd, policy.owner_uid, policy.owner_gid)
        self._sys.fchmod(self._temp_fd, policy.file_mode)
        made = self._sys.fstat(self._temp_fd)
        self._require_file(made, policy.file_mode, "temporary")
        _require(made.st_size == len(marker), "temporary-size")
        self._sys.fsync(self._temp_fd)

        self._stage = "recheck"
        self._check_directory()
        self._check_lock(lock)
        _require(
            self._read_file(policy.candidate_name, _marker.MAX_CANDIDATE, "candidate")
            == (candidate, candidate_metadata),
            "candidate-changed",
        )
        data, metadata = self._read_file(name, _MAX_MARKER, "temporary")
        _require(
            data == marker and metadata[:2] == _identity(self._sys.fstat(self._temp_fd)),
            "temporary-changed",
        )
        self._require_no_marker()
        # Keep this last before the rename.
        self._judge_in_time(confirmation, read_back, observed_to)

        self._stage = "publish"
        self._rename_attempted = True
        self._sys.rename_noreplace(self._directory, name, policy.marker_name)
        self._renamed = True

        self._stage = "directory-sync"
        self._sys.fsync(self._directory)

        self._stage = "read-back"
        data, metadata = self._read_file(policy.marker_name, _MAX_MARKER, "marker")
        _require(
            data == marker and metadata[:2] == _identity(self._sys.fstat(self._temp_fd)),
            "marker-changed",
        )
        self._check_directory()
        self._check_lock(lock)
        _require(
            self._read_file(policy.candidate_name, _marker.MAX_CANDIDATE, "candidate")
            == (candidate, candidate_metadata),
            "candidate-changed",
        )
        verified = self._judge_in_time(confirmation, read_back, observed_to)
        return PublicationCompleted(
            marker_sha256=hashlib.sha256(marker).hexdigest(),
            marker_size=len(marker),
            candidate_sha256=hashlib.sha256(candidate).hexdigest(),
            candidate_read_utc=read_back.read_utc,
            observed_to_utc=observed_to,
            verified_utc=verified,
        )


def publish_activation_marker(
    policy: PublicationPolicy,
    request: PublicationRequest,
    confirm: Callable[[object], Confirmation],
    *,
    clock: Callable[[], datetime],
    monotonic: Callable[[], float],
    nonce: Callable[[], str],
    syscalls: Syscalls,
) -> PublicationCompleted:
    """Publish the marker ``confirm`` returns for the candidate read here, or raise
    ``PublicationRefused`` or ``RecoveryRequired``. **No argument has a default.**
    ``monotonic`` is in seconds, ``nonce`` returns 32 new random hex digits."""
    if type(policy) is not PublicationPolicy or type(request) is not PublicationRequest:
        raise PublicationRefused("request", stage="request")
    return _Publication(
        policy, request, confirm, clock, monotonic, nonce, syscalls
    ).run()


__all__ = [
    "CLOCK_TOLERANCE",
    "MAX_OBSERVATION_TO_PUBLICATION",
    "Confirmation",
    "PublicationCompleted",
    "PublicationPolicy",
    "PublicationRefused",
    "PublicationRequest",
    "RecoveryRequired",
    "Syscalls",
    "publish_activation_marker",
]
