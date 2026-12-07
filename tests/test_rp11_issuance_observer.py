"""The issuance fact observer, on synthetic trees under ``tmp_path`` only.

No fact here describes a deployment host. The mount table is a synthetic file,
ACL presence and directory aliases are injected, and the tree is owned by the
test user. **No file is an approval, record or grant.**"""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import os
import shutil
import stat
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools import rp11_issuance_observer as O
from tests.test_rp11_issuance_policy import residual
from tools import rp11_issuance_policy as P

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_issuance_observer.py"
ACTIVATION = "rp11-act-20270101T110000Z-0123abcd"
ROOT_MOUNT = "25 1 8:1 / / rw,relatime shared:1 - ext4 /dev/sda1 rw\n"
#: An old instant, so that any later change moves a modification time.
PAST = 1_000_000_000_000_000_000


def mount_line(point: str) -> str:
    return f"26 25 8:2 / {point} rw,relatime - ext4 /dev/sdb1 rw\n"


def table_for(*deepest: Path) -> str:
    """A synthetic table that agrees with the real devices of each chain: a whole
    ext4 filesystem wherever the device changes. It describes no real mount."""
    lines: list[str] = []
    seen: dict[str, tuple[int, int]] = {}  # path -> (device, id of its mount)
    for path in deepest:
        above: tuple[int, int] | None = None
        for step in P._chain(str(path)):
            if step not in seen:
                dev = os.lstat(step).st_dev
                if above is None or dev != above[0]:
                    mount_id, parent_id = 25 + len(lines), 1 if above is None else above[1]
                    lines.append(
                        f"{mount_id} {parent_id} {os.major(dev)}:{os.minor(dev)} / {step} "
                        "rw - ext4 /dev/synthetic rw\n"
                    )
                    seen[step] = (dev, mount_id)
                else:
                    seen[step] = above
            above = seen[step]
    return "".join(lines)


def content(name: str) -> bytes:
    return f"synthetic {name}\n".encode()


def put(path: Path, data: bytes) -> None:
    if path.exists():
        os.chmod(path, 0o600)
    path.write_bytes(data)
    os.chmod(path, 0o444)


@dataclasses.dataclass
class World:
    host: Path
    keeper: Path
    inputs: Path
    bundle: Path
    capture: Path
    checkout: Path
    table: Path

    @property
    def parent(self) -> Path:
        """The synthetic checkout parent. No live path is observed."""
        return self.host / "tree"

    @property
    def request(self) -> O.ObservationRequest:
        layout = P.IssuanceLayout(
            keeper=str(self.keeper), bundle_root=str(self.inputs), owner_uid=os.geteuid(),
            owner_gid=os.getegid(), directory_mode=0o755, file_mode=0o444,
        )
        return O.ObservationRequest(
            layout=layout, activation_id=ACTIVATION, checkout_parent=str(self.parent),
            reserved=(str(self.capture), str(self.checkout)), mount_table=str(self.table),
        )

    def observe(self) -> O.Observation:
        return O.observe_issuance(self.request)


@pytest.fixture
def world(tmp_path: Path) -> World:
    host = tmp_path / "host"
    made = World(
        host=host, keeper=host / "keeper", inputs=host / "inputs",
        bundle=host / "inputs" / ACTIVATION, capture=host / "capture",
        checkout=host / "tree" / "checkout", table=tmp_path / "mountinfo",
    )
    for path in (
        host, made.keeper, made.inputs, made.bundle, made.capture, host / "tree", made.checkout
    ):
        path.mkdir()
        os.chmod(path, 0o755)
    for name in P.BUNDLE_FILES:
        put(made.bundle / name, content(name))
    made.table.write_text(ROOT_MOUNT)
    for path in sorted(host.rglob("*"), reverse=True):
        os.utime(path, ns=(PAST, PAST))
    return made


def records(world: World) -> None:
    put(world.keeper / P.CURRENT_NAME, b"synthetic current\n")
    put(world.keeper / P.STAGED_NAME, b"synthetic staged\n")


def refused(world: World, reason: str, subject: str) -> None:
    before = len(os.listdir("/proc/self/fd"))
    with pytest.raises(O.ObservationRefused) as caught:
        world.observe()
    assert (caught.value.reason, caught.value.subject) == (reason, subject)
    # Content-free: the message is the two fixed codes and nothing else.
    assert str(caught.value) == f"{reason}: {subject}"
    assert len(os.listdir("/proc/self/fd")) == before


def facts_for(observation: O.Observation, path: Path) -> P.DirectoryFacts:
    [item] = [d for d in observation.host.directories if d.path == str(path)]
    return item


def file_for(observation: O.Observation, name: str) -> P.FileFacts:
    [item] = [f for f in observation.bundle.files if f.name == name]
    return item


def host_problems(world: World, observation: O.Observation) -> list[str]:
    """The policy's own judgement of the observed host facts. A ``tmp_path`` tree
    also draws ancestor owner and mode problems, so callers look for one code."""
    return P._host_problems(observation.host, world.request.layout, str(world.bundle))


def listing(root: Path) -> dict[str, tuple]:
    return {
        str(path): (
            info.st_ino, info.st_mode, info.st_uid, info.st_gid, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns,
        )
        for path in (root, *root.rglob("*"))
        for info in (os.lstat(path),)
    }


# --- success ---------------------------------------------------------------------------


def test_the_directories_are_the_protected_chains_and_the_reserved_paths(world: World) -> None:
    observation = world.observe()
    chain = ["/", *(str(p) for p in reversed(world.bundle.parents) if str(p) != "/")]
    expected = {*chain, *map(str, (world.keeper, world.inputs, world.bundle)),
                str(world.capture), str(world.checkout), str(world.parent)}
    paths = [d.path for d in observation.host.directories]
    assert sorted(paths) == sorted(expected)
    for item in observation.host.directories:
        info = os.lstat(item.path)
        assert (item.mode, item.uid, item.gid, item.dev, item.ino, item.posix_acl) == (
            info.st_mode, info.st_uid, info.st_gid, info.st_dev, info.st_ino, False
        )


def test_a_reserved_paths_own_ancestor_is_verified_but_not_reported(world: World) -> None:
    extra = world.host / "other" / "leaf"
    extra.mkdir(parents=True)
    request = dataclasses.replace(
        world.request, reserved=(*world.request.reserved, str(extra))
    )
    paths = [d.path for d in O.observe_issuance(request).host.directories]
    assert str(extra) in paths and str(extra.parent) not in paths


def lstat_facts(path: Path, acl: bool | None) -> P.DirectoryFacts:
    info = os.lstat(path)
    return P.DirectoryFacts(
        path=str(path), mode=info.st_mode, uid=info.st_uid, gid=info.st_gid,
        dev=info.st_dev, ino=info.st_ino, posix_acl=acl,
    )


def test_every_direct_entry_of_the_checkout_parent_is_listed_and_not_followed(
    world: World, monkeypatch
) -> None:
    (world.parent / "platform").mkdir()
    (world.parent / "platform" / "inner").write_bytes(b"not listed, not read")
    (world.parent / "note").write_bytes(b"not read")
    (world.parent / "link").symlink_to("/etc")
    os.mkfifo(world.parent / "pipe")
    opened, real = [], os.open

    def recording(target, *args, **kwargs):
        opened.append(target)
        return real(target, *args, **kwargs)

    monkeypatch.setattr(os, "open", recording)
    entries = world.observe().host.parent_entries
    assert entries == tuple(
        lstat_facts(world.parent / name, acl)
        for name, acl in (
            ("checkout", False), ("link", None), ("note", False), ("pipe", None),
            ("platform", False),
        )
    )
    assert not {"link", "pipe", "inner", "etc"} & set(opened)


def test_an_acl_on_a_direct_entry_is_reported(world: World, monkeypatch) -> None:
    (world.parent / "platform").mkdir()
    fake_xattrs(monkeypatch, world.parent / "platform", lambda: ["system.posix_acl_access"])
    entries = world.observe().host.parent_entries
    assert [(Path(e.path).name, e.posix_acl) for e in entries] == [
        ("checkout", False), ("platform", True),
    ]


def test_the_listing_is_bounded(world: World) -> None:
    for number in range(O.MAX_ENTRIES - 1):
        (world.parent / f"e{number}").write_bytes(b"")
    assert len(world.observe().host.parent_entries) == O.MAX_ENTRIES
    (world.parent / "one-more").write_bytes(b"")
    refused(world, "unbounded", "checkout-parent")


@pytest.mark.parametrize("kind", ["inaccessible", "ambiguous", "link"])
def test_an_entry_that_cannot_be_examined_is_refused(
    world: World, monkeypatch, kind: str
) -> None:
    path = world.parent / "platform"
    path.mkdir()
    real, done = os.open, []

    def opening(target, *args, **kwargs):
        if target == "platform" and not done:
            done.append(True)
            if kind == "inaccessible":
                raise PermissionError(13, "denied", target)
            moved = world.host.parent / "moved"
            path.rename(moved)
            path.symlink_to(moved)
        return real(target, *args, **kwargs)

    def unlistable():
        raise OSError(95, "not supported")

    if kind == "ambiguous":
        fake_xattrs(monkeypatch, path, unlistable)
        refused(world, "ambiguous", "checkout-entry")
        return
    monkeypatch.setattr(os, "open", opening)
    refused(world, "inaccessible" if kind == "inaccessible" else "changed", "checkout-entry")


