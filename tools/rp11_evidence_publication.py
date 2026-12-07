"""RP-11 Pass A: publish the activation marker under one keeper lock, with the 17-file
evidence set named first. The composition of reviewed parts, and nothing else.

**Review precursor. Not wired, not covered, not authority.** Nothing imports this
module. It has no command line, caller or startup hook, and it has run only against
fakes and temporary synthetic trees: no real keeper, evidence root, set, approval,
candidate, marker, identity or host is created or read by it or by its tests. It
removes no refusal and none of the evidence set blockers of ``rp11_evidence_set``:
a completed result states them, ``HOST_UNATTESTED`` included.

What it composes (contract: ``docs/review/rp11-held-lock-evidence-publication-contract.md``)
    It is the first and only caller of ``write_evidence_set``, of
    ``review_evidence_set_pre_publication``, of the evidence-root observer and of
    ``publication_policy_values``. It adds no policy, no rule and no byte of its own
    beyond the facts and mount-table encodings, which it proves by round trip against
    the unchanged judge. ``publish_activation_with_evidence`` has no parameter that
    selects a policy, directory, path, name, owner, mode, uid, syscall layer, root or
    relaxation.

One lock, the publisher's
    A private subclass of the publisher's ``_Publication`` takes, checks and releases
    the one keeper lock through the publisher's own methods. Nothing here opens the lock
    file, calls ``flock`` or closes a descriptor of its own: the lock is released when
    its descriptor is closed, last, by the publisher. The publisher gains two private
    no-op hooks and nothing else; ``publish_activation_marker`` never overrides them.

The order, once each, under that lock
    Policy, authority and attempt checks (publisher); lock; marker name absent
    (publisher); the effective uid, the acquisition instant and the acquisition id
    and the first evidence-root judgement (here); candidate read, ``confirm``, judgement
    and the observation end (publisher); assembly of the 17 files; ``approve``; the
    live mount table; judgement of the assembled bytes in memory; the second
    evidence-root judgement; ``write_evidence_set``; the live mount table; the
    reload and judgement of the named set; then the publisher's marker steps and
    ``RENAME_NOREPLACE``. The 30-second window is the publisher's constant. This
    module adds, extends and measures no deadline.

What a caller may conclude
    ``EvidencePublicationCompleted``: this invocation named the set, reloaded and
    judged it, and published and read back the marker. It is storage and publication
    mechanics, not evidence about any host, author or earlier set.
    ``EvidencePublicationRefused``: this invocation made no public marker. A named set,
    a staging directory or a marker temporary file may have been left, and
    ``set_state`` says which. ``EvidencePublicationRecoveryRequired``: terminal. A set
    or a public marker may exist, durable or not, and nothing is deleted, replaced or
    adopted. **Any other escape, or no report at all, must be treated as
    ``EvidencePublicationRecoveryRequired``.**

Stop and retain
    This module has no retry or new-attempt function and calls each collaborator at
    most once. Every ending leaves exactly what exists. Whether, when and from what
    state any further call may follow any ending is an open owner decision this
    module does not answer, and no result, error or message states otherwise.

Not solved
    No owner, attestor or confirmer is authenticated; ``approve`` and ``confirm`` are
    trusted code. ``approve`` is shown digests only; what an owner needs to see is
    undecided. The checks are descriptor-held and repeated, not an atomic snapshot,
    and root and the directory owners can ignore the advisory lock. The two live
    mount-table readings are not tied to the table the load reads. The publisher's
    accepted final-check-to-rename gap stands. A close failure on a failure path is
    detected, never recovered. Recovery is not bound to a named set.
"""

from __future__ import annotations

import dataclasses
import hashlib
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Callable

from application.rp11.canonical import canonical_bytes

from . import rp11_activation_marker as _marker
from . import rp11_evidence_root as _root
from . import rp11_evidence_set as _set
from . import rp11_evidence_set_writer as _writer
from . import rp11_host_attestation_contract as _host
from . import rp11_issuance_observer as _observer
from . import rp11_issuance_policy as _issuance
from . import rp11_marker_publication as _pub
from . import rp11_marker_storage_policy as _policy
from .rp11_marker_storage_policy import PolicyRefused

_HEX32 = re.compile(r"[0-9a-f]{32}")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_CODE = re.compile(r"[a-z][a-z0-9-]{0,63}")
_DETAIL = re.compile(r"[a-z][a-z0-9-]{0,63}@[a-z][a-z0-9-]{0,63}")
_ERRNO = re.compile(r"[A-Z][A-Z0-9]{0,31}")
_STAGING = re.compile(r"\.staging-[0-9a-f]{32}")
_MAX_PROBLEMS = 64
_FILE_COUNT = 17
_LOCK_NAME = ".lock"

# --- the closed vocabularies (contract §7.4) ----------------------------------------------

