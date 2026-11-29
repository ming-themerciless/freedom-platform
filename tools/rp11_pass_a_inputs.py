"""RP-11 Pass A preflight inputs: protected load, anchored pins, A-3, then binding.

**Review precursor. Not wired, not covered, not authority.** Nothing operational
imports this module. It has no command line and no caller. A result **authorizes
no start**, acquisition or host act. No layout, trust delivery method, record or
grant is chosen or created here.

Order, each step able to refuse and none able to repair an earlier one. The
protected directory stays open through all of them:

1. the envelope is read from the protected directory and must have the digest
   the **anchor** states;
2. the nine records, the A-3 snapshot and its four view records are read from
   the same open directory, each against the digest the envelope states, and
   the directory and leaf bindings are rechecked;
3. the preflight's ``bind_records`` judges the records at the supplied instant;
4. the A-3 snapshot and views are judged at that same instant;
5. the directory and leaf bindings are rechecked again, immediately before the
   result is returned.

   This is still a point-in-time check. A change after that last recheck is not
   seen, and nothing is locked.

Bytes
    Every public function that takes envelope, snapshot or view bytes requires
    exact ``bytes``, non-empty and within the loader's cap for that ``Role``,
    before hashing or parsing them.

Anchor
    ``AuthenticatedAnchor`` is an argument the caller constructs. Constructing it
    is the caller's assertion that the envelope digest, identity, generation and
    activation came, **currently**, from an authenticated source independent of
    the protected directory. This module cannot check that and defines no way to
    deliver it. No expected value is computed from the envelope's own bytes.

    ``generation_floor`` is the highest generation the caller already knows. An
    older one is a known rollback. Nothing here stores it, and **no rollback or
    revocation the caller does not know of can be detected**.

Digest chain (acyclic)::

    records ◀─ four A-3 views ◀─ A-3 snapshot ◀─ pin envelope ◀─ anchor
       ▲________________________________________________│

A-3
    A point-in-time judgement, ``issued <= now < expires``. Activity is a
    structured ``state`` field; no prose is searched. Each view names its source
    document and that document's digest. **The source documents are not read**:
    that a view reflects its source is vouched for by whoever fixed the pins.
    The "prompt identifier" has no counterpart in the nine records, so it is
    compared with the envelope's; its digest is also compared with the one the
    records bind.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, fields
from datetime import datetime, timedelta, timezone
from enum import Enum
from types import MappingProxyType
from typing import Mapping

from application.rp11.canonical import CanonicalError, canonical_bytes, parse_canonical

from .phase_5_0_evidence.capture_contract import sha256_hex
from .rp11_pass_a_preflight import (
    BANDS,
    CAPTURE_ROOT,
    HOST,
    PASS_ID,
    BoundRecords,
    Records,
    TrustRoot,
    bind_records,
)
from .rp11_protected_files import SIZE_CAPS, ProtectedDirectory, ProtectedLayout, Role

ENVELOPE_SCHEMA = "rp11-pin-envelope/1"
SNAPSHOT_SCHEMA = "rp11-a3-snapshot/1"
VIEW_SCHEMA = "rp11-a3-view/1"
AUTHORITY_SCHEMA = "rp11-a3-authority/1"

#: The four A-3 current-state roles, each with the one source it stands for.
VIEW_SOURCES = MappingProxyType({
    Role.VIEW_HANDOVER: "docs/review/Handover information",
    Role.VIEW_DISPOSABLE_SERVER: "docs/operations/disposable-test-server.md",
    Role.VIEW_STATUS: "docs/project-management/status.md",
    Role.VIEW_PLAN_SECTION_20: "docs/implementation-plan.md#20",
})

#: The nine records, in the preflight's own names.
RECORD_NAMES: tuple[str, ...] = tuple(f.name for f in fields(Records))
_TRUST_KEYS: tuple[str, ...] = tuple(f.name for f in fields(TrustRoot))

_ENVELOPE_KEYS = (
    "schema", "envelope_id", "generation", "prompt_id", "prompt_sha256", "trust",
    "a3_snapshot_sha256", "views",
)
_COMMON_KEYS = (
    "schema", "generation", "state", "prompt_id", "prompt_sha256", "pinned_commit",
    "authority_sha256", "scope",
)
_SNAPSHOT_KEYS = (*_COMMON_KEYS, "issued_utc", "expires_utc", "views")
_VIEW_KEYS = (*_COMMON_KEYS, "role", "source", "source_sha256")
_SCOPE_KEYS = ("activation_id", "pass_id", "host", "capture_root", "operator", "bands")
#: Every state other than ``active`` refuses; these three say why.
_INACTIVE = ("revoked", "superseded", "narrowed")

_HEX64 = re.compile(r"[0-9a-f]{64}")
_IDENTITY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


class InputsRefused(ValueError):
    """An anchor, envelope or A-3 refusal. ``reason`` is a fixed, content-free
    code and ``record`` the input it was found in. The loader and the binding
    raise their own refusal types."""

    REASONS = frozenset({
        "anchor", "provenance", "instant", "rollback", "not-canonical", "keys", "schema",
        "value", "identity", "generation", "scope", "not-distinct", "state", "revoked",
        "superseded", "narrowed", "future", "expired", "prompt", "commit", "authority",
        "pins", "role", "type", "size",
    })

    def __init__(self, reason: str, record: str) -> None:
        if reason not in self.REASONS:
            raise ValueError("unknown input refusal")
        self.reason = reason
        self.record = record
        super().__init__(f"{reason}: {record}")


def _require(condition: bool, reason: str, record: str) -> None:
    if not condition:
        raise InputsRefused(reason, record)


def _digest(value: object) -> bool:
    return type(value) is str and _HEX64.fullmatch(value) is not None


def _identity(value: object) -> bool:
    return type(value) is str and _IDENTITY.fullmatch(value) is not None


def _generation(value: object) -> bool:
    return type(value) is int and value >= 1


# --- the anchor ------------------------------------------------------------------------


class AnchorProvenance(Enum):
    #: The caller obtained the anchor, current, from an authenticated source.
    AUTHENTICATED_CURRENT = "authenticated-current"
    #: Anything less. Always refused.
    UNCONFIRMED = "unconfirmed"


@dataclass(frozen=True, slots=True, kw_only=True)
class AuthenticatedAnchor:
    """What is currently expected, from outside the protected directory. No defaults."""

    provenance: AnchorProvenance
    envelope_id: str
    envelope_sha256: str
    generation: int
    activation_id: str

    def __post_init__(self) -> None:
        _require(self.provenance is AnchorProvenance.AUTHENTICATED_CURRENT, "provenance", "anchor")
        _require(
            _identity(self.envelope_id) and _identity(self.activation_id)
            and _digest(self.envelope_sha256) and _generation(self.generation),
            "anchor", "anchor",
        )


# --- the pin envelope ------------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class PinEnvelope:
    """The pins an accepted envelope fixes."""

    envelope_id: str
    envelope_sha256: str
    generation: int
    prompt_id: str
    prompt_sha256: str
    trust: TrustRoot
    a3_snapshot_sha256: str
    #: View role to the digest of its record.
    views: Mapping[Role, str]


def _bounded(data: object, role: Role) -> bytes:
    """``data``, if it is exact ``bytes`` of a size ``role``'s file could have."""
    _require(type(data) is bytes, "type", role.value)
    _require(0 < len(data) <= SIZE_CAPS[role], "size", role.value)
    return data


