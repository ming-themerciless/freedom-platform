"""The evidence root observer and its containment judgement.

Synthetic trees under ``tmp_path`` and invented facts only. The mount table is
always a synthetic file or invented ``MountFacts``; no real table is read, and
the selected ``/var/lib/fb-rp11-activation-evidence`` is never opened. ACL
presence is injected, except where a real ACL attribute is set on a temporary
directory. **No file is evidence, approval or grant.**"""

from __future__ import annotations

import ast
import builtins
import dataclasses
import hashlib
import inspect
import itertools
import os
import stat
import struct
from pathlib import Path

import pytest

from tools import rp11_evidence_root as E
from tools import rp11_issuance_observer as O
from tools import rp11_issuance_policy as P
from tools import rp11_marker_storage_policy as S
from tools import rp11_mount_residual as M
from tools import rp11_residual_acceptance as R

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_evidence_root.py"
SELECTED = "/var/lib/fb-rp11-activation-evidence"
CHAIN = ("/", "/var", "/var/lib", SELECTED)
#: An old instant, so that any later change moves a modification time.
PAST = 1_000_000_000_000_000_000
DEV = 0x801
OTHER_DEV = 0x802
BLOCKERS = (
    "evidence-root-mount-residual-unevidenced",
    "evidence-set-objects-unobserved",
    "mount-residual-host-unattested",
)


# --- invented facts at the selected paths ----------------------------------------------


def directory(path: str, **changes) -> P.DirectoryFacts:
    values = dict(
        path=path, mode=stat.S_IFDIR | (0o700 if path == SELECTED else 0o755), uid=0, gid=0,
        dev=DEV, ino=100 + CHAIN.index(path) if path in CHAIN else 900, posix_acl=False,
    )
    return P.DirectoryFacts(**{**values, **changes})


def mount(mount_id: int = 25, parent_id: int = 1, point: str = "/", **changes) -> P.MountFacts:
    values = dict(
        mount_id=mount_id, parent_id=parent_id, dev=DEV, root="/", point=point,
        options=("rw",), optional=(), fs_type="ext4", source="/dev/synthetic",
        super_options=("rw",),
    )
    return P.MountFacts(**{**values, **changes})


def facts(*extra: P.MountFacts, changes: dict | None = None, mounts=None) -> P.HostFacts:
    changes = changes or {}
    return P.HostFacts(
        directories=tuple(directory(path, **changes.get(path, {})) for path in CHAIN),
        mounts=(mount(), *extra) if mounts is None else mounts,
        parent_entries=None,
    )


def problems(found: P.HostFacts) -> tuple[str, ...]:
    """Everything but the blockers, which must be last and complete."""
    result = E.evidence_root_problems(found)
    assert result[-len(BLOCKERS):] == BLOCKERS
    return result[:-len(BLOCKERS)]


def test_the_selected_values_are_the_policys() -> None:
    assert S.EVIDENCE_ROOT == SELECTED
    assert (S.OWNER_UID, S.OWNER_GID, S.EVIDENCE_DIRECTORY_MODE) == (0, 0, 0o700)
    assert S.ANCESTOR_UIDS == frozenset({0}) and S.STICKY_ANCESTORS == frozenset()
    assert P._chain(S.EVIDENCE_ROOT) == CHAIN
    # A sibling directly below ``/var/lib``, apart from every other protected tree.
    layout = P.CANDIDATE_LAYOUT
    for tree in (layout.keeper, layout.bundle_root, *P.RESERVED_TREES):
        assert not P._under(SELECTED, tree) and not P._under(tree, SELECTED), tree


def test_clean_facts_leave_exactly_the_blockers() -> None:
    assert E.BLOCKERS == BLOCKERS
    assert E.evidence_root_problems(facts()) == BLOCKERS
    assert P.HOST_UNATTESTED[0] in E.BLOCKERS


def test_a_separate_filesystem_seen_at_one_path_only_passes() -> None:
    found = facts(
        mount(26, 25, "/var", dev=OTHER_DEV, source="/dev/other"),
        changes={path: {"dev": OTHER_DEV} for path in CHAIN[1:]},
    )
    assert problems(found) == ()


def test_a_mount_elsewhere_is_not_judged() -> None:
    assert problems(facts(mount(26, 25, "/mnt", dev=OTHER_DEV, fs_type="nfs"))) == ()


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"uid": 1000}, "owner"),
        ({"gid": 1000}, "owner"),
        ({"mode": stat.S_IFDIR | 0o755}, "mode"),
        ({"mode": stat.S_IFDIR | 0o750}, "mode"),
        ({"mode": stat.S_IFDIR | 0o500}, "mode"),
        ({"mode": stat.S_IFDIR | 0o1700}, "mode"),
        ({"mode": stat.S_IFDIR | 0o2700}, "mode"),
        ({"mode": stat.S_IFDIR | 0o4700}, "mode"),
        ({"mode": stat.S_IFLNK | 0o700}, "type"),
        ({"mode": stat.S_IFREG | 0o700}, "type"),
        ({"posix_acl": True}, "acl"),
        ({"posix_acl": None}, "acl"),
        ({"posix_acl": 0}, "acl"),
    ],
)
def test_the_root_must_be_exactly_root_root_0700_without_acl(changes, expected) -> None:
    assert problems(facts(changes={SELECTED: changes})) == (f"{expected}:{SELECTED}",)