PARENT_CHANGES = {
    "entry-added": (lambda w: (w.parent / "late").mkdir(), "checkout-entry"),
    "entry-removed": (lambda w: (w.parent / "platform").rmdir(), "checkout-entry"),
    "entry-mode": (lambda w: os.chmod(w.parent / "platform", 0o700), "checkout-entry"),
    "entry-replaced": (lambda w: replace_with_copy(w.parent / "platform"), "checkout-entry"),
    "parent-mode": (lambda w: os.chmod(w.parent, 0o700), "checkout-parent"),
}


@pytest.mark.parametrize("change", list(PARENT_CHANGES))
#: The first relisting, and the file rechecks that precede the final relisting. Both
#: precede the second mount table reading, which is the last observation.
@pytest.mark.parametrize(("hook", "number"), [("_list_parent", 2), ("_recheck_files", 1)])
def test_a_change_under_the_checkout_parent_during_the_observation_is_refused(
    world: World, monkeypatch, change: str, hook: str, number: int
) -> None:
    (world.parent / "platform").mkdir()
    os.chmod(world.parent / "platform", 0o755)
    os.utime(world.parent, ns=(PAST, PAST))
    action, subject = PARENT_CHANGES[change]
    before_call(monkeypatch, hook, number, lambda: action(world))
    with pytest.raises(O.ObservationRefused) as caught:
        world.observe()
    # The entries are listed again before the directories are, so they name it first.
    assert (caught.value.reason, caught.value.subject) == ("changed", subject)


def checkout_request(world: World, **changes) -> O.CheckoutRequest:
    values = {
        "checkout_parent": str(world.parent), "checkout": str(world.checkout),
        "mount_table": str(world.table), **changes,
    }
    return O.CheckoutRequest(**values)


def test_the_checkout_parent_can_be_observed_before_anything_is_provisioned(
    world: World,
) -> None:
    for path in (world.keeper, world.inputs):
        shutil.rmtree(path)
    (world.parent / "platform").mkdir()
    before, descriptors = listing(world.host), len(os.listdir("/proc/self/fd"))
    facts = O.observe_checkout_parent(checkout_request(world))
    assert listing(world.host) == before
    assert len(os.listdir("/proc/self/fd")) == descriptors
    chain = ["/", *(str(p) for p in reversed(world.checkout.parents) if str(p) != "/")]
    assert sorted(d.path for d in facts.directories) == sorted([*chain, str(world.checkout)])
    assert [Path(e.path).name for e in facts.parent_entries] == ["checkout", "platform"]
    assert [m.point for m in facts.mounts] == ["/"]


def test_an_absent_checkout_is_a_fact_not_a_refusal(world: World) -> None:
    for path in (world.keeper, world.inputs, world.checkout):
        shutil.rmtree(path)
    (world.parent / "platform").mkdir()
    before, descriptors = listing(world.host), len(os.listdir("/proc/self/fd"))
    facts = O.observe_checkout_parent(checkout_request(world))
    assert listing(world.host) == before
    assert len(os.listdir("/proc/self/fd")) == descriptors
    chain = ["/", *(str(p) for p in reversed(world.parent.parents) if str(p) != "/")]
    assert sorted(d.path for d in facts.directories) == sorted([*chain, str(world.parent)])
    # Absence is what the complete listing shows.
    assert [Path(e.path).name for e in facts.parent_entries] == ["platform"]


@pytest.mark.parametrize("present", [False, True], ids=["absent", "present"])
def test_observed_facts_of_either_state_can_be_judged_for_impact(
    world: World, monkeypatch, present: bool
) -> None:
    """Synthetic parent and findings. No source is acquired and no host is read."""
    world.checkout.rmdir()
    checkout = world.parent / "rp11-source"
    for name in ("platform", "runtime", *(["rp11-source"] if present else [])):
        (world.parent / name).mkdir()
    monkeypatch.setattr(P, "SELECTED_CHECKOUT_PARENT", P.CheckoutParentExpectation(
        parent=str(world.parent), checkout=str(checkout), owner_uid=0, owner_gid=0,
        directory_mode=0o755,
    ))
    world.table.write_text(table_for(world.parent))
    facts = O.observe_checkout_parent(checkout_request(world, checkout=str(checkout)))
    assert checkout.exists() is present
    state = P.CHECKOUT_PRESENT if present else P.CHECKOUT_ABSENT
    instant = datetime(2027, 1, 1, tzinfo=timezone.utc)
    findings = tuple(
        P.ImpactFinding(
            item=item, outcome=P.NO_DISRUPTION, verifier="Synthetic",
            evidence_sha256="0" * 64, verified_utc=instant,
            entries_considered=("platform", "runtime", "rp11-source"),
            checkout_state=state if item == P.SOURCE_ITEM else None,
            operations_evaluated=P.SOURCE_OPERATIONS if item == P.SOURCE_ITEM else (),
        )
        for item in P.IMPACT_ITEMS
    )
    made_in = P.Attempt(attempt_id="a" * 32, started_utc=instant)
    stated = residual(facts, collected=instant, made_in=made_in)

    def judged(evidence):
        return P.impact_problems(
            facts, findings, mount_residual=evidence, attempt=made_in, now=instant
        )

    # The attestation stop holds; without it, only to see the rest, nothing else does.
    assert judged(stated) == P.HOST_UNATTESTED == ("mount-residual-host-unattested",)
    monkeypatch.setattr(P, "HOST_UNATTESTED", ())
    assert judged(stated) == ()
    assert judged(None) == ("mount-residual-unevidenced",)


@pytest.mark.parametrize(("kind", "reason"), [("link", "symlink"), ("file", "type")])
def test_a_listed_checkout_that_is_not_a_real_directory_is_refused(
    world: World, kind: str, reason: str
) -> None:
    world.checkout.rmdir()
    if kind == "link":
        world.checkout.symlink_to(world.capture)
    else:
        world.checkout.write_bytes(b"x")
    with pytest.raises(O.ObservationRefused) as caught:
        O.observe_checkout_parent(checkout_request(world))
    assert (caught.value.reason, caught.value.subject) == (reason, "reserved")


def test_a_checkout_that_appears_during_the_observation_is_refused(
    world: World, monkeypatch
) -> None:
    world.checkout.rmdir()
    os.utime(world.parent, ns=(PAST, PAST))
    # Before the relisting, which precedes the second mount table reading.
    before_call(monkeypatch, "_relist", 1, world.checkout.mkdir)
    with pytest.raises(O.ObservationRefused) as caught:
        O.observe_checkout_parent(checkout_request(world))
    assert (caught.value.reason, caught.value.subject) == ("changed", "checkout-entry")


def test_a_checkout_removed_after_the_listing_is_a_change_not_an_absence(
    world: World, monkeypatch
) -> None:
    descriptors = len(os.listdir("/proc/self/fd"))
    # The second walk is the listed checkout's.
    calls = before_call(monkeypatch, "_walk", 2, world.checkout.rmdir)
    with pytest.raises(O.ObservationRefused) as caught:
        O.observe_checkout_parent(checkout_request(world))
    assert calls[0] == 2
    assert (caught.value.reason, caught.value.subject) == ("changed", "reserved")
    assert len(os.listdir("/proc/self/fd")) == descriptors


@pytest.mark.parametrize(
    "changes",
    [
        {"checkout_parent": None}, {"checkout_parent": "relative"}, {"mount_table": None},
        {"checkout": "/elsewhere/checkout"}, {"checkout": "/a/../b"},
    ],
)
def test_an_inexact_checkout_request_is_refused_before_any_read(
    world: World, changes: dict
) -> None:
    with pytest.raises(O.ObservationRefused) as caught:
        checkout_request(world, **changes)
    assert (caught.value.reason, caught.value.subject) == ("request", "request")
    with pytest.raises(O.ObservationRefused):
        O.observe_checkout_parent(None)


@pytest.mark.parametrize(
    ("hook", "subject"),
    [
        # Added before the first listing: only the parent's own metadata shows it.
        ("_read_mount_table", "checkout-parent"),
        # Added after it: the relisting shows it.
        ("_relist", "checkout-entry"),
    ],
)
def test_a_change_during_the_checkout_observation_is_refused(
    world: World, monkeypatch, hook: str, subject: str
) -> None:
    os.utime(world.parent, ns=(PAST, PAST))
    before_call(monkeypatch, hook, 1, lambda: (world.parent / "late").mkdir())
    with pytest.raises(O.ObservationRefused) as caught:
        O.observe_checkout_parent(checkout_request(world))
    assert (caught.value.reason, caught.value.subject) == ("changed", subject)


def test_the_bundle_listing_is_complete_with_exact_file_facts(world: World) -> None:
    observation = world.observe()
    assert observation.bundle.directory == str(world.bundle)
    assert [f.name for f in observation.bundle.files] == sorted(P.BUNDLE_FILES)
    for item in observation.bundle.files:
        info = os.lstat(world.bundle / item.name)
        assert item == P.FileFacts(
            name=item.name, mode=info.st_mode, uid=info.st_uid, gid=info.st_gid, nlink=1,
            size=len(content(item.name)),
            sha256=hashlib.sha256(content(item.name)).hexdigest(), posix_acl=False,
        )
    assert (observation.current_record, observation.staged_record) == (None, None)


