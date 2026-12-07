"""The candidate single-host layout and issuance policy, over synthetic facts only.

No fact here was observed on any host. Nothing is created outside ``tmp_path``."""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import os
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from tests.test_rp11_pass_a_inputs import layout_for, write
from tools import rp11_current_approval as A
from tools import rp11_issuance_policy as P
from tools import rp11_mount_residual as M
from tools import rp11_pass_a_preflight as F
from tools import rp11_protected_files as L
from tools import rp11_residual_acceptance as R
from tools.phase_5_0_evidence.execution import pass_a_plan

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_issuance_policy.py"

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=timezone.utc)
ACTIVATION = "rp11-act-20270101T110000Z-0123abcd"
OLD_ACTIVATION = "rp11-act-20261231T110000Z-89abcdef"
LAYOUT = P.CANDIDATE_LAYOUT
KEEPER = LAYOUT.keeper
INPUTS = LAYOUT.bundle_root
BUNDLE = f"{INPUTS}/{ACTIVATION}"
CAPTURE_PARENT = "/var/lib/fb-rp11"
CHECKOUT = "/opt/freedom-blades/rp11-source"
PARENT = "/opt/freedom-blades"


#: The module's own value, kept for the tests of the attestation stop.
UNATTESTED = P.HOST_UNATTESTED


@pytest.fixture(autouse=True)
def as_if_the_host_were_attested(monkeypatch) -> None:
    """**No attestation exists and every real judgement refuses.** The stop is
    lifted here only so that the other judgements can be seen; the tests of it
    restore it."""
    monkeypatch.setattr(P, "HOST_UNATTESTED", ())


def digest(number: int) -> str:
    return f"{number:064x}"


DIGESTS = {name: digest(i + 1) for i, name in enumerate(P.BUNDLE_FILES)}
RECORD_SHA = digest(100)


def directory(path: str, ino: int, **changes) -> P.DirectoryFacts:
    values = {
        "path": path, "mode": stat.S_IFDIR | 0o755, "uid": 0, "gid": 0, "dev": 1, "ino": ino,
        "posix_acl": False, **changes,
    }
    return P.DirectoryFacts(**values)


def entry(name: str, ino: int, **changes) -> P.DirectoryFacts:
    """A direct child of the checkout parent, owned by an unprivileged identity."""
    return directory(f"{PARENT}/{name}", ino, **{"uid": 1000, "gid": 1000, **changes})


ROOT_ID = 25


def mount(point: str, **changes) -> P.MountFacts:
    """A whole separate ext4 filesystem mounted at ``point``, on the root mount.
    ``dev=1`` with a ``root`` makes it a bind of the root filesystem instead."""
    values = {
        "mount_id": 26, "parent_id": ROOT_ID, "dev": 2, "root": "/", "point": point,
        "options": ("rw", "relatime"), "optional": (), "fs_type": "ext4",
        "source": "/dev/synthetic", "super_options": ("rw",), **changes,
    }
    return P.MountFacts(**values)


ROOT_MOUNT = mount("/", mount_id=ROOT_ID, parent_id=1, dev=1)


def mounted(item: P.DirectoryFacts, mounts) -> P.DirectoryFacts:
    """``item`` on the device the stated table puts its path on."""
    above = [
        m for m in mounts or ()
        if item.path == m.point or item.path.startswith(m.point.rstrip("/") + "/")
    ]
    if not above:
        return item
    deepest = max(reversed(above), key=lambda m: len(m.point))
    return dataclasses.replace(item, dev=deepest.dev)


def host(
    edits: dict | None = None, *, drop=(), extra=(), mounts=(ROOT_MOUNT,), entries="default"
) -> P.HostFacts:
    """Synthetic facts in the **selected** state. No host is claimed to have it."""
    paths = (
        "/", "/var", "/var/lib", KEEPER, INPUTS, BUNDLE, CAPTURE_PARENT, CHECKOUT,
        "/opt", PARENT,
    )
    items = {path: directory(path, 10 + i) for i, path in enumerate(paths)}
    items[CAPTURE_PARENT] = dataclasses.replace(
        items[CAPTURE_PARENT], mode=stat.S_IFDIR | 0o770, gid=978
    )
    items = {path: mounted(item, mounts) for path, item in items.items()}
    for path, changes in (edits or {}).items():
        items[path] = dataclasses.replace(items[path], **changes)
    if entries == "default":
        entries = (
            mounted(entry("platform", 40), mounts), mounted(entry("runtime", 41), mounts),
            items[CHECKOUT],
        )
    return P.HostFacts(
        directories=(*(v for k, v in items.items() if k not in drop), *extra),
        mounts=None if mounts is None else tuple(mounts),
        parent_entries=entries,
    )


def file(name: str, content_digest: str, /, **changes) -> P.FileFacts:
    values = {
        "name": name, "mode": stat.S_IFREG | 0o444, "uid": 0, "gid": 0, "nlink": 1, "size": 100,
        "sha256": content_digest, "posix_acl": False, **changes,
    }
    return P.FileFacts(**values)


def bundle(edits: dict | None = None, *, drop=(), extra=()) -> P.BundleFacts:
    files = [
        file(name, sha, **(edits or {}).get(name, {}))
        for name, sha in DIGESTS.items() if name not in drop
    ]
    return P.BundleFacts(directory=BUNDLE, files=(*files, *extra))


def verification(**changes) -> P.ByteVerification:
    values = {"verifier": "Issuer", "directory": BUNDLE, "digests": dict(DIGESTS), **changes}
    return P.ByteVerification(**values)


ACQUIRED = NOW - timedelta(minutes=2)
#: The record's own instants: exactly the owner's 15-minute maximum.
ISSUED = NOW - timedelta(minutes=5)
EXPIRES = NOW + timedelta(minutes=10)
#: The semantic review precedes the lock.
REVIEWED = ACQUIRED - timedelta(minutes=1)
#: The current attempt: after the record's issue, before its review.
STARTED = REVIEWED - timedelta(seconds=30)
ATTEMPT_ID = "a" * 32
RETRY_ID = "b" * 32


def attempt(**changes) -> P.Attempt:
    return P.Attempt(**{"attempt_id": ATTEMPT_ID, "started_utc": STARTED, **changes})


def ended(**changes) -> P.EndedAttempt:
    return P.EndedAttempt(**{"attempt_id": ATTEMPT_ID, "ended_utc": STARTED, **changes})


#: When the default synthetic snapshot was collected and accepted.
COLLECTED = ACQUIRED - timedelta(seconds=30)


def snapshot_bytes(mounts, made_in: P.Attempt, collected: datetime) -> bytes:
    """Canonical bytes of an invented snapshot: one reader that saw only ``mounts``.
    Nothing was collected."""
    task = M.Task(
        pid=1, tid=1, started=1, state=M.INSPECTED, namespace=1, view=0,
        descriptors_complete=True, held=(), mount_ids=(),
    )
    return M._encode(M.Snapshot(
        attempt_id=made_in.attempt_id, attempt_started_utc=made_in.started_utc,
        collected_from_utc=collected, collected_to_utc=collected, mounts=mounts,
        collector_pid=1, collector_namespace=1, listing_changed=False, tasks=(task,),
        views=(M.View(namespace=1, mounts=mounts),),
    ))


def residual(
    facts: P.HostFacts | None = None, *, collected: datetime = COLLECTED,
    accepted: datetime | None = None, made_in: P.Attempt | None = None,
) -> P.MountResidualEvidence:
    """Retained evidence for the table in ``facts``. Where acceptance is refused, or
    no snapshot can be encoded, the acceptance is not a record, so that the policy's
    own refusal shows."""
    mounts = (facts or host()).mounts
    made_in = made_in or attempt()
    raw = (
        snapshot_bytes(mounts, made_in, collected)
        if P._is_table(mounts) and mounts else b"{}"
    )
    sha = hashlib.sha256(raw).hexdigest()
    try:
        return R.accept_residuals(
            raw, sha256=sha, mounts=mounts, attempt=made_in, now=accepted or collected
        )
    except R.AcceptanceRefused:
        return P.MountResidualEvidence(
            snapshot=raw, snapshot_sha256=sha, acceptance=b"{}", acceptance_sha256=digest(0)
        )


def approval(**changes) -> P.ApprovalEvidence:
    values = {
        "source": P.ATTENDING_OWNER, "activation_id": ACTIVATION,
        "envelope_sha256": DIGESTS[P.ENVELOPE_NAME], "record_sha256": RECORD_SHA,
        "under_lock": True, "approved_utc": NOW - timedelta(minutes=1),
        "issued_utc": ISSUED, "expires_utc": EXPIRES, **changes,
    }
    return P.ApprovalEvidence(**values)


IDENTITY = tuple(sorted(DIGESTS.items()))


def review(**changes) -> P.PublicationReviewEvidence:
    values = {
        "attempt_id": ATTEMPT_ID,
        "record_sha256": RECORD_SHA, "envelope_sha256": DIGESTS[P.ENVELOPE_NAME],
        "activation_id": ACTIVATION, "record_issued": ISSUED, "record_expires": EXPIRES,
        "reviewed_at": REVIEWED, "bundle": IDENTITY, "approved_sha256": RECORD_SHA,
        "staged_sha256": RECORD_SHA, "reverified_bundle": IDENTITY,
        "reverified_utc": NOW - timedelta(seconds=30), "compared_under_lock": True,
        "comparison_returned": True, **changes,
    }
    return P.PublicationReviewEvidence(**values)


