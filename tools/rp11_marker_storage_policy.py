"""RP-11 Pass A: selected storage and authority policy for activation, and its judge.

**Review precursor. Not wired, not covered, not authority.** Its only importers are
the equally unwired ``rp11_evidence_root``, which reads its selected evidence root
constants, and ``rp11_evidence_set``, which reads its evidence set selections and
which nothing imports, and the equally unwired ``rp11_evidence_set_writer``, which
reads its selections and authority and which nothing imports, and the equally unwired
held-lock orchestrator ``rp11_evidence_publication``, which reads its selections and
judgements and which nothing imports. It has no command line, caller or startup
hook. It performs no I/O: it
reads no file, clock, environment or process, writes, creates and removes
nothing, and takes bytes and instants as arguments. **No directory, lock,
candidate, marker, evidence, approval, identity or retained set exists**, and it
provisions, publishes and deletes none. It removes no refusal:
``mount-residual-host-unattested`` stays.

Three different things, never conflated
    * **Selected future policy** (owner assignment, 2026-12-02): the constants
      here. They state what a later, separately authorized provisioning and
      wiring is to do.
    * **Observed state**: none. No constant here says that any host has anything.
    * **Authorship**: none. A digest shows identity and consistency. An identity
      and role in a record are stated, compared with an allowlist and **not
      authenticated**. Fabricated bytes that match each other pass.

Storage (selected, not observed)
    ``KEEPER`` is the already reviewed keeper. Its one pre-existing issue and
    revocation lock, ``LOCK_NAME``, **is the only lock**; nothing here adds one
    for the evidence root. The inactive candidate and the marker are
    ``CANDIDATE_NAME`` and ``MARKER_NAME`` in the keeper, beside the current
    record, which neither replaces. Keeper ``root:root`` ``0755``, lock
    ``root:root`` ``0600``, published files ``root:root`` ``0444``.

    ``EVIDENCE_ROOT`` is a separate sibling. It holds mount tables that can name
    remote hosts, shares or users, so it is not public: the root and each set
    directory ``0700``, each file ``0400`` (as TM-8 describes). Every ancestor of
    both is root-owned and not group- or world-writable, with no sticky
    exception. Version 9 of the pinned trust-model record names the root and every
    set as protected objects and states this selection in TM-8, with the further
    requirements that the root and each set directory have no POSIX access or
    default ACL, and that each set file be a regular file without a POSIX ACL and
    with one hard link. **Nothing here judges any of those requirements, and
    nothing here observes any set object.** The unwired ``rp11_evidence_set``
    states a metadata observer and judge of one selected set and, separately, a
    content load that returns ``EvidenceFile`` values and verifies nothing, and two
    reviews that each give exactly one load's values to one judgement here,
    ``pre_publication_problems`` or ``retained_activation_problems``; nothing calls
    either review.

The evidence set
    One directory, ``<activation id>.<attempt id>``, written once, holding
    exactly ``SET_FILES``:

    * the **core files** (``CORE_FILES``): the exact candidate, marker,
      pre-issue record, one evidence file for each of TM-1 to TM-8, the mount
      table, residual snapshot and acceptance, and the activation facts (attempt,
      host, attestor, confirmer, lock acquisition, candidate read-back instant);
    * ``MANIFEST_NAME``: names, SHA-256 and length of the core files, with the
      activation and attempt. **It does not list itself or the approval.** It is
      rebuilt here and compared whole. Its SHA-256 is the **core identity**;
    * ``APPROVAL_NAME``: the owner approval, which names the core identity.

    The **set identity** (``set_identity``) is computed from the core identity
    and the approval digest. It is stored in neither, so no digest has a cycle.
    A missing, extra, repeated, oversize, non-canonical or altered file refuses.
    A name outside the set, a staging directory or a private temporary file is
    no part of a set and is never authority. Nothing here may hold a secret or
    player data; the opaque evidence bytes are **not inspected**, so that is the
    writer's obligation.

Authority (selected)
    Filesystem mutation, issue, revocation, reconciliation, manual recovery and
    any later disposal: effective uid 0 only (``mutation_authority_problems``).
    Both judgements below require the caller's effective uid and apply this rule:
    ``issue`` for pre-publication, ``reconciliation`` for retained recovery.
    The capture identity, agents, input suppliers, attestors and confirmers
    cannot write. An ordinary future startup read stays read-only under at least
    ``LOCK_SH``; the writing acts hold ``LOCK_EX``. **uid 0 is not approval**:
    the attending owner is a separate required human.

    Attestor, confirmer and owner are each allowed only as an exact
    ``(identity, role)`` pair of ``ActorAllowlists``, with the one selected role
    of its act. No default, wildcard, prefix or case folding. No identity is
    chosen here. One identity may be listed for several acts; **no two-person
    rule exists**.

The owner approval (``rp11-activation-owner-approval/1``)
    Fresh for one attempt and one lock acquisition. It names the owner, the
    activation, attempt id and start, candidate, marker, core identity, the lock
    name, acquisition id and instant, its own instant and expiry, and the one
    scope ``publish-this-marker``. Required order: attempt start <= lock acquired
    <= candidate read-back <= confirmation observation <= marker attestation <=
    approval <= now < approval expiry <= candidate expiry.

    **It grants only permission to publish that exact marker.** It does not show
    that publication occurred or that any host claim is true.

Order a later writer is to follow, under one unbroken ``LOCK_EX``
    candidate read-back; residual snapshot and acceptance already kept under the
    evidence root (TM-8 covers only bytes kept by the observation); confirmation;
    core assembled; owner asked; set written to a private staging directory,
    synced and named without replacing; named set read again and judged by
    ``pre_publication_problems``; marker published. **No orchestrating writer
    exists.** The unwired ``rp11_evidence_set_writer`` performs only the staging,
    sync, no-replace naming and read-back of one set, takes no lock and judges
    nothing; the unwired publisher has none of the owner or evidence steps.

The existing 30-second window
    ``MAX_OBSERVATION_TO_PUBLICATION`` is the publisher's reviewed bound, held
    equal to it by a test. ``pre_publication_problems`` refuses when more than that
    lies between the marker's ``observed_to_utc`` and ``now``. The owner's answer,
    the set write and the named-set read all fall inside it, and nothing extends
    it. It is a constraint a later writer and rehearsal must meet. ``now`` is the
    caller's statement, so a writer must read the clock **after** the named set is
    read again. The publisher's own later deadline checks still apply. The retained
    judgement does not apply the bound: recovery necessarily comes later.

Two judgements
    Neither has a default for ``effective_uid``. An unauthorized one returns only
    ``writer-unauthorized``, and nothing else is judged. So neither is a judgement
    for an ordinary read; none is written here.
    ``pre_publication_problems`` also takes the live lock acquisition and mount
    table, and applies the 30-second window. ``retained_activation_problems`` is for a later recovery: attempt,
    attestor, confirmer, lock acquisition, instants, table and every evidence
    byte come from the retained set. The caller states only which directory it
    read, the keeper's candidate and marker, the current host, the deployment
    allowlists and the clock. It **cannot show that the lock was really held** or
    that an earlier attempt's identifiers were not reused unstated.

    Both return fixed problem codes. Empty means the stated bytes are consistent
    and unexpired. It adopts, activates and publishes nothing.

Retention
    The candidate, marker, core evidence and approval are one logical set, kept
    at least ``MIN_RETENTION`` after the later of candidate expiry and explicit
    revocation. A manual-recovery or incident hold forbids disposal. **No
    deletion exists**, and ``disposal_problems`` always refuses with
    ``DISPOSAL_UNDEFINED``: disposal needs a later attended, reviewed procedure.

Not done here
    Authentication of any identity, provisioning, any wiring of the unwired storage
    writer precursor or of a loader,
    metadata, ACL or mount judgement of the evidence root (**required before any
    writer, loader or recovery is wired to it**; the unwired ``rp11_evidence_root``
    and ``rp11_evidence_set`` state them for the root and for one set, keep their
    blockers and are called by nothing here), disposal and manual recovery
    procedures, revocation mechanics (including how the two fixed keeper
    names are freed for a later activation), startup wiring and rehearsal.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from types import MappingProxyType
from typing import Mapping

from application.rp11.canonical import CanonicalError, canonical_bytes, parse_canonical

from . import rp11_activation_marker as _marker
from .rp11_host_attestation_contract import (
    _instant,
    _text,
    ASSUMPTIONS,
    CONFIRMED_ASSUMPTIONS,
    MAX_ATTESTATION,
    MAX_EVIDENCE,
    PRE_ISSUE_ASSUMPTIONS,
    Attestor,
    Evidence,
    HostAttestation,
    HostIdentity,
)
from .rp11_issuance_policy import (
    _attempt_id,
    _hex64,
    _is_table,
    _utc,
    ATTENDING_OWNER,
    CANDIDATE_LAYOUT,
    Attempt,
    MountFacts,
    MountResidualEvidence,
)

# --- selected future storage. **Not observed, and no authority to provision** -------------

KEEPER = CANDIDATE_LAYOUT.keeper
#: The keeper's one pre-existing issue and revocation lock. There is no other.
LOCK_NAME = ".lock"
CANDIDATE_NAME = "approval-candidate.json"
MARKER_NAME = "activation-marker.json"
EVIDENCE_ROOT = "/var/lib/fb-rp11-activation-evidence"

OWNER_UID = 0
OWNER_GID = 0
KEEPER_MODE = 0o755
LOCK_MODE = 0o600
PUBLISHED_MODE = 0o444
EVIDENCE_DIRECTORY_MODE = 0o700
EVIDENCE_FILE_MODE = 0o400
ANCESTOR_UIDS: frozenset[int] = frozenset({0})
STICKY_ANCESTORS: frozenset[str] = frozenset()

# --- selected authority ------------------------------------------------------------------

WRITER_UID = 0
#: Every act that changes, or decides a change to, what is stored.
MUTATING_OPERATIONS: tuple[str, ...] = (
    "filesystem-mutation", "issue", "revocation", "reconciliation", "manual-recovery",
    "disposal",
)

ATTESTOR_ROLE = "rp11-host-attestor"
CONFIRMER_ROLE = "rp11-confirmation-observer"
OWNER_ROLE = ATTENDING_OWNER

#: The publisher's reviewed bound from the marker's observation end, held equal to
#: ``rp11_marker_publication.MAX_OBSERVATION_TO_PUBLICATION`` by a test. This pure
#: module does not import the publisher.
MAX_OBSERVATION_TO_PUBLICATION = timedelta(seconds=30)

# --- retention ---------------------------------------------------------------------------

MIN_RETENTION = timedelta(days=90)
NO_HOLD = "none"
HOLD_MANUAL_RECOVERY = "manual-recovery"
HOLD_INCIDENT = "incident"
HOLDS: tuple[str, ...] = (NO_HOLD, HOLD_MANUAL_RECOVERY, HOLD_INCIDENT)
#: Added to every disposal judgement. No disposal procedure exists.
DISPOSAL_UNDEFINED: tuple[str, ...] = ("evidence-disposal-procedure-undefined",)

# --- the evidence set --------------------------------------------------------------------

FACTS_SCHEMA = "rp11-activation-facts/1"
MANIFEST_SCHEMA = "rp11-activation-evidence-manifest/1"
SET_IDENTITY_SCHEMA = "rp11-activation-evidence-set/1"
APPROVAL_SCHEMA = "rp11-activation-owner-approval/1"
APPROVAL_SCOPE = "publish-this-marker"

CANDIDATE_FILE = "candidate.json"
MARKER_FILE = "marker.json"
FACTS_NAME = "activation-facts.json"
PRE_ISSUE_NAME = "pre-issue-attestation.json"
MOUNT_TABLE_NAME = "mount-table.json"
SNAPSHOT_NAME = "mount-snapshot.json"
ACCEPTANCE_NAME = "mount-acceptance.json"
#: One file for each assumption, in the order of ``ASSUMPTIONS``.
EVIDENCE_NAMES: Mapping[str, str] = MappingProxyType(
    {name: f"evidence-{name.lower()}.bin" for name in ASSUMPTIONS}
)
MANIFEST_NAME = "core-manifest.json"
APPROVAL_NAME = "owner-approval.json"

MAX_FACTS = 4_096
MAX_MANIFEST = 8_192
MAX_APPROVAL = 4_096
#: The marker, acceptance, snapshot and table bounds are held equal to the
#: publisher's, the acceptance's and the collector's by a test.
MAX_MARKER = MAX_ATTESTATION
MAX_ACCEPTANCE = 8_192
MAX_SNAPSHOT = 8 << 20
MAX_MOUNT_TABLE = 1 << 20
MAX_TABLE_MOUNTS = 1_024

#: Every core file and its size cap.
CORE_FILES: Mapping[str, int] = MappingProxyType({
    CANDIDATE_FILE: _marker.MAX_CANDIDATE,
    MARKER_FILE: MAX_MARKER,
    FACTS_NAME: MAX_FACTS,
    PRE_ISSUE_NAME: MAX_ATTESTATION,
    **{name: MAX_EVIDENCE for name in EVIDENCE_NAMES.values()},
    MOUNT_TABLE_NAME: MAX_MOUNT_TABLE,
    SNAPSHOT_NAME: MAX_SNAPSHOT,
    ACCEPTANCE_NAME: MAX_ACCEPTANCE,
})
#: Exactly what a set directory holds.
SET_FILES: Mapping[str, int] = MappingProxyType(
    {**CORE_FILES, MANIFEST_NAME: MAX_MANIFEST, APPROVAL_NAME: MAX_APPROVAL}
)

_FACTS_FIELDS = frozenset({
    "schema", "activation_id", "attempt_id", "attempt_started_utc", "host", "attestor",
    "confirmer", "lock", "candidate_read_back_utc",
})
_HOST_FIELDS = frozenset({"nodename", "machine_id_sha256", "boot_id_sha256"})
_ACTOR_FIELDS = frozenset({"identity", "role"})
_LOCK_FIELDS = frozenset({"name", "acquisition_id", "acquired_utc"})
_APPROVAL_FIELDS = frozenset({
    "schema", "scope", "activation_id", "attempt_id", "attempt_started_utc",
    "candidate_sha256", "candidate_size", "marker_sha256", "marker_size",
    "core_manifest_sha256", "core_manifest_size", "owner", "lock", "approved_utc",
    "expires_utc",
})
_MOUNT_FIELDS = frozenset({
    "mount_id", "parent_id", "dev", "root", "point", "options", "optional", "fs_type",
    "source", "super_options",
})
_MOUNT_WORDS = ("options", "optional", "super_options")


class PolicyRefused(ValueError):
    """An allowlist that is not an exact, explicit one."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ActorAllowlists:
    """Who may perform each human act: exact ``(identity, role)`` pairs, supplied
    by the deployment. **No field has a default and no identity is chosen here.**
    Being listed authenticates nobody."""

    attestors: frozenset[tuple[str, str]]
    confirmers: frozenset[tuple[str, str]]
    owners: frozenset[tuple[str, str]]

    def __post_init__(self) -> None:
        for allowed, role in (
            (self.attestors, ATTESTOR_ROLE),
            (self.confirmers, CONFIRMER_ROLE),
            (self.owners, OWNER_ROLE),
        ):
            if not (
                type(allowed) is frozenset and allowed
                and all(
                    type(pair) is tuple and len(pair) == 2
                    and all(type(part) is str for part in pair)
                    # Matching is exact; a pattern character is refused so that
                    # nobody believes it matches more than itself.
                    and _text(pair[0]) and not set("*?") & set(pair[0])
                    and pair[1] == role
                    for pair in allowed
                )
            ):
                raise PolicyRefused(f"allowlist: {role}")