#: A. Module-generated: 22 reasons and 11 stages.
_OWN_REASONS = frozenset({
    "request", "policy", "writer-unauthorized", "evidence-root-refused",
    "evidence-root-unobserved", "acquisition-refused", "assembly-refused",
    "approval-failed", "approval-malformed", "judgement-refused", "mount-table-unobserved",
    "write-refused", "write-terminal", "write-untyped", "review-failed", "review-problems",
    "review-mismatch", "hook-reentered", "orchestration-inconsistent", "untyped-escape",
    "unexpected", "interrupted",
})
_OWN_STAGES = frozenset({
    "request", "gate-1", "acquisition", "assembly", "approval", "memory-judgement",
    "gate-2", "mount-table", "write", "review", "unreported",
})
#: B. The publisher's own, every one its current source can report (drift-tested).
_PUBLISHER_REASONS = frozenset({
    "request", "writer-unauthorized", "attestor-unauthorized", "confirmer-unauthorized",
    "nonce", "clock-anomaly", "confirmation-failed", "confirmation-malformed",
    "judgement-refused", "short-write", "deadline-exceeded", "close-failed", "marker-exists",
    "lock-contended", "syscall-failed", "interrupted", "unexpected",
    "directory-symlink", "directory-type", "directory-changed", "directory-owner",
    "directory-mode",
}) | frozenset(
    f"{what}-{aspect}"
    for what in ("lock", "candidate", "temporary", "marker")
    for aspect in ("symlink", "type", "owner", "mode", "links", "missing", "changed", "size")
)
_PUBLISHER_STAGES = frozenset({
    "request", "directory", "lock", "candidate", "confirmation", "judgement", "temporary",
    "recheck", "publish", "directory-sync", "read-back", "unlock",
})
_REASONS = _OWN_REASONS | _PUBLISHER_REASONS
_STAGES = _OWN_STAGES | _PUBLISHER_STAGES

_REFUSED_SETS = frozenset({"none", "staging-retained", "named"})
_TERMINAL_SETS = frozenset({"none", "named", "uncertain"})
_MARKER_STATES = frozenset({"none", "may-exist"})

#: What a plain ``Exception`` from each guarded call is reported as.
_EXCEPTION_CODES = {
    "gate-1": "evidence-root-unobserved", "gate-2": "evidence-root-unobserved",
    "acquisition": "acquisition-refused", "assembly": "assembly-refused",
    "approval": "approval-failed", "mount-table": "mount-table-unobserved",
    "review": "review-failed",
}


def _is_str(value: object, pattern: re.Pattern) -> bool:
    return type(value) is str and pattern.fullmatch(value) is not None


def _is_utc(value: object) -> bool:
    return type(value) is datetime and value.utcoffset() == timedelta(0)


def _is_size(value: object, cap: int) -> bool:
    return type(value) is int and 0 < value <= cap


def _stamp(value: datetime) -> str:
    return value.strftime(_host._INSTANT)


def _codes(problems: object) -> tuple[str, ...]:
    """A judgement's codes, each only if it has the code form, at most 64."""
    if type(problems) is not tuple:
        return ()
    return tuple(
        one if _is_str(one, _CODE) else "invalid-code" for one in problems[:_MAX_PROBLEMS]
    )