@pytest.mark.parametrize("path", CHAIN[:-1])
@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"uid": 1000}, "owner"),
        ({"mode": stat.S_IFDIR | 0o775}, "writable-ancestor"),
        ({"mode": stat.S_IFDIR | 0o757}, "writable-ancestor"),
        ({"mode": stat.S_IFDIR | 0o1777}, "writable-ancestor"),  # no sticky exception
        ({"mode": stat.S_IFLNK | 0o755}, "type"),
        ({"posix_acl": True}, "acl"),
        ({"posix_acl": None}, "acl"),
    ],
)
def test_every_ancestor_must_be_safe(path, changes, expected) -> None:
    assert problems(facts(changes={path: changes})) == (f"{expected}:{path}",)


@pytest.mark.parametrize(
    "changes", [{"gid": 4}, {"mode": stat.S_IFDIR | 0o700}, {"mode": stat.S_IFDIR | 0o2755}]
)
def test_what_is_not_selected_for_an_ancestor_is_not_refused(changes) -> None:
    assert problems(facts(changes={"/var/lib": changes})) == ()


def test_one_object_under_two_names_of_the_chain_is_an_alias() -> None:
    assert problems(facts(changes={SELECTED: {"ino": 102}})) == (f"alias:{SELECTED}",)


# --- the exact ordered chain -----------------------------------------------------------

NOT_CHAIN = ("evidence-root-facts-not-chain", *BLOCKERS)


def shaped(*directories) -> P.HostFacts:
    return dataclasses.replace(facts(), directories=directories)


@pytest.mark.parametrize("index", range(len(CHAIN)))
@pytest.mark.parametrize("where", ["adjacent", "appended"])
def test_an_identical_duplicate_is_refused(index, where) -> None:
    found = facts().directories
    at = index + 1 if where == "adjacent" else len(found)
    assert E.evidence_root_problems(shaped(*found[:at], found[index], *found[at:])) == NOT_CHAIN


@pytest.mark.parametrize(
    "order",
    [order for order in itertools.permutations(range(len(CHAIN))) if order != (0, 1, 2, 3)],
)
def test_any_other_order_is_refused(order) -> None:
    found = facts().directories
    assert E.evidence_root_problems(shaped(*(found[i] for i in order))) == NOT_CHAIN


@pytest.mark.parametrize("index", range(len(CHAIN)))
def test_a_missing_directory_fact_is_refused(index) -> None:
    found = facts().directories
    assert E.evidence_root_problems(shaped(*found[:index], *found[index + 1:])) == NOT_CHAIN


@pytest.mark.parametrize("index", range(len(CHAIN)))
@pytest.mark.parametrize(
    "other", [directory("/synthetic-secret-name"), directory(f"{SELECTED}/synthetic-set"), None]
)
def test_a_substituted_fact_of_the_right_count_is_refused(index, other) -> None:
    """``None`` stands for a repeat of a neighbour in place of the one it displaces."""
    found = list(facts().directories)
    found[index] = found[index - 1] if other is None else other
    assert E.evidence_root_problems(shaped(*found)) == NOT_CHAIN


@pytest.mark.parametrize(
    "extra", [directory("/var", ino=555), directory("/synthetic-secret-name")]
)
def test_an_extra_fact_is_refused_and_no_name_is_echoed(extra) -> None:
    assert E.evidence_root_problems(shaped(*facts().directories, extra)) == NOT_CHAIN


@pytest.mark.parametrize("directories", [(), facts().directories * 10_000, (None,) * 10_000])
def test_a_wrong_count_is_refused_before_any_element_is_examined(directories) -> None:
    assert E.evidence_root_problems(shaped(*directories)) == NOT_CHAIN


def test_the_shape_is_refused_before_any_semantic_judgment(monkeypatch) -> None:
    for name in ("_chain_problems", "_mount_problems"):
        monkeypatch.setattr(E, name, lambda *a: pytest.fail("judged"))
    bad = facts(changes={SELECTED: {"uid": 1000, "posix_acl": True}}, mounts=())
    for directories in (bad.directories[::-1], (*bad.directories, bad.directories[-1])):
        found = dataclasses.replace(bad, directories=directories)
        assert E.evidence_root_problems(found) == NOT_CHAIN


@pytest.mark.parametrize(
    "found",
    [
        None,
        object(),
        dataclasses.replace(facts(), parent_entries=()),  # a listing is not taken
        dataclasses.replace(facts(), directories=list(facts().directories)),
        dataclasses.replace(facts(), directories=(None, *facts().directories[1:])),
        facts(changes={SELECTED: {"mode": None}}),
        facts(changes={SELECTED: {"uid": False}}),
        facts(changes={SELECTED: {"gid": 0.0}}),
        facts(changes={SELECTED: {"dev": -1}}),
        dataclasses.replace(
            facts(),
            directories=(
                dataclasses.replace(directory("/"), path=None), *facts().directories[1:]
            ),
        ),
    ],
)
def test_malformed_facts_are_refused_whole_and_stay_blocked(found) -> None:
    assert E.evidence_root_problems(found) == ("evidence-root-facts-malformed", *BLOCKERS)


