"""RP-11 Pass A: reconcile the activation marker under the keeper lock.

**Review precursor. Not wired, not covered, not authority.** Nothing imports this
module. It has no command line, caller or startup hook. It has run only against
fakes and temporary synthetic directories: no real candidate, marker, evidence or
keeper directory exists. It removes no refusal: ``mount-residual-host-unattested``
stays, the current startup and the current approval adapter are unchanged, and
nothing here reads either.

Owner decisions, 2026-12-01
    1. The lock is the keeper's **issue and revocation lock**. This module and the
       publisher (``rp11_marker_publication``) take that one pre-existing lock; no
       second lock and no lock order exists.
    2. A future startup or recovery path takes that lock and revalidates candidate
       and marker in full. This is that contract, as a precursor.
    3. A valid marker is accepted only after the directory is synced and the same
       bytes and metadata are read again, **including after a publication that
       ended in** ``RecoveryRequired`` **or was interrupted**.
    4. Invalid, expired or mismatched state is a ``ManualRecoveryRequired``. It is
       **never deleted, quarantined or replaced** here or by this contract.
    5. The short gap between the publisher's last check and its rename is accepted
       under the trusted-writer model.

The procedure (``reconcile_activation_marker``)
    1. Check the request and the listed attestor and confirmer. The reader's own
       uid is **not** checked: reading needs no authority, and who may reconcile
       is undecided.
    2. Open the directory from ``/`` one component at a time, following no link,
       exactly as the publisher does (shared code).
    3. Open the existing lock file and take ``LOCK_EX`` without blocking.
       Contention is not "inactive": it is reported as manual recovery.
    4. Look at the marker name. **Absent: the result is** ``MarkerInactive``
       **after the directory, the lock and the absence are checked once more.** A
       missing marker is never adopted.
    5. Present: read the marker and the candidate (bounded, regular, one link,
       policy owner and mode, stable across the read), take both clocks, and judge
       with ``activation_problems``. Any problem, including expiry, is manual
       recovery.
    6. ``fsync`` the directory, read both again, require identical bytes and
       metadata, check directory and lock again, take the clocks again and judge
       again.
    7. Close everything, the lock last. A failed close is manual recovery.

What the result means
    ``MarkerAdopted``: at ``verified_utc`` the candidate and the marker were
    consistent with every stated input, unexpired, synced and read twice. **It is
    a point-in-time statement, not a lease.** The lock is released on return. Trust
    ends at ``candidate_expires_utc`` and never extends past a later revocation.
    ``MarkerInactive``: no marker was there. ``ManualRecoveryRequired``: stop.
    ``reason`` is a fixed code, ``stage`` the step, ``error`` an errno name and
    ``problems`` the judgement's codes; none carries a path or content. **No other
    escape exists**: every exception, ``KeyboardInterrupt`` and ``SystemExit``
    included, is returned as manual recovery with reason ``interrupted`` or
    ``unexpected``, so a caller that sees no result must treat it the same.

Read-only
    The module reaches the system through a facade that has ``open``, ``stat``,
    ``fstat``, ``read``, ``flock``, ``fsync`` and ``close`` only, and refuses any
    ``open`` that could create, write, truncate or append. It cannot unlink,
    rename, chmod, chown, write or quarantine. The ``fsync`` of the directory is
    the one durable act, and it changes no byte.

The lock contract for a future ordinary reader (not this reconciliation)
    A startup that only reads **holds at least** ``LOCK_SH`` from before it reads
    the candidate or marker until its last use of what it read, and judges with
    this module's rules. Reconciliation, as here, holds ``LOCK_EX``. Both are
    non-blocking and the lock is advisory. No ordinary reader exists, and none is
    written here.

Residuals, stated and not closed
    * The publisher's observation-to-publication deadline is **not** re-judged.
      The marker states no publication instant. A marker that a late publication
      left public is adopted if it is otherwise valid and unexpired; the bound is
      the candidate's own lifetime.
    * The candidate read-back instant is the marker's own statement. It is
      compared with the attempt and the candidate, and is not measured.
    * The confirmation evidence is a required argument. Nothing stores it.
    * The final-check-to-rename gap of the publisher is accepted (owner, decision
      5), under the trusted-writer model. Root and the directory owner can ignore
      the lock and change a name between this module's check and its next call.
    * Storage, location, writer, retention, who may reconcile, authorized
      identities, semantic candidate review and owner-approval binding stay
      undecided. A leftover temporary file is neither read nor removed.
    * ``fsync`` is trusted to mean durable. ACLs, mounts, capabilities and security
      modules are not inspected.
"""