@dataclass(frozen=True, slots=True, kw_only=True)
class LockAcquisition:
    """One acquisition of the keeper lock, as its holder states it: a new random
    32-hex id for each, and when. **It shows no lock is held.**"""

    acquisition_id: str
    acquired_utc: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidenceFile:
    """One entry of a set directory's complete listing and its bytes. **It claims
    nothing**, and nothing about owner, mode or storage."""

    name: str
    raw: bytes


def mutation_authority_problems(operation: str, *, effective_uid: int) -> tuple[str, ...]:
    """Why this effective uid may not perform this mutating act. **Empty is not
    approval of anything**, and says nothing about who the process is."""
    if type(operation) is not str or operation not in MUTATING_OPERATIONS:
        return ("authority-operation",)
    # ``type``: ``False`` equals 0.
    if type(effective_uid) is not int or effective_uid != WRITER_UID:
        return ("writer-unauthorized",)
    return ()


def publication_policy_values(actors: ActorAllowlists) -> dict:
    """The selected values as the keyword arguments of the existing publisher's
    ``PublicationPolicy``, so that no second policy type or lock is made. It builds
    no policy object and enforces nothing: that type knows no owner and no role
    restriction."""
    if type(actors) is not ActorAllowlists:
        raise PolicyRefused("allowlist")
    return {
        "directory": KEEPER, "lock_name": LOCK_NAME, "candidate_name": CANDIDATE_NAME,
        "marker_name": MARKER_NAME, "owner_uid": OWNER_UID, "owner_gid": OWNER_GID,
        "directory_mode": KEEPER_MODE, "file_mode": PUBLISHED_MODE, "lock_mode": LOCK_MODE,
        "ancestor_uids": ANCESTOR_UIDS, "sticky_ancestors": STICKY_ANCESTORS,
        "writer_uids": frozenset({WRITER_UID}), "attestors": actors.attestors,
        "confirmers": actors.confirmers, "retention": MIN_RETENTION,
    }