@pytest.mark.parametrize(
    ("mounts", "expected"),
    [
        (None, "mounts-unobserved"),
        ([], "mounts-malformed"),
        ((None,), "mounts-malformed"),
        ((), "mounts-incomplete"),
        ((mount(26, 25, "/var"),), "mounts-incomplete"),
        ((mount(), mount(25, 25, "/mnt")), "mounts-inconsistent"),
    ],
)
def test_an_absent_or_incomplete_table_is_a_problem(mounts, expected) -> None:
    found = dataclasses.replace(facts(), mounts=mounts)
    assert expected in problems(found)


@pytest.mark.parametrize(
    ("extra", "expected"),
    [
        # A second path to the root, to a directory above it, or to something in it.
        (mount(26, 25, "/mnt", root=SELECTED), "mount-alias:/mnt"),
        (mount(26, 25, "/mnt", root="/var/lib"), "mount-alias:/mnt"),
        (mount(26, 25, "/mnt", root="/"), "mount-alias:/mnt"),
        (mount(26, 25, "/mnt", root=f"{SELECTED}/synthetic-set"), "mount-alias:/mnt"),
        (mount(26, 25, "/mnt", root=f"{SELECTED}//deleted"), "mount-ambiguous:/mnt"),
        # Stacked or shadowed.
        (mount(26, 25, "/"), "mount-stacked:/"),
        (mount(26, 999, "/var/lib"), "mount-ambiguous:/var/lib"),
        # Idmapped, by either option list.
        (mount(26, 25, "/var", options=("rw", "idmapped")), "mount-idmapped:/var"),
        (mount(26, 25, "/var", super_options=("idmapped",)), "mount-idmapped:/var"),
        (mount(26, 25, "/var", fs_type="overlay"), "mount-type:/var"),
        (mount(26, 25, "/var", fs_type="nfs4"), "mount-type:/var"),
        # The table disagrees with the observed devices.
        (mount(26, 25, "/var", dev=OTHER_DEV), "mount-device:/var"),
    ],
)
def test_the_mount_table_is_judged_on_the_chain_and_subtree(extra, expected) -> None:
    assert expected in problems(facts(extra))


def test_an_observed_device_that_differs_from_the_table_is_a_problem() -> None:
    assert problems(facts(changes={SELECTED: {"dev": OTHER_DEV}})) == (
        f"mount-device:{SELECTED}",
    )


def test_two_mounts_stacked_on_an_ancestor_are_refused() -> None:
    found = facts(mount(26, 25, "/var"), mount(27, 26, "/var"))
    assert "mount-stacked:/var" in problems(found)


def test_a_filesystem_mounted_at_the_root_is_refused() -> None:
    """Of an accepted type, seen once, with agreeing devices: refused all the same."""
    found = facts(
        mount(26, 25, SELECTED, dev=OTHER_DEV, source="/dev/other"),
        changes={SELECTED: {"dev": OTHER_DEV}},
    )
    assert problems(found) == (f"mount:{SELECTED}",)


def test_a_filesystem_mounted_inside_the_root_is_refused() -> None:
    inside = f"{SELECTED}/synthetic-set"
    found = facts(mount(26, 25, inside, dev=OTHER_DEV, source="/dev/other"))
    assert problems(found) == (f"mount:{inside}",)


@pytest.mark.parametrize("other", [P.CANDIDATE_LAYOUT.keeper, "/var/lib/fb-rp11", "/tmp"])
def test_another_directory_bound_onto_the_root_is_refused(other) -> None:
    found = problems(facts(mount(26, 25, SELECTED, root=other)))
    assert set(found) == {"mount-alias:/", f"mount:{SELECTED}"}


def test_no_argument_selects_another_root_or_removes_a_blocker() -> None:
    assert list(inspect.signature(E.evidence_root_problems).parameters) == ["facts"]
    parameters = inspect.signature(E.observe_evidence_root).parameters
    assert list(parameters) == ["evidence_root", "mount_table"]
    for parameter in (*parameters.values(),
                      *inspect.signature(E.evidence_root_problems).parameters.values()):
        assert parameter.default is inspect.Parameter.empty
    moved = P.HostFacts(
        directories=tuple(
            dataclasses.replace(d, path=d.path.replace(SELECTED, "/var/lib/elsewhere"))
            for d in facts().directories
        ),
        mounts=(mount(),), parent_entries=None,
    )
    assert E.evidence_root_problems(moved) == NOT_CHAIN


# --- observation of synthetic trees ----------------------------------------------------


@dataclasses.dataclass
class World:
    above: Path
    root: Path
    table: Path

    def observe(self) -> P.HostFacts:
        return E.observe_evidence_root(evidence_root=str(self.root), mount_table=str(self.table))


ROOT_MOUNT = "25 1 8:1 / / rw,relatime shared:1 - ext4 /dev/sda1 rw\n"


@pytest.fixture
def world(tmp_path: Path) -> World:
    above = tmp_path / "above"
    made = World(above=above, root=above / "evidence", table=tmp_path / "mountinfo")
    for path in (above, made.root):
        path.mkdir()
        os.chmod(path, 0o755)
    os.chmod(made.root, 0o700)
    # A synthetic set that no observation may list, look up or read.
    inside = made.root / "synthetic-set"
    inside.mkdir()
    (inside / "marker.json").write_bytes(b"synthetic evidence\n")
    made.table.write_text(ROOT_MOUNT)
    for path in (made.root, above):
        os.utime(path, ns=(PAST, PAST))
    return made