from __future__ import annotations

import errno
import fcntl
import hashlib
import os
from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from . import rp11_activation_marker as _marker
from .rp11_marker_publication import (
    _MAX_MARKER,
    PublicationPolicy,
    Syscalls,
    _Session,
    _Stop,
)

_FORBIDDEN_OPEN = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_TRUNC | os.O_APPEND
#: ``O_TMPFILE`` contains ``O_DIRECTORY``, so it is matched as the whole value.
_TMPFILE = getattr(os, "O_TMPFILE", None)


class _ReadOnlyCalls:
    """The only calls the reconciliation can make. It cannot change a name or byte."""

    def __init__(self, syscalls: Syscalls) -> None:
        self._real = syscalls

    def open(self, name: str, flags: int, mode: int = 0o600, *, dir_fd: int | None = None) -> int:
        if flags & _FORBIDDEN_OPEN or (_TMPFILE is not None and flags & _TMPFILE == _TMPFILE):
            raise ValueError("a read-only reconciliation opened for writing")
        return self._real.open(name, flags, mode, dir_fd=dir_fd)

    def stat(self, name: str, *, dir_fd: int) -> os.stat_result:
        return self._real.stat(name, dir_fd=dir_fd)

    def fstat(self, fd: int) -> os.stat_result:
        return self._real.fstat(fd)

    def read(self, fd: int, size: int) -> bytes:
        return self._real.read(fd, size)

    def flock(self, fd: int, operation: int) -> None:
        if operation != fcntl.LOCK_EX | fcntl.LOCK_NB:
            raise ValueError("reconciliation takes the exclusive lock, without blocking")
        self._real.flock(fd, operation)

    def fsync(self, fd: int) -> None:
        self._real.fsync(fd)

    def close(self, fd: int) -> None:
        self._real.close(fd)


@dataclass(frozen=True, slots=True, kw_only=True)
class ReconciliationRequest:
    """The activation contract's inputs. **No field has a default.** ``evidence`` is
    the confirmation's, the one input the publisher received from ``confirm``."""

    pre_issue: object
    pre_issue_evidence: object
    activation_id: str
    host: object
    attestor: object
    confirmer: object
    mount_residual: object
    mounts: object
    attempt: object
    evidence: object


@dataclass(frozen=True, slots=True, kw_only=True)
class MarkerAdopted:
    """Valid, synced and read twice at ``verified_utc``. Not a lease; not evidence
    about any host."""

    marker_sha256: str
    marker_size: int
    candidate_sha256: str
    candidate_expires_utc: datetime
    verified_utc: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class MarkerInactive:
    """No marker was at the marker name. Nothing is activated."""

    checked_utc: datetime
    reason: str = "marker-absent"


@dataclass(frozen=True, slots=True, kw_only=True)
class ManualRecoveryRequired:
    """Stop. Candidate and marker are left exactly as they are."""

    reason: str
    stage: str
    error: str = ""
    problems: tuple[str, ...] = ()


ReconciliationResult = MarkerAdopted | MarkerInactive | ManualRecoveryRequired


