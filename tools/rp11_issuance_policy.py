"""RP-11 Pass A: judge stated layout and issuance facts against the candidate policy.

**Review precursor. Not wired, not covered, not authority.** Nothing imports this
module. It has no command line and no caller. It performs no I/O: it reads no
file, clock, environment or process, writes nothing and builds no record. No
directory, record, approval or grant exists.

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

Single host
    One attended issuer and one local lock for issue and revocation. There is no
    remote authority, certificate or external ledger.

Candidate (``docs/review/rp11-single-host-layout-issuance-candidate.md``)
    Keeper and bundle root are two new ``root:root`` ``0755`` directories
    directly below ``/var/lib``, every file ``0444``. Each activation has its own
    bundle directory, named by its activation id and never modified afterwards.
    The current record is replaced last, so it is the one commit point.

Limits
    Effective write access is judged from owner, mode, POSIX ACL presence, mount
    points and object identity as stated. Capabilities, other security modules,
    file attributes and aliases outside the stated paths and mount table are not
    judged. An unobserved restore is not detected.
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

#: The release order. The bundle may be prepared before the lock; no record names it
#: until the swap. The owner is asked only under the lock. The current record is
#: replaced last; what follows only confirms.
ISSUE_STEPS: tuple[str, ...] = (
    "predecessor-recorded",
    "bundle-staged",
    "bundle-synced",
    "bundle-named",
    "bundle-verified",
    "layout-observed",
    "lock-acquired",
    "predecessor-unchanged",
    "owner-approved",
    "record-staged",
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
class HostFacts:
    """Every protected directory, each of its ancestors, the existing reserved paths,
    and the complete mount table's mount points (``None``: not observed)."""

    directories: tuple[DirectoryFacts, ...]
    mount_points: tuple[str, ...] | None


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

    ``lock_held``, ``predecessor_now``, ``staged_record`` and ``approval`` describe
    the moment immediately before the swap, with the keeper lock held.
    ``lock_acquired_utc`` is when that unbroken acquisition was made; a retry is a
    new one. A release judgement is given the same statements and judges them again."""

    activation_id: str
    completed: tuple[str, ...]
    host: HostFacts
    bundle: BundleFacts
    verification: ByteVerification | None
    approval: ApprovalEvidence | None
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

    if host.mount_points is None:
        problems.append("mounts-unobserved")
    else:
        for point in host.mount_points:
            if any(_under(point, leaf) for leaf in (layout.keeper, layout.bundle_root)):
                problems.append(f"mount:{point}")
    return problems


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
    return isinstance(value, datetime) and value.utcoffset() == timedelta(0)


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
    problems += _bundle_problems(facts, layout)
    problems += _approval_problems(facts, now)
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
    "CURRENT_CAP",
    "CURRENT_NAME",
    "ENVELOPE_NAME",
    "INACTIVE_STATES",
    "ISSUE_STEPS",
    "OBSERVED_RESERVED",
    "RESERVED_TREES",
    "STAGED_NAME",
    "ApprovalEvidence",
    "BundleFacts",
    "ByteVerification",
    "DirectoryFacts",
    "FileFacts",
    "HostFacts",
    "IssuanceFacts",
    "IssuanceLayout",
    "Predecessor",
    "ReadBack",
    "RestoreFacts",
    "RevocationReadBack",
    "candidate_problems",
    "publication_problems",
    "release_problems",
    "revocation_problems",
]
