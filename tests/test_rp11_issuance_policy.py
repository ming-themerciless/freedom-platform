"""The candidate single-host layout and issuance policy, over synthetic facts only.

No fact here was observed on any host. Nothing is created outside ``tmp_path``."""

from __future__ import annotations

import ast
import dataclasses
import os
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from tests.test_rp11_pass_a_inputs import layout_for, write
from tools import rp11_current_approval as A
from tools import rp11_issuance_policy as P
from tools import rp11_pass_a_preflight as F
from tools import rp11_protected_files as L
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


def host(edits: dict | None = None, *, drop=(), extra=(), mounts=("/",)) -> P.HostFacts:
    paths = (
        "/", "/var", "/var/lib", KEEPER, INPUTS, BUNDLE, CAPTURE_PARENT, CHECKOUT,
    )
    items = {path: directory(path, 10 + i) for i, path in enumerate(paths)}
    items[CAPTURE_PARENT] = dataclasses.replace(
        items[CAPTURE_PARENT], mode=stat.S_IFDIR | 0o770, gid=978
    )
    for path, changes in (edits or {}).items():
        items[path] = dataclasses.replace(items[path], **changes)
    return P.HostFacts(
        directories=(*(v for k, v in items.items() if k not in drop), *extra),
        mount_points=None if mounts is None else tuple(mounts),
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


def approval(**changes) -> P.ApprovalEvidence:
    values = {
        "source": P.ATTENDING_OWNER, "activation_id": ACTIVATION,
        "envelope_sha256": DIGESTS[P.ENVELOPE_NAME], "record_sha256": RECORD_SHA,
        "under_lock": True, "approved_utc": NOW - timedelta(minutes=1),
        "issued_utc": NOW - timedelta(minutes=15),
        "expires_utc": NOW + timedelta(minutes=15), **changes,
    }
    return P.ApprovalEvidence(**values)


OLD = P.Predecessor(record_sha256=digest(200), activation_id=OLD_ACTIVATION)
NONE = P.Predecessor(record_sha256=None, activation_id=None)


def keeper_after(**changes) -> P.ReadBack:
    values = {
        "current_record": file(P.CURRENT_NAME, RECORD_SHA), "staged_leftover": False,
        "lock_held_through_confirmation": True, **changes,
    }
    return P.ReadBack(**values)


def issue(**changes) -> P.IssuanceFacts:
    values = {
        "activation_id": ACTIVATION, "completed": P.BEFORE_SWAP, "host": host(),
        "bundle": bundle(), "verification": verification(), "approval": approval(),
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
        (host(mounts=("/", KEEPER)), f"mount:{KEEPER}"),
        (host(mounts=("/", BUNDLE)), f"mount:{BUNDLE}"),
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
    # The bundle is prepared before the lock; the owner is asked only under it.
    assert order("bundle-named") < order("lock-acquired") < order("predecessor-unchanged")
    assert order("predecessor-unchanged") < order("owner-approved")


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
def test_a_retry_cannot_reuse_the_approval_of_an_earlier_acquisition(
    predecessor: P.Predecessor,
) -> None:
    """Record and predecessor are unchanged, as after a revocation that found no
    record. Only the lock acquisition is new."""
    same = {"predecessor_at_start": predecessor, "predecessor_now": predecessor}
    retried = {**same, "lock_acquired_utc": NOW - timedelta(seconds=30)}
    assert publish(**same) == ()
    assert publish(**retried) == ("approval-before-lock",)
    assert release(**retried) == ("approval-before-lock",)
    fresh = approval(approved_utc=NOW - timedelta(seconds=10))
    assert publish(**retried, approval=fresh) == ()


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"approval": approval(approved_utc=ACQUIRED)}, ()),
        ({"approval": approval(approved_utc=ACQUIRED - timedelta(seconds=1))},
         ("approval-before-lock",)),
        ({"approval": approval(issued_utc=NOW - timedelta(minutes=1))}, ()),
        ({"approval": approval(issued_utc=NOW - timedelta(seconds=59))}, ("approval-window",)),
        ({"lock_acquired_utc": NOW + timedelta(seconds=1)},
         ("approval-before-lock", "approval-window")),
        ({"lock_acquired_utc": datetime(2027, 1, 1, 11)}, ("instant",)),
        ({"approval": approval(approved_utc=datetime(2027, 1, 1, 11, 59))}, ("instant",)),
    ],
    ids=[
        "at-acquisition", "pre-lock", "approved-at-issue", "approved-before-issue",
        "lock-in-future", "naive-lock", "naive-approval",
    ],
)
def test_the_approval_follows_the_lock_and_the_record(changes: dict, expected: tuple) -> None:
    assert publish(**changes) == expected
    assert release(**changes) == expected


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


def test_limit_an_unstated_restore_is_not_detected() -> None:
    """``restore=None`` is the caller's statement. Nothing here can check it."""
    assert publish(restore=None) == ()


# --- containment -----------------------------------------------------------------------


def test_the_module_is_pure_mints_nothing_and_nothing_imports_it() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {"__future__", "re", "stat", "dataclasses", "datetime", "types", "typing"}
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not (names | attributes) & {
        "open", "exec", "eval", "__import__", "environ", "now_utc", "utcnow", "today",
        "canonical_bytes", "dumps", "run_pass_a",
    }
    assert "now" not in attributes
    for relative in ("infra", "tools", "application", "adapters", "domain"):
        for path in (ROOT / relative).rglob("*.py"):
            if path != MODULE and "__pycache__" not in path.parts:
                assert "rp11_issuance_policy" not in path.read_text(encoding="utf-8"), path