OLD = P.Predecessor(record_sha256=digest(200), activation_id=OLD_ACTIVATION)
NONE = P.Predecessor(record_sha256=None, activation_id=None)


def keeper_after(**changes) -> P.ReadBack:
    values = {
        "current_record": file(P.CURRENT_NAME, RECORD_SHA), "staged_leftover": False,
        "lock_held_through_confirmation": True, **changes,
    }
    return P.ReadBack(**values)


def issue(**changes) -> P.IssuanceFacts:
    if "mount_residual" not in changes:
        # Made in the stated attempt where one can have been; else in the default.
        stated = changes.get("attempt")
        usable = (
            type(stated) is P.Attempt and P._attempt_id(stated.attempt_id)
            and P._utc(stated.started_utc) and stated.started_utc <= COLLECTED
        )
        changes["mount_residual"] = residual(
            changes.get("host"), made_in=stated if usable else None
        )
    values = {
        "activation_id": ACTIVATION, "completed": P.BEFORE_SWAP, "host": host(),
        "attempt": attempt(), "earlier_attempts": (),
        "bundle": bundle(), "verification": verification(), "approval": approval(),
        "publication_review": review(),
        "staged_record": file(P.STAGED_NAME, RECORD_SHA), "predecessor_at_start": OLD,
        "predecessor_now": OLD, "prior_activation_ids": (OLD_ACTIVATION,), "lock_held": True,
        "lock_acquired_utc": ACQUIRED, "restore": None, **changes,
    }
    return P.IssuanceFacts(**values)


def publish(**changes) -> tuple[str, ...]:
    return P.publication_problems(issue(**changes), now=NOW)


def release(read_back: P.ReadBack | None = None, **changes) -> tuple[str, ...]:
    changes = {"completed": P.ISSUE_STEPS, **changes}
    read_back = read_back or keeper_after()
    return P.release_problems(issue(**changes), read_back, now=NOW)


# --- held equal to what the rest of the tree uses --------------------------------------


def test_the_constants_match_the_loader_the_plan_and_the_activation_grammar() -> None:
    from application.rp11 import authority

    assert dict(P.BUNDLE_FILES) == {L.FILE_NAMES[r]: L.SIZE_CAPS[r] for r in L.Role}
    assert (P.CURRENT_NAME, P.CURRENT_CAP) == (L.CURRENT_APPROVAL_NAME, L.CURRENT_APPROVAL_CAP)
    assert P._ACTIVATION.pattern == authority._ACTIVATION.pattern
    assert P.ENVELOPE_NAME == L.FILE_NAMES[L.Role.PIN_ENVELOPE]
    assert P.INACTIVE_STATES == A._INACTIVE
    assert pass_a_plan.CAPTURE_PARENT in P.RESERVED_TREES
    assert pass_a_plan.EVIDENCE_RUN_ROOT in P.RESERVED_TREES
    assert P.OBSERVED_RESERVED == (pass_a_plan.CAPTURE_PARENT, F.SOURCE_CHECKOUT)
    for path in (pass_a_plan.CAPTURE_ROOT_A, pass_a_plan.CAPTURE_ROOT_B, F.SOURCE_CHECKOUT):
        assert any(path.startswith(tree + "/") for tree in P.RESERVED_TREES), path
    assert pass_a_plan.PARENT_CONTRACT.mode == 0o770
    selected = P.SELECTED_CHECKOUT_PARENT
    assert selected.checkout == F.SOURCE_CHECKOUT
    assert selected.parent == str(Path(F.SOURCE_CHECKOUT).parent) == PARENT
    assert (selected.owner_uid, selected.owner_gid, selected.directory_mode) == (0, 0, 0o755)
    assert P.IMPACT_ITEMS[P.SOURCE_ITEM] == (Path(selected.checkout).name,)
    assert P.MAX_APPROVAL_LIFETIME == timedelta(minutes=15)
    assert P.OWNERSHIP_FAITHFUL_TYPES == ("ext4", "xfs")
    assert P.MOUNT_RESIDUALS == (
        "other-mount-namespaces", "unlisted-or-later-mounts", "id-mapping-report",
        "stacked-or-exported-views",
    )


def test_the_candidate_is_expressible_as_the_loader_layout_contract() -> None:
    assert P.candidate_problems(LAYOUT) == ()
    for path in (KEEPER, BUNDLE):
        L.ProtectedLayout(
            directory=path, owner_uid=LAYOUT.owner_uid, owner_gid=LAYOUT.owner_gid,
            directory_mode=LAYOUT.directory_mode, file_mode=LAYOUT.file_mode,
            ancestor_uids=frozenset({0}), sticky_ancestors=frozenset(),
        )


# --- the candidate layout --------------------------------------------------------------


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"keeper": f"{CAPTURE_PARENT}/approval"}, "reserved:keeper"),
        ({"keeper": f"{CAPTURE_PARENT}/capture-a"}, "reserved:keeper"),
        ({"keeper": CAPTURE_PARENT}, "reserved:keeper"),
        ({"keeper": "/var/lib/fb-evidence-p5-0"}, "reserved:keeper"),
        ({"keeper": f"{CHECKOUT}/approval"}, "reserved:keeper"),
        ({"keeper": "/opt/freedom-blades/approval"}, "reserved:keeper"),
        ({"bundle_root": "/var/lib/freedom-blades-rp11"}, "reserved:bundle-root"),
        ({"bundle_root": "/tmp/inputs"}, "reserved:bundle-root"),
        ({"keeper": "/var/lib"}, "reserved:keeper"),  # contains the capture parent
        ({"keeper": "/srv/approval"}, "parent:keeper"),
        ({"keeper": "/var/lib/a/b"}, "parent:keeper"),
        ({"keeper": f"{INPUTS}/approval"}, "overlap"),
        ({"keeper": INPUTS}, "overlap"),
        ({"keeper": "/var/lib/x/../fb-rp11"}, "path:keeper"),
        ({"keeper": "var/lib/approval"}, "path:keeper"),
        ({"keeper": "/var/lib/approval/"}, "path:keeper"),
        ({"keeper": "/var//lib/approval"}, "path:keeper"),
        ({"owner_uid": 1000}, "owner"),
        ({"owner_gid": 978}, "owner"),
        ({"directory_mode": 0o770}, "directory-mode"),
        ({"file_mode": 0o644}, "file-mode"),
    ],
)
def test_an_inconsistent_candidate_is_named(changes: dict, expected: str) -> None:
    layout = dataclasses.replace(LAYOUT, **changes)
    assert expected in P.candidate_problems(layout)
    assert expected in P.publication_problems(issue(), now=NOW, layout=layout)


def test_a_shared_name_prefix_is_not_containment() -> None:
    """``/var/lib/fb-rp11-approval`` is a sibling of ``/var/lib/fb-rp11``, not inside it."""
    assert KEEPER.startswith(CAPTURE_PARENT)
    assert P.candidate_problems(LAYOUT) == ()


# --- stated host facts -----------------------------------------------------------------


def test_consistent_facts_raise_no_problem_before_or_after_the_swap() -> None:
    assert publish() == ()
    assert release() == ()
    assert publish(predecessor_at_start=NONE, predecessor_now=NONE) == ()


@pytest.mark.parametrize(
    ("facts", "expected"),
    [
        (host({KEEPER: {"uid": 1000}}), f"owner:{KEEPER}"),
        (host({KEEPER: {"gid": 978}}), f"owner:{KEEPER}"),
        (host({KEEPER: {"mode": stat.S_IFDIR | 0o770}}), f"mode:{KEEPER}"),
        (host({BUNDLE: {"mode": stat.S_IFDIR | 0o700}}), f"mode:{BUNDLE}"),
        (host({KEEPER: {"mode": stat.S_IFLNK | 0o755}}), f"type:{KEEPER}"),
        (host({KEEPER: {"posix_acl": True}}), f"acl:{KEEPER}"),
        (host({"/var/lib": {"posix_acl": None}}), "acl:/var/lib"),
        (host({"/var/lib": {"uid": 1000}}), "owner:/var/lib"),
        (host({"/var/lib": {"mode": stat.S_IFDIR | 0o775}}), "writable-ancestor:/var/lib"),
        (host({"/var": {"mode": stat.S_IFDIR | 0o1777}}), "writable-ancestor:/var"),
        (host({INPUTS: {"mode": stat.S_IFDIR | 0o775}}), f"mode:{INPUTS}"),
        (host(drop=("/var",)), "unobserved:/var"),
        (host(drop=(CAPTURE_PARENT,)), f"unobserved:{CAPTURE_PARENT}"),
        (host(drop=(CHECKOUT,)), f"unobserved:{CHECKOUT}"),
        (host(extra=(directory(KEEPER, 99),)), f"conflicting:{KEEPER}"),
        # The keeper is the capture parent, or the checkout, under another name.
        (host({KEEPER: {"ino": 16}}), f"alias:{CAPTURE_PARENT}"),
        (host({BUNDLE: {"ino": 17}}), f"alias:{CHECKOUT}"),
        (host(mounts=None), "mounts-unobserved"),
        (host(mounts=(ROOT_MOUNT, mount(KEEPER))), f"mount:{KEEPER}"),
        (host(mounts=(ROOT_MOUNT, mount(BUNDLE))), f"mount:{BUNDLE}"),
    ],
)
def test_wrong_owner_mode_ancestor_alias_or_mount_is_named(
    facts: P.HostFacts, expected: str
) -> None:
    assert expected in publish(host=facts)
    assert expected in release(host=facts)


