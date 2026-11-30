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

Publication review
    ``review_proposed_publication`` judges **proposed record bytes** that are not
    yet current, with the bundle they name at its final path (a directory named by
    the activation id; candidate layout, C-2). The record rules, the input
    composition and the run comparison are the ones above. It takes no keeper
    layout, so it reads no keeper, and it asserts no anchor as current. Its
    result identifies the bytes judged, for **publication review only**: it is
    not an approval, not permission to publish and not a start input. A startup
    still reads the keeper afresh and decides again, at its own instant.

    The result identifies the proposed record by digest and all fifteen bundle
    files by name and digest (``bundle``).

    ``require_reviewed_publication`` compares that identity with the approved
    digest, the staged record bytes and a bundle identity the issuer has taken
    again from the final path, all three supplied by the caller. The review's
    record digest must be an exact ``str`` of lowercase 64-hex before anything is
    compared with it. Both identities, the caller's and the review's, must pass
    ``is_bundle_identity`` before they are compared: the fifteen fixed names in
    order, with exact built-in types. It reads no file, holds no lock and cannot
    tell that any argument is what the caller says. In particular it **cannot tell a reverified identity from the review's
    own, passed back**; that would check nothing. A file beyond the fifteen is
    refused only if the caller's identity includes it, so the issuer must take it
    from the directory's complete listing.

    Not judged by a review: the keeper's layout or its separation from the
    bundle, files beyond the fifteen, anything after the review's last recheck of
    the bundle, and whether the window, record or A-3 state will still hold later.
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
    BundleIdentity,
    InputsRefused,
    ProposedAnchor,
    is_bundle_identity,
    load_bound_inputs,
    review_proposed_inputs,
)
from .rp11_protected_files import (
    CURRENT_APPROVAL,
    CURRENT_APPROVAL_CAP,
    CurrentApprovalDirectory,
    ProtectedLayout,
)

APPROVAL_SCHEMA = "rp11-current-approval/1"