# --- the four public types (contract §7.0 to §7.3) ----------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class ApprovalSubject:
    """What the owner is shown to approve: digests and sizes of the exact bytes that
    will be stored. No evidence byte, host, identity, path or mount text."""

    activation_id: str
    attempt_id: str
    attempt_started_utc: datetime
    lock_name: str
    lock_acquisition_id: str
    lock_acquired_utc: datetime
    candidate_sha256: str
    marker_sha256: str
    core_manifest_sha256: str
    candidate_size: int
    marker_size: int
    core_manifest_size: int

    def __post_init__(self) -> None:
        caps = _policy.SET_FILES
        if not (
            _marker._activation(self.activation_id)
            and _is_str(self.attempt_id, _HEX32)
            and _is_utc(self.attempt_started_utc)
            and self.lock_name == _LOCK_NAME
            and _is_str(self.lock_acquisition_id, _HEX32)
            and _is_utc(self.lock_acquired_utc)
            and self.attempt_started_utc <= self.lock_acquired_utc
            and all(
                _is_str(one, _HEX64)
                for one in (self.candidate_sha256, self.marker_sha256, self.core_manifest_sha256)
            )
            and _is_size(self.candidate_size, caps[_policy.CANDIDATE_FILE])
            and _is_size(self.marker_size, caps[_policy.MARKER_FILE])
            and _is_size(self.core_manifest_size, caps[_policy.MANIFEST_NAME])
        ):
            raise PolicyRefused("ApprovalSubject")


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidencePublicationCompleted:
    """The only success. Storage and publication mechanics of one invocation, not
    evidence about any host, author or earlier set."""

    activation_id: str
    attempt_id: str
    directory_name: str
    set_state: str
    file_count: int
    total_bytes: int
    marker_sha256: str
    candidate_sha256: str
    marker_size: int
    candidate_read_utc: datetime
    observed_to_utc: datetime
    reviewed_utc: datetime
    verified_utc: datetime

    def __post_init__(self) -> None:
        window = _pub.MAX_OBSERVATION_TO_PUBLICATION
        valid = (
            _marker._activation(self.activation_id) and _is_str(self.attempt_id, _HEX32)
            and self.set_state == "named" and type(self.file_count) is int
            and self.file_count == _FILE_COUNT and type(self.total_bytes) is int
            and self.total_bytes > 0 and _is_str(self.marker_sha256, _HEX64)
            and _is_str(self.candidate_sha256, _HEX64) and type(self.marker_size) is int
            and self.marker_size > 0
            and all(
                _is_utc(one) for one in (
                    self.candidate_read_utc, self.observed_to_utc, self.reviewed_utc,
                    self.verified_utc,
                )
            )
        )
        if valid:
            valid = (
                self.directory_name == _policy.set_name(self.activation_id, self.attempt_id)
                and self.candidate_read_utc <= self.observed_to_utc <= self.reviewed_utc
                <= self.verified_utc
                and self.reviewed_utc - self.observed_to_utc <= window
                and self.verified_utc - self.observed_to_utc <= window
            )
        if not valid:
            raise PolicyRefused("EvidencePublicationCompleted")

    @property
    def standing_blockers(self) -> tuple[str, ...]:
        """``rp11_evidence_set.BLOCKERS``, whatever the fields hold."""
        return _set.BLOCKERS


_PASSED = frozenset({"__traceback__", "__cause__", "__context__", "__suppress_context__"})


def _property(slot: str) -> property:
    return property(lambda self: getattr(self, slot))


class _EvidencePublicationError(Exception):
    """Common backing of the two errors: fixed codes, a stage and an errno name only.
    Attribute-immutable by ordinary syntax; not a security boundary."""

    __slots__ = (
        "_reason", "_stage", "_error", "_detail", "_problems", "_set_state",
        "_lock_close_failed",
    )

    def __setattr__(self, name: str, value: object) -> None:
        if name in _PASSED:
            Exception.__setattr__(self, name, value)
            return
        raise AttributeError(name)

    def __delattr__(self, name: str) -> None:
        if name in _PASSED:
            Exception.__delattr__(self, name)
            return
        raise AttributeError(name)

    def __reduce__(self):
        raise TypeError("not copyable")

    def _store(self, **values: object) -> None:
        for name, value in values.items():
            object.__setattr__(self, f"_{name}", value)

    reason = _property("_reason")
    stage = _property("_stage")
    error = _property("_error")
    detail = _property("_detail")
    problems = _property("_problems")
    set_state = _property("_set_state")
    lock_close_failed = _property("_lock_close_failed")


def _common_valid(
    reason: object, stage: object, error: object, detail: object, problems: object,
    lock_close_failed: object,
) -> bool:
    return (
        type(reason) is str and reason in _REASONS and type(stage) is str and stage in _STAGES
        and type(error) is str and (error in ("", "unknown") or _ERRNO.fullmatch(error) is not None)
        and type(detail) is str and (detail == "" or _DETAIL.fullmatch(detail) is not None)
        and type(problems) is tuple and len(problems) <= _MAX_PROBLEMS
        and all(_is_str(one, _CODE) for one in problems)
        and type(lock_close_failed) is bool
    )


class EvidencePublicationRefused(_EvidencePublicationError):
    """This invocation made no public marker. A named set, a staging directory or a
    marker temporary file may be left; none is touched."""

    __slots__ = ("_staging_name", "_marker_temp_retained")

    def __init__(
        self, *, reason: str, stage: str, error: str, detail: str, problems: tuple[str, ...],
        set_state: str, staging_name: str, marker_temp_retained: bool, lock_close_failed: bool,
    ) -> None:
        if not (
            _common_valid(reason, stage, error, detail, problems, lock_close_failed)
            and type(set_state) is str and set_state in _REFUSED_SETS
            and type(staging_name) is str
            and (
                staging_name == ""
                or (set_state == "staging-retained" and _STAGING.fullmatch(staging_name))
            )
            and type(marker_temp_retained) is bool
        ):
            raise PolicyRefused("EvidencePublicationRefused")
        Exception.__init__(self, f"{reason} at {stage}")
        self._store(
            reason=reason, stage=stage, error=error, detail=detail, problems=problems,
            set_state=set_state, lock_close_failed=lock_close_failed,
            staging_name=staging_name, marker_temp_retained=marker_temp_retained,
        )

    staging_name = _property("_staging_name")
    marker_temp_retained = _property("_marker_temp_retained")