def test_a_keeper_below_the_0770_capture_parent_is_refused_by_the_real_loader_too(
    tmp_path: Path,
) -> None:
    """A group-writable ancestor, as the capture parent is, lets that group rename
    the keeper away. The loader refuses it whatever the layout says about sticky."""
    parent = tmp_path / "parent"
    keeper = parent / "keeper"
    keeper.mkdir(parents=True)
    os.chmod(keeper, 0o700)
    write(keeper / L.CURRENT_APPROVAL_NAME, b"{}\n")
    os.chmod(parent, 0o770)
    with pytest.raises(L.ProtectedReadRefused) as caught:
        with L.CurrentApprovalDirectory(layout_for(keeper)):
            pass
    assert (caught.value.reason, caught.value.record) == ("mode", L.DIRECTORY)


# --- the bundle, its verification and the approval -------------------------------------


@pytest.mark.parametrize("name", list(P.BUNDLE_FILES))
def test_every_missing_or_corrupt_file_is_named_before_and_after_the_swap(name: str) -> None:
    for facts, expected in (
        (bundle(drop=(name,)), f"missing-file:{name}"),
        (bundle({name: {"sha256": digest(999)}}), f"mismatch:{name}"),
    ):
        assert expected in publish(bundle=facts)
        assert expected in release(bundle=facts)


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"mode": stat.S_IFREG | 0o644}, "mode"),
        ({"mode": stat.S_IFLNK | 0o444}, "type"),
        ({"uid": 1000}, "owner"),
        ({"nlink": 2}, "links"),
        ({"size": 0}, "size"),
        ({"size": 65_537}, "size"),
        ({"posix_acl": True}, "acl"),
    ],
)
def test_an_unprotected_bundle_file_is_named(changes: dict, expected: str) -> None:
    assert f"{expected}:a1.md" in publish(bundle=bundle({"a1.md": changes}))


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"bundle": bundle(extra=(file("notes.txt", digest(300)),))}, "extra-file:notes.txt"),
        ({"bundle": bundle(extra=(file("a1.md", DIGESTS["a1.md"]),))}, "duplicate-file"),
        ({"bundle": dataclasses.replace(bundle(), directory=INPUTS)}, "bundle-directory"),
        ({"activation_id": "rp11-act-../../fb-rp11"}, "activation-id"),
        ({"verification": None}, "unverified"),
        ({"verification": verification(verifier="  ")}, "unverified"),
        ({"verification": verification(directory=f"{INPUTS}/.staging-{ACTIVATION}")},
         "verification-directory"),
        ({"verification": verification(digests={"a1.md": DIGESTS["a1.md"]})},
         "verification-incomplete"),
        ({"approval": None}, "unapproved"),
        # The A-1 record in the bundle is not the owner's approval to publish.
        ({"approval": approval(source="a1.md")}, "approval-source"),
        ({"approval": approval(under_lock=False)}, "approval-not-under-lock"),
        ({"approval": approval(under_lock="yes")}, "approval-not-under-lock"),
        ({"lock_acquired_utc": None}, "instant"),
        ({"approval": approval(activation_id=OLD_ACTIVATION)}, "approval-activation"),
        ({"approval": approval(envelope_sha256=digest(400))}, "approval-envelope"),
        ({"approval": approval(record_sha256=digest(401))}, "mismatch:staged-record"),
        ({"approval": approval(issued_utc=NOW + timedelta(seconds=1))}, "approval-window"),
        ({"approval": approval(expires_utc=NOW)}, "approval-window"),
        ({"approval": approval(approved_utc=NOW + timedelta(seconds=1))}, "approval-window"),
        ({"approval": approval(expires_utc=datetime(2027, 1, 1, 13))}, "instant"),
    ],
)
def test_unverified_unapproved_or_mismatched_evidence_is_named(
    changes: dict, expected: str
) -> None:
    assert expected in publish(**changes)


# --- release order, concurrency and failure --------------------------------------------


@pytest.mark.parametrize("count", range(len(P.BEFORE_SWAP)))
def test_publication_is_premature_after_any_incomplete_prefix(count: int) -> None:
    assert publish(completed=P.BEFORE_SWAP[:count]) == ("order",)


def test_a_skipped_reordered_or_repeated_step_is_refused() -> None:
    steps = P.BEFORE_SWAP
    skipped = tuple(s for s in steps if s != "bundle-verified")
    reordered = (*skipped, "bundle-verified")
    for completed in (skipped, reordered, (*steps, steps[-1]), P.ISSUE_STEPS):
        assert publish(completed=completed) == ("order",)


def test_the_swap_is_after_every_check_and_only_confirmation_follows_it() -> None:
    order = P.ISSUE_STEPS.index
    assert P.ISSUE_STEPS[order("record-swapped") + 1:] == ("keeper-synced", "read-back")
    for earlier in ("bundle-synced", "bundle-verified", "owner-approved", "record-staged"):
        assert order(earlier) < order("record-swapped")
    # The bundle is prepared and reviewed before the lock; the owner is asked under it.
    assert order("bundle-verified") < order("attempt-started") < order("publication-reviewed")
    assert order("publication-reviewed") < order("lock-acquired")
    assert order("lock-acquired") < order("predecessor-unchanged") < order("owner-approved")
    assert order("owner-approved") < order("record-staged")
    # The reviewed-publication comparison is the last thing before the swap.
    assert P.BEFORE_SWAP[-2:] == ("record-staged", "publication-reverified")


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"lock_held": False}, "lock"),
        ({"lock_held": "yes"}, "lock"),
        # Revoked by replacement, revoked by removal, or issued by someone else.
        ({"predecessor_now": P.Predecessor(
            record_sha256=digest(201), activation_id=OLD_ACTIVATION)}, "predecessor-changed"),
        ({"predecessor_now": NONE}, "predecessor-changed"),
        ({"predecessor_at_start": NONE}, "predecessor-changed"),
        ({"staged_record": None}, "record-not-staged"),
        ({"staged_record": file(P.CURRENT_NAME, RECORD_SHA)}, "staged-name"),
        ({"staged_record": file(P.STAGED_NAME, RECORD_SHA, size=4_097)}, "size:staged-record"),
        ({"staged_record": file(P.STAGED_NAME, digest(402))}, "mismatch:staged-record"),
        ({"prior_activation_ids": (ACTIVATION,)}, "activation-reused"),
        ({"predecessor_at_start": P.Predecessor(
            record_sha256=digest(202), activation_id=ACTIVATION)}, "activation-reused"),
    ],
)
def test_concurrency_and_staging_failures_are_named(changes: dict, expected: str) -> None:
    assert expected in publish(**changes)


@pytest.mark.parametrize(
    ("read_back", "expected"),
    [
        (keeper_after(current_record=None), "record-absent"),
        (keeper_after(current_record=file(P.CURRENT_NAME, digest(403))),
         "mismatch:current-record"),
        (keeper_after(current_record=file(
            P.CURRENT_NAME, RECORD_SHA, mode=stat.S_IFREG | 0o600)),
         "mode:current-record"),
        (keeper_after(staged_leftover=True), "staged-leftover"),
    ],
)
def test_an_unconfirmed_release_is_named(read_back: P.ReadBack, expected: str) -> None:
    assert expected in release(read_back)


def test_a_release_without_the_synced_read_back_is_not_confirmed() -> None:
    for completed in (P.ISSUE_STEPS[:-1], P.ISSUE_STEPS[:-2], P.BEFORE_SWAP):
        assert release(completed=completed) == ("order",)


@pytest.mark.parametrize("held", [False, None, "yes", 1])
def test_a_release_needs_the_same_lock_through_confirmation(held) -> None:
    read_back = keeper_after(lock_held_through_confirmation=held)
    assert release(read_back) == ("lock-not-through-confirmation",)


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"lock_held": False}, "lock"),
        ({"predecessor_now": NONE}, "predecessor-changed"),
        ({"staged_record": None}, "record-not-staged"),
        ({"staged_record": file(P.STAGED_NAME, digest(402))}, "mismatch:staged-record"),
        ({"staged_record": file(P.CURRENT_NAME, RECORD_SHA)}, "staged-name"),
        ({"approval": None}, "unapproved"),
    ],
)
def test_a_release_judges_the_pre_swap_facts_despite_complete_step_labels(
    changes: dict, expected: str
) -> None:
    assert release(**changes) == (expected,)