def _document(data: bytes, keys: tuple[str, ...], schema: str, record: str) -> dict:
    try:
        document = parse_canonical(data)
    except CanonicalError:
        raise InputsRefused("not-canonical", record) from None
    _require(type(document) is dict and set(document) == set(keys), "keys", record)
    _require(document["schema"] == schema, "schema", record)
    return document


def _closed(value: object, keys: tuple[str, ...], record: str) -> dict:
    _require(type(value) is dict and set(value) == set(keys), "keys", record)
    return value


def accept_envelope(
    data: bytes, anchor: AuthenticatedAnchor, *, generation_floor: int
) -> PinEnvelope:
    """The pins in ``data``, only if ``data`` is what the anchor currently expects.

    Type and size are checked first; the digest is compared before anything is
    parsed."""
    record = Role.PIN_ENVELOPE.value
    _require(type(anchor) is AuthenticatedAnchor, "provenance", "anchor")
    _require(_generation(generation_floor), "value", "generation_floor")
    _require(anchor.generation >= generation_floor, "rollback", "anchor")
    data = _bounded(data, Role.PIN_ENVELOPE)
    _require(sha256_hex(data) == anchor.envelope_sha256, "pins", record)
    document = _document(data, _ENVELOPE_KEYS, ENVELOPE_SCHEMA, record)
    _require(document["envelope_id"] == anchor.envelope_id, "identity", record)
    _require(
        _generation(document["generation"]) and document["generation"] == anchor.generation,
        "generation", record,
    )
    _require(
        _identity(document["prompt_id"]) and _digest(document["prompt_sha256"])
        and _digest(document["a3_snapshot_sha256"]),
        "value", record,
    )
    # ``TrustRoot`` validates its own values.
    trust = TrustRoot(**_closed(document["trust"], _TRUST_KEYS, record))
    _require(trust.activation_id == anchor.activation_id, "scope", record)
    names = _closed(document["views"], tuple(r.value for r in VIEW_SOURCES), record)
    _require(all(_digest(v) for v in names.values()), "value", record)
    views = MappingProxyType({role: names[role.value] for role in VIEW_SOURCES})
    leaves = [
        *(getattr(trust, f"{name}_sha256") for name in RECORD_NAMES),
        document["a3_snapshot_sha256"],
        *views.values(),
    ]
    _require(len(set(leaves)) == len(leaves), "not-distinct", record)
    return PinEnvelope(
        envelope_id=anchor.envelope_id,
        envelope_sha256=anchor.envelope_sha256,
        generation=anchor.generation,
        prompt_id=document["prompt_id"],
        prompt_sha256=document["prompt_sha256"],
        trust=trust,
        a3_snapshot_sha256=document["a3_snapshot_sha256"],
        views=views,
    )


