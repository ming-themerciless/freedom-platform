"""RP-11 Pass A: judge stated layout and issuance facts against the candidate policy.

**Review precursor. Not wired, not covered, not authority.** Its only importers
are the equally unwired fact observer, ``rp11_issuance_observer``, rehearsal
contract, ``rp11_issuance_contract``, mount residual precursor,
``rp11_mount_residual``, residual acceptance, ``rp11_residual_acceptance``, host
attestation contract, ``rp11_host_attestation_contract``, activation marker,
``rp11_activation_marker``, marker storage policy,
``rp11_marker_storage_policy``, evidence root observer,
``rp11_evidence_root``, evidence set observer, ``rp11_evidence_set``, and
held-lock orchestrator, ``rp11_evidence_publication``.
It imports the acceptance only inside the residual judgement, to recompute from
retained bytes. It has no command line and no caller. It performs no I/O: it
reads no file, clock, environment or process, writes nothing and builds no
record. No directory, record, approval or grant exists.

What a result means
    Each function returns a tuple of fixed problem codes. Empty means only that
    **the facts supplied** are consistent with the candidate. It is not
    permission to publish or start, and it is not evidence about any host: every
    fact is the caller's statement. A later gate must observe the real host,
    afresh, and the protected loader must still read the real bytes.

Approval
    The source is the attending owner, asked after the issuer takes the keeper
    lock, to publish the record with this exact digest. Nothing here mints, stores
    or resumes an approval. The earlier A-1 review of the exact contract bytes and
    commit is a different act, and so is verifying the bundle's bytes. Neither
    replaces the other or the approval.

Attempt
    One attempt runs from before its semantic review to its stop or release.
    ``Attempt`` states its id and start; ``earlier_attempts`` states every ended
    one of this issue. A retry is a new id, started no earlier than any of them
    ended. The required order is record issue <= attempt start <= semantic
    review <= lock acquisition <= owner's approval <= comparison <= now <
    expiry. A review of another attempt is refused even for identical bytes: its
    window and A-3 results were judged then. **An earlier attempt that is not
    stated, with its boundary stated again, is not detected.**

Semantic review
    The proposed record and the final-path bundle are reviewed in full
    **before** the keeper lock is taken, so that the review neither delays a
    revocation nor is waited on under the lock. After the record is staged, under
    the lock, only the comparison is made: the staged bytes and a new complete
    bundle identity against that review, immediately before the swap.
    ``PublicationReviewEvidence`` states both. They are performed elsewhere;
    nothing here calls them, so these are statements. A passing comparison grants
    no permission, and a startup still reads the current record afresh and decides
    for itself. A time-dependent result of the review, other than the record's
    window, is not judged again after the review.

Lifetime
    ``MAX_APPROVAL_LIFETIME`` is the owner's 15-minute maximum, a constant and
    not a parameter. It is judged from the record's ``issued_utc`` and
    ``expires_utc``, before the swap and at release. It is a start-by deadline:
    nothing here asks that a pass end before expiry, or stops one. The approval
    adapter and the startup path do not apply this constant.

Checkout parent
    ``SELECTED_CHECKOUT_PARENT`` is the owner's **selected** state, held as a
    constant so that no caller can supply an alternate. It says nothing about any
    host: observed facts are compared with it, and differ until the parent has
    been provisioned under its own authority. ``impact_problems`` judges whether
    the impact verification of changing it is stated completely. It runs before
    provisioning and acquisition, so the checkout may be present or absent; the
    judgement of an issue still requires it present.

Mounts
    ``HostFacts.mounts`` is the complete mount table, every field. A mount at or
    inside the keeper or bundle root is refused (C-6). Otherwise no mount is
    refused for its location alone. Judged, for the chains and subtrees of the
    checkout parent, keeper and bundle root: another mount that exposes any of
    them under a second path (``mount-alias``); an ``idmapped`` mount; a
    filesystem type outside ``OWNERSHIP_FAITHFUL_TYPES``; stacked or shadowed
    mounts; and observed devices that disagree with the table. A separate
    filesystem of an accepted type, seen at one path only, passes.

    **The mount table cannot prove the negative.** What it cannot show is
    ``MOUNT_RESIDUALS``. ``rp11_mount_residual`` collects a bounded snapshot and
    **clears none of the four**, because a snapshot cannot establish those
    negatives. Under the owner's decision of 2026-11-30 a finding that is only
    ``unsupported`` may be accepted under the written trust-model record that
    ``rp11_residual_acceptance`` pins; every ``open`` finding refuses.
    ``MountResidualEvidence`` is bytes only: findings are recomputed here for
    this table and attempt, and no caller can state that a residual is cleared.
    Without it every judgement that reads mounts refuses. Whether the bytes were
    collected from the real host is not checked.

Host attestation
    The trust model states assumptions about the host. A real-host attestation of
    them is required. ``rp11_host_attestation_contract`` and
    ``rp11_activation_marker`` state its bytes and bindings, unwired; nothing
    here reads either, no procedure makes one and none exists. **The release
    judged here has no marker step**, so it does not yet carry the owner's rule
    that confirmation precedes activation. ``HOST_UNATTESTED`` therefore adds a
    refusal to every issue, release and impact judgement, whatever else is
    supplied. It is a constant and not a parameter. **The gate is closed.**

Single host
    One attended issuer and one local lock for issue and revocation. There is no
    remote authority, certificate or external ledger.

Candidate (``docs/review/rp11-single-host-layout-issuance-candidate.md``)
    Keeper and bundle root are two new ``root:root`` ``0755`` directories
    directly below ``/var/lib``, every file ``0444``. Each activation has its own
    bundle directory, named by its activation id and never modified afterwards.
    The current record is replaced last, so it is the one commit point.

Limits
    Effective write access is judged from owner, mode, POSIX ACL presence,
    object identity and the mount table, all as stated. Capabilities, other
    security modules and file attributes are not judged. Mounts are judged only
    as far as stated above. An unobserved restore is not detected.
"""

from __future__ import annotations

import re
import stat
from dataclasses import dataclass
from datetime import datetime, timedelta
from types import MappingProxyType
from typing import Mapping

# --- the candidate, as data ------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class IssuanceLayout:
    keeper: str
    bundle_root: str
    owner_uid: int
    owner_gid: int
    directory_mode: int
    file_mode: int


CANDIDATE_LAYOUT = IssuanceLayout(
    keeper="/var/lib/fb-rp11-approval",
    bundle_root="/var/lib/fb-rp11-inputs",
    owner_uid=0,
    owner_gid=0,
    directory_mode=0o755,
    file_mode=0o444,
)

#: Where both protected directories sit.
PARENT = "/var/lib"