@pytest.mark.parametrize("predecessor", [OLD, NONE], ids=["previous-record", "no-record"])
def test_a_retry_cannot_reuse_the_approval_or_comparison_of_an_earlier_acquisition(
    predecessor: P.Predecessor,
) -> None:
    """Record and predecessor are unchanged, as after a revocation that found no
    record."""
    same = {"predecessor_at_start": predecessor, "predecessor_now": predecessor}
    retried = {**same, "lock_acquired_utc": NOW - timedelta(seconds=20)}
    assert publish(**same) == ()
    stale = ("approval-before-lock", "publication-comparison-stale")
    assert publish(**retried) == stale
    assert release(**retried) == stale
    # A new answer alone is not enough: the comparison is also old.
    fresh = approval(approved_utc=NOW - timedelta(seconds=10))
    assert publish(**retried, approval=fresh) == (
        "publication-comparison-stale", "publication-review-order",
    )
    # A retry is also a new attempt. A new comparison does not renew the review.
    new = {
        "earlier_attempts": (ended(ended_utc=NOW - timedelta(seconds=26)),),
        "attempt": attempt(attempt_id=RETRY_ID, started_utc=NOW - timedelta(seconds=25)),
        "approval": fresh,
    }
    again = review(reverified_utc=NOW - timedelta(seconds=5))
    old = residual()
    assert publish(**retried, **new, publication_review=again, mount_residual=old) == (
        "mount-residual-refused:other-attempt", "publication-review-earlier-attempt",
    )
    renewed = review(
        attempt_id=RETRY_ID, reviewed_at=NOW - timedelta(seconds=23),
        reverified_utc=NOW - timedelta(seconds=5),
    )
    evidence = residual(collected=NOW - timedelta(seconds=22), made_in=new["attempt"])
    assert publish(**retried, **new, publication_review=renewed, mount_residual=evidence) == ()


# --- the attempt boundary --------------------------------------------------------------

#: A retry made after every instant of the first review, with identical bytes.
SECOND = NOW - timedelta(seconds=100)


def second_attempt(**review_changes) -> dict:
    """A complete second attempt. Only ``review_changes`` differ from a good one."""
    return {
        "earlier_attempts": (ended(ended_utc=SECOND - timedelta(seconds=5)),),
        "attempt": attempt(attempt_id=RETRY_ID, started_utc=SECOND),
        "lock_acquired_utc": SECOND + timedelta(seconds=20),
        "mount_residual": residual(
            collected=SECOND + timedelta(seconds=15),
            made_in=attempt(attempt_id=RETRY_ID, started_utc=SECOND),
        ),
        "approval": approval(approved_utc=SECOND + timedelta(seconds=30)),
        "publication_review": review(**{
            "attempt_id": RETRY_ID, "reviewed_at": SECOND + timedelta(seconds=10),
            "reverified_utc": SECOND + timedelta(seconds=40), **review_changes,
        }),
    }


def test_a_retry_with_its_own_boundary_and_review_raises_no_problem() -> None:
    assert both(**second_attempt()) == ()


@pytest.mark.parametrize(
    "changes",
    [
        # The first attempt's review as it was: identical bytes, old id, old instant.
        {"attempt_id": ATTEMPT_ID, "reviewed_at": REVIEWED},
        # The old review relabelled with the new id.
        {"reviewed_at": REVIEWED},
        # The old id with an instant inside this attempt, as with a coarse clock.
        {"attempt_id": ATTEMPT_ID},
        {"reviewed_at": SECOND - timedelta(microseconds=1)},
    ],
    ids=["as-it-was", "relabelled", "old-id", "just-before-start"],
)
def test_a_review_from_an_earlier_attempt_is_refused_though_the_bytes_are_identical(
    changes: dict,
) -> None:
    assert both(**second_attempt(**changes)) == ("publication-review-earlier-attempt",)


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        # The earlier boundary stated again.
        ({"earlier_attempts": (ended(ended_utc=NOW - timedelta(seconds=100)),)},
         ("attempt-reused", "attempt-before-earlier-end")),
        # The earlier id with a new instant.
        ({"earlier_attempts": (ended(ended_utc=STARTED - timedelta(seconds=1)),)},
         ("attempt-reused",)),
        # A new id that started before an earlier attempt ended.
        ({"earlier_attempts": (
            ended(attempt_id=RETRY_ID, ended_utc=STARTED + timedelta(seconds=1)),)},
         ("attempt-before-earlier-end",)),
        # Starting at the instant the earlier one ended is not before it.
        ({"earlier_attempts": (ended(attempt_id=RETRY_ID, ended_utc=STARTED),)}, ()),
        ({"attempt": None}, ("mount-residual-refused:request", "attempt-missing")),
    ],
    ids=["same-boundary", "same-id", "overlap", "adjacent", "missing"],
)
def test_a_retry_needs_a_new_attempt_boundary(changes: dict, expected: tuple) -> None:
    assert both(**changes) == expected


@pytest.mark.parametrize(
    "changes",
    [
        {"attempt": attempt(attempt_id="A" * 32)},
        {"attempt": attempt(attempt_id="a" * 31)},
        {"attempt": attempt(attempt_id=None)},
        {"attempt": attempt(started_utc=datetime(2027, 1, 1, 11, 56))},
        {"attempt": attempt(started_utc=None)},
        {"attempt": {"attempt_id": ATTEMPT_ID, "started_utc": STARTED}},
        {"earlier_attempts": None},
        {"earlier_attempts": []},
        {"earlier_attempts": (ended(attempt_id=None),)},
        {"earlier_attempts": (ended(attempt_id=RETRY_ID, ended_utc=None),)},
        {"earlier_attempts": (RETRY_ID,)},
    ],
)
def test_a_malformed_attempt_statement_is_refused(changes: dict) -> None:
    # Evidence cannot be read for an attempt that is itself malformed.
    unread = ("mount-residual-refused:request",) if "attempt" in changes else ()
    assert both(**changes) == (*unread, "attempt-malformed")


@pytest.mark.parametrize(
    ("started", "expected"),
    [
        (ISSUED, ()),
        (ISSUED - timedelta(microseconds=1), ("attempt-before-record",)),
        (REVIEWED, ()),
        (REVIEWED + timedelta(microseconds=1), ("publication-review-earlier-attempt",)),
    ],
    ids=["at-issue", "before-issue", "at-review", "after-review"],
)
def test_the_attempt_starts_between_the_record_issue_and_the_review(
    started: datetime, expected: tuple
) -> None:
    assert both(attempt=attempt(started_utc=started)) == expected


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"approval": approval(approved_utc=ACQUIRED)}, ()),
        ({"approval": approval(approved_utc=ACQUIRED - timedelta(seconds=1))},
         ("approval-before-lock",)),
        # Issued, reviewed, locked and approved at one instant.
        ({"approval": approval(issued_utc=ACQUIRED, approved_utc=ACQUIRED),
          "publication_review": review(record_issued=ACQUIRED, reviewed_at=ACQUIRED),
          "attempt": attempt(started_utc=ACQUIRED),
          "mount_residual": residual(
              collected=ACQUIRED, made_in=attempt(started_utc=ACQUIRED))}, ()),
        # Reviewed before the record was issued.
        ({"approval": approval(issued_utc=REVIEWED + timedelta(seconds=1)),
          "publication_review": review(record_issued=REVIEWED + timedelta(seconds=1))},
         ("publication-review-window", "attempt-before-record")),
        ({"lock_acquired_utc": NOW + timedelta(seconds=1)},
         ("approval-before-lock", "approval-window", "publication-comparison-stale")),
        ({"lock_acquired_utc": datetime(2027, 1, 1, 11)}, ("instant",)),
        ({"approval": approval(approved_utc=datetime(2027, 1, 1, 11, 59))}, ("instant",)),
    ],
    ids=[
        "at-acquisition", "pre-lock", "all-at-once", "reviewed-before-issue",
        "lock-in-future", "naive-lock", "naive-approval",
    ],
)
def test_the_approval_follows_the_lock_and_the_record(changes: dict, expected: tuple) -> None:
    assert publish(**changes) == expected
    assert release(**changes) == expected


# --- the owner's maximum lifetime ------------------------------------------------------

MAXIMUM = timedelta(minutes=15)
TICK = timedelta(microseconds=1)


def lived(expires: object) -> dict:
    """One record, issued at ``ISSUED``, stated alike by the approval and the review."""
    return {
        "approval": approval(expires_utc=expires),
        "publication_review": review(record_expires=expires),
    }


@pytest.mark.parametrize(
    ("lifetime", "expected"),
    [
        (MAXIMUM - TICK, ()),
        (MAXIMUM, ()),
        (MAXIMUM + TICK, ("record-lifetime",)),
        (MAXIMUM + timedelta(seconds=1), ("record-lifetime",)),
        (timedelta(minutes=30), ("record-lifetime",)),
        (timedelta(days=365), ("record-lifetime",)),
    ],
)
def test_the_maximum_lifetime_is_judged_before_the_swap_and_at_release(
    lifetime: timedelta, expected: tuple
) -> None:
    assert both(**lived(ISSUED + lifetime)) == expected


def test_the_lifetime_is_a_start_by_deadline_and_asks_nothing_of_a_pass() -> None:
    # No minimum: a record need not outlast any pass.
    assert both(**lived(NOW + TICK)) == ()
    # At the instant of expiry it is expired, however short it lived.
    assert both(**lived(NOW)) == ("approval-window", "publication-review-window")


def test_a_restated_instant_cannot_shorten_the_lifetime_judged() -> None:
    long_ago = NOW - timedelta(minutes=20)
    refused = ("record-lifetime", "mismatch:reviewed-issue")
    # Either statement of a long record is judged, and the two must agree.
    assert both(publication_review=review(record_issued=long_ago)) == refused
    assert both(approval=approval(issued_utc=long_ago)) == refused
    assert both(approval=None, publication_review=review(record_issued=long_ago)) == (
        "unapproved", "record-lifetime",
    )
    assert both(approval=approval(issued_utc=long_ago), publication_review=None) == (
        "record-lifetime", "publication-review-missing",
    )