@pytest.mark.parametrize("present", [(P.CURRENT_NAME,), (P.STAGED_NAME,),
                                     (P.CURRENT_NAME, P.STAGED_NAME)])
def test_a_present_record_is_reported_and_an_absent_one_is_none(world: World, present) -> None:
    for name in present:
        put(world.keeper / name, name.encode())
    observation = world.observe()
    for name, found in (
        (P.CURRENT_NAME, observation.current_record),
        (P.STAGED_NAME, observation.staged_record),
    ):
        if name not in present:
            assert found is None
            continue
        assert (found.name, found.size, found.sha256) == (
            name, len(name), hashlib.sha256(name.encode()).hexdigest()
        )


def test_the_policy_accepts_the_observed_bundle(world: World) -> None:
    observation = world.observe()
    verification = P.ByteVerification(
        verifier="Synthetic", directory=str(world.bundle),
        digests={n: hashlib.sha256(content(n)).hexdigest() for n in P.BUNDLE_FILES},
    )
    stated = SimpleNamespace(bundle=observation.bundle, verification=verification)
    assert P._bundle_problems(stated, world.request.layout) == []


def test_the_observed_host_leaves_the_policy_nothing_unobserved(
    world: World, monkeypatch
) -> None:
    monkeypatch.setattr(P, "OBSERVED_RESERVED", world.request.reserved)
    # Synthetic stand-in for the selected parent; the real one is never read here.
    monkeypatch.setattr(P, "SELECTED_CHECKOUT_PARENT", P.CheckoutParentExpectation(
        parent=str(world.parent), checkout=str(world.checkout), owner_uid=0, owner_gid=0,
        directory_mode=0o755,
    ))
    world.table.write_text(table_for(world.bundle, world.checkout))
    problems = host_problems(world, world.observe())
    # Only what a tree below /tmp owned by the test user must draw.
    assert not [p for p in problems if not p.startswith(("owner:", "writable-ancestor:"))]


def test_observing_changes_nothing_and_leaves_no_descriptor(world: World) -> None:
    records(world)
    before, descriptors = listing(world.host), len(os.listdir("/proc/self/fd"))
    first = world.observe()
    assert world.observe() == first
    assert listing(world.host) == before
    assert len(os.listdir("/proc/self/fd")) == descriptors


def test_this_process_mount_table_parses() -> None:
    """The one real input: the format of ``/proc/self/mountinfo`` on the test host,
    and that its ``major:minor`` is the device ``stat`` reports."""
    mounts = O._mounts(O._read_mount_table("/proc/self/mountinfo"))
    assert any(m.point == "/" for m in mounts)
    assert len({m.mount_id for m in mounts}) == len(mounts)
    proc = [m for m in mounts if m.point == "/proc"][-1]
    assert (proc.fs_type, proc.dev) == ("proc", os.stat("/proc").st_dev)


def test_every_field_of_a_mount_line_is_retained() -> None:
    raw = (
        ROOT_MOUNT
        + r"98 25 8:17 /srv\040a/b\134c /mnt/p\040q rw,nosuid,idmapped shared:7 master:2"
        + r" - ext4 /dev/sd\040x rw,errors=remount-ro" + "\n"
        + "99 25 0:4 net:[4026531992] /run/handle rw - nsfs nsfs rw\n"
        + "100 25 0:50 / /mnt/empty rw - tmpfs  rw\n"
    ).encode()
    root, rich, handle, empty = O._mounts(raw)
    assert (root.mount_id, root.parent_id, root.dev, root.optional) == (
        25, 1, os.makedev(8, 1), ("shared:1",)
    )
    assert rich == P.MountFacts(
        mount_id=98, parent_id=25, dev=os.makedev(8, 17), root="/srv a/b\\c", point="/mnt/p q",
        options=("rw", "nosuid", "idmapped"), optional=("shared:7", "master:2"), fs_type="ext4",
        source="/dev/sd\\040x", super_options=("rw", "errors=remount-ro"),
    )
    assert (handle.root, handle.fs_type, handle.optional) == ("net:[4026531992]", "nsfs", ())
    assert empty.source == ""


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("26 25 8:1 /opt/freedom-blades /mnt/alias rw - ext4 /dev/sda1 rw",
         ["mount-alias:/mnt/alias"]),
        # An escaped spelling of the same root is the same root.
        (r"26 25 8:1 /opt/freedom\055blades /mnt/a\040b rw - ext4 /dev/sda1 rw",
         ["mount-alias:/mnt/a b"]),
        ("26 25 8:2 / /opt/freedom-blades rw,idmapped - ext4 /dev/sdb1 rw",
         ["mount-idmapped:/opt/freedom-blades"]),
        ("26 25 8:2 / /opt rw - ext4 /dev/sdb1 rw", []),
    ],
    ids=["bind", "escaped-bind", "idmapped", "separate-filesystem"],
)
def test_a_parsed_table_reaches_the_policy_judgement(line: str, expected: list) -> None:
    """A literal path in a synthetic table; nothing at it is read."""
    facts = P.HostFacts(
        directories=(), mounts=O._mounts(f"{ROOT_MOUNT}{line}\n".encode()), parent_entries=()
    )
    assert P._mount_problems(facts, ("/opt/freedom-blades",)) == expected


#: One line whose every field can be changed alone.
FIELD_TABLE = ROOT_MOUNT + "26 25 8:2 / /mnt rw,relatime shared:2 - ext4 /dev/sdb1 rw\n"
FIELD_CHANGES = {
    "mount-id": ("26 25 ", "27 25 "),
    "parent-id": ("26 25 ", "26 24 "),
    "device": ("8:2", "8:3"),
    "root": (" / /mnt", " /srv /mnt"),
    "point": (" /mnt ", " /opt "),
    "mount-option": ("rw,relatime shared:2", "rw,relatime,idmapped shared:2"),
    "propagation": ("shared:2", "shared:3"),
    "type": ("- ext4 /dev/sdb1", "- vfat /dev/sdb1"),
    "source": ("/dev/sdb1", "/dev/sdc1"),
    "super-option": ("/dev/sdb1 rw", "/dev/sdb1 ro"),
}


@pytest.mark.parametrize("change", list(FIELD_CHANGES))
@pytest.mark.parametrize("which", ["issuance", "checkout-parent"])
def test_a_change_to_any_mount_field_during_the_observation_is_refused(
    world: World, monkeypatch, which: str, change: str
) -> None:
    old, new = FIELD_CHANGES[change]
    assert FIELD_TABLE.count(old) == 1
    world.table.write_text(FIELD_TABLE)
    before_call(
        monkeypatch, "_read_mount_table", 2,
        lambda: world.table.write_text(FIELD_TABLE.replace(old, new)),
    )
    with pytest.raises(O.ObservationRefused) as caught:
        if which == "issuance":
            world.observe()
        else:
            O.observe_checkout_parent(checkout_request(world))
    assert (caught.value.reason, caught.value.subject) == ("changed", "mount-table")


# --- reported for the policy to judge --------------------------------------------------


def test_a_wrong_mode_is_reported_not_repaired_or_refused(world: World) -> None:
    os.chmod(world.keeper, 0o775)
    os.chmod(world.bundle / "a1.md", 0o644)
    observation = world.observe()
    assert stat.S_IMODE(facts_for(observation, world.keeper).mode) == 0o775
    assert stat.S_IMODE(file_for(observation, "a1.md").mode) == 0o644
    assert f"mode:{world.keeper}" in host_problems(world, observation)
    assert stat.S_IMODE(os.stat(world.keeper).st_mode) == 0o775


@pytest.mark.parametrize("name", list(P.BUNDLE_FILES))
def test_a_missing_bundle_file_is_absent_from_the_listing(world: World, name: str) -> None:
    (world.bundle / name).unlink()
    found = [f.name for f in world.observe().bundle.files]
    assert found == sorted(set(P.BUNDLE_FILES) - {name})


def test_an_empty_file_is_reported(world: World) -> None:
    put(world.bundle / "a1.md", b"")
    assert file_for(world.observe(), "a1.md").size == 0


def test_every_mount_point_is_reported_with_its_escapes_decoded(world: World) -> None:
    points = ("/proc", str(world.keeper), str(world.bundle / "a1.md"))
    world.table.write_text(
        ROOT_MOUNT + "".join(map(mount_line, points)) + mount_line(r"/mnt/a\040b\134c")
        + mount_line("/proc")
    )
    observation = world.observe()
    assert [m.point for m in observation.host.mounts] == ["/", *points, "/mnt/a b\\c", "/proc"]
    problems = host_problems(world, observation)
    assert f"mount:{world.keeper}" in problems
    assert f"mount:{world.bundle / 'a1.md'}" in problems