#: Trees the protected directories must not be, contain or lie inside.
RESERVED_TREES: tuple[str, ...] = (
    "/var/lib/fb-rp11",  # capture parent, root:capture 0770, holds both capture roots
    "/var/lib/fb-evidence-p5-0",  # evidence run root
    "/opt/freedom-blades",  # source checkout and runtime; not root-owned on oracle-test
    "/var/lib/freedom-blades",  # laboratory and recovery state
    "/var/lib/freedom-blades-rp11",  # role store
    "/run/freedom-blades-rp11",  # activation run tree
    "/etc/freedom-blades-rp11",  # the H-1 baseline requires it absent
    "/usr/local/libexec/freedom-blades-rp11",  # installed artifact
    "/tmp",
    "/var/tmp",
)

#: Reserved paths that exist at admission, so their identity must be observed.
OBSERVED_RESERVED: tuple[str, ...] = ("/var/lib/fb-rp11", "/opt/freedom-blades/rp11-source")


@dataclass(frozen=True, slots=True, kw_only=True)
class CheckoutParentExpectation:
    parent: str
    checkout: str
    owner_uid: int
    owner_gid: int
    directory_mode: int


#: Selected for ``oracle-test`` (owner, recorded 2026-11-29). **Selected, not
#: observed.** It is not a parameter of any judgement: an alternate path, owner or
#: mode needs a new owner decision and a reviewed change.
SELECTED_CHECKOUT_PARENT = CheckoutParentExpectation(
    parent="/opt/freedom-blades",
    checkout="/opt/freedom-blades/rp11-source",
    owner_uid=0,
    owner_gid=0,
    directory_mode=0o755,
)

#: The impact verification of changing the parent: each item, and the direct
#: children of the parent it is about. Each must exist as a real directory,
#: except the checkout, which may be absent before its acquisition.
IMPACT_ITEMS: Mapping[str, tuple[str, ...]] = MappingProxyType({
    "platform-sync": ("platform",),
    "runtime-recreation": ("runtime",),
    "host-reset-setup": (),
    "source-acquisition": ("rp11-source",),
    "other-direct-children": (),
})
NO_DISRUPTION = "no-disruption"
DISRUPTS = "disrupts"
#: Whether the checkout entry was in the observed listing.
CHECKOUT_PRESENT = "present"
CHECKOUT_ABSENT = "absent"
#: What the source-acquisition finding must have evaluated, in either state: the
#: commands that create the entry and the ones that later replace what it holds.
SOURCE_ITEM = "source-acquisition"
SOURCE_OPERATIONS: tuple[str, ...] = ("first-acquisition", "re-acquisition", "replacement")

#: The owner's maximum current-approval lifetime (recorded 2026-11-29). A
#: start-by deadline; not a parameter of any judgement.
MAX_APPROVAL_LIFETIME = timedelta(minutes=15)

#: Filesystem types, on a judged chain or subtree, whose reported ownership is
#: taken to be the stored one. A reviewable choice; any other type is refused.
OWNERSHIP_FAITHFUL_TYPES: tuple[str, ...] = ("ext4", "xfs")
#: The mount option that marks an id-mapped mount, where the kernel reports it.
IDMAPPED_OPTION = "idmapped"
#: What a mount table cannot show. Each needs a later explicit evidence step.
#:
#: * ``other-mount-namespaces``: an alias or id-mapped mount in another namespace.
#: * ``unlisted-or-later-mounts``: a detached mount still held open, and a mount
#:   made or propagated after the table was read.
#: * ``id-mapping-report``: that this kernel marks id-mapped mounts at all, and
#:   what any mapping is (the table never states it).
#: * ``stacked-or-exported-views``: another filesystem or service backed by these
#:   objects (overlay layers, loop or FUSE backing, a network export).
MOUNT_RESIDUALS: tuple[str, ...] = (
    "other-mount-namespaces",
    "unlisted-or-later-mounts",
    "id-mapping-report",
    "stacked-or-exported-views",
)

#: Added to every judgement that reads mounts. No attestation of the trust model's
#: assumptions exists or is read here, so nothing a caller states removes it.
#: Removing it is a reviewed change that must bind an attestation in its place.
HOST_UNATTESTED: tuple[str, ...] = ("mount-residual-host-unattested",)

_SMALL = 16_384
_RECORD = 65_536
#: Every bundle file and its size cap. Held equal to the loader's table by a test.
BUNDLE_FILES: Mapping[str, int] = MappingProxyType({
    "pass-a.json": _RECORD,
    "machine-a2.json": _RECORD,
    "a1.md": _RECORD,
    "a6.md": _RECORD,
    "acquisition-authorization.md": _RECORD,
    "acquisition-result.md": _RECORD,
    "written-a2.md": _RECORD,
    "a5.md": _RECORD,
    "execution-authorization.md": _RECORD,
    "pin-envelope.json": _SMALL,
    "a3-snapshot.json": _SMALL,
    "a3-view-handover.json": _SMALL,
    "a3-view-disposable-server.json": _SMALL,
    "a3-view-status.json": _SMALL,
    "a3-view-plan-section-20.json": _SMALL,
})
ENVELOPE_NAME = "pin-envelope.json"
CURRENT_NAME = "current-approval.json"
#: The one staging name of an issue. Created exclusively; a leftover stops the next issue.
STAGED_NAME = ".current-approval.json.issue"
CURRENT_CAP = 4_096

#: The only source accepted for the approval to publish.
ATTENDING_OWNER = "attending-owner"

#: The release order. The bundle is prepared and reviewed before the lock; no record
#: names it until the swap. A retry starts again at ``attempt-started``. The owner is
#: asked only under the lock, and the review is accepted only within its attempt and
#: through the comparison made there. The current record is replaced last; what
#: follows only confirms.
ISSUE_STEPS: tuple[str, ...] = (
    "predecessor-recorded",
    "bundle-staged",
    "bundle-synced",
    "bundle-named",
    "bundle-verified",
    "attempt-started",
    "publication-reviewed",
    "layout-observed",
    "lock-acquired",
    "predecessor-unchanged",
    "owner-approved",
    "record-staged",
    "publication-reverified",
    "record-swapped",
    "keeper-synced",
    "read-back",
)
#: Exactly these, in order, immediately before the swap.
BEFORE_SWAP: tuple[str, ...] = ISSUE_STEPS[: ISSUE_STEPS.index("record-swapped")]

#: The only record states that confirm a revocation. Held equal to the adapter's by a
#: test. Anything else present may make the loader refuse, but confirms nothing.
INACTIVE_STATES: tuple[str, ...] = ("revoked", "superseded", "narrowed")