class _Shrinks(datetime):
    """A subclass whose difference is always nothing."""

    def __sub__(self, _other: object) -> timedelta:
        return timedelta(0)


@pytest.mark.parametrize(
    "expires",
    [
        _Shrinks(2027, 1, 1, 13, tzinfo=timezone.utc),
        datetime(2027, 1, 1, 12, 10),
        datetime(2027, 1, 1, 13, 10, tzinfo=timezone(timedelta(hours=1))),
        "2027-01-01T12:10:00Z",
        None,
    ],
    ids=["subclass", "naive", "offset", "text", "none"],
)
def test_an_instant_that_is_not_an_exact_utc_datetime_is_never_measured(expires) -> None:
    assert both(**lived(expires)) == ("instant", "publication-review-malformed")


# --- revocation and restore ------------------------------------------------------------


def revoked(**changes) -> tuple[str, ...]:
    present = changes.get("present", True)
    values = {
        "target_activation_id": ACTIVATION, "present": True,
        "activation_id": ACTIVATION if present else None, "state": "revoked",
        "directory_synced": True, "read_back": True, "lock_held_through_confirmation": True,
        **changes,
    }
    return P.revocation_problems(P.RevocationReadBack(**values))


@pytest.mark.parametrize(
    ("present", "state"),
    [(False, None), (True, "revoked"), (True, "superseded"), (True, "narrowed")],
)
def test_a_removed_or_inactive_record_confirms_a_revocation(present, state) -> None:
    assert revoked(present=present, state=state) == ()


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"state": "active"}, "still-active"),
        # Malformed or unknown is not a confirmed revocation.
        ({"state": None}, "state-unconfirmed"),
        ({"state": ""}, "state-unconfirmed"),
        ({"state": "REVOKED"}, "state-unconfirmed"),
        ({"state": "malformed"}, "state-unconfirmed"),
        ({"state": 0}, "state-unconfirmed"),
        # Another activation's inactive record says nothing about the requested one.
        ({"activation_id": OLD_ACTIVATION}, "activation-mismatch"),
        ({"activation_id": None}, "activation-mismatch"),
        ({"activation_id": ACTIVATION[:-1]}, "activation-mismatch"),
        # Absent must come with no state and no id.
        ({"present": False, "state": "active"}, "contradictory"),
        ({"present": False, "state": "revoked"}, "contradictory"),
        ({"present": False, "state": ""}, "contradictory"),
        ({"present": False, "state": None, "activation_id": ACTIVATION}, "contradictory"),
        ({"present": None, "state": None}, "presence"),
        ({"present": 0, "state": None}, "presence"),
        ({"present": 1}, "presence"),
        ({"directory_synced": False}, "not-synced"),
        ({"read_back": False}, "not-read-back"),
        ({"lock_held_through_confirmation": False}, "lock-not-through-confirmation"),
    ],
)
def test_an_unconfirmed_revocation_is_named(changes: dict, expected: str) -> None:
    assert revoked(**changes) == (expected,)


@pytest.mark.parametrize("target", ["unknown", "", None])
def test_a_revocation_needs_an_exact_target(target) -> None:
    changes = {"target_activation_id": target, "present": False, "state": None}
    assert revoked(**changes) == ("target-activation",)


def restore(**changes) -> P.RestoreFacts:
    values = {
        "restored_utc": NOW - timedelta(hours=1), "inherited_invalidated": True,
        "inherited_activation_ids": (OLD_ACTIVATION,), **changes,
    }
    return P.RestoreFacts(**values)


def test_a_fresh_approval_after_an_invalidated_restore_raises_no_problem() -> None:
    after = {"restore": restore(), "predecessor_at_start": NONE, "predecessor_now": NONE}
    assert publish(**after) == ()
    assert release(**after) == ()


@pytest.mark.parametrize(
    ("facts", "expected"),
    [
        (restore(inherited_invalidated=False), "restore-not-invalidated"),
        (restore(inherited_activation_ids=(ACTIVATION,)), "restore-inherited-activation"),
        (restore(restored_utc=NOW - timedelta(minutes=1)), "restore-stale-approval"),
        (restore(restored_utc=NOW), "restore-stale-approval"),
    ],
)
def test_an_inherited_approval_after_a_restore_is_named(facts, expected: str) -> None:
    assert expected in publish(restore=facts)


def test_a_review_from_before_a_restore_is_named_though_the_approval_is_newer() -> None:
    assert both(restore=restore(restored_utc=REVIEWED + timedelta(seconds=30))) == (
        "restore-stale-attempt", "restore-stale-review",
    )
    # An attempt that began before the restore is stale even with a later review.
    between = STARTED + timedelta(seconds=1)
    assert both(restore=restore(restored_utc=between)) == ("restore-stale-attempt",)


def test_limit_an_unstated_restore_is_not_detected() -> None:
    """``restore=None`` is the caller's statement. Nothing here can check it."""
    assert publish(restore=None) == ()


# --- the semantic review and its re-use before the swap --------------------------------

CHANGED = tuple((n, digest(999) if n == "a1.md" else d) for n, d in IDENTITY)


class _Agrees:
    """Equal to everything: it must be refused for its type, not compared."""

    def __eq__(self, _other: object) -> bool:
        return True

    __hash__ = object.__hash__


def both(**changes) -> tuple[str, ...]:
    """The same judgement before the swap and at release."""
    before, after = publish(**changes), release(**changes)
    assert before == after
    return before


def test_missing_review_evidence_is_refused_despite_complete_step_labels() -> None:
    assert both(publication_review=None) == ("publication-review-missing",)


@pytest.mark.parametrize(
    "changes",
    [
        {"record_sha256": None}, {"record_sha256": "A" * 64}, {"record_sha256": b"0" * 64},
        {"record_sha256": _Agrees()}, {"envelope_sha256": ""}, {"approved_sha256": None},
        {"approved_sha256": _Agrees()}, {"staged_sha256": "0" * 63}, {"activation_id": None},
        {"bundle": list(IDENTITY)}, {"bundle": IDENTITY[:-1]}, {"bundle": None},
        {"reverified_bundle": tuple(reversed(IDENTITY))},
        {"reverified_bundle": (*IDENTITY, ("stray", digest(1)))},
        {"reverified_bundle": _Agrees()},
        {"record_expires": datetime(2027, 1, 1, 12, 10)}, {"reviewed_at": None},
        {"record_issued": None}, {"record_issued": datetime(2027, 1, 1, 11, 55)},
        {"attempt_id": None}, {"attempt_id": "a" * 31}, {"attempt_id": b"a" * 32},
        {"reverified_utc": datetime(2027, 1, 1, 11, 59, 30)},
    ],
)
def test_malformed_review_evidence_is_refused(changes: dict) -> None:
    assert both(publication_review=review(**changes)) == ("publication-review-malformed",)


def test_review_evidence_of_another_type_is_refused() -> None:
    stated = dataclasses.asdict(review())
    assert both(publication_review=stated) == ("publication-review-malformed",)


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        # A review of other record bytes, consistently compared with itself.
        ({"record_sha256": digest(500), "approved_sha256": digest(500),
          "staged_sha256": digest(500)}, ("mismatch:reviewed-record",)),
        ({"record_sha256": digest(500)},
         ("mismatch:rechecked-record", "mismatch:reviewed-record")),
        ({"staged_sha256": digest(501)}, ("mismatch:rechecked-record",)),
        ({"approved_sha256": digest(501)}, ("mismatch:rechecked-record",)),
        ({"activation_id": OLD_ACTIVATION}, ("mismatch:reviewed-activation",)),
        ({"reverified_bundle": CHANGED}, ("mismatch:reverified-bundle",)),
        ({"bundle": CHANGED, "reverified_bundle": CHANGED}, ("mismatch:reviewed-bundle",)),
        ({"envelope_sha256": digest(502)}, ("mismatch:reviewed-envelope",)),
        ({"record_expires": NOW + timedelta(minutes=9)}, ("mismatch:reviewed-expiry",)),
        ({"record_issued": NOW - timedelta(minutes=4)}, ("mismatch:reviewed-issue",)),
        ({"compared_under_lock": False}, ("publication-comparison-not-under-lock",)),
        ({"compared_under_lock": 1}, ("publication-comparison-not-under-lock",)),
        ({"comparison_returned": False}, ("publication-comparison-not-passed",)),
        ({"comparison_returned": "yes"}, ("publication-comparison-not-passed",)),
        # The review precedes the lock; one made after it is out of order.
        ({"reviewed_at": ACQUIRED}, ()),
        ({"reviewed_at": ACQUIRED + timedelta(seconds=1)}, ("publication-review-order",)),
        # A comparison from before this acquisition is stale.
        ({"reverified_utc": ACQUIRED - timedelta(seconds=1)},
         ("publication-comparison-stale", "publication-review-order")),
        # Compared before the owner answered.
        ({"reverified_utc": NOW - timedelta(seconds=90)}, ("publication-review-order",)),
        ({"reviewed_at": ISSUED - timedelta(seconds=1)},
         ("publication-review-window", "publication-review-earlier-attempt")),
        ({"attempt_id": RETRY_ID}, ("publication-review-earlier-attempt",)),
        ({"reverified_utc": NOW + timedelta(seconds=1)}, ("publication-review-window",)),
    ],
)
def test_stale_or_mismatched_review_evidence_is_refused(changes: dict, expected: tuple) -> None:
    assert both(publication_review=review(**changes)) == expected