@pytest.mark.parametrize("acl", ["system.posix_acl_access", "system.posix_acl_default"])
@pytest.mark.parametrize("where", ["/", "host", "keeper", "inputs", "bundle", "capture", "file"])
def test_an_access_or_default_acl_is_reported(
    world: World, monkeypatch, acl: str, where: str
) -> None:
    target = {
        "/": Path("/"), "host": world.host, "keeper": world.keeper, "inputs": world.inputs,
        "bundle": world.bundle, "capture": world.capture, "file": world.bundle / "a1.md",
    }[where]
    fake_xattrs(monkeypatch, target, lambda: ["user.other", acl])
    observation = world.observe()
    if where == "file":
        assert file_for(observation, "a1.md").posix_acl is True
        assert [f.name for f in observation.bundle.files if f.posix_acl] == ["a1.md"]
    else:
        assert [d.path for d in observation.host.directories if d.posix_acl] == [str(target)]


def fake_xattrs(monkeypatch, target: Path, answer) -> None:
    """``answer()`` becomes the attribute names of the object at ``target``."""
    info = os.stat(target)
    wanted, real = (info.st_dev, info.st_ino), os.listxattr

    def listxattr(fd, *args, **kwargs):
        found = os.fstat(fd)
        if (found.st_dev, found.st_ino) == wanted:
            return answer()
        return real(fd, *args, **kwargs)

    monkeypatch.setattr(os, "listxattr", listxattr)


def test_one_object_under_two_observed_names_shows_as_an_alias(
    world: World, monkeypatch
) -> None:
    """Injected: a real directory alias needs a bind mount."""
    keeper, checkout = os.stat(world.keeper), os.stat(world.checkout)

    def renamed(real):
        def call(*args, **kwargs):
            info = real(*args, **kwargs)
            if (info.st_dev, info.st_ino) != (checkout.st_dev, checkout.st_ino):
                return info
            values = {k: getattr(info, k) for k in dir(info) if k.startswith("st_")}
            return SimpleNamespace(**{**values, "st_dev": keeper.st_dev, "st_ino": keeper.st_ino})

        return call

    monkeypatch.setattr(os, "stat", renamed(os.stat))
    monkeypatch.setattr(os, "fstat", renamed(os.fstat))
    observation = world.observe()
    first, second = (facts_for(observation, p) for p in (world.keeper, world.checkout))
    assert (first.dev, first.ino) == (second.dev, second.ino)
    assert f"alias:{world.checkout}" in host_problems(world, observation)


# --- refusals --------------------------------------------------------------------------

DIRECTORIES = [
    ("keeper", "keeper"), ("inputs", "bundle-root"), ("bundle", "bundle"),
    ("capture", "reserved"), ("checkout", "reserved"), ("parent", "checkout-parent"),
]


@pytest.mark.parametrize(("which", "subject"), DIRECTORIES)
def test_a_missing_directory_is_refused(world: World, which: str, subject: str) -> None:
    path = getattr(world, which)
    path.rename(world.host.parent / "moved-away")
    refused(world, "missing", subject)


@pytest.mark.parametrize(("which", "subject"), DIRECTORIES)
def test_a_symlinked_directory_is_refused(world: World, which: str, subject: str) -> None:
    path, moved = getattr(world, which), world.host.parent / "real"
    path.rename(moved)
    path.symlink_to(moved)
    refused(world, "symlink", subject)


def test_a_symlinked_ancestor_is_refused(world: World) -> None:
    moved = world.host.parent / "real-host"
    world.host.rename(moved)
    world.host.symlink_to(moved)
    refused(world, "symlink", "keeper")


@pytest.mark.parametrize(("which", "subject"), DIRECTORIES)
def test_a_file_where_a_directory_belongs_is_refused(
    world: World, which: str, subject: str
) -> None:
    path = getattr(world, which)
    shutil.rmtree(path)
    path.write_bytes(b"x")
    refused(world, "type", subject)


@pytest.mark.parametrize(
    ("name", "subject"),
    [("a1.md", "a1.md"), (P.CURRENT_NAME, "current-record"), (P.STAGED_NAME, "staged-record")],
)
@pytest.mark.parametrize("kind", ["symlink", "dangling", "directory", "fifo", "hardlink"])
def test_a_leaf_that_is_not_one_regular_file_is_refused(
    world: World, name: str, subject: str, kind: str
) -> None:
    records(world)
    path = (world.bundle if subject == name else world.keeper) / name
    other = world.host.parent / "other"
    other.write_bytes(b"not an input")
    path.unlink()
    if kind in ("symlink", "dangling"):
        path.symlink_to(other if kind == "symlink" else world.host.parent / "nothing")
        refused(world, "symlink", subject)
    elif kind == "directory":
        path.mkdir()
        refused(world, "type", subject)
    elif kind == "fifo":
        os.mkfifo(path)  # refused before any open, so this cannot block
        refused(world, "type", subject)
    else:
        os.link(other, path)
        refused(world, "links", subject)


@pytest.mark.parametrize("name", ["pass-a.json", "pin-envelope.json"])
def test_a_bundle_file_over_its_cap_is_refused(world: World, name: str) -> None:
    cap = P.BUNDLE_FILES[name]
    put(world.bundle / name, b"x" * cap)
    assert file_for(world.observe(), name).size == cap
    put(world.bundle / name, b"x" * (cap + 1))
    refused(world, "size", name)


@pytest.mark.parametrize(
    ("name", "subject"), [(P.CURRENT_NAME, "current-record"), (P.STAGED_NAME, "staged-record")]
)
def test_a_record_over_its_cap_is_refused(world: World, name: str, subject: str) -> None:
    put(world.keeper / name, b"x" * P.CURRENT_CAP)
    world.observe()
    put(world.keeper / name, b"x" * (P.CURRENT_CAP + 1))
    refused(world, "size", subject)


@pytest.mark.parametrize("name", ["notes.txt", "a1.md.bak", ".a1.md", "A1.md", "odd\nname"])
@pytest.mark.parametrize("kind", ["file", "directory", "symlink"])
def test_an_extra_bundle_entry_is_refused_unread_and_unnamed(
    world: World, monkeypatch, name: str, kind: str
) -> None:
    path = world.bundle / name
    if kind == "file":
        path.write_bytes(b"unknown content")
    elif kind == "directory":
        path.mkdir()
    else:
        path.symlink_to("/etc/hostname")
    opened, real = [], os.open

    def recording(target, *args, **kwargs):
        opened.append(target)
        return real(target, *args, **kwargs)

    monkeypatch.setattr(os, "open", recording)
    refused(world, "extra-entry", "bundle")
    assert name not in opened


@pytest.mark.parametrize(
    ("which", "subject"),
    [("keeper", "keeper"), ("capture", "reserved"), ("a1.md", "a1.md")],
)
def test_an_inaccessible_object_is_refused(
    world: World, monkeypatch, which: str, subject: str
) -> None:
    """Injected, so that it holds as root too."""
    real = os.open

    def denied(path, *args, **kwargs):
        if path == which:
            raise PermissionError(13, "denied", str(path))
        return real(path, *args, **kwargs)

    monkeypatch.setattr(os, "open", denied)
    refused(world, "inaccessible", subject)


@pytest.mark.parametrize(
    ("which", "subject"), [("keeper", "keeper"), ("a1.md", "a1.md")]
)
def test_unlistable_attributes_are_ambiguous_not_absent(
    world: World, monkeypatch, which: str, subject: str
) -> None:
    def fail():
        raise OSError(95, "not supported")

    fake_xattrs(
        monkeypatch, world.keeper if which == "keeper" else world.bundle / which, fail
    )
    refused(world, "ambiguous", subject)


@pytest.mark.parametrize(
    "text",
    [
        "",
        ROOT_MOUNT.rstrip("\n"),  # cut short
        mount_line("/proc"),  # no root
        ROOT_MOUNT + "\n",
        ROOT_MOUNT + "not a mount line\n",
        ROOT_MOUNT + "26 25 8:2 / /mnt rw - ext4\n",
        ROOT_MOUNT + mount_line("relative"),
        ROOT_MOUNT + mount_line("/mnt/../x"),
        ROOT_MOUNT + mount_line(r"/mnt/a\x20"),
        ROOT_MOUNT + mount_line(r"/mnt/a\777"),
        ROOT_MOUNT + mount_line("/mnt/a\\"),
        # Every other field is held to its form too.
        ROOT_MOUNT + "x 25 8:2 / /mnt rw - ext4 /dev/sdb1 rw\n",
        ROOT_MOUNT + "26 -1 8:2 / /mnt rw - ext4 /dev/sdb1 rw\n",
        ROOT_MOUNT + "26 25 82 / /mnt rw - ext4 /dev/sdb1 rw\n",
        ROOT_MOUNT + "26 25 8:x / /mnt rw - ext4 /dev/sdb1 rw\n",
        ROOT_MOUNT + "26 25 99999999999:2 / /mnt rw - ext4 /dev/sdb1 rw\n",
        ROOT_MOUNT + "26 25 8:2  /mnt rw - ext4 /dev/sdb1 rw\n",
        ROOT_MOUNT + "26 25 8:2 / /mnt  - ext4 /dev/sdb1 rw\n",
        ROOT_MOUNT + "26 25 8:2 / /mnt rw -  /dev/sdb1 rw\n",
        ROOT_MOUNT + "26 25 8:2 / /mnt rw - ext4 /dev/sdb1 \n",
        ROOT_MOUNT + "26 25 8:2 / /mnt rw - ext4 /dev/sdb1 rw extra\n",
        ROOT_MOUNT + r"26 25 8:2 /a\x20 /mnt rw - ext4 /dev/sdb1 rw" + "\n",
    ],
)
def test_an_unparsable_or_incomplete_mount_table_is_refused(world: World, text: str) -> None:
    world.table.write_text(text)
    refused(world, "ambiguous", "mount-table")