# --- canonical forms ---------------------------------------------------------------------


def set_name(activation_id: str, attempt_id: str) -> str:
    """The name of one attempt's set directory under ``EVIDENCE_ROOT``."""
    if not (_marker._activation(activation_id) and _attempt_id(attempt_id)):
        raise PolicyRefused("set-name")
    return f"{activation_id}.{attempt_id}"


def set_identity(core_manifest: bytes, owner_approval: bytes) -> str:
    """The identity of a whole set. **Computed, never stored in the set**, and no
    statement that either argument is valid."""
    if type(core_manifest) is not bytes or type(owner_approval) is not bytes:
        raise PolicyRefused("set-identity")
    return _sha(canonical_bytes({
        "schema": SET_IDENTITY_SCHEMA,
        "core_manifest_sha256": _sha(core_manifest),
        "owner_approval_sha256": _sha(owner_approval),
    }))


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _document(raw: bytes) -> object:
    try:
        return parse_canonical(raw)
    except CanonicalError:
        return None


def _object(value: object, fields: frozenset[str]) -> bool:
    return type(value) is dict and value.keys() == fields


def _lock_form(value: object) -> bool:
    return (
        _object(value, _LOCK_FIELDS) and value["name"] == LOCK_NAME
        and _attempt_id(value["acquisition_id"])
        and _instant(value["acquired_utc"]) is not None
    )