_ACTIVATION = re.compile(r"rp11-act-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_ATTEMPT = re.compile(r"[0-9a-f]{32}")
_BUNDLE_NAMES: tuple[str, ...] = tuple(sorted(BUNDLE_FILES))


# --- facts -----------------------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class DirectoryFacts:
    """One path as ``lstat`` would show it. ``mode`` is the complete ``st_mode``."""

    path: str
    mode: int
    uid: int
    gid: int
    dev: int
    ino: int
    posix_acl: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class MountFacts:
    """One line of ``proc_pid_mountinfo(5)``, complete. ``dev`` is the device number
    of its ``major:minor``. ``root`` is what of that filesystem is seen at
    ``point``; for a pseudo filesystem it need not be a path. ``options`` are the
    per-mount ones, ``super_options`` the filesystem's."""

    mount_id: int
    parent_id: int
    dev: int
    root: str
    point: str
    options: tuple[str, ...]
    optional: tuple[str, ...]
    fs_type: str
    source: str
    super_options: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class HostFacts:
    """Every protected directory, each of its ancestors, the existing reserved paths,
    the checkout parent and its ancestors, the complete mount table
    and the complete listing of the checkout parent (``None``: not observed).

    A listing entry is a ``DirectoryFacts`` under its full path **whatever its
    type**, which ``mode`` states. ``posix_acl`` is ``None`` for an entry that is
    neither a directory nor a regular file."""

    directories: tuple[DirectoryFacts, ...]
    mounts: tuple[MountFacts, ...] | None
    parent_entries: tuple[DirectoryFacts, ...] | None


@dataclass(frozen=True, slots=True, kw_only=True)
class MountResidualEvidence:
    """What a mount table cannot show, as retained bytes: the canonical snapshot of
    ``rp11_mount_residual`` and the acceptance record of
    ``rp11_residual_acceptance``, each with its SHA-256. **It claims nothing**:
    the table, attempt, instants and findings are read and recomputed from the
    bytes."""

    snapshot: bytes
    snapshot_sha256: str
    acceptance: bytes
    acceptance_sha256: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Attempt:
    """The current attempt: a new random 32-hex id and when it started."""

    attempt_id: str
    started_utc: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EndedAttempt:
    """An earlier attempt of this issue, and when it stopped or was found stopped."""

    attempt_id: str
    ended_utc: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class FileFacts:
    name: str
    mode: int
    uid: int
    gid: int
    nlink: int
    size: int
    sha256: str
    posix_acl: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class BundleFacts:
    """The complete listing of one bundle directory."""

    directory: str
    files: tuple[FileFacts, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class ByteVerification:
    """The installed bytes were compared with independently pinned digests: these
    digests, in this directory. It is not the A-1 review and not an approval."""

    verifier: str
    directory: str
    digests: Mapping[str, str]


@dataclass(frozen=True, slots=True, kw_only=True)
class ApprovalEvidence:
    """The attending owner's approval to publish, as the issuer states it.
    ``record_sha256`` is the digest of the exact current record approved;
    ``issued_utc`` and ``expires_utc`` are that record's own fields."""

    source: str
    activation_id: str
    envelope_sha256: str
    record_sha256: str
    under_lock: bool
    approved_utc: datetime
    issued_utc: datetime
    expires_utc: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class PublicationReviewEvidence:
    """The semantic review and its re-use before the swap, as the issuer states them.

    ``attempt_id`` is the attempt the review was made in. The next seven fields
    are copied from the review, made before the lock, of
    the proposed record and the final-path bundle; ``record_issued`` and
    ``record_expires`` are the reviewed record's own instants. The rest state
    what the comparison made after staging was given, when, whether under the
    lock and whether it returned. ``staged_sha256`` is the digest of the exact
    bytes handed to it. ``reverified_bundle`` must have been taken again, from a
    new complete listing of the final path: **a copy of ``bundle`` passed back is
    indistinguishable here and would check nothing.**"""

    attempt_id: str
    record_sha256: str
    envelope_sha256: str
    activation_id: str
    record_issued: datetime
    record_expires: datetime
    reviewed_at: datetime
    #: ``(file name, SHA-256)`` for the fifteen files, ordered by name.
    bundle: tuple[tuple[str, str], ...]
    approved_sha256: str
    staged_sha256: str
    reverified_bundle: tuple[tuple[str, str], ...]
    reverified_utc: datetime
    compared_under_lock: bool
    comparison_returned: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class ImpactFinding:
    """One impact item as verified. ``entries_considered`` names the direct children
    of the checkout parent that the verification accounts for.

    The source-acquisition finding also states the ``checkout_state`` it was made
    for and the ``operations_evaluated`` (``SOURCE_OPERATIONS``). Every other
    item states ``None`` and ``()``."""

    item: str
    outcome: str
    verifier: str
    evidence_sha256: str
    verified_utc: datetime
    entries_considered: tuple[str, ...]
    checkout_state: str | None
    operations_evaluated: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class Predecessor:
    """The current record as found. Both ``None`` means there was none."""

    record_sha256: str | None
    activation_id: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class RestoreFacts:
    """Stated by the administrator after any restore or rebuild."""

    restored_utc: datetime
    inherited_invalidated: bool
    #: Every activation id found in restored records or bundle directories.
    inherited_activation_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class IssuanceFacts:
    """One issue so far. No field has a default: absence must be stated.

    ``lock_held``, ``predecessor_now``, ``staged_record``, ``approval`` and the
    comparison in ``publication_review`` describe the moment immediately before
    the swap, with the keeper lock held. The review itself precedes the lock.
    ``lock_acquired_utc`` is when that unbroken acquisition was made; a retry is a
    new one, in a new ``attempt``. ``mount_residual`` is collected and accepted in
    this attempt, before the lock, for the table in ``host``. A release judgement is given the
    same statements and judges them again."""

    activation_id: str
    completed: tuple[str, ...]
    attempt: Attempt | None
    #: Every earlier, ended attempt of this issue.
    earlier_attempts: tuple[EndedAttempt, ...]
    host: HostFacts
    mount_residual: MountResidualEvidence | None
    bundle: BundleFacts
    verification: ByteVerification | None
    approval: ApprovalEvidence | None
    publication_review: PublicationReviewEvidence | None
    staged_record: FileFacts | None
    predecessor_at_start: Predecessor
    predecessor_now: Predecessor
    #: Activation ids that already had a bundle or record before this issue.
    prior_activation_ids: tuple[str, ...]
    lock_held: bool
    lock_acquired_utc: datetime | None
    restore: RestoreFacts | None


@dataclass(frozen=True, slots=True, kw_only=True)
class ReadBack:
    """The keeper after the swap. ``lock_held_through_confirmation``: the acquisition
    made before the swap was never released until this read-back had finished. Taking
    the lock again does not count."""

    current_record: FileFacts | None
    staged_leftover: bool
    lock_held_through_confirmation: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class RevocationReadBack:
    """The keeper after a revocation of ``target_activation_id``. ``activation_id``
    and ``state`` are what a present record reads back; both ``None`` if absent."""

    target_activation_id: str
    present: bool
    activation_id: str | None
    state: str | None
    directory_synced: bool
    read_back: bool
    lock_held_through_confirmation: bool


# --- layout ----------------------------------------------------------------------------


def _under(path: str, ancestor: str) -> bool:
    return path == ancestor or path.startswith(ancestor.rstrip("/") + "/")


def _normalized(path: object) -> bool:
    return (
        type(path) is str and path.startswith("/") and "\0" not in path
        and all(part not in ("", ".", "..") for part in path[1:].split("/"))
    )


def _chain(path: str) -> tuple[str, ...]:
    """``/``, every ancestor and ``path`` itself."""
    parts = path[1:].split("/")
    return ("/", *("/" + "/".join(parts[: i + 1]) for i in range(len(parts))))


def _unique(problems: list[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(problems))


def candidate_problems(layout: IssuanceLayout) -> tuple[str, ...]:
    """Whether the stated layout itself is consistent. Empty means it is."""
    problems: list[str] = []
    named = (("keeper", layout.keeper), ("bundle-root", layout.bundle_root))
    for name, path in named:
        if not _normalized(path):
            problems.append(f"path:{name}")
            continue
        if path.rsplit("/", 1)[0] != PARENT:
            problems.append(f"parent:{name}")
        if any(_under(path, tree) or _under(tree, path) for tree in RESERVED_TREES):
            problems.append(f"reserved:{name}")
    if all(_normalized(p) for _n, p in named) and (
        _under(layout.keeper, layout.bundle_root) or _under(layout.bundle_root, layout.keeper)
    ):
        problems.append("overlap")
    if (layout.owner_uid, layout.owner_gid) != (0, 0):
        problems.append("owner")
    if layout.directory_mode != 0o755:
        problems.append("directory-mode")
    if layout.file_mode != 0o444:
        problems.append("file-mode")
    return _unique(problems)


def _host_problems(
    host: HostFacts, layout: IssuanceLayout, bundle_directory: str
) -> list[str]:
    problems: list[str] = []
    seen: dict[str, DirectoryFacts] = {}
    identities: dict[tuple[int, int], str] = {}
    for item in host.directories:
        if not _normalized(item.path) and item.path != "/":
            problems.append("host-path")
            continue
        if seen.setdefault(item.path, item) != item:
            problems.append(f"conflicting:{item.path}")
        # One object under two names is an alias, wherever it is.
        if identities.setdefault((item.dev, item.ino), item.path) != item.path:
            problems.append(f"alias:{item.path}")

    leaves = (layout.keeper, layout.bundle_root, bundle_directory)
    protected = tuple(dict.fromkeys(p for leaf in leaves for p in _chain(leaf)))
    for path in protected:
        item = seen.get(path)
        if item is None:
            problems.append(f"unobserved:{path}")
            continue
        mode = stat.S_IMODE(item.mode)
        if not stat.S_ISDIR(item.mode):  # includes a symbolic link, seen by lstat
            problems.append(f"type:{path}")
        if item.posix_acl is not False:
            problems.append(f"acl:{path}")
        if path in leaves:
            if (item.uid, item.gid) != (layout.owner_uid, layout.owner_gid):
                problems.append(f"owner:{path}")
            if mode != layout.directory_mode:
                problems.append(f"mode:{path}")
        else:
            if item.uid != 0:
                problems.append(f"owner:{path}")
            if mode & 0o022:  # no sticky exception
                problems.append(f"writable-ancestor:{path}")
    for path in OBSERVED_RESERVED:
        if path not in seen:
            problems.append(f"unobserved:{path}")

    problems += _checkout_problems(host, seen, identities)

    leaf_trees = (layout.keeper, layout.bundle_root)
    problems += _mount_problems(host, (SELECTED_CHECKOUT_PARENT.parent, *leaf_trees))
    if _is_table(host.mounts):
        # At or inside the two protected directories, any mount is refused (C-6).
        for mount in host.mounts:
            if any(_under(mount.point, leaf) for leaf in leaf_trees):
                problems.append(f"mount:{mount.point}")
    return problems


# --- mounts ----------------------------------------------------------------------------


def _is_table(mounts: object) -> bool:
    """A tuple of well-formed ``MountFacts``, every field of its exact type."""

    def words(value: object) -> bool:
        return type(value) is tuple and all(type(item) is str for item in value)

    return type(mounts) is tuple and all(
        type(m) is MountFacts
        and type(m.mount_id) is int and type(m.parent_id) is int and type(m.dev) is int
        and type(m.root) is str and (_normalized(m.point) or m.point == "/")
        and type(m.fs_type) is str and type(m.source) is str
        and words(m.options) and words(m.optional) and words(m.super_options)
        for m in mounts
    )


def _covering(mounts: tuple[MountFacts, ...], path: str) -> MountFacts | None:
    """The mount ``path`` is on: the longest mount point at or above it."""
    found = [m for m in mounts if _under(path, m.point)]
    return max(reversed(found), key=lambda m: len(m.point), default=None)


def _remainder(path: str, ancestor: str) -> str:
    """What of ``path`` lies below ``ancestor``, which is at or above it."""
    return path[len(ancestor.rstrip("/")):]


def _join(base: str, rest: str) -> str:
    return base.rstrip("/") + rest.rstrip("/") or "/"


def _in_filesystem(root: str) -> bool:
    """Whether a mount root names a path in its filesystem."""
    return root == "/" or _normalized(root)


def _exposures(mounts: tuple[MountFacts, ...], path: str) -> list[str]:
    """Every mount of the same filesystem that makes ``path``'s object, or anything
    below it there, reachable under a second path."""
    covering = _covering(mounts, path)
    if covering is None or not _in_filesystem(covering.root):
        return [f"mount-ambiguous:{path}"]
    location = _join(covering.root, _remainder(path, covering.point))
    problems: list[str] = []
    for mount in mounts:
        if mount.dev != covering.dev:
            continue
        if not _in_filesystem(mount.root):  # includes a deleted source
            problems.append(f"mount-ambiguous:{mount.point}")
        elif _under(location, mount.root):  # shows the object itself
            if _join(mount.point, _remainder(location, mount.root)) != path:
                problems.append(f"mount-alias:{mount.point}")
        elif _under(mount.root, location):  # shows something inside it
            if mount.point != _join(path, _remainder(mount.root, location)):
                problems.append(f"mount-alias:{mount.point}")
    return problems


def _mount_problems(host: HostFacts, subjects: tuple[str, ...]) -> list[str]:
    """The mount table against the chains and subtrees of ``subjects``. **Empty
    does not clear them**: see ``MOUNT_RESIDUALS``."""
    mounts = host.mounts
    if mounts is None:
        return ["mounts-unobserved"]
    if not _is_table(mounts):
        return ["mounts-malformed"]
    if not any(m.point == "/" for m in mounts):
        return ["mounts-incomplete"]
    if len({m.mount_id for m in mounts}) != len(mounts):
        return ["mounts-inconsistent"]

    relevant = tuple(
        m for m in mounts
        if any(_under(s, m.point) or _under(m.point, s) for s in subjects)
    )
    points = [m.point for m in relevant]
    problems: list[str] = []
    for mount in relevant:
        if points.count(mount.point) > 1:
            problems.append(f"mount-stacked:{mount.point}")
        if mount.point != "/":
            # Mounted on anything else, it or that is hidden by a later mount.
            below = _covering(mounts, mount.point.rsplit("/", 1)[0] or "/")
            if below is None or mount.parent_id != below.mount_id:
                problems.append(f"mount-ambiguous:{mount.point}")
        if mount.fs_type not in OWNERSHIP_FAITHFUL_TYPES:
            problems.append(f"mount-type:{mount.point}")
        if IDMAPPED_OPTION in (*mount.options, *mount.super_options):
            problems.append(f"mount-idmapped:{mount.point}")

    # Each subject, and whatever else is mounted inside one.
    inside = (m.point for m in relevant if any(_under(m.point, s) for s in subjects))
    for path in dict.fromkeys((*subjects, *inside)):
        problems += _exposures(mounts, path)

    # A device that differs from the table's means the table is not the whole story.
    for item in (*host.directories, *(host.parent_entries or ())):
        if _normalized(item.path) or item.path == "/":
            covering = _covering(mounts, item.path)
            if covering is not None and covering.dev != item.dev:
                problems.append(f"mount-device:{item.path}")
    return problems


def _residual_assessment(
    host: HostFacts,
    evidence: MountResidualEvidence | None,
    attempt: Attempt | None,
    now: datetime,
) -> tuple[list[str], datetime | None]:
    """The retained evidence for this table and attempt: its problems and, if there
    are none, when it was accepted."""
    if evidence is None:
        return ["mount-residual-unevidenced"], None
    if type(evidence) is not MountResidualEvidence:
        return ["mount-residual-evidence"], None
    # Imported here because it imports this module.
    from .rp11_residual_acceptance import assess

    problems, accepted = assess(evidence, mounts=host.mounts, attempt=attempt, now=now)
    return list(problems), accepted


def _entry_names(
    host: HostFacts, problems: list[str]
) -> dict[str, DirectoryFacts] | None:
    """The checkout parent's listing by entry name, or ``None`` if not observed."""
    if host.parent_entries is None:
        problems.append("entries-unobserved")
        return None
    parent = SELECTED_CHECKOUT_PARENT.parent
    entries: dict[str, DirectoryFacts] = {}
    for item in host.parent_entries:
        if not _normalized(item.path) or item.path.rsplit("/", 1)[0] != parent:
            problems.append("entry-path")
            continue
        name = item.path.rsplit("/", 1)[1]
        if name in entries:
            problems.append(f"conflicting:{item.path}")
            continue
        entries[name] = item
    return entries


def _checkout_problems(
    host: HostFacts, seen: dict[str, DirectoryFacts], identities: dict[tuple[int, int], str]
) -> list[str]:
    """Observed facts against the selected checkout parent. The checkout's own
    owner, mode and contents are not selected, so they are not judged."""
    expected = SELECTED_CHECKOUT_PARENT
    problems: list[str] = []
    for path in _chain(expected.parent):
        item = seen.get(path)
        if item is None:
            problems.append(f"unobserved:{path}")
            continue
        mode = stat.S_IMODE(item.mode)
        if not stat.S_ISDIR(item.mode):
            problems.append(f"type:{path}")
        if item.posix_acl is not False:
            problems.append(f"acl:{path}")
        if path == expected.parent:
            if (item.uid, item.gid) != (expected.owner_uid, expected.owner_gid):
                problems.append(f"owner:{path}")
            if mode != expected.directory_mode:
                problems.append(f"mode:{path}")
        else:
            if item.uid != 0:
                problems.append(f"owner:{path}")
            if mode & 0o022:
                problems.append(f"writable-ancestor:{path}")

    checkout = seen.get(expected.checkout)
    if checkout is None:
        problems.append(f"unobserved:{expected.checkout}")
    elif not stat.S_ISDIR(checkout.mode):
        problems.append(f"type:{expected.checkout}")

    entries = _entry_names(host, problems)
    if entries is None:
        return problems
    if expected.checkout.rsplit("/", 1)[1] not in entries:
        problems.append(f"entry-missing:{expected.checkout}")
    for item in entries.values():
        # The same path must be the same object however it was read.
        if seen.get(item.path, item) != item:
            problems.append(f"conflicting:{item.path}")
        if stat.S_ISDIR(item.mode) and (
            identities.setdefault((item.dev, item.ino), item.path) != item.path
        ):
            problems.append(f"alias:{item.path}")
    return problems


def _checkout_state(
    host: HostFacts, entries: dict[str, DirectoryFacts], problems: list[str]
) -> str | None:
    """Present or absent as the complete listing shows it, or ``None`` when the
    facts contradict each other or the entry is not a real directory."""
    path = SELECTED_CHECKOUT_PARENT.checkout
    listed = entries.get(path.rsplit("/", 1)[1])
    # Facts read by path must be the listed object; none may exist for an absent one.
    if any(item != listed for item in host.directories if item.path == path):
        problems.append(f"conflicting:{path}")
        return None
    if listed is None:
        return CHECKOUT_ABSENT
    if not stat.S_ISDIR(listed.mode):
        problems.append(f"type:{path}")
        return None
    return CHECKOUT_PRESENT


def impact_problems(
    host: HostFacts,
    findings: tuple[ImpactFinding, ...],
    *,
    mount_residual: MountResidualEvidence | None,
    attempt: Attempt | None,
    now: datetime,
) -> tuple[str, ...]:
    """Every stated reason the impact verification of changing the checkout parent
    is not complete and clear. ``host`` is the state observed **before** any change;
    its owners and modes are not judged here. Its mounts are, and
    ``mount_residual`` must be evidence for that table made in ``attempt``.
    ``HOST_UNATTESTED`` applies here too.

    The checkout may be absent: it needs neither provisioning nor acquisition.
    The source-acquisition finding must have been made for the observed state.

    Empty means the statements are complete and none reports disruption. It is not
    permission to change the parent or to acquire source. Any
    ``stop-return-to-owner`` code is the stop rule: no alternate path, owner or
    mode may be selected from here."""
    problems: list[str] = []
    entries = _entry_names(host, problems)
    if entries is None:
        return _unique(problems)
    problems += _mount_problems(host, (SELECTED_CHECKOUT_PARENT.parent,))
    problems += _residual_assessment(host, mount_residual, attempt, now)[0]
    problems += HOST_UNATTESTED
    checkout_name = SELECTED_CHECKOUT_PARENT.checkout.rsplit("/", 1)[1]
    for required in IMPACT_ITEMS.values():
        for name in required:
            if name == checkout_name:
                continue  # judged by its state
            if name not in entries or not stat.S_ISDIR(entries[name].mode):
                problems.append(f"impact-entry-missing:{name}")
    state = _checkout_state(host, entries, problems)

    stated: dict[str, ImpactFinding] = {}
    for finding in findings:
        if type(finding) is not ImpactFinding or type(finding.item) is not str:
            problems.append("impact-malformed")
        elif finding.item not in IMPACT_ITEMS:
            problems.append("impact-unknown-item")
        elif finding.item in stated:
            problems.append(f"impact-duplicate:{finding.item}")
        else:
            stated[finding.item] = finding

    specific = {name for required in IMPACT_ITEMS.values() for name in required}
    for item, required in IMPACT_ITEMS.items():
        finding = stated.get(item)
        if finding is None:
            problems.append(f"impact-unverified:{item}")
            continue
        if finding.outcome == DISRUPTS:
            problems.append(f"stop-return-to-owner:{item}")
        elif finding.outcome != NO_DISRUPTION:
            problems.append(f"impact-unverified:{item}")
        if not (
            type(finding.verifier) is str and finding.verifier.strip()
            and _hex64(finding.evidence_sha256)
            and _utc(now) and _utc(finding.verified_utc) and finding.verified_utc <= now
        ):
            problems.append(f"impact-evidence:{item}")
        operations = finding.operations_evaluated
        if item == SOURCE_ITEM:
            if not (type(finding.checkout_state) is str and finding.checkout_state == state):
                problems.append(f"impact-checkout-state:{item}")
            if type(operations) is not tuple or not all(
                type(o) is str and o in SOURCE_OPERATIONS for o in operations
            ):
                problems.append(f"impact-evidence:{item}")
            else:
                problems += [
                    f"impact-unevaluated:{item}:{o}"
                    for o in SOURCE_OPERATIONS if o not in operations
                ]
        elif finding.checkout_state is not None or operations != ():
            problems.append(f"impact-evidence:{item}")
        considered = finding.entries_considered
        if type(considered) is not tuple or not all(type(n) is str for n in considered):
            problems.append(f"impact-evidence:{item}")
            continue
        # Reset or setup must account for every direct child; the last item for
        # every child that no specific item is about.
        if item == "host-reset-setup":
            wanted = tuple(entries)
        elif item == "other-direct-children":
            wanted = tuple(n for n in entries if n not in specific)
        else:
            wanted = required
        problems += [f"impact-unconsidered:{item}:{n}" for n in wanted if n not in considered]
    return _unique(problems)


# --- bytes and evidence ----------------------------------------------------------------


def _file_problems(
    item: FileFacts, layout: IssuanceLayout, cap: int, label: str
) -> list[str]:
    problems: list[str] = []
    if not stat.S_ISREG(item.mode):
        problems.append(f"type:{label}")
    if (item.uid, item.gid) != (layout.owner_uid, layout.owner_gid):
        problems.append(f"owner:{label}")
    if stat.S_IMODE(item.mode) != layout.file_mode:
        problems.append(f"mode:{label}")
    if item.nlink != 1:
        problems.append(f"links:{label}")
    if not 0 < item.size <= cap:
        problems.append(f"size:{label}")
    if item.posix_acl is not False:
        problems.append(f"acl:{label}")
    if type(item.sha256) is not str or _HEX64.fullmatch(item.sha256) is None:
        problems.append(f"digest:{label}")
    return problems


def _bundle_problems(facts: IssuanceFacts, layout: IssuanceLayout) -> list[str]:
    bundle, verification = facts.bundle, facts.verification
    problems: list[str] = []
    names = [item.name for item in bundle.files]
    problems += [f"missing-file:{n}" for n in BUNDLE_FILES if n not in names]
    problems += [f"extra-file:{n}" for n in names if n not in BUNDLE_FILES]
    if len(set(names)) != len(names):
        problems.append("duplicate-file")
    for item in bundle.files:
        if item.name in BUNDLE_FILES:
            problems += _file_problems(item, layout, BUNDLE_FILES[item.name], item.name)
    if verification is None:
        problems.append("unverified")
        return problems
    if type(verification.verifier) is not str or not verification.verifier.strip():
        problems.append("unverified")
    if verification.directory != bundle.directory:
        problems.append("verification-directory")
    if set(verification.digests) != set(BUNDLE_FILES):
        problems.append("verification-incomplete")
    for item in bundle.files:
        if item.name in BUNDLE_FILES and verification.digests.get(item.name) != item.sha256:
            problems.append(f"mismatch:{item.name}")
    return problems


def _utc(value: object) -> bool:
    """An exact ``datetime`` in UTC: a subclass could decide its own arithmetic."""
    return type(value) is datetime and value.utcoffset() == timedelta(0)


def _hex64(value: object) -> bool:
    return type(value) is str and _HEX64.fullmatch(value) is not None


def bundle_identity(bundle: BundleFacts) -> tuple[tuple[str, str], ...]:
    """``(file name, SHA-256)`` for **every** listed file, ordered by name. Take it
    from a new complete listing to rebuild the identity independently of a review:
    an extra or missing file then shows."""
    return tuple(sorted(((f.name, f.sha256) for f in bundle.files), key=lambda e: e[0]))


def _is_identity(value: object) -> bool:
    """Exactly the fifteen fixed names in order with lowercase 64-hex digests. Every
    type is required before the value is compared."""
    return (
        type(value) is tuple
        and len(value) == len(_BUNDLE_NAMES)
        and all(
            type(entry) is tuple and len(entry) == 2
            and type(entry[0]) is str and entry[0] == name and _hex64(entry[1])
            for entry, name in zip(value, _BUNDLE_NAMES)
        )
    )


def _lifetime_problems(issued: datetime, expires: datetime) -> list[str]:
    """The owner's maximum, from a record's own instants, both already ``_utc``.
    Exactly the maximum passes. Nothing is asked about how long a pass runs."""
    return ["record-lifetime"] if expires - issued > MAX_APPROVAL_LIFETIME else []


def _attempt_id(value: object) -> bool:
    return type(value) is str and _ATTEMPT.fullmatch(value) is not None


def _current_attempt(facts: IssuanceFacts) -> Attempt | None:
    """The attempt, only if it is well formed enough to be compared with."""
    attempt = facts.attempt
    if type(attempt) is Attempt and _attempt_id(attempt.attempt_id) and _utc(attempt.started_utc):
        return attempt
    return None


def _attempt_problems(facts: IssuanceFacts) -> list[str]:
    """That this is a new boundary against every stated earlier attempt."""
    if facts.attempt is None:
        return ["attempt-missing"]
    attempt, earlier = _current_attempt(facts), facts.earlier_attempts
    if not (
        attempt is not None
        and type(earlier) is tuple
        and all(
            type(e) is EndedAttempt and _attempt_id(e.attempt_id) and _utc(e.ended_utc)
            for e in earlier
        )
    ):
        return ["attempt-malformed"]
    problems: list[str] = []
    if any(e.attempt_id == attempt.attempt_id for e in earlier):
        problems.append("attempt-reused")
    if any(attempt.started_utc < e.ended_utc for e in earlier):
        problems.append("attempt-before-earlier-end")
    return problems


def _residual_problems(facts: IssuanceFacts, now: datetime) -> list[str]:
    """The mount evidence belongs to this table and attempt, and was accepted before
    the lock. That it was collected no earlier than the attempt is checked in
    reading it."""
    problems, accepted = _residual_assessment(
        facts.host, facts.mount_residual, facts.attempt, now
    )
    acquired = facts.lock_acquired_utc
    if accepted is not None and _utc(acquired) and accepted > acquired:
        problems.append("mount-residual-stale")
    return problems


def _publication_review_problems(facts: IssuanceFacts, now: datetime) -> list[str]:
    """The semantic review made in this attempt before the lock, and the comparison
    made under it after staging, against the approval, the bundle and the lock."""
    evidence, approval = facts.publication_review, facts.approval
    acquired = facts.lock_acquired_utc
    if evidence is None:
        return ["publication-review-missing"]
    # Form first: nothing is compared with a value of another type.
    if not (
        type(evidence) is PublicationReviewEvidence
        and all(map(_hex64, (
            evidence.record_sha256, evidence.envelope_sha256, evidence.approved_sha256,
            evidence.staged_sha256,
        )))
        and type(evidence.activation_id) is str
        and _attempt_id(evidence.attempt_id)
        and _is_identity(evidence.bundle) and _is_identity(evidence.reverified_bundle)
        and all(map(_utc, (
            evidence.record_issued, evidence.record_expires, evidence.reviewed_at,
            evidence.reverified_utc,
        )))
    ):
        return ["publication-review-malformed"]
    problems = _lifetime_problems(evidence.record_issued, evidence.record_expires)
    if evidence.compared_under_lock is not True:
        problems.append("publication-comparison-not-under-lock")
    if evidence.comparison_returned is not True:
        problems.append("publication-comparison-not-passed")
    if evidence.activation_id != facts.activation_id:
        problems.append("mismatch:reviewed-activation")
    if not evidence.record_sha256 == evidence.approved_sha256 == evidence.staged_sha256:
        problems.append("mismatch:rechecked-record")
    if evidence.reverified_bundle != evidence.bundle:
        problems.append("mismatch:reverified-bundle")
    if bundle_identity(facts.bundle) != evidence.bundle:
        problems.append("mismatch:reviewed-bundle")
    if dict(evidence.bundle)[ENVELOPE_NAME] != evidence.envelope_sha256:
        problems.append("mismatch:reviewed-envelope")

    if not (_utc(now) and _utc(acquired)):
        problems.append("instant")
        return problems
    # The comparison belongs to this acquisition: an earlier one is stale.
    if evidence.reverified_utc < acquired:
        problems.append("publication-comparison-stale")
    # The review precedes the lock.
    if evidence.reviewed_at > acquired:
        problems.append("publication-review-order")
    # The record exists before it is reviewed, and is unexpired when compared and now.
    if not (
        evidence.record_issued <= evidence.reviewed_at <= evidence.reverified_utc
        <= now < evidence.record_expires
    ):
        problems.append("publication-review-window")
    attempt = _current_attempt(facts)
    if attempt is not None:
        # Identical bytes do not carry an earlier attempt's results into this one.
        if (
            evidence.attempt_id != attempt.attempt_id
            or evidence.reviewed_at < attempt.started_utc
        ):
            problems.append("publication-review-earlier-attempt")
        if attempt.started_utc < evidence.record_issued:
            problems.append("attempt-before-record")

    if approval is None:
        return problems  # reported as unapproved
    if approval.record_sha256 != evidence.record_sha256:
        problems.append("mismatch:reviewed-record")
    if approval.envelope_sha256 != evidence.envelope_sha256:
        problems.append("mismatch:reviewed-envelope")
    if approval.expires_utc != evidence.record_expires:
        problems.append("mismatch:reviewed-expiry")
    # A restated issue instant could otherwise shorten the lifetime judged.
    if approval.issued_utc != evidence.record_issued:
        problems.append("mismatch:reviewed-issue")
    if not _utc(approval.approved_utc):
        problems.append("instant")
    # The owner is asked about the reviewed digest, then the comparison is made.
    elif approval.approved_utc > evidence.reverified_utc:
        problems.append("publication-review-order")
    return problems


def _approval_problems(facts: IssuanceFacts, now: datetime) -> list[str]:
    approval, acquired = facts.approval, facts.lock_acquired_utc
    if approval is None:
        return ["unapproved"]
    problems: list[str] = []
    if approval.source != ATTENDING_OWNER:
        problems.append("approval-source")
    if approval.under_lock is not True:
        problems.append("approval-not-under-lock")
    if approval.activation_id != facts.activation_id:
        problems.append("approval-activation")
    envelope = [f.sha256 for f in facts.bundle.files if f.name == ENVELOPE_NAME]
    if envelope != [approval.envelope_sha256]:
        problems.append("approval-envelope")
    times = (acquired, approval.approved_utc, approval.issued_utc, approval.expires_utc)
    if not _utc(now) or not all(_utc(t) for t in times):
        problems.append("instant")
        return problems
    problems += _lifetime_problems(approval.issued_utc, approval.expires_utc)
    # An answer from before this acquisition is cached, whatever it approved.
    if approval.approved_utc < acquired:
        problems.append("approval-before-lock")
    # The record exists before it can be approved by its digest.
    if not (
        acquired <= now
        and approval.issued_utc <= approval.approved_utc <= now < approval.expires_utc
    ):
        problems.append("approval-window")
    return problems


def _restore_problems(facts: IssuanceFacts) -> list[str]:
    restore = facts.restore
    if restore is None:
        return []
    problems: list[str] = []
    if restore.inherited_invalidated is not True:
        problems.append("restore-not-invalidated")
    if facts.activation_id in restore.inherited_activation_ids:
        problems.append("restore-inherited-activation")
    approval = facts.approval
    if approval is not None and not (
        _utc(restore.restored_utc) and _utc(approval.approved_utc)
        and approval.approved_utc > restore.restored_utc
    ):
        problems.append("restore-stale-approval")
    attempt = _current_attempt(facts)
    if attempt is not None and not (
        _utc(restore.restored_utc) and attempt.started_utc > restore.restored_utc
    ):
        problems.append("restore-stale-attempt")
    review = facts.publication_review
    if type(review) is PublicationReviewEvidence and not (
        _utc(restore.restored_utc) and _utc(review.reviewed_at)
        and review.reviewed_at > restore.restored_utc
    ):
        problems.append("restore-stale-review")
    return problems


def _standing_problems(
    facts: IssuanceFacts, now: datetime, layout: IssuanceLayout
) -> list[str]:
    """What must hold both before the swap and when the release is confirmed."""
    problems = list(candidate_problems(layout))
    if _ACTIVATION.fullmatch(facts.activation_id) is None:
        # No path is built from an unchecked name.
        return [*problems, "activation-id"]
    directory = f"{layout.bundle_root}/{facts.activation_id}"
    if facts.bundle.directory != directory:
        problems.append("bundle-directory")
    if problems:
        return problems
    problems += _host_problems(facts.host, layout, directory)
    problems += _residual_problems(facts, now)
    problems += HOST_UNATTESTED
    problems += _bundle_problems(facts, layout)
    problems += _approval_problems(facts, now)
    problems += _attempt_problems(facts)
    problems += _publication_review_problems(facts, now)
    problems += _restore_problems(facts)
    if (
        facts.activation_id in facts.prior_activation_ids
        or facts.activation_id == facts.predecessor_at_start.activation_id
    ):
        problems.append("activation-reused")
    return problems


def _swap_problems(facts: IssuanceFacts, layout: IssuanceLayout) -> list[str]:
    """What must have held immediately before the swap. Judged at publication and
    again at release, from the facts and never from the step labels."""
    problems: list[str] = []
    if facts.lock_held is not True:
        problems.append("lock")
    if facts.predecessor_now != facts.predecessor_at_start:
        problems.append("predecessor-changed")
    staged = facts.staged_record
    if staged is None:
        problems.append("record-not-staged")
    else:
        problems += _file_problems(staged, layout, CURRENT_CAP, "staged-record")
        if staged.name != STAGED_NAME:
            problems.append("staged-name")
        if facts.approval is not None and staged.sha256 != facts.approval.record_sha256:
            problems.append("mismatch:staged-record")
    return problems


# --- the judgements --------------------------------------------------------------------


def publication_problems(
    facts: IssuanceFacts, *, now: datetime, layout: IssuanceLayout = CANDIDATE_LAYOUT
) -> tuple[str, ...]:
    """Every stated reason the current record must not be swapped now."""
    problems = _standing_problems(facts, now, layout)
    if facts.completed != BEFORE_SWAP:
        problems.append("order")
    problems += _swap_problems(facts, layout)
    return _unique(problems)


def release_problems(
    facts: IssuanceFacts,
    read_back: ReadBack,
    *,
    now: datetime,
    layout: IssuanceLayout = CANDIDATE_LAYOUT,
) -> tuple[str, ...]:
    """Every stated reason a swapped release is not confirmed. The procedure's
    answer to any of them is revocation, not repair."""
    problems = _standing_problems(facts, now, layout)
    if facts.completed != ISSUE_STEPS:
        problems.append("order")
    problems += _swap_problems(facts, layout)
    if read_back.lock_held_through_confirmation is not True:
        problems.append("lock-not-through-confirmation")
    current = read_back.current_record
    if current is None:
        problems.append("record-absent")
    else:
        problems += _file_problems(current, layout, CURRENT_CAP, "current-record")
        if current.name != CURRENT_NAME:
            problems.append("record-name")
        if facts.approval is not None and current.sha256 != facts.approval.record_sha256:
            problems.append("mismatch:current-record")
    if read_back.staged_leftover is not False:
        problems.append("staged-leftover")
    return _unique(problems)


def revocation_problems(read_back: RevocationReadBack) -> tuple[str, ...]:
    """Every stated reason a revocation is not confirmed. It asks for no layout,
    verification or approval: nothing may stand in the way of the act of revoking.

    Absence confirms that no activation is published, at that read-back and under
    that lock; a later issue needs the lock and a new attended approval. A present
    record confirms only for the activation it names."""
    problems: list[str] = []
    target = read_back.target_activation_id
    if type(target) is not str or _ACTIVATION.fullmatch(target) is None:
        problems.append("target-activation")
    if type(read_back.present) is not bool:
        problems.append("presence")
    elif not read_back.present:
        if read_back.state is not None or read_back.activation_id is not None:
            problems.append("contradictory")
    else:
        if read_back.activation_id != target:
            problems.append("activation-mismatch")
        if read_back.state == "active":
            problems.append("still-active")
        elif type(read_back.state) is not str or read_back.state not in INACTIVE_STATES:
            # Malformed or unknown: possibly refused at start, not a confirmed revocation.
            problems.append("state-unconfirmed")
    if read_back.directory_synced is not True:
        problems.append("not-synced")
    if read_back.read_back is not True:
        problems.append("not-read-back")
    if read_back.lock_held_through_confirmation is not True:
        problems.append("lock-not-through-confirmation")
    return tuple(problems)


__all__ = [
    "ATTENDING_OWNER",
    "BEFORE_SWAP",
    "BUNDLE_FILES",
    "CANDIDATE_LAYOUT",
    "CHECKOUT_ABSENT",
    "CHECKOUT_PRESENT",
    "CURRENT_CAP",
    "CURRENT_NAME",
    "DISRUPTS",
    "ENVELOPE_NAME",
    "HOST_UNATTESTED",
    "IDMAPPED_OPTION",
    "IMPACT_ITEMS",
    "INACTIVE_STATES",
    "ISSUE_STEPS",
    "MAX_APPROVAL_LIFETIME",
    "MOUNT_RESIDUALS",
    "NO_DISRUPTION",
    "OBSERVED_RESERVED",
    "OWNERSHIP_FAITHFUL_TYPES",
    "RESERVED_TREES",
    "SELECTED_CHECKOUT_PARENT",
    "SOURCE_ITEM",
    "SOURCE_OPERATIONS",
    "STAGED_NAME",
    "ApprovalEvidence",
    "Attempt",
    "BundleFacts",
    "ByteVerification",
    "CheckoutParentExpectation",
    "DirectoryFacts",
    "EndedAttempt",
    "FileFacts",
    "HostFacts",
    "ImpactFinding",
    "IssuanceFacts",
    "IssuanceLayout",
    "MountFacts",
    "MountResidualEvidence",
    "Predecessor",
    "PublicationReviewEvidence",
    "ReadBack",
    "RestoreFacts",
    "RevocationReadBack",
    "bundle_identity",
    "candidate_problems",
    "impact_problems",
    "publication_problems",
    "release_problems",
    "revocation_problems",
]