_KEYS = (
    "schema", "state", "generation", "envelope_id", "envelope_sha256", "activation_id",
    "operator", "pinned_commit", "issued_utc", "expires_utc",
)
_INACTIVE = ("revoked", "superseded", "narrowed")
#: The record's keys that name the inputs: the fields of either kind of anchor.
_NAMED = ("envelope_id", "envelope_sha256", "generation", "activation_id")
_IDENTITY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_NAME = re.compile(r"[A-Za-z][A-Za-z0-9 ._-]{0,63}")
_COMMIT = re.compile(r"[0-9a-f]{40}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


class ApprovalRefused(ValueError):
    """The current approval does not cover this run. ``reason`` is a fixed,
    content-free code and ``record`` the input it was found in."""

    REASONS = frozenset({
        "layout", "overlap", "run", "instant", "lifetime", "not-canonical", "keys", "schema",
        "state", "revoked", "superseded", "narrowed", "value", "future", "expired",
        "activation", "operator", "commit",
        # Publication review only.
        "type", "size", "path", "reviewed",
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
) -> tuple[dict, datetime, datetime]:
    """What the record names (``_NAMED``, not yet validated), its issue instant and
    its expiry, only if it is active, in its window and for exactly this run. Says
    nothing about where ``data`` came from."""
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
    return {key: document[key] for key in _NAMED}, issued, expires


def _anchor(kind: type, **values):
    """``kind(**values)``, with a malformed named value reported against the record."""
    try:
        return kind(**values)
    except InputsRefused:
        raise ApprovalRefused("value", CURRENT_APPROVAL) from None


def _require_request(run: IntendedRun, now: datetime, max_lifetime: timedelta) -> None:
    _require(type(run) is IntendedRun, "run", "run")
    _require(
        isinstance(now, datetime) and now.utcoffset() == timedelta(0), "instant", "now"
    )
    _require(
        type(max_lifetime) is timedelta and max_lifetime > timedelta(0),
        "lifetime", "max_lifetime",
    )


def _require_bound_run(bound, run: IntendedRun) -> None:
    """The records the inputs bind are for the same run as the one intended."""
    _require(bound.activation_id == run.activation_id, "activation", "inputs")
    _require(bound.operator == run.operator, "operator", "inputs")
    _require(bound.pinned_commit == run.pinned_commit, "commit", "inputs")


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
    _require_request(run, now, max_lifetime)
    with CurrentApprovalDirectory(current_layout) as keeper:
        data = keeper.read_current()
        # Before any byte is used.
        keeper.recheck()
        named, _issued, expires = _judge(data, run, now, max_lifetime)
        # The one place the provenance is asserted: the bytes came, just now, from
        # the protected keeper directory.
        anchor = _anchor(
            AuthenticatedAnchor, provenance=AnchorProvenance.AUTHENTICATED_CURRENT, **named
        )
        inputs = load_bound_inputs(
            inputs_layout, anchor, plan, now=now, generation_floor=anchor.generation
        )
        _require_bound_run(inputs.bound, run)
        result = CurrentBoundInputs(
            inputs=inputs, approval_sha256=sha256_hex(data), approval_expires=expires
        )
        # After every validation, so an approval revoked or replaced while they
        # ran yields nothing. Keep this last.
        keeper.recheck()
        return result


# --- publication review ----------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class PublicationReview:
    """Which unpublished bytes were judged, for which run and when.
    **For publication review only: not an approval, not permission to publish and
    not a start input.** It carries no bound records."""

    #: Of the exact proposed record bytes: what the owner is asked to approve.
    record_sha256: str
    envelope_sha256: str
    a3_snapshot_sha256: str
    envelope_id: str
    generation: int
    activation_id: str
    operator: str
    pinned_commit: str
    #: The record's own ``issued_utc`` and ``expires_utc``.
    record_issued: datetime
    record_expires: datetime
    reviewed_at: datetime
    #: All fifteen bundle files judged: ``(file name, SHA-256)``, ordered by name.
    bundle: BundleIdentity


def _record_bytes(data: object, where: str) -> bytes:
    """``data``, if it is exact ``bytes`` of a size the keeper loader would read."""
    _require(type(data) is bytes, "type", where)
    _require(0 < len(data) <= CURRENT_APPROVAL_CAP, "size", where)
    return data


def review_proposed_publication(
    record: bytes,
    inputs_layout: ProtectedLayout,
    run: IntendedRun,
    plan,
    *,
    now: datetime,
    max_lifetime: timedelta,
) -> PublicationReview:
    """Judge proposed record bytes and their bundle as a startup at ``now`` would
    judge them once published, without publishing or treating them as current.

    Raises ``ProtectedReadRefused``, ``ApprovalRefused``, ``InputsRefused`` or
    ``PreflightRefused``; there is no partial result."""
    # Refuse bad arguments and a bad record before touching the filesystem.
    _require(type(inputs_layout) is ProtectedLayout, "layout", "layout")
    _require_request(run, now, max_lifetime)
    # The final path, not a staging directory.
    _require(inputs_layout.directory.rsplit("/", 1)[1] == run.activation_id, "path", "inputs")
    record = _record_bytes(record, "proposed")
    named, issued, expires = _judge(record, run, now, max_lifetime)
    reviewed = review_proposed_inputs(
        inputs_layout, _anchor(ProposedAnchor, **named), plan, now=now
    )
    _require_bound_run(reviewed, run)
    return PublicationReview(
        record_sha256=sha256_hex(record),
        envelope_sha256=reviewed.envelope_sha256,
        a3_snapshot_sha256=reviewed.a3_snapshot_sha256,
        envelope_id=reviewed.envelope_id,
        generation=reviewed.generation,
        activation_id=reviewed.activation_id,
        operator=reviewed.operator,
        pinned_commit=reviewed.pinned_commit,
        record_issued=issued,
        record_expires=expires,
        reviewed_at=now,
        bundle=reviewed.bundle,
    )


def require_reviewed_publication(
    review: PublicationReview,
    *,
    approved_sha256: str,
    staged: bytes,
    verified_bundle: BundleIdentity,
) -> None:
    """Refuse unless the approved digest and the staged bytes are both the record
    that was reviewed, and ``verified_bundle``, taken again from the final path, is
    exactly the bundle that was reviewed. For use under the issue lock. Returning
    says only that; it is not permission to swap."""
    _require(type(review) is PublicationReview, "reviewed", "review")
    # A review can be built by hand, so its type vouches for no field. The two
    # trusted here, ``record_sha256`` and ``bundle``, are each required to have
    # their form before anything is compared with them.
    _require(_matches(_SHA256, review.record_sha256), "reviewed", "review")
    _require(
        type(approved_sha256) is str and approved_sha256 == review.record_sha256,
        "reviewed", "approved",
    )
    _require(
        sha256_hex(_record_bytes(staged, "staged")) == review.record_sha256, "reviewed", "staged"
    )
    # Both shapes before any equality: a nested object must not decide the comparison.
    _require(is_bundle_identity(review.bundle), "reviewed", "review")
    # Then whole-tuple equality: no digest differs.
    _require(
        is_bundle_identity(verified_bundle) and verified_bundle == review.bundle,
        "reviewed", "bundle",
    )


__all__ = [
    "APPROVAL_SCHEMA",
    "ApprovalRefused",
    "CurrentBoundInputs",
    "IntendedRun",
    "PublicationReview",
    "load_current_inputs",
    "require_reviewed_publication",
    "review_proposed_publication",
]