class EvidencePublicationRecoveryRequired(_EvidencePublicationError):
    """**Terminal.** A named set and a public marker may exist, durable or not. Nothing
    is deleted, replaced, adopted or repeated."""

    __slots__ = ("_marker_state",)

    def __init__(
        self, *, reason: str, stage: str, error: str, detail: str, problems: tuple[str, ...],
        set_state: str, marker_state: str, lock_close_failed: bool,
    ) -> None:
        if not (
            _common_valid(reason, stage, error, detail, problems, lock_close_failed)
            and type(set_state) is str and set_state in _TERMINAL_SETS
            and type(marker_state) is str and marker_state in _MARKER_STATES
            and not (set_state == "none" and marker_state == "may-exist")
        ):
            raise PolicyRefused("EvidencePublicationRecoveryRequired")
        Exception.__init__(self, f"{reason} at {stage}")
        self._store(
            reason=reason, stage=stage, error=error, detail=detail, problems=problems,
            set_state=set_state, lock_close_failed=lock_close_failed, marker_state=marker_state,
        )

    marker_state = _property("_marker_state")


# --- the record, the handoff and the guarded call (contract §5.1) ------------------------


class _Handoff(Exception):
    """Carries nothing. Raised outside every handler so that it has no cause."""


class _Fault(Exception):
    """This module's own validation failure: a fixed code and nothing from any text."""

    def __init__(
        self, code: str, *, error: str = "", detail: str = "", problems: tuple[str, ...] = ()
    ) -> None:
        self.code = code
        self.error = error
        self.detail = detail
        self.problems = problems
        super().__init__(code)


class _Record:
    """Bookkeeping of one invocation. ``writer`` alone says what the set may be."""

    def __init__(self) -> None:
        self.call: str | None = None
        self.writer = "not-called"
        self.writer_report: tuple[str, str, str, bool, str] | None = None
        self.hook_failure: tuple[str, str, str, str, tuple[str, ...]] | None = None
        self.close_failed = False
        self.reviewed = False
        self.locked_entries = 0
        self.judged_entries = 0
        self.euid: int | None = None
        self.acquired: datetime | None = None
        self.acquisition_id: str | None = None
        self.candidate = b""
        self.marker = b""
        self.core: dict[str, bytes] = {}
        self.files: tuple = ()
        self.total = 0
        self.lock: object = None
        self.directory = ""
        self.subject: object = None
        self.mounts: tuple = ()
        self.reviewed_utc: datetime | None = None


def _failure(call: str, exc: BaseException) -> tuple[str, str, str, tuple[str, ...]]:
    """``(code, error, detail, problems)`` of one failure. Nothing of the exception's
    text, type name or traceback is read."""
    if type(exc) is _Fault:
        return exc.code, exc.error, exc.detail, exc.problems
    if isinstance(exc, Exception):
        return _EXCEPTION_CODES.get(call, "unexpected"), "", "", ()
    return "interrupted", "", "", ()


def _mount_bytes(mounts: object) -> bytes:
    if not (type(mounts) is tuple and mounts and all(
        type(one) is _issuance.MountFacts for one in mounts
    )):
        raise _Fault("assembly-refused")
    items = []
    for mount in mounts:
        item = dataclasses.asdict(mount)
        items.append({k: list(v) if type(v) is tuple else v for k, v in item.items()})
    return canonical_bytes(items)


def _evidence_by_name(offered: object, assumptions: tuple[str, ...]) -> dict[str, bytes]:
    """Exactly one piece of evidence for each of these assumptions, by file name."""
    if not (type(offered) is tuple and all(type(one) is _host.Evidence for one in offered)):
        raise _Fault("assembly-refused")
    held = {one.assumption: one.raw for one in offered}
    if len(held) != len(offered) or set(held) != set(assumptions):
        raise _Fault("assembly-refused")
    return {_policy.EVIDENCE_NAMES[name]: held[name] for name in assumptions}


