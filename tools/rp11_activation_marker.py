"""RP-11 Pass A: the activation marker that confirmation must produce.

**Review precursor. Not wired, not covered, not authority.** Its importers are the
publication writer and reconciliation reader precursors,
``rp11_marker_publication`` and ``rp11_marker_recovery``, the storage policy
precursor, ``rp11_marker_storage_policy``, and the held-lock orchestrator,
``rp11_evidence_publication``, which only unwired precursors import. It has no command line and no caller. It performs no I/O: it reads no
file, clock, environment or process, and takes bytes, tables and instants as
arguments. **It builds no candidate, marker or evidence and publishes nothing**,
and none exists. No startup code reads it.

Owner decision, 2026-11-30
    A release may not rest on the TM-7 and TM-8 undertakings alone. Confirmation
    is a prerequisite to activation. This replaces the post-release confirmation
    ``rp11-host-post-release-confirmation/1``, which is refused.

Two objects
    The **approval candidate** (``rp11-approval-candidate/1``) has the keys of the
    current approval record under another schema and the one state
    ``candidate``. It is inactive: the current approval adapter, which is
    unchanged, refuses those bytes wherever they are put.

    The **activation marker** (``rp11-activation-marker/1``) is the final
    confirmation and the completion certificate. It names the exact candidate
    bytes, the activation and attempt, the host, the trust-model record, the
    pre-issue attestation, the residual snapshot and acceptance, the candidate
    read-back instant, and TM-7 and TM-8 with the digests of their evidence.

Time, and what the activation act is
    attempt start <= candidate read-back <= observation start <= observation end
    <= attestation <= ``now`` < candidate expiry. **TM-7 ends at the observation
    end**, the last observation before the marker (trust-model record version 3,
    unchanged in the pinned version 10). A record naming version 3, 4, 5, 6, 7, 8 or 9
    is refused.
    The act of activation is the trusted, atomic publication of the marker bytes,
    **which this module does not perform, observe or define**; the unwired
    ``rp11_marker_publication`` is a precursor of it. The marker states
    no publication instant, location, read-back or digest of its own, so it claims
    nothing that was still in the future when it was made and attests nothing
    about its own storage. TM-8 is stated only as of the observation, for bytes
    kept by then.

What a result means
    ``activation_problems`` returns fixed problem codes. Missing, partial,
    non-canonical, old or mismatched input refuses. Empty means only that **the
    stated bytes** are consistent with each other and with the stated facts. It
    activates nothing, grants nothing, is not permission to publish and removes no
    refusal: ``mount-residual-host-unattested`` stays.

    ``now`` is the instant of judgement. The candidate must be unexpired then. A
    later reader must judge again; **nothing here bounds how long after a
    judgement a marker is published**.

Not judged
    The candidate's envelope, inputs, generation, operator and commit are checked
    for form only: the pre-publication semantic review and the startup path judge
    ``rp11-current-approval/1`` records and refuse a candidate. The owner's
    approval is not bound. A predecessor, a lock and revocation are not judged.

Not decided here
    Where candidate, marker, records and evidence are kept, under what names, who
    writes them, by what atomic and durable operation, and for how long (names,
    places, authority and retention since selected, not provisioned, by
    ``rp11_marker_storage_policy``); which
    identity and role may attest or confirm; whether the owner approves for each
    issue; how any instant, outcome or evidence is obtained; how startup would
    read a marker and how one is revoked. The expected activation, host, attestor
    and confirmer are **required arguments with no default**.

Limits
    All content is stated. A digest shows consistency, not authorship. Fabricated
    bytes that match each other return no problem.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime, timezone

from .rp11_host_attestation_contract import (
    _binding_problems,
    _common_form,
    _entry_problems,
    _evidence_problems,
    _expected,
    _instant,
    _outcome_list,
    _read,
    _text,
    _COMMON_FIELDS,
    CONFIRMED_ASSUMPTIONS,
    NOT_DETERMINED,
    NOT_MET,
    Attestor,
    Evidence,
    HostAttestation,
    HostIdentity,
    pre_issue_problems,
)
from .rp11_issuance_policy import (
    _hex64,
    _utc,
    MAX_APPROVAL_LIFETIME,
    Attempt,
    MountFacts,
    MountResidualEvidence,
)

CANDIDATE_SCHEMA = "rp11-approval-candidate/1"
CANDIDATE_STATE = "candidate"
MARKER_SCHEMA = "rp11-activation-marker/1"
#: Held equal to the current approval record's cap by a test.
MAX_CANDIDATE = 4_096

HELD_THROUGH_OBSERVATION = "held-through-confirmation-observation"
HELD_AS_OF_OBSERVATION = "held-as-of-observation"
#: The one passing word of each confirmed assumption.
_PASSING = {"TM-7": HELD_THROUGH_OBSERVATION, "TM-8": HELD_AS_OF_OBSERVATION}
CONFIRMATION_OUTCOMES: tuple[str, ...] = (
    HELD_THROUGH_OBSERVATION, HELD_AS_OF_OBSERVATION, NOT_MET, NOT_DETERMINED,
)

#: Held equal to the current approval record's keys by a test.
_CANDIDATE_FIELDS = frozenset({
    "schema", "state", "generation", "envelope_id", "envelope_sha256", "activation_id",
    "operator", "pinned_commit", "issued_utc", "expires_utc",
})
_MARKER_FIELDS = _COMMON_FIELDS | {
    "activation_id", "candidate_sha256", "candidate_size", "candidate_read_back_utc",
    "pre_issue_sha256", "confirmed",
}

_ACTIVATION = re.compile(r"rp11-act-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}")
_COMMIT = re.compile(r"[0-9a-f]{40}")
#: The current approval record's instant spelling: whole seconds.
_SECONDS = "%Y-%m-%dT%H:%M:%SZ"


@dataclass(frozen=True, slots=True, kw_only=True)
class CandidateReadBack:
    """The candidate bytes as read back, and when. **It claims nothing.**"""

    raw: bytes
    read_utc: datetime


def _activation(value: object) -> bool:
    return type(value) is str and _ACTIVATION.fullmatch(value) is not None


def _second(value: object) -> datetime | None:
    """Exactly the canonical spelling of a whole-second UTC instant, or ``None``."""
    if type(value) is not str:
        return None
    try:
        parsed = datetime.strptime(value, _SECONDS).replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    return parsed if parsed.strftime(_SECONDS) == value else None


def _candidate_form(document: object) -> bool:
    return (
        type(document) is dict and document.keys() == _CANDIDATE_FIELDS
        and document["schema"] == CANDIDATE_SCHEMA
        and document["state"] == CANDIDATE_STATE
        and type(document["generation"]) is int and document["generation"] >= 0
        and _text(document["envelope_id"]) and _hex64(document["envelope_sha256"])
        and _activation(document["activation_id"])
        and _text(document["operator"])
        and type(document["pinned_commit"]) is str
        and _COMMIT.fullmatch(document["pinned_commit"]) is not None
        and _second(document["issued_utc"]) is not None
        and _second(document["expires_utc"]) is not None
    )


def _marker_form(document: object) -> bool:
    return (
        type(document) is dict and document.keys() == _MARKER_FIELDS
        and _common_form(document)
        and _activation(document["activation_id"])
        and _hex64(document["candidate_sha256"])
        # ``type`` and not ``isinstance``: a boolean is not a length.
        and type(document["candidate_size"]) is int
        and 0 < document["candidate_size"] <= MAX_CANDIDATE
        and _instant(document["candidate_read_back_utc"]) is not None
        and _hex64(document["pre_issue_sha256"])
        and _outcome_list(document["confirmed"], CONFIRMATION_OUTCOMES)
    )


def _parse(raw: object, form) -> dict | None:
    """The document of exact canonical bytes of the given form, or ``None``."""
    if type(raw) is not bytes:
        return None
    # Neither object has an independently stated digest; its bytes are the subject.
    document, _problem = _read(
        HostAttestation(raw=raw, sha256=hashlib.sha256(raw).hexdigest()), form
    )
    return document


def _candidate_problems(
    candidate: object, read_back: object, *, activation_id: str, attempt: Attempt, now: datetime
) -> tuple[str, ...]:
    """The candidate and its read-back. Anything here stops the judgement."""
    if candidate is None:
        return ("activation-candidate-missing",)
    document = _parse(candidate, _candidate_form)
    if document is None or len(candidate) > MAX_CANDIDATE:
        return ("activation-candidate-malformed",)
    if read_back is None:
        return ("activation-read-back-missing",)
    if not (
        type(read_back) is CandidateReadBack
        and type(read_back.raw) is bytes
        and _utc(read_back.read_utc)
    ):
        return ("activation-read-back-malformed",)

    problems: list[str] = []
    if read_back.raw != candidate:
        problems.append("activation-read-back-mismatch")
    if not attempt.started_utc <= read_back.read_utc <= now:
        problems.append("activation-read-back-order")
    if document["activation_id"] != activation_id:
        problems.append("activation-candidate-activation")
    issued, expires = _second(document["issued_utc"]), _second(document["expires_utc"])
    # The record exists before the attempt that releases it.
    if not issued <= attempt.started_utc:
        problems.append("activation-candidate-order")
    if not issued < expires:
        problems.append("activation-candidate-window")
    if expires - issued > MAX_APPROVAL_LIFETIME:
        problems.append("activation-candidate-lifetime")
    if not now < expires:
        problems.append("activation-candidate-expired")
    return tuple(problems)


def activation_problems(
    marker: bytes | None,
    *,
    candidate: bytes | None,
    candidate_read_back: CandidateReadBack | None,
    evidence: tuple[Evidence, ...] | None,
    pre_issue: HostAttestation | None,
    pre_issue_evidence: tuple[Evidence, ...] | None,
    activation_id: str,
    host: HostIdentity,
    attestor: Attestor,
    confirmer: Attestor,
    mount_residual: MountResidualEvidence | None,
    mounts: tuple[MountFacts, ...],
    attempt: Attempt,
    now: datetime,
) -> tuple[str, ...]:
    """Every way the stated marker, or what it must be bound to, falls short.
    **Empty activates nothing and opens no gate.**"""
    prefix = "activation-marker"
    if not (
        _expected(host, attestor, attempt, now)
        and _expected(host, confirmer, attempt, now)
        and _activation(activation_id)
    ):
        return (f"{prefix}-request",)
    unbound = _candidate_problems(
        candidate, candidate_read_back, activation_id=activation_id, attempt=attempt, now=now
    )
    if unbound:
        return unbound
    read_utc = candidate_read_back.read_utc
    # As of the read-back: a record attested later, or stale by then, refuses.
    earlier = pre_issue_problems(
        pre_issue, evidence=pre_issue_evidence, host=host, attestor=attestor,
        mount_residual=mount_residual, mounts=mounts, attempt=attempt, now=read_utc,
    )
    if earlier:
        return (f"{prefix}-pre-issue", *earlier)
    if marker is None:
        return (f"{prefix}-missing",)
    document = _parse(marker, _marker_form)
    if document is None:
        return (f"{prefix}-malformed",)

    problems = _binding_problems(
        document, schema=MARKER_SCHEMA, host=host, attestor=confirmer, attempt=attempt,
        mount_residual=mount_residual, prefix=prefix,
    )
    if document["activation_id"] != activation_id:
        problems.append(f"{prefix}-activation")
    if (document["candidate_sha256"], document["candidate_size"]) != (
        hashlib.sha256(candidate).hexdigest(), len(candidate)
    ):
        problems.append(f"{prefix}-candidate")
    if _instant(document["candidate_read_back_utc"]) != read_utc:
        problems.append(f"{prefix}-read-back")
    if document["pre_issue_sha256"] != pre_issue.sha256:
        problems.append(f"{prefix}-pre-issue-identity")
    if not (
        read_utc
        <= _instant(document["observed_from_utc"])
        <= _instant(document["observed_to_utc"])
        <= _instant(document["attested_utc"])
        <= now
    ):
        problems.append(f"{prefix}-order")
    problems += _entry_problems(
        document["confirmed"], CONFIRMED_ASSUMPTIONS, "outcome", _PASSING, "unmet", prefix,
    )
    late = _evidence_problems(evidence, document["confirmed"], CONFIRMED_ASSUMPTIONS, prefix)
    problems += late
    # Both sets passed their own checks before they are compared with each other.
    if not late and {one.raw for one in evidence} & {one.raw for one in pre_issue_evidence}:
        problems.append(f"{prefix}-evidence-repeated")
    return tuple(dict.fromkeys(problems))


__all__ = [
    "CANDIDATE_SCHEMA",
    "CANDIDATE_STATE",
    "CONFIRMATION_OUTCOMES",
    "HELD_AS_OF_OBSERVATION",
    "HELD_THROUGH_OBSERVATION",
    "MARKER_SCHEMA",
    "MAX_CANDIDATE",
    "CandidateReadBack",
    "activation_problems",
]
