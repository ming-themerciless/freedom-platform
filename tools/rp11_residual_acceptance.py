"""RP-11 Pass A: accept ``unsupported`` mount residual findings under one record.

**Review precursor. Not wired, not covered, not authority.** Its only importers
are ``rp11_issuance_policy``, which nothing wired imports, and
``rp11_host_attestation_contract``, which only the unwired activation marker
precursor imports. It is pure: it calls no
function that reads or writes anything, and takes bytes, tables and instants as
arguments. Nothing here was run against any host.

Rule (owner, 2026-11-30)
    A finding may be accepted only when it is ``unsupported``, and only for the
    limitations the trust-model record accepts. **Every ``open`` finding is an
    unconditional stop**: it is reported whatever acceptance bytes are supplied.

What is bound
    The canonical snapshot bytes and their digest, re-read by
    ``rp11_mount_residual`` against the exact table and attempt, with the
    findings recomputed from them; and an acceptance record whose bytes are
    **rebuilt here** from that snapshot and compared whole. The record names the
    trust-model version and the SHA-256 of its file, the snapshot digest, the
    attempt, the collection and acceptance instants and each accepted limitation.
    Its one free value is the acceptance instant.

Limits
    The record is derived, so it shows what was accepted and under what, **not
    who decided**: it names no person. The trust model states assumptions that
    nothing here observes; the issuance policy refuses separately for the missing
    host attestation. A fabricated snapshot with no adverse content is not
    detected.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Mapping

from .rp11_issuance_policy import (
    _hex64,
    _utc,
    MOUNT_RESIDUALS,
    Attempt,
    MountFacts,
    MountResidualEvidence,
)
from .rp11_mount_residual import (
    UNSUPPORTED,
    ResidualFinding,
    ResidualRefused,
    Snapshot,
    _read,
    judge,
)

#: The written record, and the SHA-256 of its file. A test holds the pin to the
#: file. Changing either is a reviewed change.
TRUST_MODEL_PATH = "docs/review/rp11-mount-residual-trust-model.md"
TRUST_MODEL_VERSION = "rp11-mount-residual-trust-model/10"
TRUST_MODEL_SHA256 = "44fc5ea476e8999a51aa8367aa32a782542d394b718387648bc815592e724ac2"

#: What that record accepts, written out so that a limitation added to the
#: collector is **not** accepted by being added there.
ACCEPTED_LIMITATIONS: Mapping[str, tuple[str, ...]] = MappingProxyType({
    "other-mount-namespaces": (
        "processless-namespace-not-enumerable",
        "pid-namespace-bounded",
        "later-namespace-not-seen",
    ),
    "unlisted-or-later-mounts": (
        "future-mounts-not-observable",
        "non-descriptor-references-not-inspected",
    ),
    "id-mapping-report": (
        "marking-support-not-established",
        "mapping-not-reported",
    ),
    "stacked-or-exported-views": (
        "userspace-services-not-enumerable",
        "loop-backing-and-export-tables-not-read",
    ),
})

ACCEPTANCE_SCHEMA = "rp11-mount-residual-acceptance/1"
MAX_ACCEPTANCE = 8_192
_INSTANT = "%Y-%m-%dT%H:%M:%S.%fZ"


class AcceptanceRefused(ValueError):
    """No acceptance record. ``problems`` are fixed codes."""

    def __init__(self, problems: tuple[str, ...]) -> None:
        self.problems = problems
        super().__init__(", ".join(problems))


def _stops(findings: tuple[ResidualFinding, ...]) -> list[str]:
    """Why these findings cannot be accepted, whatever record is supplied."""
    if tuple(f.residual for f in findings) != MOUNT_RESIDUALS:
        return ["mount-residual-evidence"]
    problems: list[str] = []
    for finding in findings:
        # Anything but a plain ``unsupported`` is treated as open.
        if finding.status != UNSUPPORTED or finding.reasons:
            problems.append(f"mount-residual-open:{finding.residual}")
        elif not finding.limitations or not set(finding.limitations) <= set(
            ACCEPTED_LIMITATIONS.get(finding.residual, ())
        ):
            problems.append(f"mount-residual-unaccepted:{finding.residual}")
    return problems


def _record(
    snapshot: Snapshot,
    findings: tuple[ResidualFinding, ...],
    snapshot_sha256: str,
    accepted_utc: datetime,
) -> bytes:
    """The one canonical record for these values."""
    document = {
        "schema": ACCEPTANCE_SCHEMA,
        "trust_model_version": TRUST_MODEL_VERSION,
        "trust_model_sha256": TRUST_MODEL_SHA256,
        "snapshot_sha256": snapshot_sha256,
        "attempt_id": snapshot.attempt_id,
        "attempt_started_utc": snapshot.attempt_started_utc.strftime(_INSTANT),
        "collected_from_utc": snapshot.collected_from_utc.strftime(_INSTANT),
        "collected_to_utc": snapshot.collected_to_utc.strftime(_INSTANT),
        "accepted_utc": accepted_utc.strftime(_INSTANT),
        "accepted": [
            {
                "residual": f.residual,
                "status": f.status,
                "limitations": list(f.limitations),
            }
            for f in findings
        ],
    }
    text = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return text.encode("ascii") + b"\n"


def _snapshot(
    raw: object, sha256: object, mounts: object, attempt: object, now: object
) -> tuple[Snapshot, tuple[ResidualFinding, ...]]:
    try:
        snapshot = _read(raw, sha256, mounts, attempt, now)
    except ResidualRefused as exc:
        raise AcceptanceRefused((f"mount-residual-refused:{exc.reason}",)) from None
    return snapshot, judge(snapshot)


def accept_residuals(
    raw: bytes,
    *,
    sha256: str,
    mounts: tuple[MountFacts, ...],
    attempt: Attempt,
    now: datetime,
) -> MountResidualEvidence:
    """The evidence the issuance judgement reads, accepted at ``now``, or
    ``AcceptanceRefused``. **Nothing is saved**; retaining both byte strings is the
    caller's duty under the trust model."""
    snapshot, findings = _snapshot(raw, sha256, mounts, attempt, now)
    stops = _stops(findings)
    if stops:
        raise AcceptanceRefused(tuple(stops))
    accepted = _record(snapshot, findings, sha256, now)
    return MountResidualEvidence(
        snapshot=raw,
        snapshot_sha256=sha256,
        acceptance=accepted,
        acceptance_sha256=hashlib.sha256(accepted).hexdigest(),
    )