class _Orchestrated(_pub._Publication):
    """One invocation, used once. Overrides the two hooks and ``_close_all`` only."""

    def __init__(self, *args, rec: _Record, actors, approve: Callable) -> None:
        super().__init__(*args)
        self._rec = rec
        self._actors = actors
        self._approve_cb = approve

    def _close_all(self) -> bool:
        clean = super()._close_all()
        if not clean:
            self._rec.close_failed = True
        return clean

    def _guarded(self, call: str, fn: Callable):
        rec = self._rec
        rec.call = call
        failure = None
        try:
            result = fn()
        except BaseException as exc:
            failure = _failure(call, exc)
        rec.call = None
        if failure is None:
            return result
        if rec.hook_failure is None:
            rec.hook_failure = (failure[0], call, failure[1], failure[2], failure[3])
        raise _Handoff()

    # --- the two hooks: nothing but guarded calls --------------------------------------

    def _on_locked(self) -> None:
        self._guarded("acquisition", self._acquire)
        self._guarded("gate-1", self._gate)

    def _on_judged(self, read_back, confirmation, observed_to) -> None:
        self._guarded("assembly", lambda: self._assemble(read_back, confirmation))
        self._guarded("approval", self._approve_subject)
        self._guarded("mount-table", self._read_mounts)
        self._guarded("memory-judgement", self._judge_memory)
        self._guarded("gate-2", self._gate)
        self._guarded("write", self._write)
        self._guarded("mount-table", self._read_mounts)
        self._guarded("review", self._review)

    # --- guarded bodies ------------------------------------------------------------------

    def _acquire(self) -> None:
        rec = self._rec
        rec.locked_entries += 1
        if rec.locked_entries != 1:
            raise _Fault("hook-reentered")
        euid = self._sys.geteuid()
        if not (type(euid) is int and euid in self._policy.writer_uids):
            raise _Fault("writer-unauthorized")
        acquired = self._now()
        identifier = self._nonce()
        if not _is_str(identifier, _HEX32):
            raise _Fault("acquisition-refused")
        rec.euid, rec.acquired, rec.acquisition_id = euid, acquired, identifier

    def _gate(self) -> None:
        facts = _root.observe_evidence_root(
            evidence_root=_policy.EVIDENCE_ROOT, mount_table=_set.MOUNT_TABLE
        )
        # Equality is not clearance: no blocker is removed, filtered or reworded.
        if _root.evidence_root_problems(facts) != _root.BLOCKERS:
            raise _Fault("evidence-root-refused")

    def _read_mounts(self) -> None:
        table = _observer._mounts(_observer._read_mount_table(_set.MOUNT_TABLE))
        if not (type(table) is tuple and table):
            raise _Fault("mount-table-unobserved")
        self._rec.mounts = table

    def _assemble(self, read_back, confirmation) -> None:
        rec, request = self._rec, self._request
        rec.judged_entries += 1
        if rec.judged_entries != 1:
            raise _Fault("hook-reentered")
        attempt = request.attempt
        started = getattr(attempt, "started_utc", None)
        if not (
            type(read_back) is _marker.CandidateReadBack and type(read_back.raw) is bytes
            and type(confirmation) is _pub.Confirmation and type(confirmation.marker) is bytes
            and type(request.pre_issue) is _host.HostAttestation
            and type(request.pre_issue.raw) is bytes
            and type(request.mount_residual) is _issuance.MountResidualEvidence
            and type(request.mount_residual.snapshot) is bytes
            and type(request.mount_residual.acceptance) is bytes
            and type(request.host) is _host.HostIdentity
            and type(request.attestor) is _host.Attestor
            and type(request.confirmer) is _host.Attestor
            and _is_utc(started) and _is_utc(read_back.read_utc)
        ):
            raise _Fault("assembly-refused")
        directory = _policy.set_name(request.activation_id, attempt.attempt_id)
        lock_block = {
            "name": _policy.LOCK_NAME, "acquisition_id": rec.acquisition_id,
            "acquired_utc": _stamp(rec.acquired),
        }
        facts = {
            "schema": _policy.FACTS_SCHEMA, "activation_id": request.activation_id,
            "attempt_id": attempt.attempt_id, "attempt_started_utc": _stamp(started),
            "host": dataclasses.asdict(request.host),
            "attestor": dataclasses.asdict(request.attestor),
            "confirmer": dataclasses.asdict(request.confirmer),
            "lock": lock_block, "candidate_read_back_utc": _stamp(read_back.read_utc),
        }
        core = {
            _policy.CANDIDATE_FILE: read_back.raw,
            _policy.MARKER_FILE: confirmation.marker,
            _policy.FACTS_NAME: canonical_bytes(facts),
            _policy.PRE_ISSUE_NAME: request.pre_issue.raw,
            _policy.MOUNT_TABLE_NAME: _mount_bytes(request.mounts),
            _policy.SNAPSHOT_NAME: request.mount_residual.snapshot,
            _policy.ACCEPTANCE_NAME: request.mount_residual.acceptance,
            **_evidence_by_name(request.pre_issue_evidence, _host.PRE_ISSUE_ASSUMPTIONS),
            **_evidence_by_name(confirmation.evidence, _host.CONFIRMED_ASSUMPTIONS),
        }
        if set(core) != set(_policy.CORE_FILES):
            raise _Fault("assembly-refused")
        manifest = _policy._manifest(facts, core)
        self._check_sizes({**core, _policy.MANIFEST_NAME: manifest})
        subject = ApprovalSubject(
            activation_id=request.activation_id, attempt_id=attempt.attempt_id,
            attempt_started_utc=started, lock_name=_LOCK_NAME,
            lock_acquisition_id=rec.acquisition_id, lock_acquired_utc=rec.acquired,
            candidate_sha256=hashlib.sha256(read_back.raw).hexdigest(),
            marker_sha256=hashlib.sha256(confirmation.marker).hexdigest(),
            core_manifest_sha256=hashlib.sha256(manifest).hexdigest(),
            candidate_size=len(read_back.raw), marker_size=len(confirmation.marker),
            core_manifest_size=len(manifest),
        )
        rec.candidate, rec.marker = read_back.raw, confirmation.marker
        rec.core = {**core, _policy.MANIFEST_NAME: manifest}
        rec.directory = directory
        rec.subject = subject
        rec.lock = _policy.LockAcquisition(
            acquisition_id=rec.acquisition_id, acquired_utc=rec.acquired
        )

    @staticmethod
    def _check_sizes(held: dict[str, bytes]) -> None:
        for name, raw in held.items():
            if not (type(raw) is bytes and 0 < len(raw) <= _policy.SET_FILES[name]):
                raise _Fault("assembly-refused")

    def _approve_subject(self) -> None:
        rec = self._rec
        approval = self._approve_cb(rec.subject)
        if not (
            type(approval) is bytes
            and 0 < len(approval) <= _policy.SET_FILES[_policy.APPROVAL_NAME]
        ):
            raise _Fault("approval-malformed")
        held = {**rec.core, _policy.APPROVAL_NAME: approval}
        files = tuple(
            _policy.EvidenceFile(name=name, raw=held[name]) for name in sorted(_policy.SET_FILES)
        )
        if set(held) != set(_policy.SET_FILES) or len(files) != _FILE_COUNT:
            raise _Fault("assembly-refused")
        rec.files = files
        rec.total = sum(len(one.raw) for one in files)

    def _judge_memory(self) -> None:
        rec, request = self._rec, self._request
        problems = _policy.pre_publication_problems(
            rec.files, directory_name=rec.directory, candidate=rec.candidate,
            marker=rec.marker, lock=rec.lock, host=request.host, mounts=rec.mounts,
            actors=self._actors, effective_uid=rec.euid, now=self._now(),
        )
        if problems != ():
            raise _Fault("judgement-refused", problems=_codes(problems))

    def _write(self) -> None:
        rec, request = self._rec, self._request
        report = None
        returned = False
        rec.writer = "open"
        try:
            written = _writer.write_evidence_set(
                activation_id=request.activation_id, attempt_id=request.attempt.attempt_id,
                files=rec.files,
            )
        except BaseException as exc:
            report = _writer_report(exc)
        else:
            returned = (
                type(written) is _writer.EvidenceSetWritten
                and written.directory_name == rec.directory
                and type(written.file_count) is int and written.file_count == _FILE_COUNT
                and type(written.total_bytes) is int and written.total_bytes == rec.total
            )
        if returned:
            rec.writer = "returned"
            return
        if report is not None:
            kind, fields = report
            rec.writer_report = fields
            rec.writer = kind
            detail = f"{fields[0]}@{fields[1]}"
            if kind == "refused":
                raise _Fault("write-refused", error=fields[2], detail=detail)
            raise _Fault("write-terminal", error=fields[2], detail=detail)
        raise _Fault("write-untyped")

    def _review(self) -> None:
        rec, request = self._rec, self._request

        def clock() -> datetime:
            value = self._now()
            rec.reviewed_utc = value
            return value

        review = _set.review_evidence_set_pre_publication(
            activation_id=request.activation_id, attempt_id=request.attempt.attempt_id,
            candidate=rec.candidate, marker=rec.marker, lock=rec.lock, host=request.host,
            mounts=rec.mounts, actors=self._actors, effective_uid=rec.euid, clock=clock,
        )
        if type(review) is not _set.PrePublicationSetReview:
            raise _Fault("review-failed")
        if review.problems != ():
            raise _Fault("review-problems", problems=_codes(review.problems))
        if review.directory_name != rec.directory or review.files != rec.files:
            raise _Fault("review-mismatch")
        if not _is_utc(rec.reviewed_utc):
            raise _Fault("review-failed")
        rec.reviewed = True