@pytest.mark.parametrize(
    ("kind", "reason"),
    [("missing", "missing"), ("symlink", "symlink"), ("directory", "type"),
     ("oversize", "unbounded")],
)
def test_an_unusable_mount_table_is_refused(world: World, kind: str, reason: str) -> None:
    if kind == "oversize":
        line = mount_line("/mnt")
        world.table.write_text(ROOT_MOUNT + line * (O.MOUNT_TABLE_LIMIT // len(line) + 1))
    else:
        world.table.unlink()
        if kind == "symlink":
            world.table.symlink_to("/proc/self/mountinfo")
        elif kind == "directory":
            world.table.mkdir()
    refused(world, reason, "mount-table")


# --- changes during the observation ----------------------------------------------------


def before_call(monkeypatch, name: str, number: int, action) -> list[int]:
    """Run ``action`` just before the ``number``-th call of the module's ``name``."""
    real, calls = getattr(O, name), [0]

    def wrapper(*args):
        calls[0] += 1
        if calls[0] == number:
            action()
        return real(*args)

    monkeypatch.setattr(O, name, wrapper)
    return calls


def replace_with_copy(path: Path) -> None:
    """The same names, bytes, modes and times in new objects."""
    moved = path.parent / f"{path.name}.old"
    path.rename(moved)
    shutil.copytree(moved, path)


def rename_over(path: Path) -> None:
    other = path.parent.parent / "incoming"
    put(other, path.read_bytes())
    other.rename(path)


CHANGES = {
    "file-rewritten": (lambda w: put(w.bundle / "a1.md", b"longer " * 20), "a1.md"),
    "file-removed": (lambda w: (w.bundle / "a1.md").unlink(), "a1.md"),
    "file-replaced": (lambda w: rename_over(w.bundle / "a1.md"), "a1.md"),
    "file-linked": (lambda w: os.link(w.bundle / "a1.md", w.host.parent / "x"), "a1.md"),
    "file-mode": (lambda w: os.chmod(w.bundle / "a1.md", 0o644), "a1.md"),
    "extra-added": (lambda w: (w.bundle / "late").write_bytes(b"x"), "bundle"),
    "current-removed": (lambda w: (w.keeper / P.CURRENT_NAME).unlink(), "current-record"),
    "current-replaced": (lambda w: rename_over(w.keeper / P.CURRENT_NAME), "current-record"),
    "staged-removed": (lambda w: (w.keeper / P.STAGED_NAME).unlink(), "staged-record"),
    "keeper-entry-added": (lambda w: (w.keeper / "late").write_bytes(b"x"), "keeper"),
    "root-entry-added": (lambda w: (w.inputs / "late").mkdir(), "bundle-root"),
    # The first directory held that no longer matches is the one named.
    "bundle-replaced": (lambda w: replace_with_copy(w.bundle), "bundle-root"),
    "keeper-replaced": (lambda w: replace_with_copy(w.keeper), "keeper"),
    "ancestor-replaced": (lambda w: replace_with_copy(w.host), "keeper"),
    "ancestor-mode": (lambda w: os.chmod(w.host, 0o700), "keeper"),
    "reserved-replaced": (lambda w: replace_with_copy(w.capture), "reserved"),
    "checkout-parent-replaced": (lambda w: replace_with_copy(w.parent), "checkout-parent"),
    "reserved-removed": (lambda w: w.capture.rmdir(), "reserved"),
    "mount-added": (
        lambda w: w.table.write_text(ROOT_MOUNT + mount_line(str(w.keeper))), "mount-table"
    ),
    "mount-table-removed": (lambda w: w.table.unlink(), "mount-table"),
}


@pytest.mark.parametrize("change", list(CHANGES))
def test_a_change_after_the_files_were_read_is_refused(
    world: World, monkeypatch, change: str
) -> None:
    records(world)
    for path in (world.keeper, world.bundle, world.inputs):
        os.utime(path, ns=(PAST, PAST))
    action, subject = CHANGES[change]
    # After both readings of every file and before the first relisting, so before
    # every final recheck; the second mount table read follows them all.
    done = late_hook(monkeypatch, "_relist", 1, "before", lambda: action(world))
    with pytest.raises(O.ObservationRefused) as caught:
        world.observe()
    # The change was made there, once. Which later check refuses it, and so how many
    # relistings run, depends on the change.
    assert done == [True]
    assert (caught.value.reason, caught.value.subject) == ("changed", subject)


@pytest.mark.parametrize(
    ("change", "subject"),
    [
        (lambda w: put(w.bundle / "a1.md", content("a1.md").upper()), "bundle"),
        (lambda w: (w.bundle / "a1.md").unlink(), "bundle"),
        (lambda w: (w.bundle / "late").write_bytes(b"x"), "bundle"),
        (lambda w: put(w.keeper / P.CURRENT_NAME, b"SYNTHETIC CURRENT\n"), "current-record"),
        (lambda w: (w.keeper / P.STAGED_NAME).unlink(), "staged-record"),
    ],
    ids=["same-size-rewrite", "removed", "extra", "current-same-size", "staged-removed"],
)
def test_a_difference_between_the_two_readings_is_refused(
    world: World, monkeypatch, change, subject: str
) -> None:
    records(world)
    before_call(monkeypatch, "_collect_files", 2, lambda: change(world))
    refused(world, "changed", subject)


@pytest.mark.parametrize(
    ("name", "subject"), [(P.CURRENT_NAME, "current-record"), (P.STAGED_NAME, "staged-record")]
)
def test_a_record_that_appears_during_the_observation_is_refused(
    world: World, monkeypatch, name: str, subject: str
) -> None:
    before_call(monkeypatch, "_recheck_files", 1, lambda: put(world.keeper / name, b"x"))
    refused(world, "changed", subject)


def test_a_file_that_changes_while_it_is_read_is_refused(world: World, monkeypatch) -> None:
    real = O._read_bounded

    def appending(fd, limit, subject):
        data = real(fd, limit, subject)
        if subject == "a1.md":
            put(world.bundle / "a1.md", data + b"more")
        return data

    monkeypatch.setattr(O, "_read_bounded", appending)
    refused(world, "changed", "a1.md")


@pytest.mark.parametrize(
    ("which", "subject"),
    [("a1.md", "a1.md"), ("keeper", "keeper"), ("capture", "reserved")],
)
def test_a_link_swapped_in_between_examination_and_open_is_not_followed(
    world: World, monkeypatch, which: str, subject: str
) -> None:
    path = world.bundle / which if which == "a1.md" else getattr(world, which)
    real, done = os.open, []

    def swapping(target, *args, **kwargs):
        if target == which and not done:
            done.append(True)
            moved = world.host.parent / "moved"
            path.rename(moved)
            path.symlink_to(moved)
        return real(target, *args, **kwargs)

    monkeypatch.setattr(os, "open", swapping)
    refused(world, "changed", subject)
    assert done


def test_an_acl_that_appears_during_the_observation_is_refused(
    world: World, monkeypatch
) -> None:
    def add() -> None:
        fake_xattrs(monkeypatch, world.host, lambda: ["system.posix_acl_access"])

    before_call(monkeypatch, "_recheck_directories", 1, add)
    refused(world, "changed", "keeper")


def replace_table(world: World) -> None:
    """A different regular file, with the same bytes, under the same name."""
    incoming = world.table.with_name("incoming")
    incoming.write_text(world.table.read_text())
    incoming.rename(world.table)


def swap_table_for_link(world: World) -> None:
    moved = world.table.with_name("moved")
    world.table.rename(moved)
    world.table.symlink_to(moved)


@pytest.mark.parametrize("swap", [replace_table, swap_table_for_link], ids=["file", "link"])
@pytest.mark.parametrize("number", [1, 2])
def test_a_mount_table_swapped_between_examination_and_open_is_refused(
    world: World, monkeypatch, swap, number: int
) -> None:
    """The first examination and the second one, which follows both file readings."""
    real, seen = O._open, []

    def swapping(dir_fd, name, flags, subject):
        if subject == "mount-table":
            seen.append(name)
            if len(seen) == number:
                swap(world)
        return real(dir_fd, name, flags, subject)

    monkeypatch.setattr(O, "_open", swapping)
    refused(world, "changed", "mount-table")
    assert len(seen) == number


@pytest.mark.parametrize("swap", [replace_table, swap_table_for_link], ids=["file", "link"])
@pytest.mark.parametrize("number", [1, 2])
def test_a_mount_table_swapped_after_it_was_read_is_refused(
    world: World, monkeypatch, swap, number: int
) -> None:
    """Same bytes, so only the name's binding to the opened descriptor can refuse it."""
    real, reads = O._read_bounded, []

    def reading(fd, limit, subject):
        data = real(fd, limit, subject)
        if subject == "mount-table":
            reads.append(True)
            if len(reads) == number:
                swap(world)
        return data

    monkeypatch.setattr(O, "_read_bounded", reading)
    refused(world, "changed", "mount-table")
    assert len(reads) == number


def test_a_mount_table_that_is_gone_after_it_was_read_is_refused(
    world: World, monkeypatch
) -> None:
    real = O._read_bounded

    def reading(fd, limit, subject):
        data = real(fd, limit, subject)
        if subject == "mount-table":
            world.table.unlink()
        return data

    monkeypatch.setattr(O, "_read_bounded", reading)
    refused(world, "changed", "mount-table")


def test_the_real_mount_table_is_read_through_the_bound_descriptor() -> None:
    """``/proc/self`` is a link in the path and the file states size 0."""
    first = O._read_mount_table("/proc/self/mountinfo")
    assert first and O._mounts(first)


# The final recheck of the files precedes the second mount table read.
FINAL_FILES = [
    ("a1.md", "a1.md"), ("pin-envelope.json", "pin-envelope.json"),
    (P.CURRENT_NAME, "current-record"), (P.STAGED_NAME, "staged-record"),
]


def file_path(world: World, name: str) -> Path:
    return (world.keeper if name in (P.CURRENT_NAME, P.STAGED_NAME) else world.bundle) / name


@pytest.mark.parametrize("acl", ["system.posix_acl_access", "system.posix_acl_default"])
@pytest.mark.parametrize(("name", "subject"), FINAL_FILES)
def test_an_acl_added_after_the_second_file_reading_is_refused(
    world: World, monkeypatch, name: str, subject: str, acl: str
) -> None:
    records(world)

    def add() -> None:
        fake_xattrs(monkeypatch, file_path(world, name), lambda: ["user.other", acl])

    before_call(monkeypatch, "_recheck_files", 1, add)
    refused(world, "changed", subject)


@pytest.mark.parametrize("acl", ["system.posix_acl_access", "system.posix_acl_default"])
@pytest.mark.parametrize(("name", "subject"), FINAL_FILES)
def test_an_acl_removed_after_the_second_file_reading_is_refused(
    world: World, monkeypatch, name: str, subject: str, acl: str
) -> None:
    records(world)
    present = [True]
    fake_xattrs(
        monkeypatch, file_path(world, name),
        lambda: ["user.other", acl] if present[0] else ["user.other"],
    )
    # The first two readings see the ACL, so only the last examination can see it go.
    before_call(monkeypatch, "_recheck_files", 1, lambda: present.__setitem__(0, False))
    refused(world, "changed", subject)


def test_an_unchanged_acl_is_accepted_at_the_final_recheck(world: World, monkeypatch) -> None:
    records(world)
    fake_xattrs(monkeypatch, world.bundle / "a1.md", lambda: ["system.posix_acl_access"])
    fake_xattrs(monkeypatch, world.keeper / P.CURRENT_NAME, lambda: ["system.posix_acl_default"])
    observation = world.observe()
    assert [f.name for f in observation.bundle.files if f.posix_acl] == ["a1.md"]
    assert observation.current_record.posix_acl is True
    assert observation.staged_record.posix_acl is False


@pytest.mark.parametrize(("name", "subject"), FINAL_FILES)
@pytest.mark.parametrize("swap", ["file", "link", "removed"])
def test_a_file_swapped_between_the_final_examination_and_open_is_refused(
    world: World, monkeypatch, name: str, subject: str, swap: str
) -> None:
    """The final recheck opens by name, so the descriptor must be bound to the entry."""
    records(world)
    path, real, state = file_path(world, name), O._open, {"final": False, "done": False}

    def before_final_recheck() -> None:
        state["final"] = True

    def opening(dir_fd, target, flags, subject_):
        if state["final"] and target == name and not state["done"]:
            state["done"] = True
            if swap == "file":
                incoming = path.with_name("incoming")
                put(incoming, path.read_bytes())
                incoming.rename(path)
            elif swap == "link":
                moved = path.with_name("moved")
                path.rename(moved)
                path.symlink_to(moved)
            else:
                path.unlink()
        return real(dir_fd, target, flags, subject_)

    monkeypatch.setattr(O, "_open", opening)
    before_call(monkeypatch, "_recheck_files", 1, before_final_recheck)
    refused(world, "changed", subject)
    assert state["done"]


# --- the second table reading is the last observation ----------------------------------
#
# Both observations read the table a second time after every file recheck, listing,
# relisting and directory recheck, immediately before the descriptors are closed. The
# first reading's placement is unchanged.


def late_hook(monkeypatch, name: str, number: int, when: str, action) -> list[bool]:
    """Run ``action`` once, just ``when`` the ``number``-th call of the module's ``name``
    begins (``before``) or returns (``after``)."""
    real, calls, done = getattr(O, name), [0], []

    def wrapper(*args):
        calls[0] += 1
        mine = calls[0] == number
        if mine and when == "before":
            action()
            done.append(True)
        result = real(*args)
        if mine and when == "after":
            action()
            done.append(True)
        return result

    monkeypatch.setattr(O, name, wrapper)
    return done


def during_directory_recheck(monkeypatch, action) -> list[bool]:
    """Run ``action`` once, after the first held directory's ACL presence is examined by
    the final directory recheck: the recheck has begun and has not finished."""
    state, done = {"inside": False}, []
    real_recheck, real_acl = O._recheck_directories, O._posix_acl

    def rechecking(*args):
        state["inside"] = True
        try:
            return real_recheck(*args)
        finally:
            state["inside"] = False

    def examining(fd, subject):
        result = real_acl(fd, subject)
        if state["inside"] and not done:
            action()
            done.append(True)
        return result

    monkeypatch.setattr(O, "_recheck_directories", rechecking)
    monkeypatch.setattr(O, "_posix_acl", examining)
    return done


def at_late_phase(monkeypatch, phases: dict, phase: str, action) -> list[bool]:
    if phase == "during-directory-recheck":
        return during_directory_recheck(monkeypatch, action)
    name, number, when = phases[phase]
    return late_hook(monkeypatch, name, number, when, action)


#: ``observe_issuance``: every moment from the second file reading to the end of the
#: final directory recheck. The second table reading follows all of them. The record
#: recheck is the sixteenth, after the fifteen bundle files.
ISSUANCE_PHASES = {
    "after-second-file-reading": ("_collect_files", 2, "after"),
    "before-first-relist": ("_relist", 1, "before"),
    "after-first-relist": ("_relist", 1, "after"),
    "before-file-rechecks": ("_recheck_files", 1, "before"),
    "after-one-file-recheck": ("_recheck_file", 1, "after"),
    "before-record-recheck": ("_recheck_file", 16, "before"),
    "after-file-rechecks": ("_recheck_files", 1, "after"),
    "before-final-relist": ("_relist", 2, "before"),
    "after-final-relist": ("_relist", 2, "after"),
    "before-directory-recheck": ("_recheck_directories", 1, "before"),
    "during-directory-recheck": None,
    "after-directory-recheck": ("_recheck_directories", 1, "after"),
}

#: ``observe_checkout_parent`` with the checkout listed: from the first listing to the
#: end of the final directory recheck.
CHECKOUT_PHASES = {
    "after-first-listing": ("_list_parent", 1, "after"),
    "after-checkout-walk": ("_walk", 2, "after"),
    "before-relist": ("_relist", 1, "before"),
    "after-relist": ("_relist", 1, "after"),
    "before-directory-recheck": ("_recheck_directories", 1, "before"),
    "during-directory-recheck": None,
    "after-directory-recheck": ("_recheck_directories", 1, "after"),
}
#: The same, with the checkout absent: there is no second walk.
ABSENT_PHASES = {k: v for k, v in CHECKOUT_PHASES.items() if k != "after-checkout-walk"}


def table_remove(world: World) -> None:
    world.table.unlink()


def table_directory(world: World) -> None:
    world.table.unlink()
    world.table.mkdir()


def table_add(point: str):
    def change(world: World) -> None:
        world.table.write_text(world.table.read_text() + mount_line(point))

    return change


GENERIC_TABLE_CHANGES = {
    "idmapped": lambda w: w.table.write_text(ROOT_MOUNT.replace("rw,relatime", "rw,idmapped")),
    "propagation": lambda w: w.table.write_text(ROOT_MOUNT.replace("shared:1", "shared:2")),
    "empty": lambda w: w.table.write_text(""),
    "unparsable": lambda w: w.table.write_text("garbage\n"),
    "oversize": lambda w: w.table.write_bytes(b"x" * (O.MOUNT_TABLE_LIMIT + 1)),
    "removed": table_remove,
    "linked": swap_table_for_link,
    "directory": table_directory,
}


def mounts_at(world: World, kind: str) -> list[tuple[str, str]]:
    """A mount at, under and above each subject the observation protects or reports."""
    if kind == "issuance":
        subjects = {
            "keeper": world.keeper, "bundle-root": world.inputs, "bundle": world.bundle,
            "bundle-file": world.bundle / "a1.md",
            "current-record": world.keeper / P.CURRENT_NAME,
            "checkout-parent": world.parent, "checkout": world.checkout,
            "reserved": world.capture, "ancestor": world.host,
        }
    else:
        subjects = {
            "checkout-parent": world.parent, "checkout": world.checkout,
            "direct-entry": world.parent / "platform", "ancestor": world.host,
        }
    found = [(f"mount-at-{n}", str(p)) for n, p in subjects.items()]
    found += [(f"mount-under-{n}", f"{p}/new") for n, p in subjects.items()]
    return found + [("mount-elsewhere", "/mnt")]


def table_changes(world: World, kind: str) -> dict:
    changes = dict(GENERIC_TABLE_CHANGES)
    for name, point in mounts_at(world, kind):
        changes[name] = table_add(point)
    return changes


#: The names only, from a world that is never touched.
CHANGE_NAMES = {
    kind: sorted(table_changes(World(*(Path("/unused"),) * 7), kind))
    for kind in ("issuance", "checkout")
}


def observe_kind(world: World, kind: str):
    return world.observe() if kind == "issuance" else O.observe_checkout_parent(
        checkout_request(world)
    )


def prepare_kind(world: World, kind: str) -> None:
    records(world)
    if kind != "issuance":
        (world.parent / "platform").mkdir()
    if kind == "checkout-absent":
        world.checkout.rmdir()
    for path in sorted(world.host.rglob("*"), reverse=True):
        os.utime(path, ns=(PAST, PAST))


FLOWS = [
    ("issuance", "issuance", ISSUANCE_PHASES),
    ("checkout", "checkout", CHECKOUT_PHASES),
    ("checkout-absent", "checkout", ABSENT_PHASES),
]
FLOW_IDS = [name for name, _kind, _phases in FLOWS]
LATE_MATRIX = [
    pytest.param(name, kind, phase, id=f"{name}-{phase}")
    for name, kind, phases in FLOWS for phase in phases
]
CHANGE_MATRIX = [
    pytest.param(name, kind, phase, change, id=f"{name}-{phase}-{change}")
    for name, kind, phases in FLOWS for phase in phases for change in CHANGE_NAMES[kind]
]


def phases_of(name: str) -> dict:
    return {n: p for n, _k, p in FLOWS}[name]


def descriptors() -> int:
    return len(os.listdir("/proc/self/fd"))


@pytest.mark.parametrize(("name", "kind", "phase", "change"), CHANGE_MATRIX)
def test_a_mount_table_change_at_any_late_phase_is_refused(
    world: World, monkeypatch, name: str, kind: str, phase: str, change: str
) -> None:
    """Whatever the second reading finds, or fails to read, is a change of the table,
    and nothing is returned. A mount at or under a protected subject is no exception."""
    changes = table_changes(world, kind)
    prepare_kind(world, name)
    done = at_late_phase(monkeypatch, phases_of(name), phase, lambda: changes[change](world))
    before = descriptors()
    with pytest.raises(O.ObservationRefused) as caught:
        observe_kind(world, kind)
    assert done
    assert (caught.value.reason, caught.value.subject) == ("changed", "mount-table")
    assert str(caught.value) == "changed: mount-table"
    assert descriptors() == before


@pytest.mark.parametrize(("name", "kind", "phase"), LATE_MATRIX)
def test_an_unchanged_table_at_any_late_phase_is_accepted(
    world: World, monkeypatch, name: str, kind: str, phase: str
) -> None:
    """The control: the same hooks, with nothing changed, observe the same facts."""
    prepare_kind(world, name)
    expected = observe_kind(world, kind)
    done = at_late_phase(monkeypatch, phases_of(name), phase, lambda: None)
    assert observe_kind(world, kind) == expected
    assert done


@pytest.mark.parametrize(("name", "kind", "phase"), LATE_MATRIX)
def test_a_same_bytes_new_table_file_between_the_readings_is_not_detected(
    world: World, monkeypatch, name: str, kind: str, phase: str
) -> None:
    """A stated limit: the two readings are compared as bytes, and each binds the
    file's identity only within itself. Another object with the same bytes, put under
    the name after the first reading and before the second, observes the same facts."""
    prepare_kind(world, name)
    expected = observe_kind(world, kind)
    before = world.table.stat().st_ino, world.table.read_bytes()
    done = at_late_phase(monkeypatch, phases_of(name), phase, lambda: replace_table(world))
    assert observe_kind(world, kind) == expected
    assert done
    assert world.table.stat().st_ino != before[0]
    assert world.table.read_bytes() == before[1]


SPIED_OS = (
    "stat", "lstat", "fstat", "open", "read", "pread", "listxattr", "getxattr", "scandir",
    "listdir", "readlink", "access", "statvfs", "fstatvfs", "walk",
)


@pytest.mark.parametrize("name", FLOW_IDS)
def test_the_second_table_reading_is_the_last_observation(
    world: World, monkeypatch, name: str
) -> None:
    """After the second reading nothing is walked, listed, relisted, rechecked, opened,
    read, examined or attributed: the only things left are closing the descriptors and
    returning."""
    kind = "issuance" if name == "issuance" else "checkout"
    prepare_kind(world, name)
    after: list[str] = []
    state, reads = {"second": False}, []
    real_read = O._read_mount_table

    def reading(path):
        reads.append(1)
        result = real_read(path)
        state["second"] = len(reads) == 2
        return result

    monkeypatch.setattr(O, "_read_mount_table", reading)
    for function in (
        "_walk", "_list_parent", "_relist", "_collect_files", "_recheck_files",
        "_recheck_file", "_recheck_directories", "_read_entry", "_read_file", "_entry",
        "_fstat", "_posix_acl", "_open", "_read_bounded",
    ):
        real = getattr(O, function)

        def spy(*args, real=real, function=function):
            if state["second"]:
                after.append(function)
            return real(*args)

        monkeypatch.setattr(O, function, spy)
    for function in SPIED_OS:
        real_os = getattr(os, function)

        def spy_os(*args, real=real_os, function=function, **kwargs):
            if state["second"]:
                after.append(f"os.{function}")
            return real(*args, **kwargs)

        monkeypatch.setattr(os, function, spy_os)
    open_before = descriptors()
    observe_kind(world, kind)
    monkeypatch.undo()
    assert len(reads) == 2 and state["second"]
    assert after == []
    assert descriptors() == open_before


def test_the_issuance_observation_reads_its_table_first_after_the_walks_and_last(
    world: World, monkeypatch
) -> None:
    records(world)
    order: list[str] = []
    for function in (
        "_walk", "_read_mount_table", "_list_parent", "_collect_files", "_relist",
        "_recheck_files", "_recheck_directories",
    ):
        real = getattr(O, function)

        def spy(*args, real=real, function=function):
            order.append(function)
            return real(*args)

        monkeypatch.setattr(O, function, spy)
    world.observe()
    walks = order.index("_read_mount_table")
    assert order[:walks] == ["_walk"] * 6
    assert order[walks:] == [
        "_read_mount_table", "_list_parent", "_collect_files", "_collect_files",
        "_relist", "_list_parent", "_recheck_files", "_relist", "_list_parent",
        "_recheck_directories", "_read_mount_table",
    ]


@pytest.mark.parametrize("present", [True, False], ids=["present", "absent"])
def test_the_checkout_observation_reads_its_table_first_after_the_parent_and_last(
    world: World, monkeypatch, present: bool
) -> None:
    (world.parent / "platform").mkdir()
    if not present:
        world.checkout.rmdir()
    order: list[str] = []
    for function in (
        "_walk", "_read_mount_table", "_list_parent", "_relist", "_recheck_directories",
    ):
        real = getattr(O, function)

        def spy(*args, real=real, function=function):
            order.append(function)
            return real(*args)

        monkeypatch.setattr(O, function, spy)
    O.observe_checkout_parent(checkout_request(world))
    assert order == [
        "_walk", "_read_mount_table", "_list_parent", *(["_walk"] if present else []),
        "_relist", "_list_parent", "_recheck_directories", "_read_mount_table",
    ]


@pytest.mark.parametrize("name", FLOW_IDS)
def test_a_second_reading_that_cannot_be_made_is_a_table_change_not_a_pass(
    world: World, monkeypatch, name: str
) -> None:
    """Fail closed: the second reading's own refusal (``missing`` here) is reported as
    ``changed`` on the table, never as a pass or as its own reason."""
    kind = "issuance" if name == "issuance" else "checkout"
    prepare_kind(world, name)
    done = at_late_phase(
        monkeypatch, phases_of(name), "after-directory-recheck", world.table.unlink
    )
    with pytest.raises(O.ObservationRefused) as caught:
        observe_kind(world, kind)
    assert (caught.value.reason, caught.value.subject) == ("changed", "mount-table")
    assert done


@pytest.mark.parametrize("name", FLOW_IDS)
def test_a_mount_after_the_second_reading_is_not_seen(
    world: World, monkeypatch, name: str
) -> None:
    """A stated limit: nothing is examined after the last reading, so a mount made in
    the time left is in neither the table compared nor the facts returned."""
    kind = "issuance" if name == "issuance" else "checkout"
    prepare_kind(world, name)
    reads, real = [], O._read_mount_table

    def reading(path):
        data = real(path)
        reads.append(1)
        if len(reads) == 2:
            table_add(str(world.keeper))(world)
        return data

    monkeypatch.setattr(O, "_read_mount_table", reading)
    mounts = observe_kind(world, kind)
    mounts = mounts.host.mounts if kind == "issuance" else mounts.mounts
    assert len(reads) == 2
    assert [m.point for m in mounts] == ["/"]


def test_a_directory_change_after_its_final_recheck_is_not_seen(
    world: World, monkeypatch
) -> None:
    """The other side of the same limit: the directories are last examined before the
    second reading, so a change made while the table is read goes unseen. That is the
    price of the table being last, and the module states it."""
    prepare_kind(world, "issuance")
    mode = stat.S_IMODE(os.lstat(world.keeper).st_mode)
    done = late_hook(
        monkeypatch, "_recheck_directories", 1, "after", lambda: os.chmod(world.keeper, 0o700)
    )
    found = world.observe()
    assert done and mode != 0o700
    assert stat.S_IMODE(facts_for(found, world.keeper).mode) == mode


@pytest.mark.parametrize("phase", ["before-file-rechecks", "before-final-relist",
                                   "before-directory-recheck", "during-directory-recheck"])
def test_a_directory_change_before_or_during_the_final_rechecks_is_still_refused(
    world: World, monkeypatch, phase: str
) -> None:
    """Putting the table reading after the rechecks costs the rechecks nothing."""
    prepare_kind(world, "issuance")
    done = at_late_phase(
        monkeypatch, ISSUANCE_PHASES, phase, lambda: os.chmod(world.inputs, 0o700)
    )
    refused(world, "changed", "bundle-root")
    assert done


# --- the request -----------------------------------------------------------------------


def request_values(world: World) -> dict:
    return {f.name: getattr(world.request, f.name) for f in dataclasses.fields(O.ObservationRequest)}


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"activation_id": "rp11-act-../../capture"}, "request"),
        ({"activation_id": f"{ACTIVATION}/.."}, "request"),
        ({"activation_id": None}, "request"),
        ({"layout": None}, "request"),
        ({"reserved": ()}, "request"),
        ({"reserved": ["/var"]}, "request"),
        ({"reserved": ("/var", "/var")}, "request"),
        ({"reserved": ("var",)}, "request"),
        ({"reserved": ("/var/../etc",)}, "request"),
        ({"reserved": ("/",)}, "request"),
        ({"mount_table": "mountinfo"}, "request"),
        ({"mount_table": None}, "request"),
        ({"checkout_parent": None}, "request"),
        ({"checkout_parent": "opt"}, "request"),
        ({"checkout_parent": "/"}, "request"),
        ({"checkout_parent": "/a/../b"}, "request"),
        ({"checkout_parent": "/a" * (O.MAX_DEPTH + 1)}, "unbounded"),
        ({"reserved": tuple(f"/r{i}" for i in range(O.MAX_RESERVED + 1))}, "unbounded"),
        ({"reserved": ("/a" * (O.MAX_DEPTH + 1),)}, "unbounded"),
        ({"reserved": ("/" + "a" * O.MAX_PATH,)}, "unbounded"),
    ],
)
def test_an_inexact_or_unbounded_request_is_refused_before_any_read(
    world: World, changes: dict, reason: str
) -> None:
    values = {**request_values(world), **changes}
    with pytest.raises(O.ObservationRefused) as caught:
        O.ObservationRequest(**values)
    assert (caught.value.reason, caught.value.subject) == (reason, "request")