def refused(world: World, reason: str, subject: str = "evidence-root") -> None:
    with pytest.raises(O.ObservationRefused) as caught:
        world.observe()
    assert (caught.value.reason, caught.value.subject) == (reason, subject)
    assert str(world.root) not in str(caught.value)


def test_the_facts_are_the_chain_as_lstat_shows_it(world: World) -> None:
    found = world.observe()
    assert tuple(d.path for d in found.directories) == P._chain(str(world.root))
    for item in found.directories:
        info = os.lstat(item.path)
        assert (item.mode, item.uid, item.gid, item.dev, item.ino) == (
            info.st_mode, info.st_uid, info.st_gid, info.st_dev, info.st_ino
        )
        assert item.posix_acl is False
    assert found.parent_entries is None
    assert [m.point for m in found.mounts] == ["/"]


def test_nothing_below_the_root_is_listed_examined_opened_or_read(
    world: World, monkeypatch
) -> None:
    opened: list[str] = []
    examined: list[str] = []
    read_from: set[int] = set()
    descriptors: dict[int, str] = {}
    real_open, real_stat, real_read = os.open, os.stat, os.read

    def spy_open(name, flags, *args, **kwargs):
        fd = real_open(name, flags, *args, **kwargs)
        opened.append(str(name))
        descriptors[fd] = str(name)
        return fd

    def spy_stat(name, *args, **kwargs):
        examined.append(str(name))
        return real_stat(name, *args, **kwargs)

    def spy_read(fd, size):
        read_from.add(fd)
        assert descriptors[fd] == str(world.table)
        return real_read(fd, size)

    def forbidden(*args, **kwargs):
        raise AssertionError("listing or content access")

    monkeypatch.setattr(os, "open", spy_open)
    monkeypatch.setattr(os, "stat", spy_stat)
    monkeypatch.setattr(os, "read", spy_read)
    for name in ("scandir", "listdir", "getxattr", "walk"):
        monkeypatch.setattr(os, name, forbidden)
    monkeypatch.setattr(builtins, "open", forbidden)
    world.observe()
    monkeypatch.undo()
    for seen in (opened, examined):
        assert seen
        assert not [n for n in seen if "synthetic-set" in n or "marker.json" in n]
    assert read_from


def test_the_table_is_read_first_and_last_around_the_directories(world: World, monkeypatch) -> None:
    order: list[str] = []
    for name in ("_read_mount_table", "_walk", "_recheck_directories"):
        real = getattr(E, name)

        def spy(*args, real=real, name=name):
            order.append(name)
            return real(*args)

        monkeypatch.setattr(E, name, spy)
    world.observe()
    # The second reading is the last observation (see the late-ordering tests).
    assert order == [
        "_read_mount_table", "_walk", "_recheck_directories", "_read_mount_table"
    ]


def test_every_directory_open_is_relative_and_no_follow(world: World, monkeypatch) -> None:
    calls: list[tuple[str, int, int | None]] = []
    real = os.open

    def spy(name, flags, *args, dir_fd=None):
        calls.append((str(name), flags, dir_fd))
        return real(name, flags, *args, dir_fd=dir_fd)

    monkeypatch.setattr(os, "open", spy)
    world.observe()
    directories = [c for c in calls if c[1] & os.O_DIRECTORY]
    assert len(directories) == len(P._chain(str(world.root)))
    assert directories[0][0] == "/" and directories[0][2] is None
    for name, flags, dir_fd in calls:
        assert flags & os.O_NOFOLLOW and flags & os.O_ACCMODE == os.O_RDONLY
    for name, _flags, dir_fd in directories[1:]:
        assert "/" not in name and dir_fd is not None


def test_observing_changes_nothing_and_leaves_no_descriptor(world: World) -> None:
    def snapshot() -> list:
        return [
            (str(p), os.lstat(p).st_mode, os.lstat(p).st_mtime_ns, os.lstat(p).st_ctime_ns)
            for p in (world.above, world.root, world.root / "synthetic-set", world.table)
        ]

    before, open_before = snapshot(), len(os.listdir("/proc/self/fd"))
    world.observe()
    assert snapshot() == before
    assert len(os.listdir("/proc/self/fd")) == open_before


def test_an_observed_temporary_tree_is_judged_as_what_it_is(world: World, monkeypatch) -> None:
    """The selected path is replaced by the temporary one for this test only. The
    tree belongs to the test user below a shared temporary directory, and the
    synthetic table does not describe its devices: all of that must show."""
    monkeypatch.setattr(E, "EVIDENCE_ROOT", str(world.root))
    found = E.evidence_root_problems(world.observe())
    assert found[-len(BLOCKERS):] == BLOCKERS
    if os.geteuid() != 0:
        assert f"owner:{world.root}" in found and f"owner:{world.above}" in found
    assert f"mount-device:{world.root}" in found or os.lstat(world.root).st_dev == os.makedev(8, 1)
    assert "evidence-root-facts-not-chain" not in found
    assert not [p for p in found if p.startswith(("alias:", "mode:"))]


@pytest.mark.parametrize("which", ["root", "above"])
def test_a_missing_directory_is_refused(world: World, which) -> None:
    gone = dataclasses.replace(world, root=world.above / "absent" / "evidence")
    if which == "root":
        gone = dataclasses.replace(world, root=world.above / "absent")
    refused(gone, "missing")