def _writer_report(exc: BaseException) -> tuple[str, tuple[str, str, str, bool, str]] | None:
    """``("refused" | "terminal", (reason, stage, error, staging_retained, staging_name))``
    for a typed writer error whose five fixed fields pass the check, else ``None``."""
    if type(exc) is _writer.WriteRefused:
        kind = "refused"
    elif type(exc) is _writer.RecoveryRequired:
        kind = "terminal"
    else:
        return None
    reason = getattr(exc, "reason", None)
    stage = getattr(exc, "stage", None)
    error = getattr(exc, "error", None)
    retained = getattr(exc, "staging_retained", None)
    name = getattr(exc, "staging_name", None)
    if not (
        _is_str(reason, _CODE) and _is_str(stage, _CODE) and type(error) is str
        and (error in ("", "unknown") or _ERRNO.fullmatch(error) is not None)
        and type(retained) is bool
        and type(name) is str and (name == "" or _STAGING.fullmatch(name) is not None)
    ):
        return None
    return kind, (reason, stage, error, retained, name)


# --- the outcome adapter (contract §5.2, §5.3) ------------------------------------------


def _base_set_state(writer: str, report: tuple | None) -> str:
    """The set's state as the writer alone shows it."""
    if writer == "returned":
        return "named"
    if writer == "refused":
        return "staging-retained" if report is not None and report[3] else "none"
    if writer in ("open", "terminal"):
        return "uncertain"
    return "none"