def test_a_bundle_changed_and_reverified_after_the_review_is_still_refused() -> None:
    """Byte verification of the new bytes does not make them the reviewed ones."""
    changed = {
        "bundle": bundle({"a1.md": {"sha256": digest(999)}}),
        "verification": verification(digests={**DIGESTS, "a1.md": digest(999)}),
    }
    assert both(**changed) == ("mismatch:reviewed-bundle",)


def test_the_rebuilt_identity_is_of_the_complete_listing() -> None:
    assert P.bundle_identity(bundle()) == IDENTITY
    extra = bundle(extra=(file("notes.txt", digest(300)),))
    assert ("notes.txt", digest(300)) in P.bundle_identity(extra)
    assert len(P.bundle_identity(bundle(drop=("a1.md",)))) == 14


# --- the checkout parent: selected state against stated facts --------------------------


@pytest.mark.parametrize(
    ("facts", "expected"),
    [
        # The last record of the host, 2026-11-24: ``ubuntu:ubuntu`` 755.
        (host({PARENT: {"uid": 1000, "gid": 1000}}), (f"owner:{PARENT}",)),
        (host({PARENT: {"gid": 1000}}), (f"owner:{PARENT}",)),
        (host({PARENT: {"mode": stat.S_IFDIR | 0o775}}), (f"mode:{PARENT}",)),
        (host({PARENT: {"mode": stat.S_IFDIR | 0o750}}), (f"mode:{PARENT}",)),
        (host({PARENT: {"mode": stat.S_IFDIR | 0o2755}}), (f"mode:{PARENT}",)),
        (host({PARENT: {"mode": stat.S_IFLNK | 0o755}}), (f"type:{PARENT}",)),
        (host({PARENT: {"posix_acl": True}}), (f"acl:{PARENT}",)),
        (host({PARENT: {"posix_acl": None}}), (f"acl:{PARENT}",)),
        (host({"/opt": {"uid": 1000}}), ("owner:/opt",)),
        (host({"/opt": {"mode": stat.S_IFDIR | 0o775}}), ("writable-ancestor:/opt",)),
        (host({"/opt": {"mode": stat.S_IFDIR | 0o1777}}), ("writable-ancestor:/opt",)),
        (host({"/opt": {"posix_acl": True}}), ("acl:/opt",)),
        (host({"/opt": {"mode": stat.S_IFLNK | 0o755}}), ("type:/opt",)),
        (host(drop=("/opt",)), ("unobserved:/opt",)),
        (host(drop=(PARENT,)), (f"unobserved:{PARENT}",)),
        (host({CHECKOUT: {"mode": stat.S_IFLNK | 0o755}}), (f"type:{CHECKOUT}",)),
        (host(entries=None), ("entries-unobserved",)),
        (host(entries=()), (f"entry-missing:{CHECKOUT}",)),
        (host(entries=(directory(CHECKOUT, 99),)), (f"conflicting:{CHECKOUT}",)),
        (host(entries=(directory(CHECKOUT, 17), directory("/opt/stray", 90))), ("entry-path",)),
        (host(entries=(directory(CHECKOUT, 17), entry("a", 90), entry("a", 91))),
         (f"conflicting:{PARENT}/a",)),
        # The keeper under a second name inside the parent.
        (host(entries=(directory(CHECKOUT, 17), entry("copy", 13))), (f"alias:{PARENT}/copy",)),
    ],
)
def test_a_checkout_parent_that_is_not_the_selected_state_is_refused(
    facts: P.HostFacts, expected: tuple
) -> None:
    assert both(host=facts) == expected


@pytest.mark.parametrize(
    "point", ["/opt", PARENT, CHECKOUT, f"{CHECKOUT}/inner", f"{PARENT}/runtime", "/var"]
)
@pytest.mark.parametrize("fs_type", ["ext4", "xfs"])
def test_a_mount_there_is_not_refused_for_its_location_alone(point: str, fs_type: str) -> None:
    """A separate filesystem seen at one path does not weaken the selected
    ownership. The facts judged are those of whatever is mounted."""
    table = (ROOT_MOUNT, mount(point, fs_type=fs_type))
    assert both(host=host(mounts=table)) == ()
    # The selected state is still required of a mounted parent.
    writable = host({PARENT: {"mode": stat.S_IFDIR | 0o775}}, mounts=table)
    assert both(host=writable) == (f"mode:{PARENT}",)


@pytest.mark.parametrize(
    ("facts", "expected"),
    [
        # The parent is the keeper under a second name; ``/opt`` is ``/var``. The
        # table shows only a bind of each onto itself.
        (host({PARENT: {"ino": 13}}, mounts=(ROOT_MOUNT, mount(PARENT, dev=1, root=PARENT))),
         (f"alias:{PARENT}",)),
        (host({"/opt": {"ino": 11}}, mounts=(ROOT_MOUNT, mount("/opt", dev=1, root="/opt"))),
         ("alias:/opt",)),
    ],
    ids=["parent", "opt"],
)
def test_an_alias_that_identity_demonstrates_is_refused(
    facts: P.HostFacts, expected: tuple
) -> None:
    assert both(host=facts) == expected


def judged(*extra: P.MountFacts, root: P.MountFacts = ROOT_MOUNT) -> tuple[str, ...]:
    """What the **table** judgement says of ``root`` and ``extra``. The residual
    codes are judged separately below."""
    problems = both(host=host(mounts=(root, *extra)))
    return tuple(p for p in problems if not p.startswith("mount-residual-"))


def bind(point: str, root: str, **changes) -> P.MountFacts:
    """A bind of the root filesystem's ``root`` at ``point``."""
    return mount(point, dev=1, root=root, **changes)


@pytest.mark.parametrize(
    ("point", "root"),
    [
        ("/mnt/parent", PARENT),
        ("/mnt/opt", "/opt"),
        ("/mnt/rootfs", "/"),
        ("/mnt/checkout", CHECKOUT),
        ("/mnt/inside", f"{CHECKOUT}/inner"),
        ("/srv/runtime", f"{PARENT}/runtime"),
        ("/mnt/keeper", KEEPER),
        ("/mnt/inputs", INPUTS),
        ("/mnt/lib", "/var/lib"),
    ],
)
def test_a_bind_that_exposes_a_judged_object_elsewhere_is_refused(point: str, root: str) -> None:
    assert judged(bind(point, root)) == (f"mount-alias:{point}",)


@pytest.mark.parametrize(
    "root", ["/opt/other", f"{PARENT}-rp11x", "/home/ubuntu/work", "/var/lib/docker"]
)
def test_a_bind_of_something_else_is_not_an_alias(root: str) -> None:
    assert judged(bind("/srv/elsewhere", root)) == ()


@pytest.mark.parametrize("point", ["/opt", PARENT, CHECKOUT, f"{PARENT}/runtime"])
def test_a_bind_onto_the_chain_from_elsewhere_is_refused_as_exposed_by_the_root(
    point: str,
) -> None:
    """The other direction: what is seen on the chain is also writable elsewhere."""
    assert judged(bind(point, "/home/ubuntu/source")) == ("mount-alias:/",)


def test_a_bind_of_a_path_onto_itself_is_not_a_second_name() -> None:
    assert judged(bind(PARENT, PARENT)) == ()


@pytest.mark.parametrize(("point", "below"), [("/opt", "/freedom-blades"), (PARENT, "")])
def test_a_separate_filesystem_seen_twice_is_an_alias(point: str, below: str) -> None:
    for root in ("/", f"{below}/rp11-source"):
        second = mount("/mnt/second", mount_id=27, root=root)
        assert judged(mount(point), second) == ("mount-alias:/mnt/second",)
    # Another filesystem's equal path is not this one.
    assert judged(mount(point), mount("/mnt/second", mount_id=27, dev=3)) == ()


@pytest.mark.parametrize(
    "point", ["/opt", PARENT, CHECKOUT, f"{CHECKOUT}/inner", f"{PARENT}/runtime", "/var"]
)
@pytest.mark.parametrize("where", ["options", "super_options"])
def test_an_id_mapped_mount_on_a_judged_chain_is_refused(point: str, where: str) -> None:
    assert judged(mount(point, **{where: ("rw", "idmapped")})) == (f"mount-idmapped:{point}",)


def test_an_id_mapped_root_mount_is_refused_and_an_unrelated_one_is_not() -> None:
    mapped = dataclasses.replace(ROOT_MOUNT, options=("rw", "idmapped"))
    assert judged(root=mapped) == ("mount-idmapped:/",)
    assert judged(mount("/mnt/elsewhere", options=("rw", "idmapped"))) == ()


@pytest.mark.parametrize("point", ["/opt", PARENT, f"{PARENT}/runtime"])
@pytest.mark.parametrize(
    "fs_type",
    ["vfat", "ntfs3", "fuseblk", "fuse.sshfs", "nfs4", "cifs", "overlay", "tmpfs", "9p",
     "btrfs", "EXT4", ""],
)
def test_a_filesystem_whose_ownership_is_not_taken_as_stored_is_refused(
    point: str, fs_type: str
) -> None:
    assert judged(mount(point, fs_type=fs_type)) == (f"mount-type:{point}",)
    assert judged(mount("/mnt/elsewhere", fs_type=fs_type)) == ()