@pytest.mark.parametrize("which", ["root", "above"])
def test_a_symlink_is_refused_and_not_followed(world: World, which) -> None:
    target = world.root if which == "root" else world.above
    moved = target.with_name("moved")
    target.rename(moved)
    target.symlink_to(moved)
    refused(world, "symlink")


@pytest.mark.parametrize("which", ["root", "above"])
def test_something_else_where_a_directory_belongs_is_refused(world: World, which) -> None:
    if which == "root":
        plain = world.above / "plain"
    else:
        plain = world.above.with_name("plain")
    plain.write_bytes(b"synthetic\n")
    root = plain if which == "root" else plain / "evidence"
    refused(dataclasses.replace(world, root=root), "type")


@pytest.mark.skipif(os.geteuid() == 0, reason="root opens a mode 0 directory")
def test_a_root_that_cannot_be_opened_is_refused(world: World) -> None:
    os.chmod(world.root, 0)
    try:
        refused(world, "inaccessible")
    finally:
        os.chmod(world.root, 0o700)


@pytest.mark.parametrize("field", ["evidence_root", "mount_table"])
@pytest.mark.parametrize(
    ("path", "reason"),
    [
        (None, "request"), ("relative", "request"), ("/a/../b", "request"), ("/", "request"),
        ("/a/", "request"), ("/a\0b", "request"),
        ("/a" * (O.MAX_DEPTH + 1), "unbounded"), ("/" + "a" * O.MAX_PATH, "unbounded"),
    ],
)
def test_an_inexact_or_unbounded_path_is_refused_before_any_read(
    world: World, field, path, reason, monkeypatch
) -> None:
    values = {"evidence_root": str(world.root), "mount_table": str(world.table), field: path}
    monkeypatch.setattr(E, "_read_mount_table", lambda *a: pytest.fail("read"))
    monkeypatch.setattr(E, "_walk", lambda *a: pytest.fail("walked"))
    with pytest.raises(O.ObservationRefused) as caught:
        E.observe_evidence_root(**values)
    assert (caught.value.reason, caught.value.subject) == (reason, "request")


# --- ACLs ------------------------------------------------------------------------------


def fake_xattrs(monkeypatch, target: Path, answer) -> None:
    identity = (os.lstat(target).st_dev, os.lstat(target).st_ino)
    real = os.listxattr

    def listing(fd):
        info = os.fstat(fd)
        if (info.st_dev, info.st_ino) == identity:
            return answer()
        return real(fd)

    monkeypatch.setattr(os, "listxattr", listing)


@pytest.mark.parametrize("which", ["root", "above"])
@pytest.mark.parametrize("name", ["system.posix_acl_access", "system.posix_acl_default"])
def test_an_access_or_default_acl_is_reported(world: World, monkeypatch, which, name) -> None:
    target = getattr(world, which)
    fake_xattrs(monkeypatch, target, lambda: [name])
    found = {d.path: d.posix_acl for d in world.observe().directories}
    assert found[str(target)] is True
    assert sum(found.values()) == 1


@pytest.mark.parametrize("name", ["system.posix_acl_access", "system.posix_acl_default"])
def test_a_real_acl_on_the_temporary_root_is_reported(world: World, name) -> None:
    undefined = 0xFFFFFFFF
    entries = ((0x01, 7, undefined), (0x02, 4, os.getuid()), (0x04, 0, undefined),
               (0x10, 4, undefined), (0x20, 0, undefined))
    value = struct.pack("<I", 2) + b"".join(struct.pack("<HHI", *e) for e in entries)
    try:
        os.setxattr(world.root, name, value)
    except OSError:
        pytest.skip("this temporary filesystem accepts no POSIX ACL")
    found = {d.path: d.posix_acl for d in world.observe().directories}
    assert found[str(world.root)] is True


def test_unlistable_attributes_are_ambiguous_not_absent(world: World, monkeypatch) -> None:
    def fail():
        raise OSError(95, "synthetic")

    fake_xattrs(monkeypatch, world.root, fail)
    refused(world, "ambiguous")


@pytest.mark.parametrize("which", ["root", "above"])
@pytest.mark.parametrize("appears", [True, False])
def test_an_acl_that_changes_during_the_observation_is_refused(
    world: World, monkeypatch, which, appears
) -> None:
    answers = iter([[], ["system.posix_acl_access"]] if appears
                   else [["system.posix_acl_access"], []])
    fake_xattrs(monkeypatch, getattr(world, which), lambda: next(answers))
    refused(world, "changed")


# --- changes and races -----------------------------------------------------------------


def after_walk(monkeypatch, action) -> list[bool]:
    done: list[bool] = []
    real = E._walk

    def walking(*args):
        real(*args)
        action()
        done.append(True)

    monkeypatch.setattr(E, "_walk", walking)
    return done


def replace_directory(path: Path) -> None:
    mode = stat.S_IMODE(os.lstat(path).st_mode)
    path.rename(path.with_name("moved"))
    path.mkdir()
    os.chmod(path, mode)


def link_directory(path: Path) -> None:
    moved = path.with_name("moved")
    path.rename(moved)
    path.symlink_to(moved)