def _terminal_set_state(value: str, marker_state: str) -> str:
    """The one normalization of every terminal ending: never ``staging-retained``, and
    never ``none`` beside ``may-exist``. It only ever widens what must be assumed."""
    if value == "staging-retained":
        return "uncertain"
    if value == "none" and marker_state == "may-exist":
        return "uncertain"
    return value


def _decide(state: dict, base: tuple) -> tuple[str, dict]:
    """The pure mapping. ``("completed" | "refused" | "terminal", fields)``. Performs
    no filesystem call, clock read or collaborator call."""
    writer, report = state["writer"], state["writer_report"]
    value = _base_set_state(writer, report)
    kind = base[0]

    def terminal(reason, stage, error, detail, problems, set_state, marker_state):
        return "terminal", {
            "reason": reason, "stage": stage, "error": error, "detail": detail,
            "problems": problems,
            "set_state": _terminal_set_state(set_state, marker_state),
            "marker_state": marker_state,
        }

    if kind == "untyped":  # 1
        marker_state = "may-exist" if state["rename_attempted"] else "none"
        return terminal("untyped-escape", "unreported", "", "", (), value, marker_state)
    if writer in ("open", "terminal"):  # 2
        marker_state = "may-exist" if kind in ("terminal", "completed") else "none"
        error, detail = ("", "")
        if report is not None:
            error, detail = report[2], f"{report[0]}@{report[1]}"
        return terminal(
            "write-terminal" if writer == "terminal" else "write-untyped", "write", error,
            detail, (), "uncertain", marker_state,
        )
    if kind == "terminal":  # 3
        _, reason, stage, error, problems, _kept = base
        return terminal(reason, stage, error, "", problems, value, "may-exist")
    if kind == "completed":  # 4
        consistent = (
            writer == "returned" and state["reviewed"] and state["entries"] == (1, 1)
            and state["hook_failure"] is None and not state["close_failed"]
            and not state["collision"]
        )
        if consistent:
            return "completed", {"result": base[1]}
        return terminal(
            "orchestration-inconsistent", "unreported", "", "", (), value, "may-exist"
        )
    _, reason, stage, error, problems, kept = base  # 5
    detail = ""
    failure = state["hook_failure"]
    if failure is not None:
        reason, stage, error, detail, problems = failure
    name = report[4] if report is not None and value == "staging-retained" else ""
    return "refused", {
        "reason": reason, "stage": stage, "error": error, "detail": detail,
        "problems": problems, "set_state": value, "staging_name": name,
        "marker_temp_retained": kept,
    }


def _copy_publisher(exc: BaseException, kind: str) -> tuple:
    """The publisher's fixed fields as plain values, or ``("untyped",)`` if its type or
    any field falls outside the closed and pattern checks."""
    expected = _pub.PublicationRefused if kind == "refused" else _pub.RecoveryRequired
    if type(exc) is not expected:
        return ("untyped",)
    reason = getattr(exc, "reason", None)
    stage = getattr(exc, "stage", None)
    error = getattr(exc, "error", None)
    problems = getattr(exc, "problems", None)
    kept = getattr(exc, "temp_retained", None)
    if not (
        type(reason) is str and reason in _REASONS and type(stage) is str and stage in _STAGES
        and type(error) is str and (error in ("", "unknown") or _ERRNO.fullmatch(error))
        and type(problems) is tuple and all(type(one) is str for one in problems)
        and type(kept) is bool
    ):
        return ("untyped",)
    return (kind, reason, stage, error, _codes(problems), kept)


def _run(pub: _Orchestrated, rec: _Record):
    try:
        result = pub.run()
    except _pub.PublicationRefused as exc:
        base = _copy_publisher(exc, "refused")
    except _pub.RecoveryRequired as exc:
        base = _copy_publisher(exc, "terminal")
    except BaseException:
        base = ("untyped",)
    else:
        base = ("completed", result)
    # Here, outside every handler: the pure mapping, then the raise or the return.
    return _finish(pub, rec, base)