@pytest.mark.parametrize("field", ["keeper", "bundle_root"])
@pytest.mark.parametrize("path", ["relative", "/a/../b", "/a/", "/"])
def test_an_inexact_layout_path_is_refused(world: World, field: str, path: str) -> None:
    layout = dataclasses.replace(world.request.layout, **{field: path})
    with pytest.raises(O.ObservationRefused) as caught:
        O.ObservationRequest(**{**request_values(world), "layout": layout})
    assert (caught.value.reason, caught.value.subject) == ("request", "request")


def test_nothing_in_a_request_has_a_default() -> None:
    for field in dataclasses.fields(O.ObservationRequest):
        assert field.default is dataclasses.MISSING, field.name
        assert field.default_factory is dataclasses.MISSING, field.name
    with pytest.raises(O.ObservationRefused):
        O.observe_issuance(None)


# --- containment -----------------------------------------------------------------------


def test_the_observer_is_read_only_and_has_only_unwired_importers() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {
        "__future__", "errno", "hashlib", "os", "re", "stat", "dataclasses",
        "rp11_issuance_policy",
    }
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    assert {a for a in attributes if a.startswith("O_")} == {
        "O_RDONLY", "O_DIRECTORY", "O_NOFOLLOW", "O_CLOEXEC", "O_NONBLOCK",
    }
    assert not (names | attributes) & {
        "exec", "eval", "__import__", "environ", "getenv", "expandvars", "listdir", "walk",
        "glob", "rglob", "write", "pwrite", "unlink", "remove", "rename", "renames", "mkdir",
        "makedirs", "rmdir", "link", "symlink", "chmod", "fchmod", "chown", "fchown",
        "truncate", "ftruncate", "utime", "setxattr", "removexattr", "flock", "lockf",
        "fcntl", "system", "now", "utcnow", "today", "run_pass_a",
    }
    assert "open" not in {
        n.func.id for n in ast.walk(tree)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
    }
    for relative in ("infra", "tools", "application", "adapters", "domain"):
        for path in (ROOT / relative).rglob("*.py"):
            # Its importers are the mount residual precursor
            # (``test_rp11_mount_residual.py``), the evidence root observer
            # (``test_rp11_evidence_root.py``) and the evidence set observer,
            # which nothing imports (``test_rp11_evidence_set.py``), and the held-lock
            # orchestrator, which nothing imports (``test_rp11_evidence_publication.py``).
            importers = (
                ROOT / "tools/rp11_mount_residual.py", ROOT / "tools/rp11_evidence_root.py",
                ROOT / "tools/rp11_evidence_set.py", ROOT / "tools/rp11_evidence_publication.py",
            )
            if path not in (MODULE, *importers) and "__pycache__" not in path.parts:
                found = observer_references(path.read_text(encoding="utf-8"))
                assert not found, (path, found)