CHANGES = {
    "root-mode": lambda w: os.chmod(w.root, 0o755),
    "root-entry-added": lambda w: (w.root / "another-set").mkdir(),
    "root-entry-removed": lambda w: (w.root / "synthetic-set").rename(w.above / "taken"),
    "root-times": lambda w: os.utime(w.root, ns=(PAST + 1, PAST + 1)),
    "root-replaced": lambda w: replace_directory(w.root),
    "root-linked": lambda w: link_directory(w.root),
    "root-removed": lambda w: w.root.rename(w.above / "taken"),
    "above-mode": lambda w: os.chmod(w.above, 0o777),
    "above-replaced": lambda w: replace_directory(w.above),
    "above-linked": lambda w: link_directory(w.above),
}


@pytest.mark.parametrize("change", sorted(CHANGES))
def test_a_change_after_the_walk_is_refused(world: World, monkeypatch, change) -> None:
    done = after_walk(monkeypatch, lambda: CHANGES[change](world))
    refused(world, "changed")
    assert done


def test_an_unrelated_entry_beside_the_root_is_not_a_change(world: World, monkeypatch) -> None:
    done = after_walk(monkeypatch, lambda: (world.above / "unrelated").mkdir())
    world.observe()
    assert done


@pytest.mark.parametrize("swap", ["replaced", "linked", "removed"])
def test_a_swap_between_examination_and_open_is_not_followed(
    world: World, monkeypatch, swap
) -> None:
    done: list[bool] = []
    real = O._open

    def opening(dir_fd, name, flags, subject):
        if name == world.root.name and not done:
            done.append(True)
            if swap == "replaced":
                replace_directory(world.root)
            elif swap == "linked":
                link_directory(world.root)
            else:
                world.root.rename(world.above / "taken")
        return real(dir_fd, name, flags, subject)

    monkeypatch.setattr(O, "_open", opening)
    open_before = len(os.listdir("/proc/self/fd"))
    refused(world, "changed")
    assert done and len(os.listdir("/proc/self/fd")) == open_before


@pytest.mark.parametrize(
    "later",
    [
        ROOT_MOUNT + "26 25 8:2 / /mnt rw - ext4 /dev/sdb1 rw\n",
        ROOT_MOUNT.replace("rw,relatime", "rw,idmapped"),
        ROOT_MOUNT.replace("shared:1", "shared:2"),
        "",
    ],
)
def test_a_different_second_table_reading_is_refused(
    world: World, monkeypatch, later
) -> None:
    done = after_walk(monkeypatch, lambda: world.table.write_text(later))
    refused(world, "changed", "mount-table")
    assert done


@pytest.mark.parametrize("swap", ["removed", "linked", "replaced"])
def test_a_table_swapped_before_the_second_reading_is_refused(
    world: World, monkeypatch, swap
) -> None:
    def act() -> None:
        moved = world.table.with_name("old-table")
        world.table.rename(moved)
        if swap == "linked":
            world.table.symlink_to(moved)
        elif swap == "replaced":
            world.table.write_text(ROOT_MOUNT + "x\n")

    done = after_walk(monkeypatch, act)
    refused(world, "changed", "mount-table")
    assert done


# --- the second table reading is the last observation -----------------------------------

#: Every moment from the walk's end to the second reading. The reading follows all of
#: them: it is the last observation, immediately before the descriptors are closed.
LATE_PHASES = [
    "after-walk", "before-directory-recheck", "during-directory-recheck",
    "after-directory-recheck",
]


def at_phase(monkeypatch, phase: str, action) -> list[bool]:
    """Run ``action`` once, at one late moment of the observation."""
    done: list[bool] = []

    def run() -> None:
        action()
        done.append(True)

    if phase == "after-walk":
        real = E._walk

        def walking(*args):
            real(*args)
            run()

        monkeypatch.setattr(E, "_walk", walking)
        return done
    real_recheck, state = E._recheck_directories, {"inside": False, "acted": False}

    def rechecking(*args):
        if phase == "before-directory-recheck":
            run()
        state["inside"] = True
        try:
            result = real_recheck(*args)
        finally:
            state["inside"] = False
        if phase == "after-directory-recheck":
            run()
        return result

    monkeypatch.setattr(E, "_recheck_directories", rechecking)
    if phase == "during-directory-recheck":
        real_acl = O._posix_acl

        def examining(fd, subject):
            result = real_acl(fd, subject)
            if state["inside"] and not state["acted"]:
                state["acted"] = True
                run()
            return result

        monkeypatch.setattr(O, "_posix_acl", examining)
    return done


def add_mount(world: World, point: str) -> None:
    text = world.table.read_text()
    world.table.write_text(text + f"99 25 8:9 / {point} rw - ext4 /dev/x rw\n")


def rewrite_table(world: World, old: str, new: str) -> None:
    world.table.write_text(world.table.read_text().replace(old, new))


def replace_table(world: World) -> None:
    """A different regular file, with the same bytes, under the same name."""
    incoming = world.table.with_name("incoming")
    incoming.write_bytes(world.table.read_bytes())
    incoming.rename(world.table)


def remove_table(world: World) -> None:
    world.table.rename(world.table.with_name("old-table"))


def link_table(world: World) -> None:
    remove_table(world)
    world.table.symlink_to(world.table.with_name("old-table"))


def directory_for_table(world: World) -> None:
    world.table.unlink()
    world.table.mkdir()