def _actor_form(value: object) -> bool:
    return _object(value, _ACTOR_FIELDS) and _text(value["identity"]) and _text(value["role"])


def _facts_form(value: object) -> bool:
    if not _object(value, _FACTS_FIELDS):
        return False
    host = value["host"]
    return (
        value["schema"] == FACTS_SCHEMA
        and _marker._activation(value["activation_id"])
        and _attempt_id(value["attempt_id"])
        and _instant(value["attempt_started_utc"]) is not None
        and _object(host, _HOST_FIELDS) and _text(host["nodename"])
        and _hex64(host["machine_id_sha256"]) and _hex64(host["boot_id_sha256"])
        and _actor_form(value["attestor"]) and _actor_form(value["confirmer"])
        and _lock_form(value["lock"])
        and _instant(value["candidate_read_back_utc"]) is not None
    )


def _approval_form(value: object) -> bool:
    def length(item: object) -> bool:
        return type(item) is int and item > 0

    return (
        _object(value, _APPROVAL_FIELDS)
        and value["schema"] == APPROVAL_SCHEMA and value["scope"] == APPROVAL_SCOPE
        and _marker._activation(value["activation_id"])
        and _attempt_id(value["attempt_id"])
        and all(_hex64(value[n]) for n in (
            "candidate_sha256", "marker_sha256", "core_manifest_sha256",
        ))
        and all(length(value[n]) for n in (
            "candidate_size", "marker_size", "core_manifest_size",
        ))
        and _actor_form(value["owner"]) and _lock_form(value["lock"])
        and all(_instant(value[n]) is not None for n in (
            "attempt_started_utc", "approved_utc", "expires_utc",
        ))
    )


