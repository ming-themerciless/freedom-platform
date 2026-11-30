"""RP-11 Pass A: what a later issuance rehearsal must do and show.

**Review precursor. Not wired, not covered, not authority.** Nothing imports this
module. It has no command line and no caller. It performs no I/O and executes
nothing: it names no host path and cannot act on any host. **No executor of these
cases exists**; one needs its own review and rehearsal authority.

What it holds
    ``CASES``: each rehearsal case with every mutating, durability and lock call
    expected of it, in order, the expected outcome, and the conditions that must
    be observed to hold. The readable form, with how a trace is normalized to
    these tokens, is ``docs/review/rp11-issuance-rehearsal-contract.md``.

What a result means
    ``rehearsal_problems`` judges **stated** evidence and fails closed: a missing,
    extra or different item is a problem. Empty means only that the statements
    match the contract. It does not read a trace, so it cannot tell that a stated
    call, outcome or condition happened. It is not permission to provision or
    publish, and no case shows that bytes would survive a power loss: it shows
    only that the calls were made and returned.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .rp11_issuance_policy import BUNDLE_FILES, CURRENT_NAME, STAGED_NAME

CONTRACT_VERSION = "rp11-issuance-rehearsal/2"
#: ``uname -n`` of the one disposable host a rehearsal may run on.
NODENAME = "Test"
LOCK_NAME = ".lock"
#: The one staging name of a revocation; a leftover issue file never blocks it.
REVOKE_STAGED_NAME = ".current-approval.json.revoke"

#: How each case is traced. The trace file and the (not yet written) executor are
#: placeholders. Both classes together cover every path and descriptor call.
TRACE_ARGV: tuple[str, ...] = (
    "/usr/bin/strace", "-f", "-y", "-o", "<trace-file>", "-e", "trace=%file,%desc", "--",
    "<executor>",
)
#: Added before ``--`` to make the named sync fail; ``<n>`` selects the call.
FAULT_ARGV: tuple[str, ...] = ("-e", "inject=fsync:error=EIO:when=<n>")

_NEW_FILE = "O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC, 0600"


@dataclass(frozen=True, slots=True)
class Case:
    id: str
    #: The release step it rehearses, or ``None`` for a control or revocation.
    step: str | None
    #: Every mutating, durability and lock call, in order. Reads are not listed.
    calls: tuple[str, ...]
    #: ``ok``, an errno name, ``refused`` (a check said no) or ``killed``.
    outcome: str
    #: Conditions that must be observed to hold.
    holds: tuple[str, ...]


def _new_file(directory: str, name: str) -> tuple[str, ...]:
    """Exclusive creation, complete write, protection, then sync."""
    return (
        f"openat({directory}, {name}, {_NEW_FILE})", "write(file)", "fchown(file, 0, 0)",
        "fchmod(file, 0444)", "fsync(file)",
    )


_MAKE_STAGING = ("mkdirat(root, .staging-<id>, 0700)", "fchown(staging, 0, 0)")
_NAME_BUNDLE = "renameat2(root, .staging-<id>, root, <id>, RENAME_NOREPLACE)"
_SWAP = f"renameat(keeper, {STAGED_NAME}, keeper, {CURRENT_NAME})"
_LOCK_NOW = "flock(lock, LOCK_EX|LOCK_NB)"
_LOCK_WAIT = "flock(lock, LOCK_EX)"
_UNLOCK = "flock(lock, LOCK_UN)"
_SYNC_KEEPER = "fsync(keeper)"
_REPLACE_REVOKED = (
    *_new_file("keeper", REVOKE_STAGED_NAME),
    f"renameat(keeper, {REVOKE_STAGED_NAME}, keeper, {CURRENT_NAME})",
    _SYNC_KEEPER,
)
_NOT_SWAPPED = ("current-unchanged", "no-swap")

_RELEASE: tuple[Case, ...] = (
    Case("predecessor-recorded", "predecessor-recorded", (), "ok",
         ("current-digest-and-id-recorded-or-absent", "used-activation-ids-listed")),
    Case("bundle-directory-staged", "bundle-staged", _MAKE_STAGING, "ok",
         ("staging-is-new",)),
    *(
        Case(f"bundle-file:{name}", "bundle-staged", _new_file("staging", name), "ok",
             ("copied-not-linked-or-moved", "file-0-0-0444-one-link"))
        for name in BUNDLE_FILES
    ),
    Case("bundle-synced", "bundle-synced", ("fsync(staging)",), "ok", ()),
    Case("bundle-named", "bundle-named",
         ("fchmod(staging, 0755)", "fsync(staging)", _NAME_BUNDLE, "fsync(root)"), "ok",
         ("final-name-is-staged-inode", "staging-name-absent")),
    Case("bundle-verified", "bundle-verified", (), "ok",
         ("listing-is-exactly-fifteen", "digests-equal-independent-pins")),
    # One attempt, from here to its stop or release. A retry begins again here.
    Case("attempt-started", "attempt-started", (), "ok",
         ("attempt-id-new-random-32-hex", "attempt-start-recorded-not-before-record-issue",
          "earlier-attempts-stated-ended-before-this-start")),
    Case("publication-reviewed", "publication-reviewed", (), "ok",
         ("review-made-in-this-attempt", "review-returned-before-lock",
          "review-max-lifetime-15-minutes")),
    # Nothing clears a mount residual: ``unsupported`` findings are accepted, which
    # is less. The policy also refuses every host as unattested, so
    # ``no-policy-host-problem`` cannot hold and no host layout can pass today.
    Case("layout-observed", "layout-observed", (), "ok",
         ("observation-not-refused", "no-policy-host-problem",
          "no-open-mount-residual-finding",
          "unsupported-mount-residuals-accepted-for-this-table-in-this-attempt")),
    Case("lock-acquired", "lock-acquired", (_LOCK_NOW,), "ok",
         ("lock-is-empty-regular-0-0-0600-one-link", "lock-name-still-bound-after-flock",
          "acquisition-time-recorded")),
    Case("predecessor-unchanged", "predecessor-unchanged", (), "ok",
         ("current-equals-predecessor",)),
    Case("owner-approved", "owner-approved", (), "ok",
         ("attending-owner-answered-after-lock", "approved-digest-is-reviewed-record")),
    Case("record-staged", "record-staged", _new_file("keeper", STAGED_NAME), "ok",
         ("current-unchanged",)),
    Case("publication-reverified", "publication-reverified", (), "ok",
         ("staged-bytes-read-from-keeper", "bundle-identity-from-new-complete-listing",
          "require-reviewed-publication-returned", "compared-under-this-lock",
          "review-evidence-states-this-attempt-id", "record-unexpired")),
    Case("record-swapped", "record-swapped", (_SWAP,), "ok",
         ("current-is-staged-inode", "staged-name-absent")),
    Case("keeper-synced", "keeper-synced", (_SYNC_KEEPER,), "ok", ()),
    Case("read-back", "read-back", (), "ok",
         ("current-digest-is-approved", "current-0-0-0444-one-link", "staged-name-absent",
          "bundle-identity-equals-review", "lock-held-since-acquisition")),
    Case("lock-released", None, (_UNLOCK,), "ok", ("released-after-read-back",)),
)

_CONTROLS: tuple[Case, ...] = (
    Case("refuse-existing-staging-directory", None, ("mkdirat(root, .staging-<id>, 0700)",),
         "EEXIST", ("existing-directory-unchanged",)),
    Case("refuse-existing-bundle-name", None, (_NAME_BUNDLE,), "EEXIST",
         ("existing-empty-directory-unchanged", "staging-kept")),
    Case("refuse-existing-record-staging-name", None,
         (f"openat(keeper, {STAGED_NAME}, {_NEW_FILE})",), "EEXIST",
         ("leftover-unchanged", "current-unchanged")),
    Case("refuse-symlink-record-staging-name", None,
         (f"openat(keeper, {STAGED_NAME}, {_NEW_FILE})",), "EEXIST",
         ("link-target-unchanged", "current-unchanged")),
    Case("refuse-held-lock", None, (_LOCK_NOW,), "EAGAIN", ("no-keeper-change",)),
    Case("refuse-changed-staged-record", None, (), "refused",
         ("comparison-refused-staged", *_NOT_SWAPPED)),
    Case("refuse-changed-bundle", None, (), "refused",
         ("comparison-refused-bundle", *_NOT_SWAPPED)),
    Case("refuse-expired-record", None, (), "refused", _NOT_SWAPPED),
    Case("file-sync-failure", None, _new_file("keeper", STAGED_NAME), "EIO", _NOT_SWAPPED),
    Case("keeper-sync-failure", None, (_SWAP, _SYNC_KEEPER), "EIO",
         ("release-not-confirmed", "then-revoked-and-confirmed")),
    Case("killed-after-record-staged", None, _new_file("keeper", STAGED_NAME), "killed",
         ("current-unchanged", "leftover-present", "lock-free-after-exit")),
    Case("killed-after-swap", None, (_SWAP,), "killed",
         ("current-is-new-record", "lock-free-after-exit", "then-revoked-and-confirmed")),
    # Under the lock: after a stop, a refusal or the owner's change of mind.
    Case("remove-unpublished-record-staging", None,
         (f"unlinkat(keeper, {STAGED_NAME})", _SYNC_KEEPER), "ok",
         ("current-unchanged", "lock-held")),
    Case("remove-failed-bundle-staging", None,
         (*(f"unlinkat(staging, {name})" for name in BUNDLE_FILES),
          "unlinkat(root, .staging-<id>, AT_REMOVEDIR)"), "ok",
         ("current-unchanged", "staging-absent")),
)

_REVOCATION: tuple[Case, ...] = (
    Case("revoke-by-replacement", None, (_LOCK_WAIT, *_REPLACE_REVOKED, _UNLOCK), "ok",
         ("current-names-target-as-revoked", "read-back-before-release")),
    Case("revoke-by-removal", None,
         (_LOCK_WAIT, f"unlinkat(keeper, {CURRENT_NAME})", _SYNC_KEEPER, _UNLOCK), "ok",
         ("current-absent", "read-back-before-release")),
    Case("revoke-already-absent", None, (_LOCK_WAIT, _SYNC_KEEPER, _UNLOCK), "ok",
         ("current-absent", "read-back-before-release")),
    Case("revoke-with-leftover-issue-file", None,
         (_LOCK_WAIT, *_REPLACE_REVOKED, _UNLOCK), "ok",
         ("current-names-target-as-revoked", "issue-leftover-unchanged")),
    Case("revoke-with-leftover-revoke-file", None,
         (_LOCK_WAIT, f"unlinkat(keeper, {REVOKE_STAGED_NAME})", *_REPLACE_REVOKED, _UNLOCK),
         "ok", ("current-names-target-as-revoked", "read-back-before-release")),
    Case("revoke-other-activation", None, (_LOCK_WAIT, _UNLOCK), "refused",
         ("current-unchanged",)),
    Case("revoke-unidentified-record", None, (_LOCK_WAIT, _UNLOCK), "refused",
         ("current-unchanged",)),
    # The wait proves the point; the lock it then holds must still be released.
    Case("revoke-waits-for-issuer", None, (_LOCK_WAIT, _UNLOCK), "ok",
         ("no-keeper-change-while-held-elsewhere", "acquired-after-release",
          "released-after-proof")),
)

#: As the ``capture`` identity: each must fail. This shows protection only against
#: that identity, not against root or another ``sudo`` user.
_AS_CAPTURE: tuple[Case, ...] = (
    Case("capture-cannot-open-lock", None, (f"openat(keeper, {LOCK_NAME}, O_RDONLY)",),
         "EACCES", ("ran-as-capture",)),
    Case("capture-cannot-write-record", None, (f"openat(keeper, {CURRENT_NAME}, O_WRONLY)",),
         "EACCES", ("ran-as-capture",)),
    Case("capture-cannot-create-in-keeper", None, (f"openat(keeper, probe, {_NEW_FILE})",),
         "EACCES", ("ran-as-capture",)),
    Case("capture-cannot-create-in-bundle-root", None, ("mkdirat(root, probe, 0700)",),
         "EACCES", ("ran-as-capture",)),
)

CASES: tuple[Case, ...] = (*_RELEASE, *_CONTROLS, *_REVOCATION, *_AS_CAPTURE)


@dataclass(frozen=True, slots=True, kw_only=True)
class CaseEvidence:
    """One case as the rehearsal states it. ``calls`` is the normalized trace;
    ``trace_sha256`` identifies the raw trace kept for review."""

    case: str
    outcome: str
    calls: tuple[str, ...]
    holds: tuple[str, ...]
    trace_sha256: str


@dataclass(frozen=True, slots=True, kw_only=True)
class RehearsalEvidence:
    contract_version: str
    nodename: str
    cases: tuple[CaseEvidence, ...]


def _strings(value: object) -> bool:
    return type(value) is tuple and all(type(item) is str for item in value)


def rehearsal_problems(evidence: RehearsalEvidence) -> tuple[str, ...]:
    """Every way the stated evidence falls short of ``CASES``. No partial credit."""
    if type(evidence) is not RehearsalEvidence or type(evidence.cases) is not tuple:
        return ("malformed",)
    problems: list[str] = []
    if evidence.contract_version != CONTRACT_VERSION:
        problems.append("contract-version")
    if evidence.nodename != NODENAME:
        problems.append("nodename")
    expected = {case.id: case for case in CASES}
    stated: dict[str, CaseEvidence] = {}
    for item in evidence.cases:
        if not (
            type(item) is CaseEvidence and type(item.case) is str
            and type(item.outcome) is str and type(item.trace_sha256) is str
            and _strings(item.calls) and _strings(item.holds)
        ):
            problems.append("malformed")
        elif item.case not in expected:
            problems.append("unknown-case")
        elif item.case in stated:
            problems.append(f"duplicate:{item.case}")
        else:
            stated[item.case] = item

    for case in CASES:
        item = stated.get(case.id)
        if item is None:
            problems.append(f"missing:{case.id}")
            continue
        if item.outcome != case.outcome:
            problems.append(f"outcome:{case.id}")
        if item.calls != case.calls:
            problems.append(f"calls:{case.id}")
        problems += [f"unheld:{case.id}:{c}" for c in case.holds if c not in item.holds]
        if any(c not in case.holds for c in item.holds):
            problems.append(f"unknown-condition:{case.id}")
        if re.fullmatch(r"[0-9a-f]{64}", item.trace_sha256) is None:
            problems.append(f"trace:{case.id}")
    return tuple(dict.fromkeys(problems))


__all__ = [
    "CASES",
    "CONTRACT_VERSION",
    "FAULT_ARGV",
    "LOCK_NAME",
    "NODENAME",
    "REVOKE_STAGED_NAME",
    "TRACE_ARGV",
    "Case",
    "CaseEvidence",
    "RehearsalEvidence",
    "rehearsal_problems",
]