#: What the table may become that the second reading refuses: other bytes (a mount at,
#: under and above each protected subject and elsewhere, among others), or a table that
#: cannot be read. A new file with the same bytes is neither; see the control below.
TABLE_CHANGES = {
    "mount-at-the-root": lambda w: add_mount(w, str(w.root)),
    "mount-under-the-root": lambda w: add_mount(w, f"{w.root}/new"),
    "mount-on-a-set-inside-the-root": lambda w: add_mount(w, f"{w.root}/synthetic-set"),
    "mount-on-the-ancestor": lambda w: add_mount(w, str(w.above)),
    "mount-elsewhere": lambda w: add_mount(w, "/mnt"),
    "idmapped": lambda w: rewrite_table(w, "rw,relatime", "rw,idmapped"),
    "propagation": lambda w: rewrite_table(w, "shared:1", "shared:2"),
    "empty": lambda w: w.table.write_text(""),
    "unparsable": lambda w: w.table.write_text("garbage\n"),
    "oversize": lambda w: w.table.write_bytes(b"x" * (O.MOUNT_TABLE_LIMIT + 1)),
    "removed": remove_table,
    "linked": link_table,
    "directory": directory_for_table,
}


@pytest.mark.parametrize("change", sorted(TABLE_CHANGES))
@pytest.mark.parametrize("phase", LATE_PHASES)
def test_a_mount_table_change_at_any_late_phase_is_refused(
    world: World, monkeypatch, phase, change
) -> None:
    """Whatever the second reading finds, or fails to read, is a change of the table,
    and nothing is returned. A mount at or under a protected subject is no exception."""
    done = at_phase(monkeypatch, phase, lambda: TABLE_CHANGES[change](world))
    before = len(os.listdir("/proc/self/fd"))
    refused(world, "changed", "mount-table")
    assert done and len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("phase", LATE_PHASES)
def test_an_unchanged_table_at_any_late_phase_is_accepted(
    world: World, monkeypatch, phase
) -> None:
    """The control: the same hooks, with nothing changed, observe the same facts."""
    expected = world.observe()
    done = at_phase(monkeypatch, phase, lambda: None)
    assert world.observe() == expected
    assert done


@pytest.mark.parametrize("phase", LATE_PHASES)
def test_a_same_bytes_new_table_file_between_the_readings_is_not_detected(
    world: World, monkeypatch, phase
) -> None:
    """A stated limit: the two readings are compared as bytes, and each binds the
    file's identity only within itself. Another object with the same bytes, put under
    the name after the first reading and before the second, observes the same facts."""
    expected = world.observe()
    before = world.table.stat().st_ino, world.table.read_bytes()
    done = at_phase(monkeypatch, phase, lambda: replace_table(world))
    assert world.observe() == expected
    assert done
    assert world.table.stat().st_ino != before[0]
    assert world.table.read_bytes() == before[1]


def test_the_second_table_reading_is_the_last_observation(world: World, monkeypatch) -> None:
    """After the second reading nothing is walked, rechecked, opened, read, examined,
    listed or attributed: the only things left are closing the descriptors and
    returning."""
    after: list[str] = []
    state = {"second": False}
    real_read, reads = E._read_mount_table, []

    def reading(path):
        reads.append(1)
        result = real_read(path)
        state["second"] = len(reads) == 2
        return result

    monkeypatch.setattr(E, "_read_mount_table", reading)
    for name in ("_walk", "_recheck_directories"):
        real = getattr(E, name)

        def spy(*args, real=real, name=name):
            if state["second"]:
                after.append(name)
            return real(*args)

        monkeypatch.setattr(E, name, spy)
    for name in (
        "stat", "lstat", "fstat", "open", "read", "pread", "listxattr", "getxattr", "scandir",
        "listdir", "readlink", "access", "statvfs", "fstatvfs", "walk",
    ):
        real_os = getattr(os, name)

        def spy_os(*args, real=real_os, name=name, **kwargs):
            if state["second"]:
                after.append(f"os.{name}")
            return real(*args, **kwargs)

        monkeypatch.setattr(os, name, spy_os)
    real_builtin_open = builtins.open

    def spy_builtin(*args, **kwargs):
        if state["second"]:
            after.append("open")
        return real_builtin_open(*args, **kwargs)

    monkeypatch.setattr(builtins, "open", spy_builtin)
    descriptors = len(os.listdir("/proc/self/fd"))
    world.observe()
    monkeypatch.undo()
    assert len(reads) == 2 and state["second"]
    assert after == []
    assert len(os.listdir("/proc/self/fd")) == descriptors


def test_a_second_reading_that_cannot_be_made_is_a_table_change_not_a_pass(
    world: World, monkeypatch
) -> None:
    """Fail closed: the second reading's own refusal (``missing`` here) is reported as
    ``changed`` on the table, and never as a pass or as its own reason."""
    done = at_phase(monkeypatch, "after-directory-recheck", world.table.unlink)
    with pytest.raises(O.ObservationRefused) as caught:
        world.observe()
    assert (caught.value.reason, caught.value.subject) == ("changed", "mount-table")
    assert done


def test_a_mount_after_the_second_reading_is_not_seen(world: World, monkeypatch) -> None:
    """A stated limit: nothing is examined after the last reading, so a mount made
    in the time left is in neither the table compared nor the facts returned."""
    calls: list[int] = []
    real = E._read_mount_table

    def reading(path):
        data = real(path)
        calls.append(1)
        if len(calls) == 2:
            add_mount(world, f"{world.root}/new")
        return data

    monkeypatch.setattr(E, "_read_mount_table", reading)
    found = world.observe()
    assert len(calls) == 2
    assert [m.point for m in found.mounts] == ["/"]