def _mount_table(raw: bytes) -> tuple[MountFacts, ...] | None:
    """The table of exact canonical bytes, or ``None``."""
    items = _document(raw)
    if type(items) is not list or not 0 < len(items) <= MAX_TABLE_MOUNTS:
        return None
    if not all(
        _object(item, _MOUNT_FIELDS) and all(type(item[n]) is list for n in _MOUNT_WORDS)
        for item in items
    ):
        return None
    table = tuple(
        MountFacts(**{**item, **{n: tuple(item[n]) for n in _MOUNT_WORDS}}) for item in items
    )
    return table if _is_table(table) else None


def _manifest(facts: dict, files: Mapping[str, bytes]) -> bytes:
    """The one core manifest of these facts and core bytes."""
    return canonical_bytes({
        "schema": MANIFEST_SCHEMA,
        "activation_id": facts["activation_id"],
        "attempt_id": facts["attempt_id"],
        "attempt_started_utc": facts["attempt_started_utc"],
        "files": [
            {"name": name, "sha256": _sha(files[name]), "size": len(files[name])}
            for name in sorted(CORE_FILES)
        ],
    })


def _listing(files: object) -> tuple[dict[str, bytes], list[str]]:
    """Exactly the set's files by name, each within its cap."""
    if type(files) is not tuple or not all(
        type(one) is EvidenceFile and type(one.name) is str and type(one.raw) is bytes
        for one in files
    ):
        return {}, ["evidence-set-malformed"]
    names = [one.name for one in files]
    problems: list[str] = []
    if len(set(names)) != len(names):
        problems.append("evidence-set-repeated")
    # An unknown name is not echoed.
    if any(name not in SET_FILES for name in names):
        problems.append("evidence-set-unexpected")
    problems += [f"evidence-set-missing:{name}" for name in SET_FILES if name not in names]
    problems += [
        f"evidence-set-size:{one.name}"
        for one in files
        if one.name in SET_FILES and not 0 < len(one.raw) <= SET_FILES[one.name]
    ]
    return {one.name: one.raw for one in files}, problems