class _Reconciliation(_Session):
    """One invocation. Used once."""

    def __init__(
        self, policy: PublicationPolicy, request: ReconciliationRequest,
        clock: Callable, monotonic: Callable, syscalls: Syscalls,
    ) -> None:
        super().__init__(policy, clock, monotonic, _ReadOnlyCalls(syscalls))
        self._request = request

    def run(self) -> ReconciliationResult:
        try:
            result = self._reconcile()
            self._stage = "unlock"
            if not self._close_all():
                return self._manual("close-failed")
            return result
        except BaseException as exc:  # noqa: BLE001 - every escape fails closed
            return self._fail(exc)

    def _manual(self, reason: str, **fields) -> ManualRecoveryRequired:
        return ManualRecoveryRequired(reason=reason, stage=self._stage, **fields)

    def _fail(self, exc: BaseException) -> ManualRecoveryRequired:
        if isinstance(exc, _Stop):
            fields = {"problems": exc.problems}
            reason = exc.reason
        elif isinstance(exc, OSError):
            reason = "interrupted" if isinstance(exc, InterruptedError) else "syscall-failed"
            fields = {"error": errno.errorcode.get(exc.errno, "unknown")}
        else:
            reason = "unexpected" if isinstance(exc, Exception) else "interrupted"
            fields = {}
        result = self._manual(reason, **fields)
        self._close_all()
        return result

    def _judge(self, marker: bytes, candidate: bytes, now: datetime) -> None:
        request = self._request
        document = _marker._parse(marker, _marker._marker_form)
        # An unreadable marker is judged as stated, and refuses there.
        stated = _marker._instant(document["candidate_read_back_utc"]) if document else None
        problems = _marker.activation_problems(
            marker,
            candidate=candidate,
            candidate_read_back=_marker.CandidateReadBack(raw=candidate, read_utc=stated or now),
            evidence=request.evidence,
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
            expired = problems == ("activation-candidate-expired",)
            raise _Stop("expired" if expired else "judgement-refused", tuple(problems))

    def _marker_present(self) -> bool:
        try:
            self._stat(self._policy.marker_name)
        except FileNotFoundError:
            return False
        return True

    def _reconcile(self) -> ReconciliationResult:
        policy = self._policy
        self._require_listed(self._request)

        self._stage = "directory"
        self._open_directory()
        self._stage = "lock"
        lock = self._take_lock()

        self._stage = "marker"
        if not self._marker_present():
            checked = self._now()
            self._check_directory()
            self._check_lock(lock)
            if self._marker_present():
                raise _Stop("marker-appeared")
            return MarkerInactive(checked_utc=checked)

        marker, marker_metadata = self._read_file(policy.marker_name, _MAX_MARKER, "marker")
        self._stage = "candidate"
        candidate, candidate_metadata = self._read_file(
            policy.candidate_name, _marker.MAX_CANDIDATE, "candidate"
        )
        self._stage = "judgement"
        self._judge(marker, candidate, self._now())

        self._stage = "directory-sync"
        self._sys.fsync(self._directory)

        self._stage = "reread"
        self._check_directory()
        self._check_lock(lock)
        _require_same(
            self._read_file(policy.marker_name, _MAX_MARKER, "marker"),
            (marker, marker_metadata), "marker-changed",
        )
        _require_same(
            self._read_file(policy.candidate_name, _marker.MAX_CANDIDATE, "candidate"),
            (candidate, candidate_metadata), "candidate-changed",
        )
        self._stage = "rejudgement"
        verified = self._now()
        self._judge(marker, candidate, verified)
        # The judgement passed, so these are the canonical bytes of a candidate.
        document = _marker._parse(candidate, _marker._candidate_form)
        expires = _marker._second(document["expires_utc"]) if document else None
        if expires is None:
            raise _Stop("candidate-malformed")
        return MarkerAdopted(
            marker_sha256=hashlib.sha256(marker).hexdigest(),
            marker_size=len(marker),
            candidate_sha256=hashlib.sha256(candidate).hexdigest(),
            candidate_expires_utc=expires,
            verified_utc=verified,
        )


def _require_same(read: tuple[bytes, tuple[int, ...]], first: tuple[bytes, tuple[int, ...]],
                  reason: str) -> None:
    if read != first:
        raise _Stop(reason)


def reconcile_activation_marker(
    policy: PublicationPolicy,
    request: ReconciliationRequest,
    *,
    clock: Callable[[], datetime],
    monotonic: Callable[[], float],
    syscalls: Syscalls,
) -> ReconciliationResult:
    """Return ``MarkerAdopted``, ``MarkerInactive`` or ``ManualRecoveryRequired``
    for the candidate and marker in the policy's directory, under the keeper lock.
    **Never raises for a state, never changes a file, and no argument has a
    default.** ``monotonic`` is in seconds."""
    if (
        type(policy) is not PublicationPolicy or type(request) is not ReconciliationRequest
        or not isinstance(syscalls, Syscalls)
    ):
        return ManualRecoveryRequired(reason="request", stage="request")
    return _Reconciliation(policy, request, clock, monotonic, syscalls).run()


__all__ = [
    "ManualRecoveryRequired",
    "MarkerAdopted",
    "MarkerInactive",
    "ReconciliationRequest",
    "ReconciliationResult",
    "reconcile_activation_marker",
]