OBSERVER = "rp11_issuance_observer"


def observer_references(source: str) -> list[str]:
    """What in ``source`` imports, names or calls the observer.

    Read from the syntax tree, so a comment or a docstring that merely mentions the
    module is not a reference. A docstring is only the first statement of a module,
    class or function; any other string that contains the name is a reference,
    which covers ``importlib.import_module("tools.rp11_issuance_observer")``.
    Limit: a name assembled at run time is not seen."""
    tree = ast.parse(source)
    docstrings = {
        id(node.body[0].value)
        for node in ast.walk(tree)
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        and node.body
        and isinstance(node.body[0], ast.Expr)
        and isinstance(node.body[0].value, ast.Constant)
        and isinstance(node.body[0].value.value, str)
    }
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [a.name for a in node.names if OBSERVER in a.name.split(".")]
        elif isinstance(node, ast.ImportFrom):
            if OBSERVER in (node.module or "").split("."):
                found.append(node.module)
            found += [a.name for a in node.names if a.name == OBSERVER]
        elif isinstance(node, ast.Name) and node.id == OBSERVER:
            found.append(node.id)
        elif isinstance(node, ast.Attribute) and node.attr == OBSERVER:
            found.append(node.attr)
        elif (
            isinstance(node, ast.Constant) and isinstance(node.value, str)
            and OBSERVER in node.value and id(node) not in docstrings
        ):
            found.append(node.value)
    return found