# --- the judgements ----------------------------------------------------------------------


def _approval_problems(
    files: Mapping[str, bytes], facts: dict, actors: ActorAllowlists, now: datetime
) -> list[str]:
    """The owner approval against a set whose activation judgement has passed."""
    raw = files[APPROVAL_NAME]
    approval = _document(raw)
    if not _approval_form(approval):
        return ["owner-approval-malformed"]
    candidate, marker = files[CANDIDATE_FILE], files[MARKER_FILE]
    core = files[MANIFEST_NAME]
    problems: list[str] = []
    if approval["activation_id"] != facts["activation_id"]:
        problems.append("owner-approval-activation")
    if (approval["attempt_id"], approval["attempt_started_utc"]) != (
        facts["attempt_id"], facts["attempt_started_utc"]
    ):
        problems.append("owner-approval-attempt")
    for what, data in (("candidate", candidate), ("marker", marker), ("core_manifest", core)):
        if (approval[f"{what}_sha256"], approval[f"{what}_size"]) != (_sha(data), len(data)):
            problems.append(f"owner-approval-{what.replace('_', '-')}")
    owner = approval["owner"]
    if (owner["identity"], owner["role"]) not in actors.owners:
        problems.append("owner-approval-owner-unauthorized")
    if approval["lock"] != facts["lock"]:
        problems.append("owner-approval-lock")

    # The activation judgement passed, so both are canonical bytes of their forms.
    stated = _marker._parse(marker, _marker._marker_form)
    record = _marker._parse(candidate, _marker._candidate_form)
    approved = _instant(approval["approved_utc"])
    expires = _instant(approval["expires_utc"])
    if approved < _instant(facts["lock"]["acquired_utc"]):
        problems.append("owner-approval-before-lock")
    if approved < _instant(stated["attested_utc"]):
        problems.append("owner-approval-before-confirmation")
    if approved > now:
        problems.append("owner-approval-future")
    if not approved < expires:
        problems.append("owner-approval-window")
    if expires > _marker._second(record["expires_utc"]):
        problems.append("owner-approval-lifetime")
    if not now < expires:
        problems.append("owner-approval-expired")
    return problems