# --- A-3 -------------------------------------------------------------------------------


def authority_digest(trust: TrustRoot) -> str:
    """The authority binding a snapshot must name: the exact nine records."""
    return sha256_hex(canonical_bytes({
        "schema": AUTHORITY_SCHEMA,
        "records": {name: getattr(trust, f"{name}_sha256") for name in RECORD_NAMES},
    }))


def _instant(value: object, record: str) -> datetime:
    _require(type(value) is str and _UTC.fullmatch(value) is not None, "value", record)
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise InputsRefused("value", record) from None


def _statement(document: dict, envelope: PinEnvelope, record: str) -> None:
    """What the snapshot and every view must each say, identically."""
    state = document["state"]
    if state != "active":
        raise InputsRefused(state if state in _INACTIVE else "state", record)
    _require(
        _generation(document["generation"]) and document["generation"] == envelope.generation,
        "generation", record,
    )
    _require(
        (document["prompt_id"], document["prompt_sha256"])
        == (envelope.prompt_id, envelope.prompt_sha256),
        "prompt", record,
    )
    trust = envelope.trust
    _require(document["pinned_commit"] == trust.pinned_commit, "commit", record)
    _require(document["authority_sha256"] == authority_digest(trust), "authority", record)
    scope = _closed(document["scope"], _SCOPE_KEYS, record)
    # Exact equality: a narrower or wider scope is not this activation.
    _require(
        scope == {
            "activation_id": trust.activation_id,
            "pass_id": PASS_ID,
            "host": HOST,
            "capture_root": CAPTURE_ROOT,
            "operator": trust.operator,
            "bands": list(BANDS),
        },
        "scope", record,
    )