def _stated(acceptance: bytes) -> tuple[datetime | None, str | None]:
    """The acceptance instant the bytes state, and a code if they are not usable."""
    try:
        document = json.loads(acceptance.decode("ascii"))
        if (
            document["trust_model_version"] != TRUST_MODEL_VERSION
            or document["trust_model_sha256"] != TRUST_MODEL_SHA256
        ):
            return None, "mount-residual-trust-model"
        text = document["accepted_utc"]
        if type(text) is not str:
            return None, "mount-residual-acceptance"
        return datetime.strptime(text, _INSTANT).replace(tzinfo=timezone.utc), None
    except (ValueError, KeyError, TypeError, IndexError, OverflowError, RecursionError):
        return None, "mount-residual-acceptance"


def assess(
    evidence: MountResidualEvidence,
    *,
    mounts: tuple[MountFacts, ...],
    attempt: Attempt,
    now: datetime,
) -> tuple[tuple[str, ...], datetime | None]:
    """``(problems, acceptance instant)``. The instant is given only when there is
    no problem, so that the caller can order it against its lock."""
    try:
        snapshot, findings = _snapshot(
            evidence.snapshot, evidence.snapshot_sha256, mounts, attempt, now
        )
    except AcceptanceRefused as exc:
        return exc.problems, None
    # Before the record is looked at: no record changes an open finding.
    stops = _stops(findings)
    if stops:
        return tuple(stops), None

    raw, stated_sha256 = evidence.acceptance, evidence.acceptance_sha256
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_ACCEPTANCE:
        return ("mount-residual-acceptance",), None
    if not (_hex64(stated_sha256) and hashlib.sha256(raw).hexdigest() == stated_sha256):
        return ("mount-residual-acceptance",), None
    accepted_utc, problem = _stated(raw)
    if problem is not None:
        return (problem,), None
    if raw != _record(snapshot, findings, evidence.snapshot_sha256, accepted_utc):
        return ("mount-residual-acceptance",), None
    if not (_utc(now) and snapshot.collected_to_utc <= accepted_utc <= now):
        return ("mount-residual-acceptance-time",), None
    return (), accepted_utc


__all__ = [
    "ACCEPTANCE_SCHEMA",
    "ACCEPTED_LIMITATIONS",
    "MAX_ACCEPTANCE",
    "TRUST_MODEL_PATH",
    "TRUST_MODEL_SHA256",
    "TRUST_MODEL_VERSION",
    "AcceptanceRefused",
    "accept_residuals",
    "assess",
]