def _set_problems(
    files: object, *, directory: object, candidate: object, marker: object, host: object,
    actors: object, mounts: object, now: object,
) -> tuple[tuple[str, ...], dict | None]:
    """``(problems, retained facts)``. ``mounts`` ``None`` means the retained table.
    Facts are returned only once the activation judgement has passed."""
    if not (type(host) is HostIdentity and type(actors) is ActorAllowlists and _utc(now)):
        return ("evidence-request",), None
    held, problems = _listing(files)
    if problems:
        return tuple(problems), None
    facts = _document(held[FACTS_NAME])
    if not _facts_form(facts):
        return ("evidence-facts-malformed",), None
    if held[MANIFEST_NAME] != _manifest(facts, held):
        return ("evidence-manifest-mismatch",), None

    if directory != set_name(facts["activation_id"], facts["attempt_id"]):
        problems.append("evidence-set-name")
    for what, stated, kept in (
        ("candidate", candidate, held[CANDIDATE_FILE]), ("marker", marker, held[MARKER_FILE]),
    ):
        if stated is None:
            problems.append(f"evidence-{what}-missing")
        elif type(stated) is not bytes or stated != kept:
            problems.append(f"evidence-{what}-mismatch")
    if facts["host"] != asdict(host):
        problems.append("evidence-host")
    attestor, confirmer = (Attestor(**facts[name]) for name in ("attestor", "confirmer"))
    if (attestor.identity, attestor.role) not in actors.attestors:
        problems.append("attestor-unauthorized")
    if (confirmer.identity, confirmer.role) not in actors.confirmers:
        problems.append("confirmer-unauthorized")
    table = _mount_table(held[MOUNT_TABLE_NAME])
    if table is None:
        return (*problems, "evidence-mount-table-malformed"), None
    if mounts is not None and mounts != table:
        problems.append("evidence-mount-table-changed")

    attempt = Attempt(
        attempt_id=facts["attempt_id"], started_utc=_instant(facts["attempt_started_utc"])
    )
    read_utc = _instant(facts["candidate_read_back_utc"])
    if not attempt.started_utc <= _instant(facts["lock"]["acquired_utc"]) <= read_utc:
        problems.append("evidence-lock-order")

    def offered(assumptions: tuple[str, ...]) -> tuple[Evidence, ...]:
        return tuple(Evidence(assumption=a, raw=held[EVIDENCE_NAMES[a]]) for a in assumptions)

    pre_issue = held[PRE_ISSUE_NAME]
    snapshot, acceptance = held[SNAPSHOT_NAME], held[ACCEPTANCE_NAME]
    # The full, unchanged activation judgement, from the retained bytes.
    activation = _marker.activation_problems(
        held[MARKER_FILE],
        candidate=held[CANDIDATE_FILE],
        candidate_read_back=_marker.CandidateReadBack(
            raw=held[CANDIDATE_FILE], read_utc=read_utc
        ),
        evidence=offered(CONFIRMED_ASSUMPTIONS),
        pre_issue=HostAttestation(raw=pre_issue, sha256=_sha(pre_issue)),
        pre_issue_evidence=offered(PRE_ISSUE_ASSUMPTIONS),
        activation_id=facts["activation_id"],
        host=host,
        attestor=attestor,
        confirmer=confirmer,
        mount_residual=MountResidualEvidence(
            snapshot=snapshot, snapshot_sha256=_sha(snapshot),
            acceptance=acceptance, acceptance_sha256=_sha(acceptance),
        ),
        mounts=table,
        attempt=attempt,
        now=now,
    )
    if activation:
        # Nothing is read from bytes that did not pass.
        return tuple(dict.fromkeys((*problems, "evidence-activation", *activation))), None
    problems += _approval_problems(held, facts, actors, now)
    return tuple(dict.fromkeys(problems)), facts


def pre_publication_problems(
    files: tuple[EvidenceFile, ...],
    *,
    directory_name: str,
    candidate: bytes | None,
    marker: bytes | None,
    lock: LockAcquisition,
    host: HostIdentity,
    mounts: tuple[MountFacts, ...],
    actors: ActorAllowlists,
    effective_uid: int,
    now: datetime,
) -> tuple[str, ...]:
    """Every way the named set, read again, falls short of permitting publication of
    exactly ``marker`` now, under ``lock``, by a process of ``effective_uid``.
    ``candidate`` is the keeper's, ``marker`` the bytes about to be published.
    ``now`` must be within ``MAX_OBSERVATION_TO_PUBLICATION`` of the marker's
    observation end. **Empty publishes nothing**, is not the owner's approval of the
    uid, and says nothing about the publisher's own checks or later deadline."""
    unauthorized = mutation_authority_problems("issue", effective_uid=effective_uid)
    if unauthorized:
        return unauthorized
    if not (
        type(lock) is LockAcquisition and _attempt_id(lock.acquisition_id)
        and _utc(lock.acquired_utc) and _is_table(mounts) and bool(mounts)
    ):
        return ("evidence-request",)
    problems, facts = _set_problems(
        files, directory=directory_name, candidate=candidate, marker=marker, host=host,
        actors=actors, mounts=mounts, now=now,
    )
    if facts is None:
        return problems
    held = facts["lock"]
    if (held["acquisition_id"], _instant(held["acquired_utc"])) != (
        lock.acquisition_id, lock.acquired_utc
    ):
        problems = (*problems, "owner-approval-other-acquisition")
    # Facts were returned, so the listing is exact and its marker passed the
    # activation judgement: the instant is read from canonical, judged bytes.
    retained_marker = next(one.raw for one in files if one.name == MARKER_FILE)
    observed_to = _marker._instant(
        _marker._parse(retained_marker, _marker._marker_form)["observed_to_utc"]
    )
    if now - observed_to > MAX_OBSERVATION_TO_PUBLICATION:
        problems = (*problems, "evidence-publication-deadline")
    return problems