def check_current_state(
    snapshot: bytes, views: Mapping[Role, bytes], envelope: PinEnvelope, *, now: datetime
) -> None:
    """A-3 at ``now``: one snapshot and exactly the four views, all agreeing."""
    record = Role.A3_SNAPSHOT.value
    _require(
        isinstance(now, datetime) and now.utcoffset() == timedelta(0), "instant", "now"
    )
    _require(set(views) == set(VIEW_SOURCES), "role", record)
    # All five are bounded before any is hashed, and each view is taken once, so
    # the bytes parsed are the bytes checked.
    snapshot = _bounded(snapshot, Role.A3_SNAPSHOT)
    bodies = {role: _bounded(views[role], role) for role in VIEW_SOURCES}
    _require(sha256_hex(snapshot) == envelope.a3_snapshot_sha256, "pins", record)
    document = _document(snapshot, _SNAPSHOT_KEYS, SNAPSHOT_SCHEMA, record)
    _statement(document, envelope, record)
    issued = _instant(document["issued_utc"], record)
    expires = _instant(document["expires_utc"], record)
    _require(issued < expires, "value", record)
    _require(issued <= now, "future", record)
    _require(now < expires, "expired", record)
    pinned = _closed(document["views"], tuple(r.value for r in VIEW_SOURCES), record)
    _require(
        pinned == {role.value: digest for role, digest in envelope.views.items()}, "pins", record
    )
    for role, source in VIEW_SOURCES.items():
        name = role.value
        _require(sha256_hex(bodies[role]) == envelope.views[role], "pins", name)
        view = _document(bodies[role], _VIEW_KEYS, VIEW_SCHEMA, name)
        _require(view["role"] == name, "role", name)
        _require(view["source"] == source and _digest(view["source_sha256"]), "role", name)
        _statement(view, envelope, name)


# --- composition -----------------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class BoundInputs:
    """The bound records and which snapshot they were judged with.
    **Not a start authorization.**"""

    bound: BoundRecords
    envelope_id: str
    envelope_sha256: str
    a3_snapshot_sha256: str
    generation: int


def load_bound_inputs(
    layout: ProtectedLayout,
    anchor: AuthenticatedAnchor,
    plan,
    *,
    now: datetime,
    generation_floor: int,
) -> BoundInputs:
    """Load, pin, bind and check A-3, or raise.

    Raises ``ProtectedReadRefused``, ``InputsRefused`` or ``PreflightRefused``;
    there is no partial result. ``plan`` is read once (see ``bind_records``)."""
    # Refuse a bad anchor or instant before touching the filesystem.
    _require(type(anchor) is AuthenticatedAnchor, "provenance", "anchor")
    _require(
        isinstance(now, datetime) and now.utcoffset() == timedelta(0), "instant", "now"
    )
    _require(_generation(generation_floor), "value", "generation_floor")
    _require(anchor.generation >= generation_floor, "rollback", "anchor")
    with ProtectedDirectory(layout) as directory:
        envelope = accept_envelope(
            directory.read(Role.PIN_ENVELOPE, sha256=anchor.envelope_sha256),
            anchor,
            generation_floor=generation_floor,
        )
        records = Records(**{
            name: directory.read(Role(name), sha256=getattr(envelope.trust, f"{name}_sha256"))
            for name in RECORD_NAMES
        })
        snapshot = directory.read(Role.A3_SNAPSHOT, sha256=envelope.a3_snapshot_sha256)
        views = {
            role: directory.read(role, sha256=digest) for role, digest in envelope.views.items()
        }
        # Before any byte is used.
        directory.recheck()
        bound = bind_records(records, envelope.trust, plan, now=now)
        _require(
            bound.expectations.prompt_sha256 == envelope.prompt_sha256,
            "prompt", Role.PIN_ENVELOPE.value,
        )
        check_current_state(snapshot, views, envelope, now=now)
        result = BoundInputs(
            bound=bound,
            envelope_id=envelope.envelope_id,
            envelope_sha256=envelope.envelope_sha256,
            a3_snapshot_sha256=envelope.a3_snapshot_sha256,
            generation=envelope.generation,
        )
        # After every validation, so nothing replaced while they ran is returned
        # as bound. Keep this last.
        directory.recheck()
        return result


__all__ = [
    "AnchorProvenance",
    "AuthenticatedAnchor",
    "BoundInputs",
    "InputsRefused",
    "PinEnvelope",
    "RECORD_NAMES",
    "VIEW_SOURCES",
    "accept_envelope",
    "authority_digest",
    "check_current_state",
    "load_bound_inputs",
]