def test_a_directory_change_after_its_final_recheck_is_not_seen(
    world: World, monkeypatch
) -> None:
    """The other side of the same limit: the directories are last examined before the
    second reading, so a change made while the table is read goes unseen. That is the
    price of the table being last, and the module states it."""
    done = at_phase(monkeypatch, "after-directory-recheck", lambda: os.chmod(world.root, 0o755))
    found = world.observe()
    assert done
    assert stat.S_IMODE(found.directories[-1].mode) == 0o700


@pytest.mark.parametrize("change", sorted(CHANGES))
@pytest.mark.parametrize("phase", ["before-directory-recheck", "during-directory-recheck"])
def test_a_directory_change_before_or_during_the_final_recheck_is_still_refused(
    world: World, monkeypatch, phase, change
) -> None:
    """Putting the table reading after the recheck costs the recheck nothing."""
    done = at_phase(monkeypatch, phase, lambda: CHANGES[change](world))
    refused(world, "changed")
    assert done


@pytest.mark.parametrize(
    "text", ["", "garbage\n", ROOT_MOUNT.rstrip("\n"), "26 25 8:2 / /mnt rw - ext4 x rw\n"]
)
def test_an_unparsable_or_incomplete_table_is_refused_before_any_walk(
    world: World, monkeypatch, text
) -> None:
    world.table.write_text(text)
    monkeypatch.setattr(E, "_walk", lambda *a: pytest.fail("walked"))
    refused(world, "ambiguous", "mount-table")


def test_an_oversize_table_is_refused(world: World) -> None:
    world.table.write_bytes(b"x" * (O.MOUNT_TABLE_LIMIT + 1))
    refused(world, "unbounded", "mount-table")


# --- containment -----------------------------------------------------------------------


def test_the_module_reads_no_content_writes_nothing_and_has_one_unwired_importer() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {
        "__future__", "stat", "rp11_issuance_observer", "rp11_issuance_policy",
        "rp11_marker_storage_policy",
    }
    imported = {
        a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names
    }
    # Neither the observer's file and listing readers nor any storage judgement.
    assert not imported & {
        "_read_file", "_read_bounded", "_collect_files", "_list_parent", "_read_entry",
        "_list_bundle", "observe_issuance", "pre_publication_problems",
        "retained_activation_problems", "disposal_problems", "EvidenceFile",
    }
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    # ``os`` is not imported, so every read and write goes through the three
    # observer helpers named above.
    assert not (names | attributes) & {
        "os", "open", "exec", "eval", "__import__", "environ", "read", "read_bytes",
        "read_text", "scandir", "listdir", "getxattr", "write", "mkdir", "rename", "unlink",
        "chmod", "chown", "flock", "geteuid", "now", "utcnow", "run_pass_a",
    }
    public = [
        n.name for n in tree.body
        if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")
    ]
    assert public == ["observe_evidence_root", "evidence_root_problems"]
    for relative in ("infra", "tools", "application", "adapters", "domain", "ext", "models",
                     "helpers", "connectors", "main.py", "config.py"):
        target = ROOT / relative
        for path in [target] if target.is_file() else target.rglob("*.py"):
            # Its importers are the evidence set observer and the held-lock
            # orchestrator, which nothing imports (``test_rp11_evidence_set.py``,
            # ``test_rp11_evidence_publication.py``).
            importers = (
                ROOT / "tools/rp11_evidence_set.py", ROOT / "tools/rp11_evidence_publication.py",
            )
            if path in (MODULE, *importers) or "__pycache__" in path.parts:
                continue
            # Docstrings may name it; no import or other string may.
            source = ast.parse(path.read_text(encoding="utf-8"))
            documented = {
                id(node.body[0].value) for node in ast.walk(source)
                if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                                     ast.AsyncFunctionDef))
                and node.body and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
            }
            for node in ast.walk(source):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    assert "rp11_evidence_root" not in ast.dump(node), path
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    assert id(node) in documented or "rp11_evidence_root" not in node.value, path


def test_the_pinned_record_protects_the_evidence_root_and_that_clears_nothing() -> None:
    raw = (ROOT / R.TRUST_MODEL_PATH).read_bytes()
    assert R.TRUST_MODEL_VERSION == "rp11-mount-residual-trust-model/10"
    assert hashlib.sha256(raw).hexdigest() == R.TRUST_MODEL_SHA256
    protected = " ".join(raw.decode("utf-8").split("\n## 2. ")[1].split("\n## 3. ")[0].split())
    assert f"activation evidence root `{SELECTED}` and its chain" in protected
    assert "each set directory and each of its files" in protected
    # Named as protected, and still neither evidenced nor observed on any real host.
    assert "no finding, acceptance or limitation of §4 covers them" in protected
    assert "it observes no set directory and no set file" not in protected
    assert "It reads no file content, looks up no other set and has observed no real host." in (
        protected.replace("**", "")
    )
    assert SELECTED not in M.SUBJECTS
    assert not [s for s in M.SUBJECTS if P._under(SELECTED, s) or P._under(s, SELECTED)]
    # The best facts there are still leave every blocker.
    assert E.evidence_root_problems(facts()) == BLOCKERS
    assert "evidence-root-mount-protection-missing" not in E.BLOCKERS
    assert P.HOST_UNATTESTED == ("mount-residual-host-unattested",)