def retained_activation_problems(
    files: tuple[EvidenceFile, ...],
    *,
    directory_name: str,
    candidate: bytes | None,
    marker: bytes | None,
    host: HostIdentity,
    actors: ActorAllowlists,
    effective_uid: int,
    now: datetime,
) -> tuple[str, ...]:
    """Every way the retained set falls short for the keeper's ``candidate`` and
    ``marker`` at ``now``, for a reconciliation by a process of ``effective_uid``.
    Candidate and approval must both still be unexpired. The publication window is
    not applied. **Empty adopts nothing** and is not evidence that this marker was
    published by anyone entitled to, or that any lock was held."""
    unauthorized = mutation_authority_problems("reconciliation", effective_uid=effective_uid)
    if unauthorized:
        return unauthorized
    return _set_problems(
        files, directory=directory_name, candidate=candidate, marker=marker, host=host,
        actors=actors, mounts=None, now=now,
    )[0]


def retention_ends(candidate_expires_utc: datetime, revoked_utc: datetime | None) -> datetime:
    """The earliest instant the minimum retention is over. ``revoked_utc`` ``None``
    states that there was no explicit revocation."""
    if not (_utc(candidate_expires_utc) and (revoked_utc is None or _utc(revoked_utc))):
        raise PolicyRefused("retention-instant")
    later = max(candidate_expires_utc, revoked_utc or candidate_expires_utc)
    try:
        return later + MIN_RETENTION
    except OverflowError:
        raise PolicyRefused("retention-instant") from None


def disposal_problems(
    *,
    candidate_expires_utc: datetime,
    revoked_utc: datetime | None,
    hold: str,
    effective_uid: int,
    now: datetime,
) -> tuple[str, ...]:
    """Every reason a set must not be disposed of. **Never empty**: no disposal
    procedure exists. No argument has a default, so the absence of a revocation
    and of a hold must each be stated."""
    problems = list(mutation_authority_problems("disposal", effective_uid=effective_uid))
    if type(hold) is not str or hold not in HOLDS:
        problems.append("evidence-hold-unknown")
    elif hold != NO_HOLD:
        problems.append(f"evidence-hold:{hold}")
    try:
        ends = retention_ends(candidate_expires_utc, revoked_utc)
    except PolicyRefused:
        problems.append("evidence-disposal-request")
    else:
        if not _utc(now):
            problems.append("evidence-disposal-request")
        elif now < ends:
            problems.append("evidence-retention-active")
    return (*problems, *DISPOSAL_UNDEFINED)


__all__ = [
    "ANCESTOR_UIDS",
    "APPROVAL_NAME",
    "APPROVAL_SCHEMA",
    "APPROVAL_SCOPE",
    "ATTESTOR_ROLE",
    "CANDIDATE_NAME",
    "CONFIRMER_ROLE",
    "CORE_FILES",
    "DISPOSAL_UNDEFINED",
    "EVIDENCE_DIRECTORY_MODE",
    "EVIDENCE_FILE_MODE",
    "EVIDENCE_NAMES",
    "EVIDENCE_ROOT",
    "FACTS_SCHEMA",
    "HOLDS",
    "HOLD_INCIDENT",
    "HOLD_MANUAL_RECOVERY",
    "KEEPER",
    "KEEPER_MODE",
    "LOCK_MODE",
    "LOCK_NAME",
    "MANIFEST_NAME",
    "MANIFEST_SCHEMA",
    "MARKER_NAME",
    "MAX_OBSERVATION_TO_PUBLICATION",
    "MIN_RETENTION",
    "MUTATING_OPERATIONS",
    "NO_HOLD",
    "OWNER_GID",
    "OWNER_ROLE",
    "OWNER_UID",
    "PUBLISHED_MODE",
    "SET_FILES",
    "SET_IDENTITY_SCHEMA",
    "STICKY_ANCESTORS",
    "WRITER_UID",
    "ActorAllowlists",
    "EvidenceFile",
    "LockAcquisition",
    "PolicyRefused",
    "disposal_problems",
    "mutation_authority_problems",
    "pre_publication_problems",
    "publication_policy_values",
    "retained_activation_problems",
    "retention_ends",
    "set_identity",
    "set_name",
]