def _finish(pub: _Orchestrated, rec: _Record, base: tuple):
    temp = pub._temp_name
    state = {
        "writer": rec.writer, "writer_report": rec.writer_report,
        "hook_failure": rec.hook_failure, "reviewed": rec.reviewed,
        "entries": (rec.locked_entries, rec.judged_entries), "close_failed": rec.close_failed,
        "rename_attempted": pub._rename_attempted,
        # The first draw is the publisher's and is not visible before the temporary name
        # exists; an equal acquisition id is detected here and never reported as success.
        "collision": bool(temp) and rec.acquisition_id is not None
        and temp.endswith("-" + rec.acquisition_id),
    }
    kind, fields = _decide(state, base)
    if kind == "completed":
        done = _completed_or_none(pub, rec, fields["result"])
        if done is not None:
            return done
        raise _inconsistent(pub, rec)
    raise _build(pub, rec, kind, fields)


def _terminal_error(rec: _Record, fields: dict):
    return EvidencePublicationRecoveryRequired(
        reason=fields["reason"], stage=fields["stage"], error=fields["error"],
        detail=fields["detail"], problems=fields["problems"], set_state=fields["set_state"],
        marker_state=fields["marker_state"], lock_close_failed=rec.close_failed,
    )


def _build(pub: _Orchestrated, rec: _Record, kind: str, fields: dict):
    """The error to raise. A value no constructor accepts is replaced by the
    conservative terminal ending."""
    try:
        if kind == "terminal":
            return _terminal_error(rec, fields)
        return EvidencePublicationRefused(lock_close_failed=rec.close_failed, **fields)
    except PolicyRefused:
        pass
    return _inconsistent(pub, rec)


def _inconsistent(pub: _Orchestrated, rec: _Record):
    return EvidencePublicationRecoveryRequired(
        reason="orchestration-inconsistent", stage="unreported", error="", detail="",
        problems=(), set_state="uncertain",
        marker_state="may-exist" if pub._rename_attempted else "none",
        lock_close_failed=rec.close_failed,
    )


def _completed_or_none(pub: _Orchestrated, rec: _Record, result):
    try:
        return _completed(pub, rec, result)
    except PolicyRefused:
        return None


def _completed(pub: _Orchestrated, rec: _Record, result) -> EvidencePublicationCompleted:
    request = pub._request
    return EvidencePublicationCompleted(
        activation_id=request.activation_id, attempt_id=request.attempt.attempt_id,
        directory_name=rec.directory, set_state="named", file_count=_FILE_COUNT,
        total_bytes=rec.total, marker_sha256=result.marker_sha256,
        candidate_sha256=result.candidate_sha256, marker_size=result.marker_size,
        candidate_read_utc=result.candidate_read_utc, observed_to_utc=result.observed_to_utc,
        reviewed_utc=rec.reviewed_utc, verified_utc=result.verified_utc,
    )


def _early(reason: str) -> EvidencePublicationRefused:
    return EvidencePublicationRefused(
        reason=reason, stage="request", error="", detail="", problems=(), set_state="none",
        staging_name="", marker_temp_retained=False, lock_close_failed=False,
    )


def publish_activation_with_evidence(
    *,
    request: _pub.PublicationRequest,
    actors: _policy.ActorAllowlists,
    confirm: Callable[[_marker.CandidateReadBack], _pub.Confirmation],
    approve: Callable[[ApprovalSubject], bytes],
    clock: Callable[[], datetime],
    monotonic: Callable[[], float],
    nonce: Callable[[], str],
) -> EvidencePublicationCompleted:
    """Publish the marker for the candidate read here, with the 17-file evidence set
    named first, under the one keeper lock; or raise ``EvidencePublicationRefused`` or
    ``EvidencePublicationRecoveryRequired``. **No argument has a default, and none
    selects a policy, path, name, owner, mode, uid, syscall layer or root.**
    ``confirm`` and ``approve`` are trusted code."""
    if not (
        type(request) is _pub.PublicationRequest and type(actors) is _policy.ActorAllowlists
        and all(callable(one) for one in (confirm, approve, clock, monotonic, nonce))
    ):
        raise _early("request")
    policy = None
    try:
        policy = _pub.PublicationPolicy(**_policy.publication_policy_values(actors))
    except (PolicyRefused, _pub.PublicationRefused):
        pass
    if policy is None:
        raise _early("policy")
    rec = _Record()
    pub = _Orchestrated(
        policy, request, confirm, clock, monotonic, nonce, _pub.Syscalls(),
        rec=rec, actors=actors, approve=approve,
    )
    return _run(pub, rec)


__all__ = [
    "ApprovalSubject",
    "EvidencePublicationCompleted",
    "EvidencePublicationRecoveryRequired",
    "EvidencePublicationRefused",
    "publish_activation_with_evidence",
]
