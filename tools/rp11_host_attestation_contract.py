"""RP-11 Pass A: the shape and bindings of the pre-issue record about the trust model.

**Review precursor. Not wired, not covered, not authority.** Its importers are
the activation marker precursor, ``rp11_activation_marker``, the storage
policy precursor, ``rp11_marker_storage_policy``, and the held-lock orchestrator,
``rp11_evidence_publication``, which only unwired precursors import. It has no command line and no caller. It performs no I/O: it reads no
file, clock, environment or process, and takes bytes, tables and instants as
arguments. **It builds no record and no evidence**, and none exists. No procedure
or collector that makes them is defined and no host was observed to write it.

Two phases, because not every assumption can be observed before the candidate
    The **pre-issue record** (``pre_issue_problems``, here) states an outcome for
    TM-1 to TM-6 and only an **undertaking** for TM-7 and TM-8. TM-7 runs until
    the end of the confirmation observation, which follows the candidate
    read-back, and the bytes TM-8 protects are kept by then at the earliest or
    not at all. The record has no field that can state an outcome or evidence for
    either, so **it cannot claim TM-7 or TM-8 is met**.

    **An undertaking activates nothing** (owner, 2026-11-30). TM-7 and TM-8 are
    confirmed only in the activation marker, ``rp11_activation_marker``, which
    must follow this record. The earlier post-release confirmation is gone.

What a result means
    ``pre_issue_problems`` returns fixed problem codes. Empty means only that
    **the stated bytes** are canonical, bound to the stated facts and evidence
    bytes, and say the passing word for each assumption. It does not show that
    anyone observed anything or that any host meets the trust model. It removes
    no refusal: the issuance policy reads no such record, and
    ``mount-residual-host-unattested`` stays. An empty result is **not** a showing
    of TM-1 to TM-8.

What is bound, each exactly
    The trust-model version and the SHA-256 of its file, from the pins of
    ``rp11_residual_acceptance`` and not from the caller. The host identity. The
    attempt id and start. The digests of the residual snapshot and acceptance
    bytes, which are first judged themselves, so an ``open`` finding stops and
    digests of unaccepted bytes attest nothing. The instants. The attestor's
    identity and role. What the record asks TM-5 to state.

    **The evidence bytes.** The caller supplies the bytes themselves, exactly one
    per observed assumption, in order. Their identity (assumption, SHA-256,
    length) is computed here and the whole tuple is compared with the record's.
    Absent, extra, repeated, reordered or different bytes refuse, as do equal
    bytes offered for two assumptions. The bytes are **opaque**: no content or
    format is defined, so none is read.

    **There is no boolean**, in a document or among the arguments.

Time
    Attempt start <= observation start <= observation end <= attestation <= now,
    and residual acceptance <= attestation. The residual collection and the host
    observation must each have started no more than ``MAX_ATTESTED_AGE`` before
    ``now``. That reuses the bound TM-7 states for the snapshot of an issue; it
    sets no retention period.

Not decided here
    Where records, evidence, snapshots and acceptance records are kept, who writes
    them and for how long (since selected, not provisioned, by
    ``rp11_marker_storage_policy`` and TM-8 of the pinned record); which identity and role may attest; whether the owner
    approves for each issue; how a host identity, an outcome or evidence is
    obtained. The expected host and attestor are **required arguments with no
    default**; none is preselected.

Limits
    A digest shows consistency, not authorship, and bytes that match show nothing
    about what they say.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

from .rp11_issuance_policy import (
    _attempt_id,
    _hex64,
    _utc,
    MAX_APPROVAL_LIFETIME,
    Attempt,
    MountFacts,
    MountResidualEvidence,
)
from .rp11_residual_acceptance import TRUST_MODEL_SHA256, TRUST_MODEL_VERSION, assess

PRE_ISSUE_SCHEMA = "rp11-host-pre-issue-attestation/2"
MAX_ATTESTATION = 8_192
MAX_EVIDENCE = 65_536
MAX_ATTESTED_AGE = MAX_APPROVAL_LIFETIME

#: Exactly the assumptions of the pinned record, in order. A test holds them to it.
ASSUMPTIONS: tuple[str, ...] = tuple(f"TM-{n}" for n in range(1, 9))

#: Assumptions a pre-issue record states an outcome for, and those it can only
#: undertake, which the activation marker confirms. Together, ``ASSUMPTIONS``.
PRE_ISSUE_ASSUMPTIONS: tuple[str, ...] = ASSUMPTIONS[:6]
CONFIRMED_ASSUMPTIONS: tuple[str, ...] = ASSUMPTIONS[6:]

MET = "met"
NOT_MET = "not-met"
NOT_DETERMINED = "not-determined"
OUTCOMES: tuple[str, ...] = (MET, NOT_MET, NOT_DETERMINED)

UNDERTAKEN = "undertaken"
NOT_UNDERTAKEN = "not-undertaken"
UNDERTAKINGS: tuple[str, ...] = (UNDERTAKEN, NOT_UNDERTAKEN)

#: Whether user namespaces are available to identities outside TM-1. Either may be
#: ``met``: TM-5 does not require them to be disabled.
USER_NAMESPACE_STATES: tuple[str, ...] = ("enabled", "disabled")

_INSTANT = "%Y-%m-%dT%H:%M:%S.%fZ"
#: Printable ASCII, no leading or trailing space.
_TEXT = re.compile(r"[!-~](?:[ -~]{0,126}[!-~])?")

_COMMON_FIELDS = frozenset({
    "schema", "trust_model_version", "trust_model_sha256", "host", "attempt_id",
    "attempt_started_utc", "snapshot_sha256", "acceptance_sha256", "observed_from_utc",
    "observed_to_utc", "attested_utc", "attestor",
})
_PRE_ISSUE_FIELDS = _COMMON_FIELDS | {
    "residual_collected_from_utc", "residual_collected_to_utc", "user_namespaces",
    "observed", "undertaken",
}
_HOST_FIELDS = frozenset({"nodename", "machine_id_sha256", "boot_id_sha256"})
_ATTESTOR_FIELDS = frozenset({"identity", "role"})
_NAMESPACE_FIELDS = frozenset({"state", "restriction", "kernel_release"})
_OUTCOME_FIELDS = frozenset({"assumption", "outcome", "evidence_sha256", "evidence_size"})
_UNDERTAKING_FIELDS = frozenset({"assumption", "status"})


@dataclass(frozen=True, slots=True, kw_only=True)
class HostIdentity:
    """The host the attestation must name. The boot id makes a restart another
    identity. Digests, so that neither raw id is carried."""

    nodename: str
    machine_id_sha256: str
    boot_id_sha256: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Attestor:
    identity: str
    role: str


@dataclass(frozen=True, slots=True, kw_only=True)
class HostAttestation:
    """The bytes of a record and their SHA-256. **It claims nothing.**"""

    raw: bytes
    sha256: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Evidence:
    """The exact bytes offered for one assumption. Opaque. **It claims nothing.**"""

    assumption: str
    raw: bytes


def _text(value: object) -> bool:
    return type(value) is str and _TEXT.fullmatch(value) is not None


def _object(value: object, fields: frozenset[str]) -> bool:
    return type(value) is dict and value.keys() == fields


def _instant(value: object) -> datetime | None:
    """Exactly the canonical spelling of a UTC instant, or ``None``."""
    if type(value) is not str:
        return None
    try:
        parsed = datetime.strptime(value, _INSTANT).replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    return parsed if parsed.strftime(_INSTANT) == value else None


def _canonical(document: dict) -> bytes:
    text = json.dumps(
        document, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    )
    return text.encode("ascii") + b"\n"


def _common_form(document: dict) -> bool:
    host, attestor = document["host"], document["attestor"]
    return (
        all(
            _text(document[name])
            for name in ("schema", "trust_model_version", "trust_model_sha256")
        )
        and _object(host, _HOST_FIELDS)
        and _text(host["nodename"])
        and _hex64(host["machine_id_sha256"]) and _hex64(host["boot_id_sha256"])
        and _attempt_id(document["attempt_id"])
        and _hex64(document["snapshot_sha256"]) and _hex64(document["acceptance_sha256"])
        and all(
            _instant(document[name]) is not None
            for name in (
                "attempt_started_utc", "observed_from_utc", "observed_to_utc", "attested_utc",
            )
        )
        and _object(attestor, _ATTESTOR_FIELDS)
        and _text(attestor["identity"]) and _text(attestor["role"])
    )


def _outcome_list(value: object, outcomes: tuple[str, ...]) -> bool:
    return type(value) is list and all(
        _object(item, _OUTCOME_FIELDS)
        and _text(item["assumption"])
        and type(item["outcome"]) is str and item["outcome"] in outcomes
        and _hex64(item["evidence_sha256"])
        # ``type`` and not ``isinstance``: a boolean is not a length.
        and type(item["evidence_size"]) is int and 0 < item["evidence_size"] <= MAX_EVIDENCE
        for item in value
    )


def _pre_issue_form(document: object) -> bool:
    """Every key and type, before any value is compared."""
    if not (_object(document, _PRE_ISSUE_FIELDS) and _common_form(document)):
        return False
    namespaces, undertaken = document["user_namespaces"], document["undertaken"]
    return (
        _instant(document["residual_collected_from_utc"]) is not None
        and _instant(document["residual_collected_to_utc"]) is not None
        and _object(namespaces, _NAMESPACE_FIELDS)
        and type(namespaces["state"]) is str and namespaces["state"] in USER_NAMESPACE_STATES
        and _text(namespaces["restriction"]) and _text(namespaces["kernel_release"])
        and _outcome_list(document["observed"], OUTCOMES)
        and type(undertaken) is list
        and all(
            _object(item, _UNDERTAKING_FIELDS)
            and _text(item["assumption"])
            and type(item["status"]) is str and item["status"] in UNDERTAKINGS
            for item in undertaken
        )
    )


def _read(
    attestation: HostAttestation, well_formed: Callable[[object], bool]
) -> tuple[dict | None, str | None]:
    """The document of canonical bytes with the stated digest, or one code."""
    raw, sha256 = attestation.raw, attestation.sha256
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_ATTESTATION:
        return None, "malformed"
    if not (_hex64(sha256) and hashlib.sha256(raw).hexdigest() == sha256):
        return None, "digest"
    try:
        document = json.loads(raw.decode("ascii"))
        # Equality with the canonical spelling also refuses a duplicate key.
        if not well_formed(document) or _canonical(document) != raw:
            return None, "malformed"
    except (ValueError, TypeError, OverflowError, RecursionError):
        return None, "malformed"
    return document, None


def _evidence_problems(
    evidence: object, items: list, assumptions: tuple[str, ...], prefix: str
) -> list[str]:
    """Compare the identity of the supplied bytes, whole, with the stated one."""
    if evidence is None:
        return [f"{prefix}-evidence-missing"]
    if type(evidence) is not tuple or not all(
        type(one) is Evidence
        and type(one.assumption) is str
        and type(one.raw) is bytes and 0 < len(one.raw) <= MAX_EVIDENCE
        for one in evidence
    ):
        return [f"{prefix}-evidence-malformed"]
    if tuple(one.assumption for one in evidence) != assumptions:
        return [f"{prefix}-evidence-set"]
    if len({one.raw for one in evidence}) != len(evidence):
        return [f"{prefix}-evidence-repeated"]
    supplied = tuple(
        (one.assumption, hashlib.sha256(one.raw).hexdigest(), len(one.raw)) for one in evidence
    )
    stated = tuple(
        (item["assumption"], item["evidence_sha256"], item["evidence_size"]) for item in items
    )
    if supplied == stated:
        return []
    if tuple(item["assumption"] for item in items) != assumptions:
        return [f"{prefix}-evidence-mismatch"]
    return [
        f"{prefix}-evidence-mismatch:{one[0]}"
        for one, other in zip(supplied, stated)
        if one != other
    ]


def _binding_problems(
    document: dict, *, schema: str, host: HostIdentity, attestor: Attestor,
    attempt: Attempt, mount_residual: MountResidualEvidence, prefix: str,
) -> list[str]:
    """The values this record and the activation marker both bind."""
    problems: list[str] = []
    if document["schema"] != schema:
        problems.append(f"{prefix}-schema")
    if (document["trust_model_version"], document["trust_model_sha256"]) != (
        TRUST_MODEL_VERSION, TRUST_MODEL_SHA256
    ):
        problems.append(f"{prefix}-model")
    if document["host"] != {
        "nodename": host.nodename,
        "machine_id_sha256": host.machine_id_sha256,
        "boot_id_sha256": host.boot_id_sha256,
    }:
        problems.append(f"{prefix}-host")
    if (
        document["attempt_id"] != attempt.attempt_id
        or _instant(document["attempt_started_utc"]) != attempt.started_utc
    ):
        problems.append(f"{prefix}-attempt")
    if document["attestor"] != {"identity": attestor.identity, "role": attestor.role}:
        problems.append(f"{prefix}-attestor")
    if (
        document["snapshot_sha256"] != mount_residual.snapshot_sha256
        or document["acceptance_sha256"] != mount_residual.acceptance_sha256
    ):
        problems.append(f"{prefix}-residual")
    return problems


def _entry_problems(
    items: list, assumptions: tuple[str, ...], key: str, passing: dict, code: str, prefix: str
) -> list[str]:
    """Exactly these assumptions in this order, each with its passing word."""
    problems: list[str] = []
    if tuple(item["assumption"] for item in items) != assumptions:
        problems.append(f"{prefix}-assumptions")
    problems += [
        f"{prefix}-{code}:{item['assumption']}"
        for item in items
        # Only a known name is repeated in a code.
        if item["assumption"] in assumptions and item[key] != passing[item["assumption"]]
    ]
    return problems


def _expected(host: object, attestor: object, attempt: object, now: object) -> bool:
    return (
        type(host) is HostIdentity
        and _text(host.nodename)
        and _hex64(host.machine_id_sha256) and _hex64(host.boot_id_sha256)
        and type(attestor) is Attestor
        and _text(attestor.identity) and _text(attestor.role)
        and type(attempt) is Attempt
        and _attempt_id(attempt.attempt_id) and _utc(attempt.started_utc)
        and _utc(now)
    )


def pre_issue_problems(
    attestation: HostAttestation | None,
    *,
    evidence: tuple[Evidence, ...] | None,
    host: HostIdentity,
    attestor: Attestor,
    mount_residual: MountResidualEvidence | None,
    mounts: tuple[MountFacts, ...],
    attempt: Attempt,
    now: datetime,
) -> tuple[str, ...]:
    """Every way the stated pre-issue record falls short for this evidence, host,
    attestor, table, residual evidence, attempt and instant. **Empty opens no
    gate and shows nothing about TM-7 or TM-8 beyond an undertaking.**"""
    prefix = "host-attestation"
    if not _expected(host, attestor, attempt, now):
        return (f"{prefix}-request",)
    if mount_residual is None:
        return ("mount-residual-unevidenced",)
    if type(mount_residual) is not MountResidualEvidence:
        return ("mount-residual-evidence",)
    residual_problems, accepted = assess(
        mount_residual, mounts=mounts, attempt=attempt, now=now
    )
    if residual_problems:
        return residual_problems
    if attestation is None:
        return (f"{prefix}-missing",)
    if type(attestation) is not HostAttestation:
        return (f"{prefix}-malformed",)
    document, problem = _read(attestation, _pre_issue_form)
    if problem is not None:
        return (f"{prefix}-{problem}",)

    problems = _binding_problems(
        document, schema=PRE_ISSUE_SCHEMA, host=host, attestor=attestor, attempt=attempt,
        mount_residual=mount_residual, prefix=prefix,
    )
    # ``assess`` rebuilt these bytes from the snapshot and found them equal.
    record = json.loads(mount_residual.acceptance)
    if (
        document["residual_collected_from_utc"] != record["collected_from_utc"]
        or document["residual_collected_to_utc"] != record["collected_to_utc"]
    ):
        problems.append(f"{prefix}-residual")

    observed_from = _instant(document["observed_from_utc"])
    observed_to = _instant(document["observed_to_utc"])
    attested = _instant(document["attested_utc"])
    if not (
        attempt.started_utc <= observed_from <= observed_to <= attested <= now
        and accepted <= attested
    ):
        problems.append(f"{prefix}-order")
    collected_from = _instant(record["collected_from_utc"])
    if now - min(observed_from, collected_from) > MAX_ATTESTED_AGE:
        problems.append(f"{prefix}-stale")

    problems += _entry_problems(
        document["observed"], PRE_ISSUE_ASSUMPTIONS, "outcome",
        dict.fromkeys(PRE_ISSUE_ASSUMPTIONS, MET), "unmet", prefix,
    )
    problems += _entry_problems(
        document["undertaken"], CONFIRMED_ASSUMPTIONS, "status",
        dict.fromkeys(CONFIRMED_ASSUMPTIONS, UNDERTAKEN), "not-undertaken", prefix,
    )
    problems += _evidence_problems(evidence, document["observed"], PRE_ISSUE_ASSUMPTIONS, prefix)
    return tuple(dict.fromkeys(problems))


__all__ = [
    "ASSUMPTIONS",
    "CONFIRMED_ASSUMPTIONS",
    "MAX_ATTESTATION",
    "MAX_ATTESTED_AGE",
    "MAX_EVIDENCE",
    "MET",
    "NOT_DETERMINED",
    "NOT_MET",
    "NOT_UNDERTAKEN",
    "OUTCOMES",
    "PRE_ISSUE_ASSUMPTIONS",
    "PRE_ISSUE_SCHEMA",
    "UNDERTAKEN",
    "UNDERTAKINGS",
    "USER_NAMESPACE_STATES",
    "Attestor",
    "Evidence",
    "HostAttestation",
    "HostIdentity",
    "pre_issue_problems",
]