def test_stacked_mounts_on_a_judged_path_are_refused() -> None:
    stacked = mount(PARENT, mount_id=27, parent_id=26, dev=3)
    assert judged(mount(PARENT), stacked) == (
        f"mount-stacked:{PARENT}", f"mount-ambiguous:{PARENT}",
    )


def test_a_mount_hidden_by_a_later_one_is_refused() -> None:
    """``runtime`` was mounted on the root mount, then ``/opt`` over it."""
    hidden = mount(f"{PARENT}/runtime")
    over = mount("/opt", mount_id=27, dev=3)
    assert judged(hidden, over) == (f"mount-ambiguous:{PARENT}/runtime",)


@pytest.mark.parametrize("root", ["net:[4026531992]", "/gone//deleted", "relative"])
def test_a_root_that_is_not_a_path_on_the_same_filesystem_is_ambiguous(root: str) -> None:
    assert judged(bind("/run/handle", root)) == ("mount-ambiguous:/run/handle",)
    # On another filesystem it says nothing about the judged objects.
    assert judged(mount("/run/handle", root=root)) == ()


def test_a_device_the_table_does_not_explain_is_refused() -> None:
    """As when a mount is missing from the table."""
    assert both(host=host({PARENT: {"dev": 9}})) == (f"mount-device:{PARENT}",)
    entries = (entry("platform", 40, dev=9), directory(CHECKOUT, 17))
    assert both(host=host(entries=entries)) == (f"mount-device:{PARENT}/platform",)


@pytest.mark.parametrize(
    ("table", "expected"),
    [
        (None, "mounts-unobserved"),
        ((), "mounts-incomplete"),
        ((mount("/opt"),), "mounts-incomplete"),
        ((ROOT_MOUNT, mount("/opt", mount_id=ROOT_ID)), "mounts-inconsistent"),
        (("/",), "mounts-malformed"),
        ([ROOT_MOUNT], "mounts-malformed"),
        ((ROOT_MOUNT, mount("relative")), "mounts-malformed"),
        ((ROOT_MOUNT, mount("/opt", dev="2")), "mounts-malformed"),
        ((ROOT_MOUNT, mount("/opt", mount_id=True)), "mounts-malformed"),
        ((ROOT_MOUNT, mount("/opt", options="rw")), "mounts-malformed"),
        ((ROOT_MOUNT, mount("/opt", super_options=(None,))), "mounts-malformed"),
        ((ROOT_MOUNT, mount("/opt", root=None)), "mounts-malformed"),
        ((ROOT_MOUNT, mount("/opt", fs_type=None)), "mounts-malformed"),
    ],
)
def test_an_unusable_mount_table_is_refused(table, expected: str) -> None:
    facts = dataclasses.replace(host(), mounts=table)
    assert expected in both(host=facts)


# --- what a mount table cannot show ----------------------------------------------------


def test_a_table_that_raises_nothing_still_clears_no_mount() -> None:
    assert both(mount_residual=None) == ("mount-residual-unevidenced",)


def test_no_statement_of_clearance_exists_to_be_made() -> None:
    fields = {f.name: f.type for f in dataclasses.fields(P.MountResidualEvidence)}
    assert fields == {
        "snapshot": "bytes", "snapshot_sha256": "str", "acceptance": "bytes",
        "acceptance_sha256": "str",
    }
    with pytest.raises(TypeError):
        P.MountResidualEvidence(
            verifier="Synthetic", evidence_sha256=digest(700), verified_utc=COLLECTED,
            mounts=host().mounts, cleared=P.MOUNT_RESIDUALS,
        )
    for other in (("cleared", P.MOUNT_RESIDUALS), P.MOUNT_RESIDUALS, True):
        assert both(mount_residual=other) == ("mount-residual-evidence",)


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        # Made for another table, or in another attempt.
        ({"facts": host(mounts=(ROOT_MOUNT, mount("/mnt/elsewhere")))},
         ("mount-residual-refused:other-table",)),
        ({"made_in": attempt(attempt_id=RETRY_ID)}, ("mount-residual-refused:other-attempt",)),
        # Accepted only after the lock, or after the instant of judgement.
        ({"accepted": ACQUIRED + timedelta(seconds=1)}, ("mount-residual-stale",)),
        ({"collected": ACQUIRED + timedelta(seconds=1)}, ("mount-residual-stale",)),
        ({"accepted": NOW + timedelta(seconds=1)}, ("mount-residual-acceptance-time",)),
        ({"collected": NOW + timedelta(seconds=1)}, ("mount-residual-refused:timing",)),
        ({"collected": STARTED}, ()),
        ({"collected": ACQUIRED}, ()),
        ({"accepted": ACQUIRED}, ()),
    ],
)
def test_residual_evidence_is_for_this_table_and_attempt_before_the_lock(
    changes: dict, expected: tuple
) -> None:
    changes = dict(changes)
    evidence = residual(changes.pop("facts", None), **changes)
    assert both(mount_residual=evidence) == expected


def test_a_snapshot_from_before_the_attempt_is_refused() -> None:
    early = snapshot_bytes(host().mounts, attempt(), STARTED - timedelta(seconds=1))
    evidence = dataclasses.replace(
        residual(), snapshot=early, snapshot_sha256=hashlib.sha256(early).hexdigest()
    )
    assert both(mount_residual=evidence) == ("mount-residual-refused:timing",)


@pytest.mark.parametrize(
    ("extra", "residual_name"),
    [
        (mount("/mnt/elsewhere", options=("rw", "idmapped")), "id-mapping-report"),
        (mount("/mnt/elsewhere", fs_type="overlay"), "stacked-or-exported-views"),
        (mount("/mnt/elsewhere", fs_type="fuse.sshfs"), "stacked-or-exported-views"),
    ],
    ids=["idmapped", "overlay", "fuse"],
)
def test_what_the_table_judgement_lets_pass_can_still_leave_a_residual_open(
    extra: P.MountFacts, residual_name: str
) -> None:
    facts = host(mounts=(ROOT_MOUNT, extra))
    assert both(host=facts) == (f"mount-residual-open:{residual_name}",)


@pytest.mark.parametrize(
    "judgement",
    [lambda: publish(), lambda: release(), lambda: impact()],
    ids=["issue", "release", "impact"],
)
def test_without_a_host_attestation_every_judgement_refuses(monkeypatch, judgement) -> None:
    """The module's own value: consistent facts and accepted evidence do not pass."""
    monkeypatch.setattr(P, "HOST_UNATTESTED", UNATTESTED)
    assert UNATTESTED == ("mount-residual-host-unattested",)
    assert judgement() == UNATTESTED


def test_residual_evidence_does_not_override_what_the_table_shows() -> None:
    facts = host(mounts=(ROOT_MOUNT, bind("/mnt/parent", PARENT)))
    assert both(host=facts, mount_residual=residual(facts)) == ("mount-alias:/mnt/parent",)


def test_what_the_disposition_does_not_select_is_not_judged() -> None:
    """The checkout's own owner and mode, and unrelated mounts."""
    assert both(host=host({CHECKOUT: {"uid": 1000, "mode": stat.S_IFDIR | 0o775}})) == ()
    unrelated = (
        mount("/optional"), mount("/opt/other", mount_id=27, dev=3),
        mount("/proc", mount_id=28, dev=4, fs_type="proc"),
    )
    assert both(host=host(mounts=(ROOT_MOUNT, *unrelated))) == ()


def finding(item: str, **changes) -> P.ImpactFinding:
    considered = {
        "platform-sync": ("platform",), "runtime-recreation": ("runtime",),
        "host-reset-setup": ("platform", "runtime", "rp11-source"),
        "source-acquisition": ("rp11-source",), "other-direct-children": (),
    }
    values = {
        "item": item, "outcome": P.NO_DISRUPTION, "verifier": "Synthetic",
        "evidence_sha256": digest(600), "verified_utc": NOW,
        "entries_considered": considered.get(item, ()),
        "checkout_state": P.CHECKOUT_PRESENT if item == P.SOURCE_ITEM else None,
        "operations_evaluated": P.SOURCE_OPERATIONS if item == P.SOURCE_ITEM else (),
        **changes,
    }
    return P.ImpactFinding(**values)


def impact(
    *, facts=None, drop=(), edits: dict | None = None, extra=(), evidence="default"
) -> tuple[str, ...]:
    findings = tuple(
        finding(item, **(edits or {}).get(item, {}))
        for item in P.IMPACT_ITEMS if item not in drop
    )
    facts = facts or host()
    if evidence == "default":
        evidence = residual(facts)
    return P.impact_problems(
        facts, (*findings, *extra), mount_residual=evidence, attempt=attempt(), now=NOW
    )


