"""RP-11 Pass A: the local current approval in front of the protected input checks.

**Review precursor. Not wired, not covered, not authority.** Nothing imports this
module. It has no command line and no caller. A result **authorizes no start**,
acquisition or host act. No real record, directory or grant exists.

Owner direction, 2026-11-28 (single server)
    An administrator keeps one protected current approval record. It is read
    afresh immediately before a startup. Revoking means editing, replacing or
    removing it, after which earlier copies of the pass inputs no longer match.
    A remote authority, certificates and automatic detection of a whole-machine
    rollback are out of scope. **After any restore an administrator invalidates
    the inherited approval and issues a fresh one before starts are enabled**
    (``docs/operations/rp11-current-approval-procedure.md``). That is an attended
    rule; **nothing here detects a restore**, and a restored, unexpired record
    with matching restored inputs is accepted.

The record (``rp11-current-approval/1``)
    One canonical JSON line, at most ``CURRENT_APPROVAL_CAP`` bytes, with exactly
    these keys: ``schema``, ``state``, ``generation``, ``envelope_id``,
    ``envelope_sha256``, ``activation_id``, ``operator``, ``pinned_commit``,
    ``issued_utc``, ``expires_utc``. Only ``state`` ``active`` passes.
    ``issued <= now < expires`` and ``expires - issued <= max_lifetime``. The
    envelope digest fixes every record, view and the prompt.

Trust
    The record has no expected digest. It is trusted because of where it is:
    ``current_layout`` states the exact directory, owner, group and modes, and the
    caller vouches that this is the reviewed layout, writable only by the
    administrator. This module checks that the layout is met and that it neither
    is, contains nor lies inside the pass input directory, comparing path text
    only: **a bind-mount alias is not detected**, so deployment must verify there
    is none. Both directories may be root-owned. It inspects no ACL or mount.

Run
    ``IntendedRun`` states the activation, operator and implementation commit the
    caller is about to start. The record and the bound inputs must both say the
    same. The caller's statement is not verified against a process or checkout.

Order
    1. open the keeper directory and read the record; it stays open;
    2. judge its form, state, window and run;
    3. ``load_bound_inputs`` with an anchor taken from the record;
    4. compare the bound run with the record;
    5. recheck the record, last.

    The judgement is at one instant. A revocation after the last recheck, or
    during a pass, is not seen.

Generation
    No floor is kept. The loader's floor argument receives the record's own
    generation, so it adds nothing here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from application.rp11.canonical import CanonicalError, parse_canonical

from .phase_5_0_evidence.capture_contract import sha256_hex
from .rp11_pass_a_inputs import (
    AnchorProvenance,
    AuthenticatedAnchor,
    BoundInputs,
    InputsRefused,
    load_bound_inputs,
)
from .rp11_protected_files import CURRENT_APPROVAL, CurrentApprovalDirectory, ProtectedLayout

APPROVAL_SCHEMA = "rp11-current-approval/1"

_KEYS = (
    "schema", "state", "generation", "envelope_id", "envelope_sha256", "activation_id",
    "operator", "pinned_commit", "issued_utc", "expires_utc",
)
_INACTIVE = ("revoked", "superseded", "narrowed")
_IDENTITY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_NAME = re.compile(r"[A-Za-z][A-Za-z0-9 ._-]{0,63}")
_COMMIT = re.compile(r"[0-9a-f]{40}")
_UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


class ApprovalRefused(ValueError):
    """The current approval does not cover this run. ``reason`` is a fixed,
    content-free code and ``record`` the input it was found in."""

    REASONS = frozenset({
        "layout", "overlap", "run", "instant", "lifetime", "not-canonical", "keys", "schema",
        "state", "revoked", "superseded", "narrowed", "value", "future", "expired",
        "activation", "operator", "commit",
    })

    def __init__(self, reason: str, record: str) -> None:
        if reason not in self.REASONS:
            raise ValueError("unknown approval refusal")
        self.reason = reason
        self.record = record
        super().__init__(f"{reason}: {record}")


def _require(condition: bool, reason: str, record: str = CURRENT_APPROVAL) -> None:
    if not condition:
        raise ApprovalRefused(reason, record)


def _matches(pattern: re.Pattern, value: object) -> bool:
    return type(value) is str and pattern.fullmatch(value) is not None


@dataclass(frozen=True, slots=True, kw_only=True)
class IntendedRun:
    """The one run the caller is about to start. No defaults."""

    activation_id: str
    operator: str
    pinned_commit: str

    def __post_init__(self) -> None:
        _require(
            _matches(_IDENTITY, self.activation_id) and _matches(_NAME, self.operator)
            and _matches(_COMMIT, self.pinned_commit),
            "run", "run",
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class CurrentBoundInputs:
    """The bound inputs and the approval record they were judged under.
    **Data only, not a start authorization.** It must not be stored and used
    later: a startup reads the record again."""

    inputs: BoundInputs
    approval_sha256: str
    approval_expires: datetime


def _separate(current: ProtectedLayout, inputs: ProtectedLayout) -> None:
    """Neither stated path is, or lies inside, the other, compared by component.
    Both loaders refuse symlinks. Bind-mount aliases are not detected."""
    _require(
        type(current) is ProtectedLayout and type(inputs) is ProtectedLayout, "layout", "layout"
    )
    first = current.directory[1:].split("/")
    second = inputs.directory[1:].split("/")
    shared = min(len(first), len(second))
    _require(first[:shared] != second[:shared], "overlap", "layout")


def _instant(value: object) -> datetime:
    _require(_matches(_UTC, value), "value")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise ApprovalRefused("value", CURRENT_APPROVAL) from None


def _judge(
    data: bytes, run: IntendedRun, now: datetime, max_lifetime: timedelta
) -> tuple[AuthenticatedAnchor, datetime]:
    """The anchor the record states and its expiry, only if it is active, in its
    window and for exactly this run."""
    try:
        document = parse_canonical(data)
    except CanonicalError:
        raise ApprovalRefused("not-canonical", CURRENT_APPROVAL) from None
    _require(type(document) is dict and set(document) == set(_KEYS), "keys")
    _require(document["schema"] == APPROVAL_SCHEMA, "schema")
    state = document["state"]
    if state != "active":
        raise ApprovalRefused(state if state in _INACTIVE else "state", CURRENT_APPROVAL)
    issued = _instant(document["issued_utc"])
    expires = _instant(document["expires_utc"])
    _require(issued < expires, "value")
    _require(expires - issued <= max_lifetime, "lifetime")
    _require(issued <= now, "future")
    _require(now < expires, "expired")
    _require(document["activation_id"] == run.activation_id, "activation")
    _require(document["operator"] == run.operator, "operator")
    _require(document["pinned_commit"] == run.pinned_commit, "commit")
    try:
        # The one place the provenance is asserted: the bytes came, just now, from
        # the protected keeper directory.
        anchor = AuthenticatedAnchor(
            provenance=AnchorProvenance.AUTHENTICATED_CURRENT,
            envelope_id=document["envelope_id"],
            envelope_sha256=document["envelope_sha256"],
            generation=document["generation"],
            activation_id=document["activation_id"],
        )
    except InputsRefused:
        raise ApprovalRefused("value", CURRENT_APPROVAL) from None
    return anchor, expires


def load_current_inputs(
    current_layout: ProtectedLayout,
    inputs_layout: ProtectedLayout,
    run: IntendedRun,
    plan,
    *,
    now: datetime,
    max_lifetime: timedelta,
) -> CurrentBoundInputs:
    """Read the current approval afresh and bind the inputs it names, or raise.

    Raises ``ProtectedReadRefused``, ``ApprovalRefused``, ``InputsRefused`` or
    ``PreflightRefused``; there is no partial result. Nothing is cached."""
    # Refuse bad arguments before touching the filesystem.
    _separate(current_layout, inputs_layout)
    _require(type(run) is IntendedRun, "run", "run")
    _require(
        isinstance(now, datetime) and now.utcoffset() == timedelta(0), "instant", "now"
    )
    _require(
        type(max_lifetime) is timedelta and max_lifetime > timedelta(0),
        "lifetime", "max_lifetime",
    )
    with CurrentApprovalDirectory(current_layout) as keeper:
        data = keeper.read_current()
        # Before any byte is used.
        keeper.recheck()
        anchor, expires = _judge(data, run, now, max_lifetime)
        inputs = load_bound_inputs(
            inputs_layout, anchor, plan, now=now, generation_floor=anchor.generation
        )
        bound = inputs.bound
        _require(bound.activation_id == run.activation_id, "activation", "inputs")
        _require(bound.operator == run.operator, "operator", "inputs")
        _require(bound.pinned_commit == run.pinned_commit, "commit", "inputs")
        result = CurrentBoundInputs(
            inputs=inputs, approval_sha256=sha256_hex(data), approval_expires=expires
        )
        # After every validation, so an approval revoked or replaced while they
        # ran yields nothing. Keep this last.
        keeper.recheck()
        return result


__all__ = [
    "APPROVAL_SCHEMA",
    "ApprovalRefused",
    "CurrentBoundInputs",
    "IntendedRun",
    "load_current_inputs",
]