@pytest.mark.parametrize(
    "source",
    [
        '"""Its only importer is rp11_issuance_observer, which nothing imports."""\n',
        '# rp11_issuance_observer\nx = 1\n',
        'def f():\n    """See rp11_issuance_observer."""\n',
        'class C:\n    """tools.rp11_issuance_observer"""\n',
        '"""Doc."""\nfrom tools import rp11_issuance_policy\n',
    ],
    ids=["module-doc", "comment", "function-doc", "class-doc", "other-import"],
)
def test_a_mention_in_a_docstring_or_comment_is_not_a_reference(source: str) -> None:
    assert observer_references(source) == []


@pytest.mark.parametrize(
    "source",
    [
        "import tools.rp11_issuance_observer",
        "import rp11_issuance_observer as o",
        "from tools import rp11_issuance_observer",
        "from tools import rp11_issuance_observer as o",
        "from tools.rp11_issuance_observer import observe_issuance",
        "from .rp11_issuance_observer import observe_issuance",
        "import importlib\nimportlib.import_module('tools.rp11_issuance_observer')",
        "__import__('tools.rp11_issuance_observer')",
        "x = 'rp11_issuance_observer'",
        "def f():\n    '''Doc.'''\n    '''tools.rp11_issuance_observer'''",
        "x = f'tools.{1}.rp11_issuance_observer'",
        "import tools\ntools.rp11_issuance_observer.observe_issuance",
        "'''Doc.'''\nrp11_issuance_observer = None",
    ],
)
def test_an_import_call_or_string_naming_the_observer_is_a_reference(source: str) -> None:
    assert observer_references(source)