def test_the_impact_gate_judges_mounts_and_needs_the_residual_step() -> None:
    assert impact(evidence=None) == ("mount-residual-unevidenced",)
    other = residual(made_in=attempt(attempt_id=RETRY_ID))
    assert impact(evidence=other) == ("mount-residual-refused:other-attempt",)
    for extra, expected in (
        (bind("/mnt/parent", PARENT), ("mount-alias:/mnt/parent",)),
        (mount(PARENT, options=("rw", "idmapped")),
         (f"mount-idmapped:{PARENT}", "mount-residual-open:id-mapping-report")),
        (mount(PARENT, fs_type="vfat"), (f"mount-type:{PARENT}",)),
        (mount(PARENT), ()),
    ):
        assert impact(facts=host(mounts=(ROOT_MOUNT, extra))) == expected
    # No keeper or bundle root exists yet, so neither is judged here.
    assert impact(facts=host(mounts=(ROOT_MOUNT, bind("/mnt/keeper", KEEPER)))) == ()


def test_complete_impact_statements_raise_no_problem_before_any_change() -> None:
    assert tuple(P.IMPACT_ITEMS) == (
        "platform-sync", "runtime-recreation", "host-reset-setup", "source-acquisition",
        "other-direct-children",
    )
    assert impact() == ()
    # The state before the change is not judged for the selected owner.
    assert impact(facts=host({PARENT: {"uid": 1000, "gid": 1000}})) == ()


@pytest.mark.parametrize("item", list(P.IMPACT_ITEMS))
def test_each_impact_item_must_be_verified_and_disruption_returns_to_the_owner(item: str) -> None:
    assert impact(drop=(item,)) == (f"impact-unverified:{item}",)
    assert impact(edits={item: {"outcome": P.DISRUPTS}}) == (f"stop-return-to-owner:{item}",)
    # No third outcome, such as an adaptation or another path, is accepted.
    assert impact(edits={item: {"outcome": "use-alternate"}}) == (f"impact-unverified:{item}",)
    for changes in (
        {"verifier": " "}, {"evidence_sha256": "x"}, {"verified_utc": NOW + timedelta(seconds=1)},
        {"verified_utc": datetime(2027, 1, 1)}, {"entries_considered": None},
    ):
        assert impact(edits={item: changes}) == (f"impact-evidence:{item}",)


def test_unknown_duplicate_or_malformed_findings_are_refused() -> None:
    assert impact(extra=(finding("something-else"),)) == ("impact-unknown-item",)
    assert impact(extra=(finding("platform-sync"),)) == ("impact-duplicate:platform-sync",)
    assert impact(extra=({"item": "platform-sync"},)) == ("impact-malformed",)


def test_the_impact_inputs_come_from_the_observed_listing() -> None:
    assert impact(facts=host(entries=None)) == ("entries-unobserved",)
    present = (entry("platform", 40), directory(CHECKOUT, 17))
    assert impact(facts=host(entries=present)) == ("impact-entry-missing:runtime",)
    not_a_directory = (*present, entry("runtime", 41, mode=stat.S_IFREG | 0o644))
    assert impact(facts=host(entries=not_a_directory)) == ("impact-entry-missing:runtime",)
    one_more = (*present, entry("runtime", 41), entry("coordinator", 42))
    assert impact(facts=host(entries=one_more)) == (
        "impact-unconsidered:host-reset-setup:coordinator",
        "impact-unconsidered:other-direct-children:coordinator",
    )
    assert impact(edits={"platform-sync": {"entries_considered": ()}}) == (
        "impact-unconsidered:platform-sync:platform",
    )


ABSENT_HOST = host(drop=(CHECKOUT,), entries=(entry("platform", 40), entry("runtime", 41)))
UNMATCHED = f"impact-checkout-state:{P.SOURCE_ITEM}"


def source(state: object, **changes) -> dict:
    return {P.SOURCE_ITEM: {"checkout_state": state, **changes}}


def test_impact_is_verifiable_with_the_checkout_absent_or_present() -> None:
    assert impact(facts=ABSENT_HOST, edits=source(P.CHECKOUT_ABSENT)) == ()
    assert impact(edits=source(P.CHECKOUT_PRESENT)) == ()
    # A finding made for the other state says nothing about this one.
    assert impact(facts=ABSENT_HOST) == (UNMATCHED,)
    assert impact(edits=source(P.CHECKOUT_ABSENT)) == (UNMATCHED,)
    for state in (None, "", "unknown", _Agrees()):
        assert impact(facts=ABSENT_HOST, edits=source(state)) == (UNMATCHED,)
        assert impact(edits=source(state)) == (UNMATCHED,)


@pytest.mark.parametrize("state", [P.CHECKOUT_ABSENT, P.CHECKOUT_PRESENT])
def test_creation_and_replacement_must_be_evaluated_in_either_state(state: str) -> None:
    facts = ABSENT_HOST if state == P.CHECKOUT_ABSENT else host()
    assert P.SOURCE_OPERATIONS == ("first-acquisition", "re-acquisition", "replacement")
    for missing in P.SOURCE_OPERATIONS:
        kept = tuple(o for o in P.SOURCE_OPERATIONS if o != missing)
        assert impact(facts=facts, edits=source(state, operations_evaluated=kept)) == (
            f"impact-unevaluated:{P.SOURCE_ITEM}:{missing}",
        )
    for operations in (None, list(P.SOURCE_OPERATIONS), (*P.SOURCE_OPERATIONS, "other")):
        assert impact(facts=facts, edits=source(state, operations_evaluated=operations)) == (
            f"impact-evidence:{P.SOURCE_ITEM}",
        )
    assert impact(facts=facts, edits=source(state, entries_considered=())) == (
        f"impact-unconsidered:{P.SOURCE_ITEM}:rp11-source",
    )
    assert impact(facts=facts, edits=source(state, outcome=P.DISRUPTS)) == (
        f"stop-return-to-owner:{P.SOURCE_ITEM}",
    )


def test_only_the_source_finding_states_a_checkout_state_or_operations() -> None:
    for changes in (
        {"checkout_state": P.CHECKOUT_PRESENT},
        {"operations_evaluated": P.SOURCE_OPERATIONS},
    ):
        assert impact(edits={"platform-sync": changes}) == ("impact-evidence:platform-sync",)


@pytest.mark.parametrize(
    ("facts", "expected"),
    [
        # Facts for a checkout the listing does not hold, or holds as another object.
        (host(entries=(entry("platform", 40), entry("runtime", 41))),
         f"conflicting:{CHECKOUT}"),
        (host(entries=(entry("platform", 40), entry("runtime", 41), directory(CHECKOUT, 99))),
         f"conflicting:{CHECKOUT}"),
        # A link or file under the name is neither present nor absent.
        (host(drop=(CHECKOUT,), entries=(
            entry("platform", 40), entry("runtime", 41),
            entry("rp11-source", 42, mode=stat.S_IFLNK | 0o777))), f"type:{CHECKOUT}"),
        (host(drop=(CHECKOUT,), entries=(
            entry("platform", 40), entry("runtime", 41),
            entry("rp11-source", 42, mode=stat.S_IFREG | 0o644))), f"type:{CHECKOUT}"),
    ],
    ids=["unlisted", "other-object", "link", "file"],
)
def test_a_checkout_that_is_neither_cleanly_present_nor_absent_matches_no_finding(
    facts: P.HostFacts, expected: str
) -> None:
    for state in (P.CHECKOUT_ABSENT, P.CHECKOUT_PRESENT):
        assert impact(facts=facts, edits=source(state)) == (expected, UNMATCHED)


def test_the_judgement_of_an_issue_still_requires_the_checkout() -> None:
    """Only the gate before provisioning and acquisition accepts its absence."""
    problems = both(host=ABSENT_HOST)
    assert f"unobserved:{CHECKOUT}" in problems
    assert f"entry-missing:{CHECKOUT}" in problems


# --- containment -----------------------------------------------------------------------


def test_the_module_is_pure_mints_nothing_and_has_only_unwired_importers() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {
        "__future__", "re", "stat", "dataclasses", "datetime", "types", "typing",
        "rp11_residual_acceptance",
    }
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not (names | attributes) & {
        "open", "exec", "eval", "__import__", "environ", "now_utc", "utcnow", "today",
        "canonical_bytes", "dumps", "run_pass_a",
    }
    assert "now" not in attributes
    # The importers are the fact observer, the rehearsal contract, the mount
    # residual precursor, the residual acceptance, the host attestation contract,
    # the activation marker, the marker storage policy, the evidence root observer
    # the evidence set observer and the held-lock evidence publication orchestrator,
    # which nothing imports. None is wired: the rehearsal contract and the
    # marker are imported by nothing, the attestation contract only by the marker,
    # the observer only by the collector, the collector only by the acceptance, and
    # the acceptance only by the policy and the attestation contract (each module's
    # own tests hold that).
    importers = (
        ROOT / "tools/rp11_issuance_observer.py", ROOT / "tools/rp11_issuance_contract.py",
        ROOT / "tools/rp11_mount_residual.py", ROOT / "tools/rp11_residual_acceptance.py",
        ROOT / "tools/rp11_host_attestation_contract.py",
        ROOT / "tools/rp11_activation_marker.py", ROOT / "tools/rp11_marker_storage_policy.py",
        ROOT / "tools/rp11_evidence_root.py", ROOT / "tools/rp11_evidence_set.py",
        ROOT / "tools/rp11_evidence_publication.py",
    )
    for relative in ("infra", "tools", "application", "adapters", "domain"):
        for path in (ROOT / relative).rglob("*.py"):
            if path not in (MODULE, *importers) and "__pycache__" not in path.parts:
                assert "rp11_issuance_policy" not in path.read_text(encoding="utf-8"), path
