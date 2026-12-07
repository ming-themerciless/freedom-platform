"""The selected evidence set observer, its judgement, its content load and the
pre-publication semantic review of one loaded set.

Synthetic trees under ``tmp_path`` and invented facts only. An autouse fixture
points the module's mount table at an absent path, and the table is read before
anything is opened, so no test can reach the real table or the selected
``/var/lib/fb-rp11-activation-evidence`` unless it first selects a temporary
tree. ACL presence is injected, except where a real ACL attribute is set on a
temporary object. **No file is evidence, approval or grant.**"""

from __future__ import annotations

import ast
import builtins
import dataclasses
import hashlib
import fcntl
import inspect
import io
import mmap
import os
import socket
import stat
import struct
from pathlib import Path

import pytest

from tests import test_rp11_marker_storage_policy as V
from tools import rp11_evidence_root as E
from tools import rp11_evidence_set as H
from tools import rp11_issuance_observer as O
from tools import rp11_issuance_policy as P
from tools import rp11_marker_storage_policy as S
from tools import rp11_residual_acceptance as R

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_evidence_set.py"
SELECTED = "/var/lib/fb-rp11-activation-evidence"
ACTIVATION = "rp11-act-20261204T120000Z-0123abcd"
ATTEMPT = "0123456789abcdef0123456789abcdef"
OTHER_ATTEMPT = "f" * 32
SET_NAME = f"{ACTIVATION}.{ATTEMPT}"
SET_PATH = f"{SELECTED}/{SET_NAME}"
IDS = dict(activation_id=ACTIVATION, attempt_id=ATTEMPT)
CHAIN = ("/", "/var", "/var/lib", SELECTED)
NAMES = tuple(sorted((
    "candidate.json", "marker.json", "activation-facts.json", "pre-issue-attestation.json",
    *(f"evidence-tm-{n}.bin" for n in range(1, 9)),
    "mount-table.json", "mount-snapshot.json", "mount-acceptance.json", "core-manifest.json",
    "owner-approval.json",
)))
BLOCKERS = (
    "evidence-root-mount-residual-unevidenced",
    "evidence-set-write-once-history-unproven",
    "evidence-set-authorship-unauthenticated",
    "evidence-set-content-unverified",
    "evidence-set-retention-unproven",
    "evidence-set-confirmation-uncovered",
    "evidence-other-sets-unobserved",
    "mount-residual-host-unattested",
)
UNOBSERVED = "evidence-set-objects-unobserved"
DEV = 0x801
OTHER_DEV = 0x802
#: An old instant, so that any later change moves a modification time.
PAST = 1_000_000_000_000_000_000
CONTENT = b"synthetic secret content, never to be read\n"


@pytest.fixture(autouse=True)
def no_descriptor_is_left():
    before = len(os.listdir("/proc/self/fd"))
    yield
    assert len(os.listdir("/proc/self/fd")) == before


@pytest.fixture(autouse=True)
def no_real_table(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(H, "MOUNT_TABLE", str(tmp_path / "no-mount-table"))


# --- invented facts at the selected paths ----------------------------------------------


def directory(path: str, **changes) -> P.DirectoryFacts:
    protected = path in (SELECTED, SET_PATH)
    values = dict(
        path=path, mode=stat.S_IFDIR | (0o700 if protected else 0o755), uid=0, gid=0,
        dev=DEV, ino=100 + (*CHAIN, SET_PATH).index(path), posix_acl=False,
    )
    return P.DirectoryFacts(**{**values, **changes})


def entry(name: str, **changes) -> H.SetEntryFacts:
    values = dict(
        name=name, mode=stat.S_IFREG | 0o400, uid=0, gid=0, dev=DEV,
        ino=200 + NAMES.index(name) if name in NAMES else 900, nlink=1, size=1,
        posix_acl=False,
    )
    return H.SetEntryFacts(**{**values, **changes})


def mount(mount_id: int = 25, parent_id: int = 1, point: str = "/", **changes) -> P.MountFacts:
    values = dict(
        mount_id=mount_id, parent_id=parent_id, dev=DEV, root="/", point=point,
        options=("rw",), optional=(), fs_type="ext4", source="/dev/synthetic",
        super_options=("rw",),
    )
    return P.MountFacts(**{**values, **changes})


def facts(
    *extra: P.MountFacts, chain: dict | None = None, own: dict | None = None,
    files: dict | None = None,
) -> H.EvidenceSetFacts:
    chain, files = chain or {}, files or {}
    return H.EvidenceSetFacts(
        root=P.HostFacts(
            directories=tuple(directory(path, **chain.get(path, {})) for path in CHAIN),
            mounts=(mount(), *extra), parent_entries=None,
        ),
        directory=directory(SET_PATH, **(own or {})),
        entries=tuple(entry(name, **files.get(name, {})) for name in NAMES),
    )


def judged(found) -> tuple[str, ...]:
    return H.evidence_set_problems(found, **IDS)


def problems(found) -> tuple[str, ...]:
    """Everything before the retained blockers, which must end every failure."""
    result = judged(found)
    tail = (UNOBSERVED, *BLOCKERS)
    assert result[-len(tail):] == tail and len(result) > len(tail)
    return result[:-len(tail)]


def refusal(code: str) -> tuple[str, ...]:
    return (code, UNOBSERVED, *BLOCKERS)


# --- the selection and the blockers ----------------------------------------------------


def test_the_selected_values_are_the_policys() -> None:
    assert S.EVIDENCE_ROOT == H.EVIDENCE_ROOT == SELECTED
    assert H.MOUNT_TABLE != SELECTED and H.SET_FILES is S.SET_FILES
    assert tuple(sorted(S.SET_FILES)) == NAMES == H._NAMES and len(NAMES) == 17
    assert all(cap > 0 for cap in S.SET_FILES.values())
    assert S.set_name(ACTIVATION, ATTEMPT) == SET_NAME and H.set_name is S.set_name
    assert (S.OWNER_UID, S.OWNER_GID) == (0, 0)
    assert (S.EVIDENCE_DIRECTORY_MODE, S.EVIDENCE_FILE_MODE) == (0o700, 0o400)


def test_the_fixed_mount_table_is_the_processes_own() -> None:
    """Read from the source: the autouse fixture replaces the attribute."""
    assert 'MOUNT_TABLE = "/proc/self/mountinfo"\n' in MODULE.read_text(encoding="utf-8")


def test_clean_facts_leave_exactly_the_blockers() -> None:
    assert H.BLOCKERS == BLOCKERS and H.SET_UNOBSERVED == UNOBSERVED
    assert judged(facts()) == BLOCKERS
    assert BLOCKERS and UNOBSERVED not in BLOCKERS
    assert P.HOST_UNATTESTED[0] in BLOCKERS


def test_the_transition_replaces_one_root_blocker_and_keeps_the_rest() -> None:
    assert UNOBSERVED in E.BLOCKERS
    assert set(E.BLOCKERS) - {UNOBSERVED} <= set(BLOCKERS)
    # The root-only path is not relaxed: the same clean root facts, judged alone.
    assert E.evidence_root_problems(facts().root) == E.BLOCKERS == (
        "evidence-root-mount-residual-unevidenced", UNOBSERVED,
        "mount-residual-host-unattested",
    )


def test_no_argument_selects_a_path_or_removes_a_blocker() -> None:
    observer = inspect.signature(H.observe_evidence_set).parameters
    assert list(observer) == ["activation_id", "attempt_id"]
    judge = inspect.signature(H.evidence_set_problems).parameters
    assert list(judge) == ["facts", "activation_id", "attempt_id"]
    for parameter in (*observer.values(), *list(judge.values())[1:]):
        assert parameter.kind is inspect.Parameter.KEYWORD_ONLY
    for parameter in (*observer.values(), *judge.values()):
        assert parameter.default is inspect.Parameter.empty
    for cls in (H.SetEntryFacts, H.EvidenceSetFacts):
        for field in dataclasses.fields(cls):
            assert field.default is dataclasses.MISSING
    assert not {"sha256", "raw", "content", "data"} & {
        f.name for f in dataclasses.fields(H.SetEntryFacts)
    }


# --- the identifiers -------------------------------------------------------------------


class Text(str):
    pass


BAD_IDS = [
    ("activation_id", value) for value in (
        None, "", "rp11-act", f"../{ACTIVATION}", f"{ACTIVATION}/x", f"{ACTIVATION}\n",
        f"{ACTIVATION}\0", ACTIVATION.upper(), f"{ACTIVATION}.{ATTEMPT}", "a" * 1_000_000,
        Text(ACTIVATION), ACTIVATION.encode(),
    )
] + [
    ("attempt_id", value) for value in (
        None, "", "..", ATTEMPT[:-1], f"{ATTEMPT}0", ATTEMPT.upper(), f"{ATTEMPT}/..",
        f"{ATTEMPT}\n", "*" * 32, "0" * 1_000_000, Text(ATTEMPT), 0,
    )
]


@pytest.mark.parametrize(("field", "value"), BAD_IDS)
def test_an_inexact_identifier_is_refused_by_both(field, value, monkeypatch) -> None:
    ids = {**IDS, field: value}
    assert H.evidence_set_problems(facts(), **ids) == refusal("evidence-set-request")
    for name in ("_read_mount_table", "_walk"):
        monkeypatch.setattr(H, name, lambda *a: pytest.fail("read"))
    with pytest.raises(O.ObservationRefused) as caught:
        H.observe_evidence_set(**ids)
    assert (caught.value.reason, caught.value.subject) == ("request", "request")


@pytest.mark.parametrize("field", ["activation_id", "attempt_id"])
def test_facts_of_another_set_are_not_the_selected_one(field) -> None:
    other = {"activation_id": ACTIVATION[:-1] + "e", "attempt_id": OTHER_ATTEMPT}
    ids = {**IDS, field: other[field]}
    assert H.evidence_set_problems(facts(), **ids) == refusal("evidence-set-facts-not-selected")


# --- malformed facts -------------------------------------------------------------------


@pytest.mark.parametrize(
    "found",
    [
        None,
        object(),
        facts().root,
        dataclasses.replace(facts(), root=None),
        dataclasses.replace(facts(), directory=None),
        dataclasses.replace(facts(), directory=entry("marker.json")),
        dataclasses.replace(facts(), entries=None),
        dataclasses.replace(facts(), entries=list(facts().entries)),
        dataclasses.replace(facts(), entries=(None, *facts().entries[1:])),
        dataclasses.replace(facts(), entries=(directory(SET_PATH), *facts().entries[1:])),
        dataclasses.replace(
            facts(), directory=dataclasses.replace(directory(SET_PATH), path=None)
        ),
        dataclasses.replace(
            facts(), directory=dataclasses.replace(directory(SET_PATH), path=Text(SET_PATH))
        ),
    ],
)
def test_malformed_facts_are_refused_whole(found) -> None:
    assert judged(found) == refusal("evidence-set-facts-malformed")


@pytest.mark.parametrize("field", ["mode", "uid", "gid", "dev", "ino"])
@pytest.mark.parametrize("value", [None, -1, False, 0.0, "0"])
def test_an_inexact_directory_field_is_refused(field, value) -> None:
    assert judged(facts(own={field: value})) == refusal("evidence-set-facts-malformed")


@pytest.mark.parametrize("field", ["mode", "uid", "gid", "dev", "ino", "nlink", "size"])
@pytest.mark.parametrize("value", [None, -1, True, 1.0, "1"])
def test_an_inexact_entry_field_is_refused(field, value) -> None:
    found = facts(files={"marker.json": {field: value}})
    assert judged(found) == refusal("evidence-set-facts-malformed")


@pytest.mark.parametrize("name", [None, b"marker.json", Text("marker.json")])
def test_an_inexact_entry_name_is_refused(name) -> None:
    found = list(facts().entries)
    found[NAMES.index("marker.json")] = dataclasses.replace(entry("marker.json"), name=name)
    assert judged(dataclasses.replace(facts(), entries=tuple(found))) == (
        refusal("evidence-set-facts-malformed")
    )


def listed(*entries) -> H.EvidenceSetFacts:
    return dataclasses.replace(facts(), entries=entries)


NOT_LISTING = refusal("evidence-set-facts-not-listing")


@pytest.mark.parametrize("index", range(len(NAMES)))
def test_a_missing_or_repeated_entry_fact_is_refused(index) -> None:
    found = facts().entries
    assert judged(listed(*found[:index], *found[index + 1:])) == NOT_LISTING
    assert judged(listed(*found, found[index])) == NOT_LISTING
    # The right count with one name twice.
    repeated = list(found)
    repeated[index] = found[index - 1]
    assert judged(listed(*repeated)) == NOT_LISTING


@pytest.mark.parametrize(
    "name",
    [
        "synthetic-secret-name", ".marker.json", "marker.json.tmp", "MARKER.JSON",
        "marker.json ", "../marker.json", "evidence-tm-9.bin", "",
    ],
)
def test_an_unknown_name_is_refused_and_not_echoed(name) -> None:
    found = facts().entries
    for entries in ((entry(name), *found[1:]), (*found, entry(name))):
        result = judged(listed(*entries))
        assert result == NOT_LISTING
        assert not name or not [code for code in result if name in code]


@pytest.mark.parametrize(
    "order",
    [
        tuple(reversed(range(17))),
        (1, 0, *range(2, 17)),
        (*range(1, 17), 0),
        (*range(15), 16, 15),
    ],
)
def test_a_reordered_listing_is_refused(order) -> None:
    found = facts().entries
    assert judged(listed(*(found[i] for i in order))) == NOT_LISTING


@pytest.mark.parametrize("entries", [(), facts().entries * 10_000, (None,) * 100_000])
def test_a_wrong_count_is_refused_before_any_element_is_examined(entries, monkeypatch) -> None:
    monkeypatch.setattr(H, "_object_problems", lambda *a: pytest.fail("judged"))
    assert judged(listed(*entries)) == NOT_LISTING


@pytest.mark.parametrize(
    "path", ["/synthetic-secret-name", SELECTED, f"{SET_PATH}/x", f"{SELECTED}/{ACTIVATION}",
             f"{SET_PATH}.tmp", f"{SELECTED}/.{SET_NAME}", f"/tmp/{SET_NAME}"]
)
def test_a_directory_fact_elsewhere_is_refused_and_not_echoed(path) -> None:
    moved = dataclasses.replace(directory(SET_PATH), path=path)
    found = dataclasses.replace(facts(), directory=moved)
    assert judged(found) == refusal("evidence-set-facts-not-selected")


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"parent_entries": ()}, "evidence-root-facts-malformed"),
        ({"directories": None}, "evidence-root-facts-malformed"),
        ({"directories": ()}, "evidence-root-facts-not-chain"),
        ({"directories": facts().root.directories[::-1]}, "evidence-root-facts-not-chain"),
        (
            {"directories": (*facts().root.directories, directory(SET_PATH))},
            "evidence-root-facts-not-chain",
        ),
    ],
)
def test_unjudgeable_root_facts_leave_the_set_unjudged(change, code, monkeypatch) -> None:
    monkeypatch.setattr(H, "_object_problems", lambda *a: pytest.fail("judged"))
    found = facts(own={"uid": 1000})
    found = dataclasses.replace(found, root=dataclasses.replace(found.root, **change))
    assert judged(found) == refusal(code)


def test_an_oversize_table_is_refused_before_any_judgement(monkeypatch) -> None:
    monkeypatch.setattr(H, "evidence_root_problems", lambda *a: pytest.fail("judged"))
    mounts = (mount(),) * (S.MAX_TABLE_MOUNTS + 1)
    found = dataclasses.replace(
        facts(), root=dataclasses.replace(facts().root, mounts=mounts)
    )
    assert judged(found) == refusal("evidence-set-facts-unbounded")


@pytest.mark.parametrize(
    "changes",
    [
        {"root": "/" + "a" * O.MOUNT_TABLE_LIMIT},
        {"point": "/a" * O.MOUNT_TABLE_LIMIT},
        {"fs_type": "a" * O.MOUNT_TABLE_LIMIT},
        {"source": "a" * O.MOUNT_TABLE_LIMIT},
        {"options": ("rw",) * O.MOUNT_TABLE_LIMIT},
        {"optional": ("",) * (O.MOUNT_TABLE_LIMIT + 1)},
        {"super_options": ("a" * O.MOUNT_TABLE_LIMIT,)},
    ],
    ids=["root", "point", "fs-type", "source", "options", "optional", "super-options"],
)
def test_oversize_mount_text_is_refused_before_any_judgement(changes, monkeypatch) -> None:
    monkeypatch.setattr(H, "evidence_root_problems", lambda *a: pytest.fail("judged"))
    found = facts(mount(26, 25, **{"point": "/mnt", **changes}))
    assert judged(found) == refusal("evidence-set-facts-unbounded")


def test_mount_text_spread_over_many_mounts_is_bounded_in_total() -> None:
    each = O.MOUNT_TABLE_LIMIT // 100
    extra = tuple(mount(26 + n, 25, f"/mnt/{n}", source="a" * each) for n in range(101))
    assert judged(facts(*extra)) == refusal("evidence-set-facts-unbounded")


def test_a_table_at_the_cap_is_judged() -> None:
    extra = tuple(
        mount(1_000 + n, 25, f"/mnt/{n}", dev=OTHER_DEV, root=f"/{n}", source="/dev/other")
        for n in range(S.MAX_TABLE_MOUNTS - 1)
    )
    assert judged(facts(*extra)) == BLOCKERS


@pytest.mark.parametrize(
    ("mounts", "code"),
    [(None, "mounts-unobserved"), ([mount()], "mounts-malformed"), ((), "mounts-incomplete")],
)
def test_an_absent_table_is_a_problem(mounts, code) -> None:
    found = dataclasses.replace(facts(), root=dataclasses.replace(facts().root, mounts=mounts))
    assert problems(found) == (code,)


# --- the judgement ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("changes", "codes"),
    [
        ({"uid": 1000}, ["owner"]),
        ({"gid": 1000}, ["owner"]),
        ({"mode": stat.S_IFDIR | 0o755}, ["mode"]),
        ({"mode": stat.S_IFDIR | 0o750}, ["mode"]),
        ({"mode": stat.S_IFDIR | 0o500}, ["mode"]),
        ({"mode": stat.S_IFDIR | 0o1700}, ["mode"]),
        ({"mode": stat.S_IFDIR | 0o2700}, ["mode"]),
        ({"mode": stat.S_IFDIR | 0o4700}, ["mode"]),
        ({"mode": stat.S_IFLNK | 0o700}, ["type"]),
        ({"mode": stat.S_IFREG | 0o700}, ["type"]),
        ({"posix_acl": True}, ["acl"]),
        ({"posix_acl": None}, ["acl"]),
        ({"posix_acl": 0}, ["acl"]),
        ({"ino": 103}, ["alias"]),  # the root
        ({"ino": 100}, ["alias"]),  # "/"
    ],
)
def test_the_set_directory_must_be_exactly_root_root_0700_without_acl(changes, codes) -> None:
    assert problems(facts(own=changes)) == tuple(f"evidence-set-directory-{c}" for c in codes)


def test_a_set_directory_on_another_device_is_a_problem() -> None:
    found = problems(facts(own={"dev": OTHER_DEV}))
    assert found[0] == "evidence-set-directory-device"
    assert set(found[1:]) == {f"evidence-set-file-device:{name}" for name in NAMES}


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"uid": 1000}, "owner"),
        ({"gid": 1000}, "owner"),
        ({"mode": stat.S_IFREG | 0o600}, "mode"),
        ({"mode": stat.S_IFREG | 0o440}, "mode"),
        ({"mode": stat.S_IFREG | 0o444}, "mode"),
        ({"mode": stat.S_IFREG}, "mode"),
        ({"mode": stat.S_IFREG | 0o4400}, "mode"),
        ({"mode": stat.S_IFREG | 0o2400}, "mode"),
        ({"mode": stat.S_IFREG | 0o1400}, "mode"),
        ({"mode": stat.S_IFLNK | 0o400}, "type"),
        ({"mode": stat.S_IFDIR | 0o400}, "type"),
        ({"mode": stat.S_IFIFO | 0o400}, "type"),
        ({"mode": stat.S_IFSOCK | 0o400}, "type"),
        ({"mode": stat.S_IFCHR | 0o400}, "type"),
        ({"mode": stat.S_IFBLK | 0o400}, "type"),
        ({"nlink": 0}, "links"),
        ({"nlink": 2}, "links"),
        ({"size": 0}, "size"),
        ({"posix_acl": True}, "acl"),
        ({"posix_acl": None}, "acl"),
        ({"posix_acl": 0}, "acl"),
        ({"dev": OTHER_DEV}, "device"),
        ({"ino": 104}, "alias"),  # the set directory
        ({"ino": 103}, "alias"),  # the root
    ],
)
def test_each_file_must_be_exactly_as_selected(name, changes, code) -> None:
    assert problems(facts(files={name: changes})) == (f"evidence-set-file-{code}:{name}",)


@pytest.mark.parametrize("name", NAMES)
def test_the_size_bounds_are_each_files_own_cap(name) -> None:
    cap = S.SET_FILES[name]
    for size in (1, cap):
        assert judged(facts(files={name: {"size": size}})) == BLOCKERS
    for size in (cap + 1, 1 << 80):
        assert problems(facts(files={name: {"size": size}})) == (
            f"evidence-set-file-size:{name}",
        )


@pytest.mark.parametrize("first", NAMES[:-1])
def test_one_inode_under_two_expected_names_is_an_alias(first) -> None:
    second = NAMES[NAMES.index(first) + 1]
    found = facts(files={second: {"ino": 200 + NAMES.index(first)}})
    assert problems(found) == (f"evidence-set-file-alias:{second}",)


def test_every_problem_is_reported_and_none_replaces_a_blocker() -> None:
    found = facts(
        chain={SELECTED: {"mode": stat.S_IFDIR | 0o755}}, own={"uid": 1000},
        files={"marker.json": {"nlink": 2, "posix_acl": True}},
    )
    assert problems(found) == (
        f"mode:{SELECTED}", "evidence-set-directory-owner",
        "evidence-set-file-acl:marker.json", "evidence-set-file-links:marker.json",
    )


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"uid": 1000}, "owner"), ({"gid": 1}, "owner"), ({"posix_acl": True}, "acl"),
        ({"mode": stat.S_IFDIR | 0o711}, "mode"),
    ],
)
def test_the_root_judgement_is_applied_unchanged(changes, code) -> None:
    assert problems(facts(chain={SELECTED: changes})) == (f"{code}:{SELECTED}",)


@pytest.mark.parametrize("point", [SET_PATH, f"{SET_PATH}/marker.json", f"{SELECTED}/other"])
def test_any_mount_at_or_inside_the_root_is_refused(point) -> None:
    parent = mount(26, 25, point, root="/elsewhere", source="/dev/synthetic")
    assert f"mount:{point}" in problems(facts(parent))


def test_a_second_path_to_the_set_is_refused() -> None:
    assert "mount-alias:/mnt" in problems(facts(mount(26, 25, "/mnt", root=SET_PATH)))


# --- observation of synthetic trees ----------------------------------------------------


def table_for(path: Path) -> str:
    """A synthetic table whose devices are the ones the tree really has."""
    lines: list[str] = []
    ids: dict[str, int] = {}
    above = None
    for step in P._chain(str(path)):
        dev = os.lstat(step).st_dev
        if dev != above:
            parent = 1 if above is None else list(ids.values())[-1]
            ids[step] = 25 + len(ids)
            lines.append(
                f"{ids[step]} {parent} {os.major(dev)}:{os.minor(dev)} / {step} rw "
                f"- ext4 /dev/synthetic{len(ids)} rw\n"
            )
        above = dev
    return "".join(lines)


@dataclasses.dataclass
class World:
    above: Path
    root: Path
    directory: Path
    table: Path

    def observe(self, **ids) -> H.EvidenceSetFacts:
        return H.observe_evidence_set(**{**IDS, **ids})


def seal(path: Path, mode: int = 0o400) -> None:
    os.chmod(path, mode)
    os.utime(path, ns=(PAST, PAST), follow_symlinks=False)


@pytest.fixture
def world(tmp_path: Path, monkeypatch, no_real_table) -> World:
    above = tmp_path / "above"
    root = above / "evidence"
    made = World(above=above, root=root, directory=root / SET_NAME, table=tmp_path / "mountinfo")
    for path in (above, root, made.directory):
        path.mkdir()
    for name in NAMES:
        (made.directory / name).write_bytes(CONTENT)
        seal(made.directory / name)
    made.table.write_text(table_for(made.directory))
    seal(made.directory, 0o700)
    seal(root, 0o700)
    seal(above, 0o755)
    monkeypatch.setattr(H, "EVIDENCE_ROOT", str(root))
    monkeypatch.setattr(E, "EVIDENCE_ROOT", str(root))
    monkeypatch.setattr(H, "MOUNT_TABLE", str(made.table))
    return made


def accept_this_user(world: World, monkeypatch) -> None:
    """For this test only, the selected owner is the test user and the temporary
    tree's ancestors are accepted as they are. Nothing else is relaxed."""
    info = os.lstat(world.directory)
    chain = P._chain(str(world.root))
    for module in (E, H):
        monkeypatch.setattr(module, "OWNER_UID", info.st_uid)
        monkeypatch.setattr(module, "OWNER_GID", info.st_gid)
    monkeypatch.setattr(E, "ANCESTOR_UIDS", frozenset(os.lstat(p).st_uid for p in chain))
    monkeypatch.setattr(E, "STICKY_ANCESTORS", frozenset(chain))


def changed(world: World, name: str, mode: int = 0o700):
    """Make the set directory writable to the unprivileged test user, then restore
    its mode. The times and, for the observer, the change time stay moved."""

    class Open:
        def __enter__(self):
            os.chmod(world.directory, 0o700)
            return world.directory / name

        def __exit__(self, *exc):
            os.chmod(world.directory, mode)

    return Open()


def refused(world: World, reason: str, subject: str, **ids) -> O.ObservationRefused:
    open_before = len(os.listdir("/proc/self/fd"))
    with pytest.raises(O.ObservationRefused) as caught:
        world.observe(**ids)
    assert (caught.value.reason, caught.value.subject) == (reason, subject)
    assert str(world.root) not in str(caught.value) and ACTIVATION not in str(caught.value)
    assert len(os.listdir("/proc/self/fd")) == open_before
    return caught.value


def test_without_a_selected_tree_nothing_is_opened(monkeypatch) -> None:
    monkeypatch.setattr(H, "_walk", lambda *a: pytest.fail("walked"))
    with pytest.raises(O.ObservationRefused) as caught:
        H.observe_evidence_set(**IDS)
    assert (caught.value.reason, caught.value.subject) == ("missing", "mount-table")


def test_the_facts_are_what_lstat_shows(world: World) -> None:
    found = world.observe()
    assert tuple(d.path for d in found.root.directories) == P._chain(str(world.root))
    assert found.root.parent_entries is None
    assert found.directory.path == str(world.directory)
    for item in (*found.root.directories, found.directory):
        info = os.lstat(item.path)
        assert (item.mode, item.uid, item.gid, item.dev, item.ino, item.posix_acl) == (
            info.st_mode, info.st_uid, info.st_gid, info.st_dev, info.st_ino, False
        )
    assert tuple(one.name for one in found.entries) == NAMES
    for one in found.entries:
        info = os.lstat(world.directory / one.name)
        assert dataclasses.astuple(one)[1:] == (
            info.st_mode, info.st_uid, info.st_gid, info.st_dev, info.st_ino, 1,
            len(CONTENT), False,
        )


def test_an_observed_exact_set_leaves_only_the_blockers(world: World, monkeypatch) -> None:
    accept_this_user(world, monkeypatch)
    assert judged(world.observe()) == BLOCKERS


@pytest.mark.skipif(os.geteuid() == 0, reason="the tree would belong to root")
def test_a_temporary_tree_is_judged_as_what_it_is(world: World) -> None:
    found = problems(world.observe())
    assert "evidence-set-directory-owner" in found
    assert {f"evidence-set-file-owner:{name}" for name in NAMES} <= set(found)
    assert not [p for p in found if "-mode" in p or "-size" in p or p.startswith(
        "evidence-set-facts"
    )]


def test_the_kernels_listing_order_does_not_matter(world: World, monkeypatch) -> None:
    expected = world.observe()
    real = os.scandir

    class Reversed:
        def __init__(self, fd):
            with real(fd) as entries:
                self.items = sorted(entries, key=lambda e: e.name, reverse=True)

        def __enter__(self):
            return iter(self.items)

        def __exit__(self, *exc):
            return None

    monkeypatch.setattr(os, "scandir", Reversed)
    assert world.observe() == expected


# --- no content ------------------------------------------------------------------------


def test_no_set_file_content_is_read(world: World, monkeypatch) -> None:
    descriptors: dict[int, str] = {}
    reads: list[str] = []
    real_open, real_read = os.open, os.read

    def spy_open(name, flags, *args, **kwargs):
        fd = real_open(name, flags, *args, **kwargs)
        descriptors[fd] = str(name)
        return fd

    def spy_read(fd, size):
        reads.append(descriptors[fd])
        assert descriptors[fd] == str(world.table)
        return real_read(fd, size)

    def forbidden(*args, **kwargs):
        raise AssertionError("content access")

    monkeypatch.setattr(os, "open", spy_open)
    monkeypatch.setattr(os, "read", spy_read)
    for name in (
        "pread", "readv", "preadv", "sendfile", "copy_file_range", "splice", "fdopen",
        "readlink", "getxattr", "listdir", "walk", "lseek",
    ):
        monkeypatch.setattr(os, name, forbidden)
    monkeypatch.setattr(builtins, "open", forbidden)
    monkeypatch.setattr(io, "open", forbidden)
    monkeypatch.setattr(mmap, "mmap", forbidden)
    monkeypatch.setattr(hashlib, "sha256", forbidden)
    found = world.observe()
    monkeypatch.undo()
    assert reads and set(reads) == {str(world.table)}
    assert set(NAMES) <= set(descriptors.values())
    assert "synthetic secret content" not in repr(found)


def test_every_open_is_read_only_no_follow_and_relative(world: World, monkeypatch) -> None:
    calls: list[tuple[str, int, int | None]] = []
    real = os.open

    def spy(name, flags, *args, dir_fd=None):
        calls.append((str(name), flags, dir_fd))
        return real(name, flags, *args, dir_fd=dir_fd)

    monkeypatch.setattr(os, "open", spy)
    world.observe()
    for _name, flags, _dir_fd in calls:
        assert flags & os.O_NOFOLLOW and flags & os.O_ACCMODE == os.O_RDONLY
        assert not flags & (os.O_CREAT | os.O_TRUNC | os.O_APPEND)
    files = [c for c in calls if c[0] in NAMES]
    assert [c[0] for c in files] == list(NAMES)
    assert len({c[2] for c in files}) == 1 and files[0][2] is not None
    assert all(c[1] & os.O_NONBLOCK for c in files)
    directories = [c for c in calls if c[1] & os.O_DIRECTORY]
    assert len(directories) == len(P._chain(str(world.directory)))
    for name, _flags, dir_fd in directories[1:]:
        assert "/" not in name and dir_fd is not None


def test_observing_changes_nothing(world: World) -> None:
    paths = (
        world.above, world.root, world.directory, world.table,
        *(world.directory / name for name in NAMES),
    )

    def snapshot() -> list:
        return [
            (str(p), i.st_mode, i.st_size, i.st_nlink, i.st_mtime_ns, i.st_ctime_ns)
            for p in paths for i in (os.lstat(p),)
        ]

    before = snapshot()
    world.observe()
    assert snapshot() == before


def test_the_order_of_the_examinations(world: World, monkeypatch) -> None:
    order: list[str] = []
    for name in (
        "_read_mount_table", "_walk", "_list_set", "_hold_entry", "_recheck_entry",
        "_recheck_directories",
    ):
        real = getattr(H, name)

        def spy(*args, real=real, name=name):
            order.append(name)
            return real(*args)

        monkeypatch.setattr(H, name, spy)
    world.observe()
    assert order == [
        "_read_mount_table", "_walk", "_walk", "_list_set", *["_hold_entry"] * 17,
        "_list_set", *["_recheck_entry"] * 17, "_list_set", "_recheck_directories",
        "_read_mount_table",
    ]


def test_another_set_is_never_looked_up(world: World, monkeypatch) -> None:
    os.chmod(world.root, 0o700)
    other = world.root / f"{ACTIVATION}.{OTHER_ATTEMPT}"
    other.mkdir()
    (other / "synthetic-other").write_bytes(b"x")
    (world.root / ".staging-synthetic").mkdir()
    listed_fds: list[int] = []
    seen: list[str] = []
    real_stat, real_scandir = os.stat, os.scandir

    def spy_stat(name, *args, **kwargs):
        seen.append(str(name))
        return real_stat(name, *args, **kwargs)

    def spy_scandir(fd):
        listed_fds.append(os.fstat(fd).st_ino)
        return real_scandir(fd)

    monkeypatch.setattr(os, "stat", spy_stat)
    monkeypatch.setattr(os, "scandir", spy_scandir)
    found = world.observe()
    monkeypatch.undo()
    assert not [n for n in seen if OTHER_ATTEMPT in n or "synthetic" in n or "staging" in n]
    assert set(listed_fds) == {os.lstat(world.directory).st_ino}
    assert len(found.entries) == 17


# --- the listing -----------------------------------------------------------------------


def make(path: Path, kind: str, target: Path) -> None:
    if kind == "file":
        path.write_bytes(b"synthetic\n")
    elif kind == "directory":
        path.mkdir()
    elif kind == "symlink":
        path.symlink_to(target)
    elif kind == "dangling":
        path.symlink_to("/nonexistent/synthetic-target")
    elif kind == "fifo":
        os.mkfifo(path)
    elif kind == "hardlink":
        os.link(target, path)
    else:  # socket; bound by a relative name, since a socket path is short
        here = os.getcwd()
        os.chdir(path.parent)
        try:
            with socket.socket(socket.AF_UNIX) as bound:
                bound.bind(path.name)
        finally:
            os.chdir(here)


@pytest.mark.parametrize(
    "name",
    [
        "synthetic-unknown-name", ".hidden-synthetic", ".candidate.json.swp",
        "candidate.json.tmp", "Candidate.json", "candidate.json ", "evidence-tm-9.bin",
        "staging",
    ],
)
@pytest.mark.parametrize("kind", ["file", "directory", "symlink", "fifo", "hardlink"])
def test_an_unknown_entry_is_refused_unexamined_and_unnamed(
    world: World, monkeypatch, name, kind
) -> None:
    with changed(world, name) as path:
        make(path, kind, world.directory / "marker.json")
    seen: list[str] = []
    for function in ("open", "stat"):
        real = getattr(os, function)

        def spy(target, *args, real=real, **kwargs):
            seen.append(str(target))
            return real(target, *args, **kwargs)

        monkeypatch.setattr(os, function, spy)
    error = refused_without_fd_count(world, "extra-entry", "evidence-set")
    monkeypatch.undo()
    assert name not in seen and name not in str(error) and name not in repr(error.args)
    assert not [n for n in seen if n in NAMES]


def refused_without_fd_count(world: World, reason: str, subject: str) -> O.ObservationRefused:
    """For a test that spies on ``os``; the autouse fixture still counts."""
    with pytest.raises(O.ObservationRefused) as caught:
        world.observe()
    assert (caught.value.reason, caught.value.subject) == (reason, subject)
    return caught.value


def test_a_huge_listing_stops_at_the_first_unknown_name(world: World, monkeypatch) -> None:
    os.chmod(world.directory, 0o700)
    for number in range(2_000):
        (world.directory / f"unknown-{number}").touch()
    consumed: list[str] = []
    real = os.scandir

    class Counted:
        def __init__(self, fd):
            self.inner = real(fd)

        def __enter__(self):
            def items():
                for item in self.inner:
                    consumed.append(item.name)
                    yield item

            return items()

        def __exit__(self, *exc):
            self.inner.close()

    monkeypatch.setattr(os, "scandir", Counted)
    refused_without_fd_count(world, "extra-entry", "evidence-set")
    assert len(consumed) <= len(NAMES) + 1
    assert sum(name not in NAMES for name in consumed) == 1


def test_an_endless_repeating_listing_is_refused_at_the_first_repeat(
    world: World, monkeypatch
) -> None:
    class Entry:
        name = "marker.json"

    class Endless:
        def __init__(self, fd):
            self.count = 0

        def __enter__(self):
            def items():
                while True:
                    self.count += 1
                    assert self.count < 3
                    yield Entry()

            return items()

        def __exit__(self, *exc):
            return None

    monkeypatch.setattr(os, "scandir", Endless)
    refused_without_fd_count(world, "ambiguous", "evidence-set")


@pytest.mark.parametrize("failure", ["open", "iterate"])
def test_an_unlistable_set_is_inaccessible(world: World, monkeypatch, failure) -> None:
    class Failing:
        def __init__(self, fd):
            if failure == "open":
                raise OSError(5, "synthetic")

        def __enter__(self):
            def items():
                raise OSError(5, "synthetic")
                yield

            return items()

        def __exit__(self, *exc):
            return None

    monkeypatch.setattr(os, "scandir", Failing)
    refused_without_fd_count(world, "inaccessible", "evidence-set")


@pytest.mark.parametrize("name", NAMES)
def test_a_missing_file_is_refused_before_any_file_is_opened(
    world: World, monkeypatch, name
) -> None:
    with changed(world, name) as path:
        path.unlink()
    monkeypatch.setattr(H, "_hold_entry", lambda *a: pytest.fail("opened"))
    refused(world, "missing", "evidence-set-file")


def test_an_empty_set_is_refused(world: World) -> None:
    os.chmod(world.directory, 0o700)
    for name in NAMES:
        (world.directory / name).unlink()
    refused(world, "missing", "evidence-set-file")


# --- wrong objects ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("kind", "reason"),
    [
        ("symlink", "symlink"), ("dangling", "symlink"), ("directory", "type"),
        ("fifo", "type"), ("socket", "type"),
    ],
)
@pytest.mark.parametrize(
    "name", ["activation-facts.json", "marker.json", "pre-issue-attestation.json"]
)
def test_a_non_regular_expected_entry_is_refused_and_never_opened(
    world: World, monkeypatch, kind, reason, name
) -> None:
    target = world.above.parent / "synthetic-target"
    target.write_bytes(b"synthetic\n")
    with changed(world, name) as path:
        path.unlink()
        make(path, kind, target)
    opened: list[str] = []
    real = os.open

    def spy(target_name, *args, **kwargs):
        opened.append(str(target_name))
        return real(target_name, *args, **kwargs)

    monkeypatch.setattr(os, "open", spy)
    refused_without_fd_count(world, reason, "evidence-set-file")
    assert name not in opened


@pytest.mark.parametrize("kind", [stat.S_IFCHR, stat.S_IFBLK])
def test_a_device_is_refused_and_never_opened(world: World, monkeypatch, kind) -> None:
    """A device node needs privilege to make, so what ``lstat`` shows is invented."""
    real = H._entry

    def invented(dir_fd, name, subject):
        info = real(dir_fd, name, subject)
        if name != "marker.json":
            return info
        values = list(info)
        values[0] = kind | 0o400
        return os.stat_result(values)

    opening = H._open

    def never(dir_fd, name, *args):
        assert name != "marker.json"
        return opening(dir_fd, name, *args)

    monkeypatch.setattr(H, "_entry", invented)
    monkeypatch.setattr(H, "_open", never)
    refused(world, "type", "evidence-set-file")


@pytest.mark.skipif(os.geteuid() == 0, reason="root opens a mode 0 file")
def test_a_file_that_cannot_be_opened_is_refused(world: World) -> None:
    os.chmod(world.directory / "marker.json", 0)
    refused(world, "inaccessible", "evidence-set-file")


@pytest.mark.skipif(os.geteuid() == 0, reason="root opens a mode 0 directory")
@pytest.mark.parametrize(
    ("which", "subject"), [("directory", "evidence-set"), ("root", "evidence-root")]
)
def test_a_directory_that_cannot_be_opened_is_refused(world: World, which, subject) -> None:
    path = getattr(world, which)
    os.chmod(path, 0)
    try:
        refused(world, "inaccessible", subject)
    finally:
        os.chmod(path, 0o700)


@pytest.mark.parametrize(
    ("which", "subject"),
    [("directory", "evidence-set"), ("root", "evidence-root"), ("above", "evidence-root")],
)
@pytest.mark.parametrize(
    ("kind", "reason"), [("missing", "missing"), ("symlink", "symlink"), ("file", "type")]
)
def test_a_missing_linked_or_wrong_directory_is_refused(
    world: World, which, subject, kind, reason
) -> None:
    path: Path = getattr(world, which)
    parent = path.parent
    os.chmod(parent, 0o700)
    moved = parent / "moved-aside"
    path.rename(moved)
    if kind == "symlink":
        path.symlink_to(moved)
    elif kind == "file":
        path.write_bytes(b"synthetic\n")
    refused(world, reason, subject)


@pytest.mark.parametrize(
    "ids", [{"attempt_id": OTHER_ATTEMPT}, {"activation_id": ACTIVATION[:-1] + "e"}]
)
def test_only_the_exact_named_set_is_observed(world: World, ids) -> None:
    refused(world, "missing", "evidence-set", **ids)


# --- metadata is reported for the judgement --------------------------------------------


@pytest.mark.parametrize("mode", [0o600, 0o440, 0o444, 0o4400])
def test_a_wrong_file_mode_is_reported_and_refused(world: World, monkeypatch, mode) -> None:
    accept_this_user(world, monkeypatch)
    os.chmod(world.directory / "marker.json", mode)
    assert problems(world.observe()) == ("evidence-set-file-mode:marker.json",)


@pytest.mark.parametrize("which", ["directory", "root"])
def test_a_wrong_directory_mode_is_reported_and_refused(
    world: World, monkeypatch, which
) -> None:
    accept_this_user(world, monkeypatch)
    path = getattr(world, which)
    os.chmod(path, 0o750)
    expected = "evidence-set-directory-mode" if which == "directory" else f"mode:{world.root}"
    assert problems(world.observe()) == (expected,)


@pytest.mark.parametrize("field", ["OWNER_UID", "OWNER_GID"])
def test_a_wrong_owner_is_refused(world: World, monkeypatch, field) -> None:
    accept_this_user(world, monkeypatch)
    monkeypatch.setattr(H, field, getattr(H, field) + 1)
    assert set(problems(world.observe())) == {
        "evidence-set-directory-owner", *(f"evidence-set-file-owner:{n}" for n in NAMES),
    }


@pytest.mark.parametrize("name", ["candidate.json", "mount-snapshot.json", "owner-approval.json"])
@pytest.mark.parametrize("over", [False, True])
def test_sizes_are_judged_from_metadata_alone(world: World, monkeypatch, name, over) -> None:
    """Sparse files: the largest cap is megabytes and nothing is read."""
    accept_this_user(world, monkeypatch)
    for size in ((S.SET_FILES[name] + 1,) if over else (1, S.SET_FILES[name])):
        os.chmod(world.directory / name, 0o600)
        os.truncate(world.directory / name, size)
        seal(world.directory / name)
        found = world.observe()
        assert found.entries[NAMES.index(name)].size == size
        if over:
            assert problems(found) == (f"evidence-set-file-size:{name}",)
        else:
            assert judged(found) == BLOCKERS


def test_an_empty_file_is_refused(world: World, monkeypatch) -> None:
    accept_this_user(world, monkeypatch)
    os.chmod(world.directory / "marker.json", 0o600)
    os.truncate(world.directory / "marker.json", 0)
    seal(world.directory / "marker.json")
    assert problems(world.observe()) == ("evidence-set-file-size:marker.json",)


def test_a_second_link_outside_the_set_is_refused(world: World, monkeypatch) -> None:
    accept_this_user(world, monkeypatch)
    os.link(world.directory / "marker.json", world.above.parent / "second-name")
    assert problems(world.observe()) == ("evidence-set-file-links:marker.json",)


def test_two_expected_names_of_one_inode_are_refused(world: World, monkeypatch) -> None:
    accept_this_user(world, monkeypatch)
    with changed(world, "marker.json") as path:
        path.unlink()
        os.link(world.directory / "candidate.json", path)
    assert problems(world.observe()) == (
        "evidence-set-file-links:candidate.json", "evidence-set-file-links:marker.json",
        "evidence-set-file-alias:marker.json",
    )


# --- ACLs ------------------------------------------------------------------------------


ACLS = ["system.posix_acl_access", "system.posix_acl_default"]


def fake_xattrs(monkeypatch, target: Path, answer) -> None:
    identity = (os.lstat(target).st_dev, os.lstat(target).st_ino)
    real = os.listxattr

    def listing(fd):
        info = os.fstat(fd)
        if (info.st_dev, info.st_ino) == identity:
            return answer()
        return real(fd)

    monkeypatch.setattr(os, "listxattr", listing)


def targets(world: World) -> dict[str, tuple[Path, str]]:
    return {
        "file": (world.directory / "marker.json", "evidence-set-file"),
        "last-file": (world.directory / NAMES[-1], "evidence-set-file"),
        "directory": (world.directory, "evidence-set"),
        "root": (world.root, "evidence-root"),
        "above": (world.above, "evidence-root"),
    }


EXPECTED_ACL = {
    "file": "evidence-set-file-acl:marker.json",
    "last-file": f"evidence-set-file-acl:{NAMES[-1]}",
    "directory": "evidence-set-directory-acl",
    "root": "acl:{root}",
    "above": "acl:{above}",
}


@pytest.mark.parametrize("which", sorted(EXPECTED_ACL))
@pytest.mark.parametrize("name", ACLS)
def test_an_access_or_default_acl_is_refused(world: World, monkeypatch, which, name) -> None:
    accept_this_user(world, monkeypatch)
    fake_xattrs(monkeypatch, targets(world)[which][0], lambda: [name])
    expected = EXPECTED_ACL[which].format(root=world.root, above=world.above)
    assert problems(world.observe()) == (expected,)


@pytest.mark.parametrize(
    ("which", "name"),
    [("file", ACLS[0]), ("directory", ACLS[0]), ("directory", ACLS[1])],
)
def test_a_real_acl_on_a_temporary_set_object_is_refused(
    world: World, monkeypatch, which, name
) -> None:
    accept_this_user(world, monkeypatch)
    undefined = 0xFFFFFFFF
    user, mask = (4, 4) if which == "file" else (5, 5)
    owner = 4 if which == "file" else 7
    entries = ((0x01, owner, undefined), (0x02, user, os.getuid()), (0x04, 0, undefined),
               (0x10, mask, undefined), (0x20, 0, undefined))
    value = struct.pack("<I", 2) + b"".join(struct.pack("<HHI", *e) for e in entries)
    try:
        os.setxattr(targets(world)[which][0], name, value)
    except OSError:
        pytest.skip("this temporary filesystem accepts no POSIX ACL")
    assert EXPECTED_ACL[which] in problems(world.observe())


@pytest.mark.parametrize("which", sorted(EXPECTED_ACL))
def test_unlistable_attributes_are_ambiguous_not_absent(
    world: World, monkeypatch, which
) -> None:
    def fail():
        raise OSError(95, "synthetic")

    target, subject = targets(world)[which]
    fake_xattrs(monkeypatch, target, fail)
    refused(world, "ambiguous", subject)


@pytest.mark.parametrize("which", sorted(EXPECTED_ACL))
@pytest.mark.parametrize("appears", [True, False])
def test_an_acl_that_changes_during_the_observation_is_refused(
    world: World, monkeypatch, which, appears
) -> None:
    answers = iter([[], [ACLS[0]]] if appears else [[ACLS[0]], []])
    target, subject = targets(world)[which]
    fake_xattrs(monkeypatch, target, lambda: next(answers))
    refused(world, "changed", subject)


# --- changes and swaps -----------------------------------------------------------------


def at(monkeypatch, point: str, action) -> list[bool]:
    """Run ``action`` once at one stage of the observation."""
    done: list[bool] = []
    function, call, when = {
        "after-first-listing": ("_list_set", 1, "after"),
        "after-one-file": ("_hold_entry", 9, "after"),
        "after-all-files": ("_hold_entry", 17, "after"),
        "after-first-relist": ("_list_set", 2, "after"),
        "after-one-recheck": ("_recheck_entry", 9, "after"),
        "after-file-rechecks": ("_recheck_entry", 17, "after"),
        "before-final-listing": ("_list_set", 3, "before"),
        "after-final-listing": ("_list_set", 3, "after"),
        "before-directory-recheck": ("_recheck_directories", 1, "before"),
        "after-directory-recheck": ("_recheck_directories", 1, "after"),
    }[point]
    real = getattr(H, function)
    calls: list[int] = []

    def wrapped(*args):
        calls.append(1)
        mine = len(calls) == call
        if mine and when == "before":
            action()
            done.append(True)
        result = real(*args)
        if mine and when == "after":
            action()
            done.append(True)
        return result

    monkeypatch.setattr(H, function, wrapped)
    return done


def with_set(world: World, action) -> None:
    os.chmod(world.directory, 0o700)
    try:
        action()
    finally:
        if world.directory.is_dir():
            os.chmod(world.directory, 0o700)


def replace_file(world: World, name: str, kind: str = "file") -> None:
    def act() -> None:
        path = world.directory / name
        path.rename(world.above.parent / f"taken-{name}")
        if kind == "file":
            path.write_bytes(CONTENT)
            seal(path)
        else:
            make(path, kind, world.above.parent / f"taken-{name}")

    with_set(world, act)


def swap_names(world: World, first: str, second: str) -> None:
    def act() -> None:
        spare = world.above.parent / "spare"
        (world.directory / first).rename(spare)
        (world.directory / second).rename(world.directory / first)
        spare.rename(world.directory / second)

    with_set(world, act)


def rewrite(world: World, name: str) -> None:
    path = world.directory / name
    os.chmod(path, 0o600)
    path.write_bytes(CONTENT.upper())
    os.chmod(path, 0o400)


def replace_set(world: World, kind: str) -> None:
    os.chmod(world.root, 0o700)
    moved = world.above.parent / "taken-set"
    world.directory.rename(moved)
    if kind == "directory":
        world.directory.mkdir()
        seal(world.directory, 0o700)
    elif kind == "symlink":
        world.directory.symlink_to(moved)


def replace_above(world: World) -> None:
    world.above.rename(world.above.with_name("taken-above"))
    world.above.mkdir()


#: Changes to the set's names or to a directory: seen at every stage.
STRUCTURAL = {
    "unknown-added": lambda w: with_set(w, lambda: (w.directory / "late").touch()),
    "temporary-added": lambda w: with_set(w, lambda: (w.directory / ".marker.json.tmp").touch()),
    "file-removed": lambda w: with_set(w, lambda: (w.directory / "marker.json").unlink()),
    "file-replaced": lambda w: replace_file(w, "marker.json"),
    "file-linked": lambda w: replace_file(w, "marker.json", "symlink"),
    "file-fifo": lambda w: replace_file(w, "marker.json", "fifo"),
    "names-swapped": lambda w: swap_names(w, "candidate.json", "marker.json"),
    "set-mode": lambda w: os.chmod(w.directory, 0o755),
    "set-times": lambda w: os.utime(w.directory, ns=(PAST + 1, PAST + 1)),
    "set-replaced": lambda w: replace_set(w, "directory"),
    "set-linked": lambda w: replace_set(w, "symlink"),
    "set-removed": lambda w: replace_set(w, "removed"),
    "root-mode": lambda w: os.chmod(w.root, 0o755),
    "root-times": lambda w: os.utime(w.root, ns=(PAST + 1, PAST + 1)),
    "above-mode": lambda w: os.chmod(w.above, 0o700),
    "above-replaced": replace_above,
}
#: Changes to a file's own metadata only.
FILE_METADATA = {
    "file-mode": lambda w: os.chmod(w.directory / "marker.json", 0o600),
    "file-times": lambda w: os.utime(w.directory / "marker.json", ns=(PAST + 1, PAST + 1)),
    "file-rewritten": lambda w: rewrite(w, "marker.json"),
    "file-second-link": lambda w: os.link(
        w.directory / "marker.json", w.above.parent / "late-link"
    ),
    "last-file-mode": lambda w: os.chmod(w.directory / NAMES[-1], 0o600),
}


@pytest.mark.parametrize(
    "point",
    ["after-first-listing", "after-one-file", "after-all-files", "after-first-relist",
     "after-one-recheck", "after-file-rechecks", "before-final-listing",
     "before-directory-recheck"],
)
@pytest.mark.parametrize("change", sorted(STRUCTURAL))
def test_a_swap_addition_or_removal_is_refused(world: World, monkeypatch, point, change) -> None:
    done = at(monkeypatch, point, lambda: STRUCTURAL[change](world))
    with pytest.raises(O.ObservationRefused) as caught:
        world.observe()
    assert done
    # Before ``marker.json``, the twelfth name, is first held, a replacement by a
    # non-regular object is refused as what it is.
    early = point in ("after-first-listing", "after-one-file")
    expected = {"file-linked": "symlink", "file-fifo": "type"}.get(change) if early else None
    assert caught.value.reason == (expected or "changed")


@pytest.mark.parametrize("point", ["after-all-files", "after-first-relist"])
@pytest.mark.parametrize("change", sorted(FILE_METADATA))
def test_a_file_metadata_change_before_its_recheck_is_refused(
    world: World, monkeypatch, point, change
) -> None:
    done = at(monkeypatch, point, lambda: FILE_METADATA[change](world))
    refused(world, "changed", "evidence-set-file")
    assert done


@pytest.mark.parametrize("swap", ["replaced", "symlink", "fifo", "removed"])
def test_a_file_swapped_between_examination_and_open_is_refused(
    world: World, monkeypatch, swap
) -> None:
    done: list[bool] = []
    real = H._open

    def opening(dir_fd, name, flags, subject):
        if name == "marker.json" and not done:
            done.append(True)
            if swap == "removed":
                with_set(world, lambda: (world.directory / name).unlink())
            else:
                replace_file(world, name, "file" if swap == "replaced" else swap)
        return real(dir_fd, name, flags, subject)

    monkeypatch.setattr(H, "_open", opening)
    refused(world, "changed", "evidence-set-file")
    assert done


@pytest.mark.parametrize("swap", ["directory", "symlink", "removed"])
def test_a_set_swapped_between_examination_and_open_is_not_followed(
    world: World, monkeypatch, swap
) -> None:
    done: list[bool] = []
    real = O._open

    def opening(dir_fd, name, flags, subject):
        if name == SET_NAME and not done:
            done.append(True)
            replace_set(world, swap)
        return real(dir_fd, name, flags, subject)

    monkeypatch.setattr(O, "_open", opening)
    refused(world, "changed", "evidence-set")
    assert done


@pytest.mark.parametrize("call", [2, 3])
@pytest.mark.parametrize("later", ["extra", "missing", "repeated", "unlistable"])
def test_a_different_later_listing_is_a_change(world: World, monkeypatch, call, later) -> None:
    calls: list[int] = []
    real = os.scandir

    class Entry:
        def __init__(self, name):
            self.name = name

    class Faked:
        def __init__(self, fd):
            calls.append(1)
            self.mine = len(calls) == call
            if self.mine and later == "unlistable":
                raise OSError(5, "synthetic")
            with real(fd) as entries:
                names = [e.name for e in entries]
            if self.mine:
                names = {
                    "extra": [*names, "late"], "missing": names[1:],
                    "repeated": [*names, names[0]],
                }[later]
            self.items = [Entry(n) for n in names]

        def __enter__(self):
            return iter(self.items)

        def __exit__(self, *exc):
            return None

    monkeypatch.setattr(os, "scandir", Faked)
    with pytest.raises(O.ObservationRefused) as caught:
        world.observe()
    assert caught.value.reason == "changed" and len(calls) == call


#: Every moment from the last file being held to the last directory recheck. The
#: second table reading follows all of them (Codex R1-2).
LATE_PHASES = [
    "after-all-files", "after-first-relist", "after-one-recheck", "after-file-rechecks",
    "before-final-listing", "after-final-listing", "before-directory-recheck",
    "after-directory-recheck",
]


def change_table(world: World, later: str) -> None:
    text = world.table.read_text()
    if later == "added":
        world.table.write_text(text + "99 25 8:9 / /mnt rw - ext4 /dev/x rw\n")
    elif later == "under-the-root":
        # The case of the finding: a mount inside the evidence root, after the
        # file, listing and directory examinations that could have shown a change.
        point = f"{world.root}/new"
        world.table.write_text(text + f"99 25 8:9 / {point} rw - ext4 /dev/x rw\n")
    elif later == "on-the-set":
        world.table.write_text(text + f"99 25 8:9 / {world.directory} rw - ext4 /dev/x rw\n")
    elif later == "idmapped":
        world.table.write_text(text.replace(" rw - ", " rw,idmapped - "))
    elif later == "empty":
        world.table.write_text("")
    else:
        moved = world.table.with_name("old-table")
        world.table.rename(moved)
        if later == "linked":
            world.table.symlink_to(moved)


TABLE_CHANGES = ["added", "under-the-root", "on-the-set", "idmapped", "empty", "removed", "linked"]


@pytest.mark.parametrize("later", TABLE_CHANGES)
@pytest.mark.parametrize("phase", LATE_PHASES)
def test_a_mount_table_change_at_any_late_phase_is_refused(
    world: World, monkeypatch, phase, later
) -> None:
    done = at(monkeypatch, phase, lambda: change_table(world, later))
    refused(world, "changed", "mount-table")
    assert done


@pytest.mark.parametrize("phase", LATE_PHASES)
def test_an_unchanged_table_at_any_late_phase_is_accepted(
    world: World, monkeypatch, phase
) -> None:
    """The control: the same hooks, with nothing changed, observe the same facts."""
    expected = world.observe()
    done = at(monkeypatch, phase, lambda: None)
    assert world.observe() == expected
    assert done


def test_the_second_table_reading_is_the_last_observation(world: World, monkeypatch) -> None:
    """After the second reading nothing is walked, listed, opened or examined: the
    only thing left is closing the descriptors and returning."""
    after: list[str] = []
    state = {"second": False}
    real_read = H._read_mount_table
    reads: list[int] = []

    def reading(path):
        reads.append(1)
        result = real_read(path)
        state["second"] = len(reads) == 2
        return result

    monkeypatch.setattr(H, "_read_mount_table", reading)
    for name in (
        "_walk", "_list_set", "_hold_entry", "_recheck_entry", "_recheck_directories",
        "_relist_set", "_entry", "_fstat", "_posix_acl", "_open",
    ):
        real = getattr(H, name)

        def spy(*args, real=real, name=name):
            if state["second"]:
                after.append(name)
            return real(*args)

        monkeypatch.setattr(H, name, spy)
    monkeypatch.setattr(os, "scandir", _spy_scandir(state, after))
    world.observe()
    assert len(reads) == 2 and state["second"]
    assert after == []


def _spy_scandir(state, after):
    real = os.scandir

    def scandir(*args, **kwargs):
        if state["second"]:
            after.append("scandir")
        return real(*args, **kwargs)

    return scandir


@pytest.mark.parametrize("later", ["added", "idmapped", "empty", "removed", "linked"])
def test_a_different_second_table_reading_is_refused(world: World, monkeypatch, later) -> None:
    done = at(monkeypatch, "after-all-files", lambda: change_table(world, later))
    refused(world, "changed", "mount-table")
    assert done


@pytest.mark.parametrize("phase", LATE_PHASES)
def test_a_late_table_change_leaves_no_partial_result_and_no_descriptor(
    world: World, monkeypatch, phase
) -> None:
    done = at(monkeypatch, phase, lambda: change_table(world, "under-the-root"))
    before = len(os.listdir("/proc/self/fd"))
    with pytest.raises(O.ObservationRefused):
        world.observe()
    assert done and len(os.listdir("/proc/self/fd")) == before


def test_a_mount_after_the_second_reading_is_not_seen(world: World, monkeypatch) -> None:
    """A stated limit: nothing is examined after the last reading."""
    real = H._read_mount_table
    reads: list[int] = []

    def reading(path):
        reads.append(1)
        result = real(path)
        if len(reads) == 2:
            change_table(world, "under-the-root")
        return result

    monkeypatch.setattr(H, "_read_mount_table", reading)
    found = world.observe()
    assert not any(m.point.startswith(str(world.root)) for m in found.root.mounts)


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("", "ambiguous"), ("garbage\n", "ambiguous"),
        ("26 25 8:2 / /mnt rw - ext4 x rw\n", "ambiguous"),
        ("x" * (O.MOUNT_TABLE_LIMIT + 1), "unbounded"),
        (
            "25 1 8:1 / / rw - ext4 /dev/s rw\n" * (S.MAX_TABLE_MOUNTS + 1),
            "unbounded",
        ),
    ],
    ids=["empty", "garbage", "no-root", "too-long", "too-many-mounts"],
)
def test_an_unusable_or_oversize_table_is_refused_before_any_walk(
    world: World, monkeypatch, text, reason
) -> None:
    world.table.write_text(text)
    monkeypatch.setattr(H, "_walk", lambda *a: pytest.fail("walked"))
    refused(world, reason, "mount-table")


# --- descriptors -----------------------------------------------------------------------


def count_opens(world: World, monkeypatch) -> int:
    calls: list[int] = []
    real = os.open

    def spy(*args, **kwargs):
        calls.append(1)
        return real(*args, **kwargs)

    monkeypatch.setattr(os, "open", spy)
    world.observe()
    monkeypatch.setattr(os, "open", real)
    return len(calls)


def test_a_failure_at_any_open_leaves_no_descriptor(world: World, monkeypatch) -> None:
    total = count_opens(world, monkeypatch)
    assert total == len(P._chain(str(world.directory))) + len(NAMES) + 2
    real = os.open
    for failing in range(total):
        calls: list[int] = []

        def spy(*args, failing=failing, calls=calls, **kwargs):
            calls.append(1)
            if len(calls) == failing + 1:
                raise OSError(24, "synthetic")
            return real(*args, **kwargs)

        monkeypatch.setattr(os, "open", spy)
        before = len(os.listdir("/proc/self/fd"))
        with pytest.raises(O.ObservationRefused):
            world.observe()
        assert len(os.listdir("/proc/self/fd")) == before, failing


@pytest.mark.parametrize("function", ["fstat", "stat", "listxattr"])
def test_a_failure_at_any_examination_leaves_no_descriptor(
    world: World, monkeypatch, function
) -> None:
    real = getattr(os, function)
    for failing in range(0, 120, 3):
        calls: list[int] = []

        def spy(*args, failing=failing, calls=calls, **kwargs):
            calls.append(1)
            if len(calls) == failing + 1:
                raise PermissionError(13, "synthetic")
            return real(*args, **kwargs)

        monkeypatch.setattr(os, function, spy)
        before = len(os.listdir("/proc/self/fd"))
        try:
            world.observe()
        except O.ObservationRefused:
            pass
        else:
            assert len(calls) <= failing, failing
        monkeypatch.setattr(os, function, real)
        assert len(os.listdir("/proc/self/fd")) == before, failing


@pytest.mark.parametrize("function", ["_hold_entry", "_recheck_entry", "_recheck_directories"])
def test_an_interruption_leaves_no_descriptor(world: World, monkeypatch, function) -> None:
    def interrupt(*args):
        raise KeyboardInterrupt

    monkeypatch.setattr(H, function, interrupt)
    before = len(os.listdir("/proc/self/fd"))
    with pytest.raises(KeyboardInterrupt):
        world.observe()
    assert len(os.listdir("/proc/self/fd")) == before


# --- the content load ------------------------------------------------------------------


def body(name: str) -> bytes:
    """Distinct invented bytes for each file, so that a mixed-up result shows."""
    return f"synthetic content of {name}\n".encode()


def refill(world: World, name: str, data: bytes) -> None:
    path = world.directory / name
    os.chmod(path, 0o600)
    path.write_bytes(data)
    seal(path)


@pytest.fixture
def loadable(world: World, monkeypatch) -> World:
    """A temporary set that passes the whole filesystem judgement."""
    for name in NAMES:
        refill(world, name, body(name))
    accept_this_user(world, monkeypatch)
    return world


def load(**ids):
    return H.load_evidence_set(**{**IDS, **ids})


def load_refused(reason: str, subject: str) -> O.ObservationRefused:
    """The autouse fixture counts descriptors; this counts them at the refusal."""
    before = len(os.listdir("/proc/self/fd"))
    with pytest.raises(O.ObservationRefused) as caught:
        load()
    assert (caught.value.reason, caught.value.subject) == (reason, subject)
    assert "synthetic content" not in f"{caught.value} {caught.value.args}"
    assert len(os.listdir("/proc/self/fd")) == before
    return caught.value


def never_read(monkeypatch) -> None:
    monkeypatch.setattr(H, "_read_content", lambda *a: pytest.fail("content read"))


def test_the_load_returns_every_file_exactly_and_in_order(loadable: World) -> None:
    found = load()
    assert type(found) is tuple and len(found) == 17
    assert all(
        type(one) is S.EvidenceFile and type(one.name) is str and type(one.raw) is bytes
        for one in found
    )
    assert [one.name for one in found] == list(NAMES) == sorted(S.SET_FILES)
    assert [one.raw for one in found] == [body(name) for name in NAMES]
    # The exact form the pure semantic policy takes: its listing check is clean.
    held, listing_problems = S._listing(found)
    assert listing_problems == [] and held == {name: body(name) for name in NAMES}


def test_loading_verifies_nothing_and_removes_no_blocker(loadable: World, monkeypatch) -> None:
    """Invented bytes that are no record at all load; nothing parses, hashes or
    judges them, and the judgement of the same set keeps every blocker."""
    def forbidden(*args, **kwargs):
        raise AssertionError("semantic use")

    for name in (
        "pre_publication_problems", "retained_activation_problems", "_set_problems",
        "_manifest", "parse_canonical", "_sha", "set_identity",
    ):
        monkeypatch.setattr(S, name, forbidden)
    # The reviews' own bindings of the policy, which neither operation here reaches.
    monkeypatch.setattr(H, "pre_publication_problems", forbidden)
    monkeypatch.setattr(H, "retained_activation_problems", forbidden)
    monkeypatch.setattr(hashlib, "sha256", forbidden)
    load()
    assert judged(loadable.observe()) == BLOCKERS == H.BLOCKERS
    assert "evidence-set-content-unverified" in H.BLOCKERS


def test_no_argument_of_the_load_selects_or_relaxes_anything() -> None:
    parameters = inspect.signature(H.load_evidence_set).parameters
    assert list(parameters) == ["activation_id", "attempt_id"]
    for parameter in parameters.values():
        assert parameter.kind is inspect.Parameter.KEYWORD_ONLY
        assert parameter.default is inspect.Parameter.empty


@pytest.mark.parametrize(("field", "value"), BAD_IDS)
def test_an_inexact_identifier_reads_nothing(field, value, monkeypatch) -> None:
    for name in ("_read_mount_table", "_walk", "_read_content"):
        monkeypatch.setattr(H, name, lambda *a: pytest.fail("read"))
    with pytest.raises(O.ObservationRefused) as caught:
        load(**{field: value})
    assert (caught.value.reason, caught.value.subject) == ("request", "request")


def test_the_load_without_a_selected_tree_opens_nothing(monkeypatch) -> None:
    monkeypatch.setattr(H, "_walk", lambda *a: pytest.fail("walked"))
    load_refused("missing", "mount-table")


@pytest.mark.parametrize(
    "ids", [{"attempt_id": OTHER_ATTEMPT}, {"activation_id": ACTIVATION[:-1] + "e"}]
)
def test_only_the_exact_named_set_is_loaded(loadable: World, ids) -> None:
    with pytest.raises(O.ObservationRefused) as caught:
        load(**ids)
    assert (caught.value.reason, caught.value.subject) == ("missing", "evidence-set")


def test_the_order_of_the_load(loadable: World, monkeypatch) -> None:
    order: list[str] = []
    for name in (
        "_read_mount_table", "_walk", "_list_set", "_hold_entry", "evidence_set_problems",
        "_read_content", "_recheck_entry", "_recheck_directories", "_release",
    ):
        real = getattr(H, name)

        def spy(*args, real=real, name=name, **kwargs):
            order.append(name)
            return real(*args, **kwargs)

        monkeypatch.setattr(H, name, spy)
    load()
    assert order == [
        "_read_mount_table", "_walk", "_walk", "_list_set", *["_hold_entry"] * 17,
        "_list_set", "evidence_set_problems", *["_read_content"] * 34,
        *["_recheck_entry"] * 17, "_list_set", "_recheck_directories",
        "_read_mount_table", "_release",
    ]


def test_nothing_is_observed_after_the_second_table_reading_of_a_load(
    loadable: World, monkeypatch
) -> None:
    after: list[str] = []
    state = {"second": False}
    real_read = H._read_mount_table
    reads: list[int] = []

    def reading(path):
        reads.append(1)
        result = real_read(path)
        state["second"] = len(reads) == 2
        return result

    monkeypatch.setattr(H, "_read_mount_table", reading)
    for name in (
        "_walk", "_list_set", "_hold_entry", "_recheck_entry", "_recheck_directories",
        "_relist_set", "_entry", "_fstat", "_posix_acl", "_open", "_read_content",
        "evidence_set_problems",
    ):
        real = getattr(H, name)

        def spy(*args, real=real, name=name, **kwargs):
            if state["second"]:
                after.append(name)
            return real(*args, **kwargs)

        monkeypatch.setattr(H, name, spy)
    monkeypatch.setattr(os, "scandir", _spy_scandir(state, after))
    load()
    assert len(reads) == 2 and state["second"] and after == []


def test_content_is_read_only_from_the_held_set_descriptors(
    loadable: World, monkeypatch
) -> None:
    opened: dict[int, str] = {}
    flags_seen: list[int] = []
    preads: list[tuple[str, int, int]] = []
    real_open, real_pread, real_read = os.open, os.pread, os.read

    def spy_open(name, flags, *args, **kwargs):
        fd = real_open(name, flags, *args, **kwargs)
        opened[fd] = str(name)
        flags_seen.append(flags)
        return fd

    def spy_pread(fd, size, offset):
        preads.append((opened[fd], size, offset))
        return real_pread(fd, size, offset)

    def spy_read(fd, size):
        assert opened[fd] == str(loadable.table)
        return real_read(fd, size)

    def forbidden(*args, **kwargs):
        raise AssertionError("other content access")

    monkeypatch.setattr(os, "open", spy_open)
    monkeypatch.setattr(os, "pread", spy_pread)
    monkeypatch.setattr(os, "read", spy_read)
    for name in ("readv", "preadv", "sendfile", "copy_file_range", "splice", "fdopen",
                 "readlink", "getxattr", "listdir", "walk", "lseek", "dup"):
        monkeypatch.setattr(os, name, forbidden)
    monkeypatch.setattr(builtins, "open", forbidden)
    monkeypatch.setattr(io, "open", forbidden)
    monkeypatch.setattr(mmap, "mmap", forbidden)
    load()
    monkeypatch.undo()
    for flags in flags_seen:
        assert flags & os.O_NOFOLLOW and flags & os.O_ACCMODE == os.O_RDONLY
        assert not flags & (os.O_CREAT | os.O_TRUNC | os.O_APPEND)
    assert [n for n in opened.values() if n in NAMES] == list(NAMES)
    # Each file twice: all of it and its end, never more than one byte beyond.
    expected = []
    for name in NAMES:
        size = len(body(name))
        expected += [(name, size + 1, 0), (name, 1, size)]
    assert preads == expected * 2


def test_loading_changes_nothing_that_is_compared(loadable: World) -> None:
    paths = (
        loadable.above, loadable.root, loadable.directory, loadable.table,
        *(loadable.directory / name for name in NAMES),
    )

    def snapshot() -> list:
        return [
            (str(p), i.st_mode, i.st_size, i.st_nlink, i.st_mtime_ns, i.st_ctime_ns)
            for p in paths for i in (os.lstat(p),)
        ]

    before = snapshot()
    load()
    assert snapshot() == before


def test_nothing_is_cached_between_loads(loadable: World) -> None:
    first = load()
    refill(loadable, "marker.json", b"another synthetic marker\n")
    second = load()
    index = NAMES.index("marker.json")
    assert first[index].raw == body("marker.json")
    assert second[index].raw == b"another synthetic marker\n"


# --- the load's bounds -----------------------------------------------------------------


@pytest.mark.parametrize("name", NAMES)
def test_an_empty_file_loads_nothing(loadable: World, monkeypatch, name) -> None:
    refill(loadable, name, b"")
    never_read(monkeypatch)
    load_refused("size", "evidence-set-file")


@pytest.mark.parametrize("name", NAMES)
def test_a_file_one_byte_over_its_own_cap_loads_nothing(
    loadable: World, monkeypatch, name
) -> None:
    path = loadable.directory / name
    os.chmod(path, 0o600)
    os.truncate(path, S.SET_FILES[name] + 1)
    seal(path)
    never_read(monkeypatch)
    load_refused("size", "evidence-set-file")


@pytest.mark.parametrize(
    "name",
    ["candidate.json", "marker.json", "mount-table.json", "mount-snapshot.json",
     "owner-approval.json", "evidence-tm-8.bin"],
)
@pytest.mark.parametrize("which", ["one", "cap"])
def test_a_file_at_either_bound_loads_whole(loadable: World, name, which) -> None:
    size = 1 if which == "one" else S.SET_FILES[name]
    data = (b"s" * (size - 1)) + b"!"
    refill(loadable, name, data)
    assert load()[NAMES.index(name)].raw == data


@pytest.mark.parametrize("size", [1, O._CHUNK - 1, O._CHUNK, O._CHUNK + 1, 3 * O._CHUNK])
def test_the_reader_returns_exactly_the_size_across_chunks(tmp_path: Path, size) -> None:
    data = bytes(n % 251 for n in range(size))
    path = tmp_path / "file"
    path.write_bytes(data)
    fd = os.open(path, os.O_RDONLY)
    try:
        os.lseek(fd, 0, os.SEEK_END)  # the offset is explicit
        assert H._read_content(fd, size) == data
        for wrong in (size - 1, size + 1):
            with pytest.raises(O.ObservationRefused) as caught:
                H._read_content(fd, wrong)
            assert caught.value.reason == "changed"
    finally:
        os.close(fd)


def test_partial_reads_are_continued(loadable: World, monkeypatch) -> None:
    real = os.pread
    monkeypatch.setattr(os, "pread", lambda fd, size, offset: real(fd, min(size, 3), offset))
    assert [one.raw for one in load()] == [body(name) for name in NAMES]


def test_an_endless_file_is_read_no_further_than_one_byte_beyond(
    loadable: World, monkeypatch
) -> None:
    asked: list[tuple[int, int]] = []

    def endless(fd, size, offset):
        asked.append((size, offset))
        assert len(asked) < 100
        return b"x" * size

    monkeypatch.setattr(os, "pread", endless)
    load_refused("changed", "evidence-set-file")
    assert asked == [(len(body(NAMES[0])) + 1, 0)]


@pytest.mark.parametrize("reading", [1, 2])
@pytest.mark.parametrize("target", [0, 8, 16])
@pytest.mark.parametrize("fault", ["short", "extra", "other-bytes", "oserror"])
def test_a_faulty_read_yields_nothing(
    loadable: World, monkeypatch, reading, target, fault
) -> None:
    """``other-bytes`` of the right length is what only the second reading shows:
    on the first it differs from the second, and on the second from the first."""
    real = H._read_content
    real_pread = os.pread
    calls: list[int] = []
    mine = (reading - 1) * 17 + target + 1

    def faulty(fd, size, offset):
        data = real_pread(fd, size, offset)
        if fault == "oserror":
            raise OSError(5, "synthetic")
        if fault == "short":
            return data[:-1] if offset == 0 else b""
        if fault == "extra":
            return data + b"+" if offset == 0 else data
        return data.swapcase()

    def reader(fd, size):
        calls.append(1)
        with monkeypatch.context() as inner:
            if len(calls) == mine:
                inner.setattr(os, "pread", faulty)
            return real(fd, size)

    monkeypatch.setattr(H, "_read_content", reader)
    load_refused("inaccessible" if fault == "oserror" else "changed", "evidence-set-file")
    assert len(calls) >= mine


@pytest.mark.parametrize("raised", [KeyboardInterrupt, SystemExit, MemoryError])
@pytest.mark.parametrize("call", [1, 9, 17, 18, 34])
def test_an_interrupted_read_yields_nothing_and_leaves_no_descriptor(
    loadable: World, monkeypatch, raised, call
) -> None:
    real = H._read_content
    calls: list[int] = []

    def reader(fd, size):
        calls.append(1)
        if len(calls) == call:
            raise raised
        return real(fd, size)

    monkeypatch.setattr(H, "_read_content", reader)
    before = len(os.listdir("/proc/self/fd"))
    with pytest.raises(raised):
        load()
    assert len(os.listdir("/proc/self/fd")) == before


# --- the load's policy -----------------------------------------------------------------


@pytest.mark.parametrize("name", ["candidate.json", "marker.json", NAMES[-1]])
@pytest.mark.parametrize("mode", [0o600, 0o440, 0o444, 0o4400])
def test_a_file_of_a_wrong_mode_loads_nothing(
    loadable: World, monkeypatch, name, mode
) -> None:
    os.chmod(loadable.directory / name, mode)
    never_read(monkeypatch)
    load_refused("policy", "evidence-set")


@pytest.mark.parametrize("which", ["directory", "root"])
def test_a_directory_of_a_wrong_mode_loads_nothing(
    loadable: World, monkeypatch, which
) -> None:
    os.chmod(getattr(loadable, which), 0o750)
    never_read(monkeypatch)
    load_refused("policy", "evidence-set")


@pytest.mark.parametrize("field", ["OWNER_UID", "OWNER_GID"])
def test_a_set_of_another_owner_loads_nothing(loadable: World, monkeypatch, field) -> None:
    monkeypatch.setattr(H, field, getattr(H, field) + 1)
    never_read(monkeypatch)
    load_refused("policy", "evidence-set")


@pytest.mark.skipif(os.geteuid() == 0, reason="the tree would belong to root")
def test_the_unrelaxed_selection_loads_nothing_from_a_temporary_tree(
    world: World, monkeypatch
) -> None:
    never_read(monkeypatch)
    load_refused("policy", "evidence-set")


@pytest.mark.parametrize("which", sorted(EXPECTED_ACL))
@pytest.mark.parametrize("name", ACLS)
def test_an_acl_anywhere_loads_nothing(loadable: World, monkeypatch, which, name) -> None:
    fake_xattrs(monkeypatch, targets(loadable)[which][0], lambda: [name])
    never_read(monkeypatch)
    load_refused("policy", "evidence-set")


def test_a_second_link_loads_nothing(loadable: World, monkeypatch) -> None:
    os.link(loadable.directory / "marker.json", loadable.above.parent / "second-name")
    never_read(monkeypatch)
    load_refused("policy", "evidence-set")


@pytest.mark.parametrize("where", ["root", "directory", "file"])
def test_a_mount_on_the_evidence_loads_nothing(loadable: World, monkeypatch, where) -> None:
    point = {
        "root": f"{loadable.root}/other", "directory": loadable.directory,
        "file": loadable.directory / "marker.json",
    }[where]
    text = loadable.table.read_text()
    loadable.table.write_text(text + f"99 25 8:9 / {point} rw - ext4 /dev/x rw\n")
    never_read(monkeypatch)
    load_refused("policy", "evidence-set")


@pytest.mark.parametrize("name", ["synthetic-unknown-name", ".marker.json.tmp"])
@pytest.mark.parametrize("kind", ["file", "symlink", "fifo"])
def test_an_unknown_entry_loads_nothing_and_is_never_opened_or_named(
    loadable: World, monkeypatch, name, kind
) -> None:
    with changed(loadable, name) as path:
        make(path, kind, loadable.directory / "marker.json")
    never_read(monkeypatch)
    seen: list[str] = []
    for function in ("open", "stat"):
        real = getattr(os, function)

        def spy(target, *args, real=real, **kwargs):
            seen.append(str(target))
            return real(target, *args, **kwargs)

        monkeypatch.setattr(os, function, spy)
    error = load_refused("extra-entry", "evidence-set")
    assert name not in seen and name not in f"{error} {error.args}"


@pytest.mark.parametrize(
    ("kind", "reason"),
    [("symlink", "symlink"), ("dangling", "symlink"), ("directory", "type"),
     ("fifo", "type"), ("socket", "type")],
)
def test_a_non_regular_entry_loads_nothing(
    loadable: World, monkeypatch, kind, reason
) -> None:
    target = loadable.above.parent / "synthetic-target"
    target.write_bytes(b"synthetic\n")
    with changed(loadable, "marker.json") as path:
        path.unlink()
        make(path, kind, target)
    never_read(monkeypatch)
    load_refused(reason, "evidence-set-file")


def test_a_missing_file_loads_nothing(loadable: World, monkeypatch) -> None:
    with changed(loadable, "marker.json") as path:
        path.unlink()
    never_read(monkeypatch)
    load_refused("missing", "evidence-set-file")


@pytest.mark.parametrize("which", ["directory", "root", "above"])
def test_a_linked_directory_is_not_followed_by_the_load(
    loadable: World, monkeypatch, which
) -> None:
    path: Path = getattr(loadable, which)
    os.chmod(path.parent, 0o700)
    moved = path.parent / "moved-aside"
    path.rename(moved)
    path.symlink_to(moved)
    never_read(monkeypatch)
    with pytest.raises(O.ObservationRefused) as caught:
        load()
    assert caught.value.reason == "symlink"


# --- changes during a load -------------------------------------------------------------


def at_read(monkeypatch, call: int, when: str, action) -> list[bool]:
    """Run ``action`` once, before or after one content reading (1 to 34)."""
    done: list[bool] = []
    real = H._read_content
    calls: list[int] = []

    def wrapped(fd, size):
        calls.append(1)
        mine = len(calls) == call
        if mine and when == "before":
            action()
            done.append(True)
        result = real(fd, size)
        if mine and when == "after":
            action()
            done.append(True)
        return result

    monkeypatch.setattr(H, "_read_content", wrapped)
    return done


#: Before the first byte, inside and between the readings, and after the last.
READ_POINTS = [(1, "before"), (9, "after"), (17, "after"), (18, "before"), (34, "after")]


@pytest.mark.parametrize(("call", "when"), READ_POINTS)
@pytest.mark.parametrize("change", sorted({*STRUCTURAL, *FILE_METADATA}))
def test_a_change_around_the_readings_yields_nothing(
    loadable: World, monkeypatch, call, when, change
) -> None:
    action = {**STRUCTURAL, **FILE_METADATA}[change]
    done = at_read(monkeypatch, call, when, lambda: action(loadable))
    with pytest.raises(O.ObservationRefused) as caught:
        load()
    assert done and caught.value.reason == "changed"


@pytest.mark.parametrize(("call", "when"), READ_POINTS)
@pytest.mark.parametrize("change", ["longer", "shorter", "empty"])
def test_a_file_resized_around_the_readings_yields_nothing(
    loadable: World, monkeypatch, call, when, change
) -> None:
    name = NAMES[8]  # the file of the ninth reading
    data = {"longer": body(name) + b"+", "shorter": body(name)[:-1], "empty": b""}[change]
    done = at_read(monkeypatch, call, when, lambda: refill(loadable, name, data))
    load_refused("changed", "evidence-set-file")
    assert done


@pytest.mark.parametrize("which", sorted(EXPECTED_ACL))
def test_an_acl_appearing_during_the_readings_yields_nothing(
    loadable: World, monkeypatch, which
) -> None:
    target, subject = targets(loadable)[which]
    done = at_read(
        monkeypatch, 17, "after",
        lambda: fake_xattrs(monkeypatch, target, lambda: [ACLS[0]]),
    )
    load_refused("changed", subject)
    assert done


@pytest.mark.parametrize(("call", "when"), READ_POINTS)
@pytest.mark.parametrize("later", TABLE_CHANGES)
def test_a_mount_table_change_around_the_readings_yields_nothing(
    loadable: World, monkeypatch, call, when, later
) -> None:
    done = at_read(monkeypatch, call, when, lambda: change_table(loadable, later))
    load_refused("changed", "mount-table")
    assert done


@pytest.mark.parametrize("phase", LATE_PHASES[2:])
def test_a_mount_added_after_the_readings_yields_nothing(
    loadable: World, monkeypatch, phase
) -> None:
    done = at(monkeypatch, phase, lambda: change_table(loadable, "under-the-root"))
    load_refused("changed", "mount-table")
    assert done


@pytest.mark.parametrize("swap", ["replaced", "symlink", "fifo", "removed"])
def test_a_file_swapped_before_its_open_is_never_loaded(
    loadable: World, monkeypatch, swap
) -> None:
    done: list[bool] = []
    real = H._open

    def opening(dir_fd, name, flags, subject):
        if name == "marker.json" and not done:
            done.append(True)
            if swap == "removed":
                with_set(loadable, lambda: (loadable.directory / name).unlink())
            else:
                replace_file(loadable, name, "file" if swap == "replaced" else swap)
        return real(dir_fd, name, flags, subject)

    monkeypatch.setattr(H, "_open", opening)
    never_read(monkeypatch)
    load_refused("changed", "evidence-set-file")
    assert done


def test_names_swapped_before_the_readings_do_not_redirect_them(
    loadable: World, monkeypatch
) -> None:
    """Bytes come from held descriptors, never from a name. The swap itself shows
    at the rechecks, so nothing is returned."""
    seen: list[bytes] = []
    real = H._read_content

    def wrapped(fd, size):
        if not seen:
            swap_names(loadable, "candidate.json", "marker.json")
        result = real(fd, size)
        seen.append(result)
        return result

    monkeypatch.setattr(H, "_read_content", wrapped)
    with pytest.raises(O.ObservationRefused) as caught:
        load()
    assert caught.value.reason == "changed"
    assert seen[:17] == [body(name) for name in NAMES]


# --- the load's descriptors ------------------------------------------------------------


def test_a_failure_at_any_open_of_a_load_leaves_no_descriptor(
    loadable: World, monkeypatch
) -> None:
    total = len(P._chain(str(loadable.directory))) + len(NAMES) + 2
    real = os.open
    for failing in range(total):
        calls: list[int] = []

        def spy(*args, failing=failing, calls=calls, **kwargs):
            calls.append(1)
            if len(calls) == failing + 1:
                raise OSError(24, "synthetic")
            return real(*args, **kwargs)

        monkeypatch.setattr(os, "open", spy)
        before = len(os.listdir("/proc/self/fd"))
        with pytest.raises(O.ObservationRefused):
            load()
        assert len(os.listdir("/proc/self/fd")) == before, failing
    monkeypatch.setattr(os, "open", real)


def held_closes(world: World) -> int:
    """The descriptors a load holds to its end: the chain, the set and its files."""
    return len(P._chain(str(world.directory))) + len(NAMES)


@pytest.mark.parametrize("raised", [OSError, KeyboardInterrupt])
@pytest.mark.parametrize("position", ["first", "middle", "last"])
def test_a_failing_close_yields_nothing_and_the_rest_are_closed(
    loadable: World, monkeypatch, raised, position
) -> None:
    """The close really happens, then reports failure; each is tried exactly once."""
    count = held_closes(loadable)
    target = {"first": 1, "middle": count // 2, "last": count}[position]
    real_close, real_release = os.close, H._release
    closed: list[int] = []

    def failing(fd):
        real_close(fd)
        closed.append(fd)
        if len(closed) == target:
            raise raised(5, "synthetic")

    def release(fds):
        with monkeypatch.context() as inner:
            inner.setattr(os, "close", failing)
            return real_release(fds)

    monkeypatch.setattr(H, "_release", release)
    before = len(os.listdir("/proc/self/fd"))
    if raised is OSError:
        load_refused("inaccessible", "evidence-set")
    else:
        with pytest.raises(KeyboardInterrupt):
            load()
    assert len(closed) == count == len(set(closed))
    assert len(os.listdir("/proc/self/fd")) == before


def test_a_failing_close_does_not_replace_an_earlier_refusal(
    loadable: World, monkeypatch
) -> None:
    done = at_read(
        monkeypatch, 17, "after", lambda: change_table(loadable, "under-the-root")
    )
    real_close, real_release = os.close, H._release

    def failing(fd):
        real_close(fd)
        raise OSError(5, "synthetic")

    def release(fds):
        with monkeypatch.context() as inner:
            inner.setattr(os, "close", failing)
            return real_release(fds)

    monkeypatch.setattr(H, "_release", release)
    load_refused("changed", "mount-table")
    assert done


# --- the pre-publication semantic review -----------------------------------------------
#
# The consistent set is the storage policy tests' invented one. Nothing in it is a
# candidate, marker, approval, identity or evidence of anything.

REVIEW_IDS = dict(activation_id=V.ACTIVATION, attempt_id=V.ATTEMPT)
BUNDLE = tuple(S.EvidenceFile(name=n, raw=raw) for n, raw in sorted(V.sealed().items()))
#: What the caller states and the review only forwards.
FORWARDED = ("candidate", "marker", "lock", "host", "mounts", "actors", "effective_uid")


def stated(**changes) -> dict:
    return {
        "candidate": V.CANDIDATE, "marker": V.MARKER, "lock": V.LOCK, "host": V.HOST,
        "mounts": V.MOUNTS, "actors": V.ACTORS, "effective_uid": 0,
        "clock": lambda: V.PUBLISH_AT, **changes,
    }


def review(**changes):
    return H.review_evidence_set_pre_publication(**{**REVIEW_IDS, **stated(), **changes})


def policy_alone(files, **changes) -> tuple[str, ...]:
    """The unchanged policy, asked directly with the same values."""
    values = {**stated(), "directory_name": V.NAME, **changes}
    clock = values.pop("clock")
    return S.pre_publication_problems(files, now=clock(), **values)


def placed(world: World, name: str, contents: dict[str, bytes]) -> Path:
    """One more set below the temporary root, sealed."""
    target = world.root / name
    target.mkdir()
    for file_name, raw in contents.items():
        (target / file_name).write_bytes(raw)
        seal(target / file_name)
    seal(target, 0o700)
    seal(world.root, 0o700)
    return target


@pytest.fixture
def reviewable(world: World, monkeypatch) -> World:
    """A temporary set that passes the filesystem judgement and the semantic one."""
    made = dataclasses.replace(world, directory=placed(world, V.NAME, V.sealed()))
    accept_this_user(made, monkeypatch)
    return made


def spied(monkeypatch, files=BUNDLE, answer=()) -> list:
    """Replace the load and the policy, recording every call."""
    calls: list = []

    def fake_load(*args, **kwargs):
        calls.append(("load", args, kwargs))
        return files

    def fake_policy(*args, **kwargs):
        calls.append(("policy", args, kwargs))
        return answer

    monkeypatch.setattr(H, "load_evidence_set", fake_load)
    monkeypatch.setattr(H, "pre_publication_problems", fake_policy)
    return calls


def uncalled(monkeypatch) -> dict:
    """A policy and a clock that must not be reached. Returns the clock argument."""
    monkeypatch.setattr(H, "pre_publication_problems", lambda *a, **k: pytest.fail("judged"))
    return {"clock": lambda: pytest.fail("clock read")}


def test_the_review_takes_only_what_the_load_and_the_policy_need() -> None:
    parameters = inspect.signature(H.review_evidence_set_pre_publication).parameters
    assert list(parameters) == ["activation_id", "attempt_id", *FORWARDED, "clock"]
    for parameter in parameters.values():
        assert parameter.kind is inspect.Parameter.KEYWORD_ONLY
        assert parameter.default is inspect.Parameter.empty
    # Everything the policy takes is forwarded, except what the review itself binds:
    # the loaded files, the derived name and the instant read after the load.
    policy = set(inspect.signature(S.pre_publication_problems).parameters)
    assert policy - {"files", "directory_name", "now"} == set(FORWARDED)
    assert H.pre_publication_problems is S.pre_publication_problems


@pytest.mark.parametrize(
    "extra", ["files", "bundle", "directory_name", "root", "path", "names", "caps", "now",
              "blockers", "review"],
)
def test_nothing_can_be_supplied_in_place_of_the_load_or_its_selection(
    extra, monkeypatch
) -> None:
    calls = spied(monkeypatch)
    with pytest.raises(TypeError):
        review(**{extra: BUNDLE})
    assert calls == []


def test_one_load_then_the_clock_then_one_judgement_of_that_very_tuple(monkeypatch) -> None:
    files = tuple(list(BUNDLE))
    answer = ("synthetic-code",)
    calls = spied(monkeypatch, files, answer)
    values = {name: object() for name in FORWARDED}
    instant = object()

    def clock():
        calls.append(("clock", (), {}))
        return instant

    result = H.review_evidence_set_pre_publication(**REVIEW_IDS, **values, clock=clock)
    assert [call[0] for call in calls] == ["load", "clock", "policy"]
    (_, load_args, load_kwargs), _, (_, args, kwargs) = calls
    assert load_args == () and load_kwargs.keys() == REVIEW_IDS.keys()
    for name, value in REVIEW_IDS.items():
        assert load_kwargs[name] is value
    assert len(args) == 1 and args[0] is files
    assert kwargs.keys() == {*FORWARDED, "directory_name", "now"}
    for name, value in values.items():
        assert kwargs[name] is value, name
    assert kwargs["now"] is instant and kwargs["directory_name"] == V.NAME
    assert type(result) is H.PrePublicationSetReview
    assert result.files is files and result.problems is answer
    assert result.directory_name == V.NAME == f"{V.ACTIVATION}.{V.ATTEMPT}"


def test_a_consistent_loaded_set_has_no_problem_and_every_blocker_stands(
    reviewable: World,
) -> None:
    result = review()
    assert result.problems == () and result.files == BUNDLE
    assert result.directory_name == V.NAME
    assert result.standing_blockers is H.BLOCKERS and H.BLOCKERS == BLOCKERS
    assert "evidence-set-content-unverified" in result.standing_blockers
    assert P.HOST_UNATTESTED[0] in result.standing_blockers
    # The metadata judgement of the same set is what it was.
    found = H.observe_evidence_set(**REVIEW_IDS)
    assert H.evidence_set_problems(found, **REVIEW_IDS) == BLOCKERS


def test_the_real_load_is_made_once_and_its_tuple_is_what_is_judged(
    reviewable: World, monkeypatch
) -> None:
    loaded: list = []
    judged_files: list = []
    order: list[str] = []
    real_load, real_policy = H.load_evidence_set, H.pre_publication_problems
    real_read, real_release = H._read_content, H._release

    def load_spy(**kwargs):
        order.append("load")
        loaded.append(real_load(**kwargs))
        return loaded[-1]

    def policy_spy(files, **kwargs):
        order.append("policy")
        judged_files.append(files)
        return real_policy(files, **kwargs)

    def read_spy(*args):
        order.append("read")
        return real_read(*args)

    def release_spy(fds):
        order.append("release")
        return real_release(fds)

    def clock():
        order.append("clock")
        return V.PUBLISH_AT

    for name, spy in (
        ("load_evidence_set", load_spy), ("pre_publication_problems", policy_spy),
        ("_read_content", read_spy), ("_release", release_spy),
    ):
        monkeypatch.setattr(H, name, spy)
    result = review(clock=clock)
    assert order == ["load", *["read"] * 34, "release", "clock", "policy"]
    assert len(loaded) == len(judged_files) == 1
    assert judged_files[0] is loaded[0] is result.files
    assert result.problems == ()


def test_only_the_derived_directory_is_loaded_and_judged(reviewable: World) -> None:
    other_name = f"{V.ACTIVATION}.{OTHER_ATTEMPT}"
    contents = {**V.sealed(), "evidence-tm-1.bin": b"synthetic other set\n"}
    placed(reviewable, other_name, contents)
    other = review(attempt_id=OTHER_ATTEMPT)
    assert other.directory_name == other_name
    assert {one.name: one.raw for one in other.files} == contents
    assert other.problems == policy_alone(other.files, directory_name=other_name) != ()
    first = review()
    assert first.directory_name == V.NAME and first.files == BUNDLE and first.problems == ()


def test_a_consistent_set_under_another_attempts_name_is_a_semantic_problem(
    reviewable: World,
) -> None:
    placed(reviewable, f"{V.ACTIVATION}.{OTHER_ATTEMPT}", V.sealed())
    result = review(attempt_id=OTHER_ATTEMPT)
    assert result.files == BUNDLE and result.problems == ("evidence-set-name",)


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"effective_uid": 1000}, ("writer-unauthorized",)),
        ({"effective_uid": False}, ("writer-unauthorized",)),
        ({"effective_uid": None}, ("writer-unauthorized",)),
        ({"candidate": None}, ("evidence-candidate-missing",)),
        ({"candidate": V.CANDIDATE + b" "}, ("evidence-candidate-mismatch",)),
        ({"marker": None}, ("evidence-marker-missing",)),
        ({"marker": V.MARKER + b" "}, ("evidence-marker-mismatch",)),
        ({"lock": None}, ("evidence-request",)),
        (
            {"lock": S.LockAcquisition(acquisition_id="d" * 32, acquired_utc=V.ACQUIRED)},
            ("owner-approval-other-acquisition",),
        ),
        ({"host": None}, ("evidence-request",)),
        ({"actors": None}, ("evidence-request",)),
        ({"mounts": None}, ("evidence-request",)),
        ({"mounts": list(V.MOUNTS)}, ("evidence-request",)),
        (
            {"mounts": tuple(
                dataclasses.replace(m, mount_id=m.mount_id + 1) for m in V.MOUNTS
            )},
            ("evidence-mount-table-changed",),
        ),
        ({"clock": lambda: V.WINDOW_ENDS}, ()),
        ({"clock": lambda: V.WINDOW_ENDS + V.TICK}, ("evidence-publication-deadline",)),
        ({"clock": lambda: None}, ("evidence-request",)),
        ({"clock": lambda: V.PUBLISH_AT.replace(tzinfo=None)}, ("evidence-request",)),
    ],
)
def test_each_forwarded_value_gets_exactly_the_policys_answer(
    reviewable: World, changes, expected
) -> None:
    result = review(**changes)
    assert result.problems == expected == policy_alone(BUNDLE, **changes)
    # A semantic refusal is a review of the loaded bundle, never an exception.
    assert result.files == BUNDLE and result.standing_blockers == BLOCKERS


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("evidence-tm-1.bin", ("evidence-manifest-mismatch",)),
        ("activation-facts.json", ("evidence-facts-malformed",)),
        ("core-manifest.json", ("evidence-manifest-mismatch",)),
        ("owner-approval.json", ("owner-approval-malformed",)),
    ],
)
def test_altered_bytes_on_disk_are_loaded_and_semantically_refused(
    reviewable: World, name, expected
) -> None:
    refill(reviewable, name, b"synthetic alteration\n")
    result = review()
    assert result.problems == expected == policy_alone(result.files)
    assert {one.name: one.raw for one in result.files}[name] == b"synthetic alteration\n"


@pytest.mark.parametrize(("field", "value"), BAD_IDS)
def test_an_inexact_identifier_is_an_observation_refusal_not_a_problem(
    field, value, monkeypatch
) -> None:
    for name in ("_read_mount_table", "_walk", "_read_content"):
        monkeypatch.setattr(H, name, lambda *a: pytest.fail("read"))
    with pytest.raises(O.ObservationRefused) as caught:
        review(**{field: value, **uncalled(monkeypatch)})
    assert (caught.value.reason, caught.value.subject) == ("request", "request")


@pytest.mark.parametrize(
    "error",
    [
        O.ObservationRefused("changed", "mount-table"),
        O.ObservationRefused("policy", "evidence-set"),
        O.ObservationRefused("inaccessible", "evidence-set"),
        S.PolicyRefused("synthetic"), RuntimeError("synthetic"), MemoryError(),
        KeyboardInterrupt(), SystemExit(1),
    ],
    ids=lambda error: type(error).__name__,
)
def test_whatever_the_load_raises_passes_through_and_nothing_else_is_called(
    error, monkeypatch
) -> None:
    calls: list[int] = []

    def failing(**kwargs):
        calls.append(1)
        raise error

    monkeypatch.setattr(H, "load_evidence_set", failing)
    with pytest.raises(type(error)) as caught:
        review(**uncalled(monkeypatch))
    assert caught.value is error and calls == [1]


def test_a_missing_set_is_an_observation_refusal(reviewable: World, monkeypatch) -> None:
    with pytest.raises(O.ObservationRefused) as caught:
        review(attempt_id="e" * 32, **uncalled(monkeypatch))
    assert (caught.value.reason, caught.value.subject) == ("missing", "evidence-set")


def test_a_set_short_of_the_filesystem_policy_is_never_judged_semantically(
    reviewable: World, monkeypatch
) -> None:
    os.chmod(reviewable.directory / "marker.json", 0o440)
    never_read(monkeypatch)
    with pytest.raises(O.ObservationRefused) as caught:
        review(**uncalled(monkeypatch))
    assert (caught.value.reason, caught.value.subject) == ("policy", "evidence-set")


def test_a_change_during_the_load_is_never_judged_semantically(
    reviewable: World, monkeypatch
) -> None:
    done = at_read(
        monkeypatch, 34, "after", lambda: change_table(reviewable, "under-the-root")
    )
    with pytest.raises(O.ObservationRefused) as caught:
        review(**uncalled(monkeypatch))
    assert done and (caught.value.reason, caught.value.subject) == ("changed", "mount-table")


@pytest.mark.parametrize("raised", [RuntimeError, KeyboardInterrupt])
@pytest.mark.parametrize("which", ["clock", "policy"])
def test_a_failing_clock_or_policy_passes_through_and_yields_no_review(
    which, raised, monkeypatch
) -> None:
    calls = spied(monkeypatch)
    error = raised("synthetic")

    def failing(*args, **kwargs):
        raise error

    changes = {}
    if which == "clock":
        changes["clock"] = failing
    else:
        monkeypatch.setattr(H, "pre_publication_problems", failing)
    monkeypatch.setattr(H, "PrePublicationSetReview", lambda **k: pytest.fail("reviewed"))
    with pytest.raises(raised) as caught:
        review(**changes)
    assert caught.value is error
    assert [call[0] for call in calls] == ["load"]


def test_a_clock_that_cannot_be_called_yields_no_review(monkeypatch) -> None:
    calls = spied(monkeypatch)
    with pytest.raises(TypeError):
        review(clock=V.PUBLISH_AT)
    assert [call[0] for call in calls] == ["load"]


def test_later_bytes_are_neither_judged_nor_returned(reviewable: World, monkeypatch) -> None:
    """The set is changed after the load and before the judgement: the review is of
    what was loaded. Nothing is read again, and nothing is kept for the next call."""
    reads: list[int] = []
    real = H._read_content

    def counted(*args):
        reads.append(1)
        return real(*args)

    monkeypatch.setattr(H, "_read_content", counted)

    def alter_then_tell():
        refill(reviewable, "evidence-tm-1.bin", b"synthetic later bytes\n")
        return V.PUBLISH_AT

    first = review(clock=alter_then_tell)
    assert len(reads) == 34 and first.files == BUNDLE and first.problems == ()
    second = review()
    assert len(reads) == 68
    assert second.problems == ("evidence-manifest-mismatch",) and second.files != first.files
    assert first.files == BUNDLE and first.problems == ()


def test_reviewing_writes_locks_logs_and_prints_nothing(
    reviewable: World, monkeypatch, capsys, caplog
) -> None:
    review()  # anything imported lazily is imported before the traps are set
    paths = (reviewable.root, reviewable.directory,
             *(reviewable.directory / name for name in NAMES))

    def snapshot() -> list:
        return [
            (str(p), i.st_mode, i.st_size, i.st_nlink, i.st_mtime_ns, i.st_ctime_ns)
            for p in paths for i in (os.lstat(p),)
        ]

    def forbidden(*args, **kwargs):
        raise AssertionError("side effect")

    opened: list[tuple[str, int]] = []
    real_open = os.open

    def open_spy(name, flags, *args, **kwargs):
        opened.append((str(name), flags))
        return real_open(name, flags, *args, **kwargs)

    before = snapshot()
    caplog.set_level(0)
    with monkeypatch.context() as inner:
        inner.setattr(os, "open", open_spy)
        for name in (
            "write", "pwrite", "rename", "replace", "unlink", "remove", "rmdir", "mkdir",
            "link", "symlink", "chmod", "chown", "utime", "truncate", "ftruncate", "fsync",
            "setxattr", "removexattr", "system", "fork", "geteuid", "getuid",
        ):
            inner.setattr(os, name, forbidden)
        inner.setattr(fcntl, "flock", forbidden)
        inner.setattr(fcntl, "lockf", forbidden)
        inner.setattr(socket, "socket", forbidden)
        inner.setattr(builtins, "open", forbidden)
        inner.setattr(io, "open", forbidden)
        result = review()
    assert result.problems == () and snapshot() == before
    assert capsys.readouterr() == ("", "") and caplog.records == []
    assert all(flags & os.O_ACCMODE == os.O_RDONLY for _name, flags in opened)
    # No keeper path, candidate, marker or lock is looked for.
    names = {name for name, _flags in opened}
    keeper = S.KEEPER.rsplit("/", 1)[1]
    assert not names & {S.KEEPER, keeper, S.LOCK_NAME, S.CANDIDATE_NAME, S.MARKER_NAME}


def test_a_review_does_not_show_the_content_in_its_repr(reviewable: World) -> None:
    result = review()
    shown = repr(result)
    assert V.NAME in shown and "files" not in shown and "EvidenceFile" not in shown
    assert "Synthetic" not in shown


# --- a review built by hand -------------------------------------------------------------


class Pair(tuple):
    pass


class FileLike(S.EvidenceFile):
    pass


def hand_built(kind: type = H.PrePublicationSetReview, **changes):
    return kind(**{"directory_name": V.NAME, "files": BUNDLE, "problems": (), **changes})


#: Each review type and the code its construction refuses with.
REVIEW_TYPES = [
    (H.PrePublicationSetReview, "set-review"),
    (H.RetainedActivationSetReview, "retained-set-review"),
]


def with_first(**changes) -> tuple:
    return (dataclasses.replace(BUNDLE[0], **changes), *BUNDLE[1:])


@pytest.mark.parametrize(("kind", "_code"), REVIEW_TYPES)
def test_a_review_is_a_closed_immutable_value(kind, _code) -> None:
    fields = dataclasses.fields(kind)
    assert [f.name for f in fields] == ["directory_name", "files", "problems"]
    assert all(f.default is dataclasses.MISSING for f in fields)
    made = hand_built(kind)
    assert not hasattr(made, "__dict__") and made.files is BUNDLE
    for name in ("directory_name", "files", "problems"):
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(made, name, None)
    with pytest.raises(TypeError):
        kind(V.NAME, BUNDLE, ())
    with pytest.raises(TypeError):
        hand_built(kind, standing_blockers=())


def test_the_two_review_types_are_distinct() -> None:
    """Neither is, or passes for, the other."""
    first, second = (kind for kind, _code in REVIEW_TYPES)
    assert not issubclass(first, second) and not issubclass(second, first)
    assert first.__bases__ == second.__bases__ == (object,)
    assert hand_built(first) != hand_built(second)


@pytest.mark.parametrize(("kind", "_code"), REVIEW_TYPES)
@pytest.mark.parametrize("problems", [(), ("synthetic-code",), ("writer-unauthorized",)])
def test_no_stated_problems_change_the_standing_blockers(problems, kind, _code) -> None:
    """A well-formed hand-built review is accepted: **shape is not origin**, and it
    still carries every blocker."""
    assert hand_built(kind, problems=problems).standing_blockers == BLOCKERS


@pytest.mark.parametrize(("kind", "code"), REVIEW_TYPES)
@pytest.mark.parametrize(
    "changes",
    [
        *({"directory_name": value} for value in (
            None, b"x", "", Text(V.NAME), V.ACTIVATION, V.ATTEMPT, f"{V.ACTIVATION}.",
            f"{V.NAME}.x", f"{V.NAME}/", f"{V.NAME}\n", f"/synthetic/{V.NAME}",
        )),
        *({"files": value} for value in (
            None, (), list(BUNDLE), Pair(BUNDLE), BUNDLE[:-1], (*BUNDLE, BUNDLE[0]),
            tuple(reversed(BUNDLE)), (BUNDLE[1], BUNDLE[0], *BUNDLE[2:]),
            (BUNDLE[0], BUNDLE[0], *BUNDLE[2:]), (None,) * 17, (None,) * 100_000,
            (None, *BUNDLE[1:]), ((BUNDLE[0].name, BUNDLE[0].raw), *BUNDLE[1:]),
            (FileLike(name=BUNDLE[0].name, raw=BUNDLE[0].raw), *BUNDLE[1:]),
            with_first(name=Text(BUNDLE[0].name)), with_first(name="synthetic-unknown"),
            with_first(name=None), with_first(raw=bytearray(b"x")), with_first(raw="x"),
            with_first(raw=None), with_first(raw=b""),
            with_first(raw=b"x" * (S.SET_FILES[BUNDLE[0].name] + 1)),
        )),
        *({"problems": value} for value in (
            None, [], "synthetic-code", ("",), (None,), (b"x",), (Text("x"),),
            ("synthetic-code", 1), Pair(("synthetic-code",)),
        )),
    ],
)
def test_a_malformed_review_cannot_be_built(changes, kind, code) -> None:
    with pytest.raises(S.PolicyRefused) as caught:
        hand_built(kind, **changes)
    assert caught.value.args == (code,)
    with pytest.raises(S.PolicyRefused):
        dataclasses.replace(hand_built(kind), **changes)


@pytest.mark.parametrize(
    ("files", "answer"),
    [
        (list(BUNDLE), ()), (BUNDLE[:-1], ()), (None, ()),
        (BUNDLE, None), (BUNDLE, []), (BUNDLE, ("",)),
    ],
)
def test_a_malformed_answer_of_either_operation_yields_no_review(
    files, answer, monkeypatch
) -> None:
    calls = spied(monkeypatch, files, answer)
    with pytest.raises(S.PolicyRefused):
        review()
    assert [call[0] for call in calls] == ["load", "policy"]


# --- the retained-activation semantic review --------------------------------------------
#
# The same invented set. Nothing is adopted, recovered or published by any of this.

#: What the caller states and the retained review only forwards.
RETAINED_FORWARDED = ("candidate", "marker", "host", "actors", "effective_uid")


def retained_stated(**changes) -> dict:
    return {
        "candidate": V.CANDIDATE, "marker": V.MARKER, "host": V.HOST, "actors": V.ACTORS,
        "effective_uid": 0, "clock": lambda: V.JUDGED_AT, **changes,
    }


def recover_review(**changes):
    return H.review_evidence_set_retained_activation(
        **{**REVIEW_IDS, **retained_stated(), **changes}
    )


def retained_alone(files, **changes) -> tuple[str, ...]:
    """The unchanged retained policy, asked directly with the same values."""
    values = {**retained_stated(), "directory_name": V.NAME, **changes}
    clock = values.pop("clock")
    return S.retained_activation_problems(files, now=clock(), **values)


def retained_spied(monkeypatch, files=BUNDLE, answer=()) -> list:
    """Replace the load and the retained policy, recording every call. The other
    policy must not be reached."""
    calls: list = []

    def fake_load(*args, **kwargs):
        calls.append(("load", args, kwargs))
        return files

    def fake_policy(*args, **kwargs):
        calls.append(("policy", args, kwargs))
        return answer

    monkeypatch.setattr(H, "load_evidence_set", fake_load)
    monkeypatch.setattr(H, "retained_activation_problems", fake_policy)
    monkeypatch.setattr(H, "pre_publication_problems", lambda *a, **k: pytest.fail("other"))
    return calls


def retained_uncalled(monkeypatch) -> dict:
    """A policy and a clock that must not be reached. Returns the clock argument."""
    monkeypatch.setattr(
        H, "retained_activation_problems", lambda *a, **k: pytest.fail("judged")
    )
    return {"clock": lambda: pytest.fail("clock read")}


def test_the_retained_review_takes_only_what_the_load_and_the_policy_need() -> None:
    parameters = inspect.signature(H.review_evidence_set_retained_activation).parameters
    assert list(parameters) == ["activation_id", "attempt_id", *RETAINED_FORWARDED, "clock"]
    for parameter in parameters.values():
        assert parameter.kind is inspect.Parameter.KEYWORD_ONLY
        assert parameter.default is inspect.Parameter.empty
    policy = set(inspect.signature(S.retained_activation_problems).parameters)
    assert policy - {"files", "directory_name", "now"} == set(RETAINED_FORWARDED)
    # The retained policy takes no lock acquisition and no mount table, so neither
    # does the review.
    assert not {"lock", "mounts"} & (policy | set(parameters))
    assert H.retained_activation_problems is S.retained_activation_problems


@pytest.mark.parametrize(
    "extra", ["lock", "mounts", "files", "bundle", "directory_name", "root", "path",
              "names", "caps", "now", "blockers", "review", "marker_path", "relax"],
)
def test_nothing_else_can_be_supplied_to_the_retained_review(extra, monkeypatch) -> None:
    calls = retained_spied(monkeypatch)
    with pytest.raises(TypeError):
        recover_review(**{extra: BUNDLE})
    assert calls == []


@pytest.mark.parametrize("missing", [*REVIEW_IDS, *RETAINED_FORWARDED, "clock"])
def test_every_input_of_the_retained_review_must_be_stated(missing, monkeypatch) -> None:
    calls = retained_spied(monkeypatch)
    values = {**REVIEW_IDS, **retained_stated()}
    del values[missing]
    with pytest.raises(TypeError):
        H.review_evidence_set_retained_activation(**values)
    assert calls == []


def test_the_retained_review_takes_no_positional_input(monkeypatch) -> None:
    calls = retained_spied(monkeypatch)
    with pytest.raises(TypeError):
        H.review_evidence_set_retained_activation(V.ACTIVATION, V.ATTEMPT, **retained_stated())
    assert calls == []


def test_one_load_then_the_clock_then_one_retained_judgement_of_that_very_tuple(
    monkeypatch,
) -> None:
    files = tuple(list(BUNDLE))
    answer = ("synthetic-code",)
    calls = retained_spied(monkeypatch, files, answer)
    values = {name: object() for name in RETAINED_FORWARDED}
    instant = object()

    def clock():
        calls.append(("clock", (), {}))
        return instant

    result = H.review_evidence_set_retained_activation(**REVIEW_IDS, **values, clock=clock)
    assert [call[0] for call in calls] == ["load", "clock", "policy"]
    (_, load_args, load_kwargs), _, (_, args, kwargs) = calls
    assert load_args == () and load_kwargs.keys() == REVIEW_IDS.keys()
    for name, value in REVIEW_IDS.items():
        assert load_kwargs[name] is value
    assert len(args) == 1 and args[0] is files
    assert kwargs.keys() == {*RETAINED_FORWARDED, "directory_name", "now"}
    for name, value in values.items():
        assert kwargs[name] is value, name
    assert kwargs["now"] is instant and kwargs["directory_name"] == V.NAME
    assert type(result) is H.RetainedActivationSetReview
    assert result.files is files and result.problems is answer
    assert result.directory_name == V.NAME == f"{V.ACTIVATION}.{V.ATTEMPT}"


def test_a_consistent_set_has_no_retained_problem_and_every_blocker_stands(
    reviewable: World,
) -> None:
    result = recover_review()
    assert result.problems == () and result.files == BUNDLE
    assert result.directory_name == V.NAME
    assert result.standing_blockers is H.BLOCKERS and H.BLOCKERS == BLOCKERS
    assert "evidence-set-content-unverified" in result.standing_blockers
    assert P.HOST_UNATTESTED[0] in result.standing_blockers
    # The metadata judgement of the same set is what it was.
    found = H.observe_evidence_set(**REVIEW_IDS)
    assert H.evidence_set_problems(found, **REVIEW_IDS) == BLOCKERS


def test_the_two_reviews_apply_their_own_judgement_to_the_same_set(
    reviewable: World,
) -> None:
    """After the publication window the retained judgement still has no problem and
    the pre-publication one does."""
    later = {"clock": lambda: V.JUDGED_AT}
    assert recover_review(**later).problems == ()
    assert review(**later).problems == ("evidence-publication-deadline",)
    assert review().problems == ()


def test_neither_review_nor_any_other_operation_reaches_the_other_judgement(
    reviewable: World, monkeypatch
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("other judgement")

    with monkeypatch.context() as inner:
        inner.setattr(H, "pre_publication_problems", forbidden)
        inner.setattr(H, "review_evidence_set_pre_publication", forbidden)
        assert recover_review().problems == ()
    with monkeypatch.context() as inner:
        inner.setattr(H, "retained_activation_problems", forbidden)
        inner.setattr(H, "review_evidence_set_retained_activation", forbidden)
        assert review().problems == ()
        assert H.load_evidence_set(**REVIEW_IDS) == BUNDLE
        found = H.observe_evidence_set(**REVIEW_IDS)
        assert H.evidence_set_problems(found, **REVIEW_IDS) == BLOCKERS


def test_the_real_load_is_made_once_and_its_tuple_is_what_the_retained_policy_judges(
    reviewable: World, monkeypatch
) -> None:
    loaded: list = []
    judged_files: list = []
    order: list[str] = []
    real_load, real_policy = H.load_evidence_set, H.retained_activation_problems
    real_read, real_release = H._read_content, H._release

    def load_spy(**kwargs):
        order.append("load")
        loaded.append(real_load(**kwargs))
        return loaded[-1]

    def policy_spy(files, **kwargs):
        order.append("policy")
        judged_files.append(files)
        return real_policy(files, **kwargs)

    def read_spy(*args):
        order.append("read")
        return real_read(*args)

    def release_spy(fds):
        order.append("release")
        return real_release(fds)

    def clock():
        order.append("clock")
        return V.JUDGED_AT

    for name, spy in (
        ("load_evidence_set", load_spy), ("retained_activation_problems", policy_spy),
        ("_read_content", read_spy), ("_release", release_spy),
    ):
        monkeypatch.setattr(H, name, spy)
    result = recover_review(clock=clock)
    assert order == ["load", *["read"] * 34, "release", "clock", "policy"]
    assert len(loaded) == len(judged_files) == 1
    assert judged_files[0] is loaded[0] is result.files
    assert result.problems == ()


def test_the_retained_review_loads_and_judges_only_the_derived_directory(
    reviewable: World,
) -> None:
    other_name = f"{V.ACTIVATION}.{OTHER_ATTEMPT}"
    contents = {**V.sealed(), "evidence-tm-1.bin": b"synthetic other set\n"}
    placed(reviewable, other_name, contents)
    other = recover_review(attempt_id=OTHER_ATTEMPT)
    assert other.directory_name == other_name
    assert {one.name: one.raw for one in other.files} == contents
    assert other.problems == retained_alone(other.files, directory_name=other_name) != ()
    first = recover_review()
    assert first.directory_name == V.NAME and first.files == BUNDLE and first.problems == ()


def test_a_copy_under_another_attempts_name_is_a_retained_semantic_problem(
    reviewable: World,
) -> None:
    placed(reviewable, f"{V.ACTIVATION}.{OTHER_ATTEMPT}", V.sealed())
    result = recover_review(attempt_id=OTHER_ATTEMPT)
    assert result.files == BUNDLE and result.problems == ("evidence-set-name",)


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"effective_uid": 1000}, ("writer-unauthorized",)),
        ({"effective_uid": False}, ("writer-unauthorized",)),
        ({"effective_uid": None}, ("writer-unauthorized",)),
        ({"candidate": None}, ("evidence-candidate-missing",)),
        ({"candidate": V.CANDIDATE + b" "}, ("evidence-candidate-mismatch",)),
        ({"candidate": bytearray(V.CANDIDATE)}, ("evidence-candidate-mismatch",)),
        ({"marker": None}, ("evidence-marker-missing",)),
        ({"marker": V.MARKER + b" "}, ("evidence-marker-mismatch",)),
        ({"host": None}, ("evidence-request",)),
        ({"host": "synthetic-host"}, ("evidence-request",)),
        ({"actors": None}, ("evidence-request",)),
        (
            {"actors": dataclasses.replace(
                V.ACTORS, owners=frozenset({("Synthetic Other", S.OWNER_ROLE)})
            )},
            ("owner-approval-owner-unauthorized",),
        ),
        ({"clock": lambda: V.APPROVAL_EXPIRES - V.TICK}, ()),
        ({"clock": lambda: V.APPROVAL_EXPIRES}, ("owner-approval-expired",)),
        ({"clock": lambda: None}, ("evidence-request",)),
        ({"clock": lambda: V.JUDGED_AT.replace(tzinfo=None)}, ("evidence-request",)),
    ],
)
def test_each_forwarded_value_gets_exactly_the_retained_policys_answer(
    reviewable: World, changes, expected
) -> None:
    result = recover_review(**changes)
    assert result.problems == expected == retained_alone(BUNDLE, **changes)
    # A semantic refusal is a review of the loaded bundle, never an exception.
    assert result.files == BUNDLE and result.standing_blockers == BLOCKERS


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"host": dataclasses.replace(V.HOST, boot_id_sha256="3" * 64)}, "evidence-host"),
        ({"clock": lambda: V.EXPIRES}, "activation-candidate-expired"),
    ],
    ids=["another-boot", "candidate-expired"],
)
def test_another_host_or_an_expired_candidate_is_a_retained_semantic_problem(
    reviewable: World, changes, code
) -> None:
    result = recover_review(**changes)
    assert code in result.problems
    assert result.problems == retained_alone(BUNDLE, **changes)
    assert result.files == BUNDLE and result.standing_blockers == BLOCKERS


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("evidence-tm-1.bin", ("evidence-manifest-mismatch",)),
        ("activation-facts.json", ("evidence-facts-malformed",)),
        ("core-manifest.json", ("evidence-manifest-mismatch",)),
        ("owner-approval.json", ("owner-approval-malformed",)),
    ],
)
def test_altered_bytes_on_disk_are_loaded_and_refused_by_the_retained_policy(
    reviewable: World, name, expected
) -> None:
    refill(reviewable, name, b"synthetic alteration\n")
    result = recover_review()
    assert result.problems == expected == retained_alone(result.files)
    assert {one.name: one.raw for one in result.files}[name] == b"synthetic alteration\n"


@pytest.mark.parametrize(("field", "value"), BAD_IDS)
def test_an_inexact_identifier_is_not_a_retained_problem(field, value, monkeypatch) -> None:
    for name in ("_read_mount_table", "_walk", "_read_content"):
        monkeypatch.setattr(H, name, lambda *a: pytest.fail("read"))
    with pytest.raises(O.ObservationRefused) as caught:
        recover_review(**{field: value, **retained_uncalled(monkeypatch)})
    assert (caught.value.reason, caught.value.subject) == ("request", "request")


@pytest.mark.parametrize(
    "error",
    [
        O.ObservationRefused("changed", "mount-table"),
        O.ObservationRefused("policy", "evidence-set"),
        O.ObservationRefused("inaccessible", "evidence-set"),
        S.PolicyRefused("synthetic"), RuntimeError("synthetic"), MemoryError(),
        KeyboardInterrupt(), SystemExit(1),
    ],
    ids=lambda error: type(error).__name__,
)
def test_whatever_the_load_raises_passes_through_the_retained_review(
    error, monkeypatch
) -> None:
    calls: list[int] = []

    def failing(**kwargs):
        calls.append(1)
        raise error

    monkeypatch.setattr(H, "load_evidence_set", failing)
    with pytest.raises(type(error)) as caught:
        recover_review(**retained_uncalled(monkeypatch))
    assert caught.value is error and calls == [1]


def test_a_missing_set_is_not_a_retained_problem(reviewable: World, monkeypatch) -> None:
    with pytest.raises(O.ObservationRefused) as caught:
        recover_review(attempt_id="e" * 32, **retained_uncalled(monkeypatch))
    assert (caught.value.reason, caught.value.subject) == ("missing", "evidence-set")


def test_a_set_short_of_the_filesystem_policy_never_reaches_the_retained_policy(
    reviewable: World, monkeypatch
) -> None:
    os.chmod(reviewable.directory / "marker.json", 0o440)
    never_read(monkeypatch)
    with pytest.raises(O.ObservationRefused) as caught:
        recover_review(**retained_uncalled(monkeypatch))
    assert (caught.value.reason, caught.value.subject) == ("policy", "evidence-set")


def test_a_change_during_the_load_never_reaches_the_retained_policy(
    reviewable: World, monkeypatch
) -> None:
    done = at_read(
        monkeypatch, 34, "after", lambda: change_table(reviewable, "under-the-root")
    )
    with pytest.raises(O.ObservationRefused) as caught:
        recover_review(**retained_uncalled(monkeypatch))
    assert done and (caught.value.reason, caught.value.subject) == ("changed", "mount-table")


@pytest.mark.parametrize(
    "error",
    [
        O.ObservationRefused("changed", "mount-table"), RuntimeError("synthetic"),
        KeyboardInterrupt(),
    ],
    ids=lambda error: type(error).__name__,
)
@pytest.mark.parametrize("which", ["clock", "policy"])
def test_a_failing_clock_or_retained_policy_yields_no_review(
    which, error, monkeypatch
) -> None:
    """An observation refusal included: nothing is caught or made a problem."""
    calls = retained_spied(monkeypatch)

    def failing(*args, **kwargs):
        raise error

    changes = {}
    if which == "clock":
        changes["clock"] = failing
    else:
        monkeypatch.setattr(H, "retained_activation_problems", failing)
    monkeypatch.setattr(H, "RetainedActivationSetReview", lambda **k: pytest.fail("reviewed"))
    with pytest.raises(type(error)) as caught:
        recover_review(**changes)
    assert caught.value is error
    assert [call[0] for call in calls] == ["load"]


def test_a_retained_clock_that_cannot_be_called_yields_no_review(monkeypatch) -> None:
    calls = retained_spied(monkeypatch)
    with pytest.raises(TypeError):
        recover_review(clock=V.JUDGED_AT)
    assert [call[0] for call in calls] == ["load"]


@pytest.mark.parametrize(
    ("files", "answer"),
    [
        (list(BUNDLE), ()), (BUNDLE[:-1], ()), (None, ()),
        (BUNDLE, None), (BUNDLE, []), (BUNDLE, ("",)),
    ],
)
def test_a_malformed_answer_of_either_part_yields_no_retained_review(
    files, answer, monkeypatch
) -> None:
    calls = retained_spied(monkeypatch, files, answer)
    with pytest.raises(S.PolicyRefused) as caught:
        recover_review()
    assert caught.value.args == ("retained-set-review",)
    assert [call[0] for call in calls] == ["load", "policy"]


def test_the_retained_review_judges_what_it_loaded_and_keeps_nothing(
    reviewable: World, monkeypatch
) -> None:
    """The set is changed after the load and before the judgement: the review is of
    what was loaded. The next call loads again."""
    reads: list[int] = []
    real = H._read_content

    def counted(*args):
        reads.append(1)
        return real(*args)

    monkeypatch.setattr(H, "_read_content", counted)

    def alter_then_tell():
        refill(reviewable, "evidence-tm-1.bin", b"synthetic later bytes\n")
        return V.JUDGED_AT

    first = recover_review(clock=alter_then_tell)
    assert len(reads) == 34 and first.files == BUNDLE and first.problems == ()
    second = recover_review()
    assert len(reads) == 68
    assert second.problems == ("evidence-manifest-mismatch",) and second.files != first.files
    assert first.files == BUNDLE and first.problems == ()


def test_the_retained_review_writes_locks_logs_and_prints_nothing(
    reviewable: World, monkeypatch, capsys, caplog
) -> None:
    recover_review()  # anything imported lazily is imported before the traps are set
    paths = (reviewable.root, reviewable.directory,
             *(reviewable.directory / name for name in NAMES))

    def snapshot() -> list:
        return [
            (str(p), i.st_mode, i.st_size, i.st_nlink, i.st_mtime_ns, i.st_ctime_ns)
            for p in paths for i in (os.lstat(p),)
        ]

    def forbidden(*args, **kwargs):
        raise AssertionError("side effect")

    opened: list[tuple[str, int]] = []
    real_open = os.open

    def open_spy(name, flags, *args, **kwargs):
        opened.append((str(name), flags))
        return real_open(name, flags, *args, **kwargs)

    before = snapshot()
    caplog.set_level(0)
    with monkeypatch.context() as inner:
        inner.setattr(os, "open", open_spy)
        for name in (
            "write", "pwrite", "rename", "replace", "unlink", "remove", "rmdir", "mkdir",
            "link", "symlink", "chmod", "chown", "utime", "truncate", "ftruncate", "fsync",
            "setxattr", "removexattr", "system", "fork", "geteuid", "getuid",
        ):
            inner.setattr(os, name, forbidden)
        inner.setattr(fcntl, "flock", forbidden)
        inner.setattr(fcntl, "lockf", forbidden)
        inner.setattr(socket, "socket", forbidden)
        inner.setattr(builtins, "open", forbidden)
        inner.setattr(io, "open", forbidden)
        result = recover_review()
    assert result.problems == () and snapshot() == before
    assert capsys.readouterr() == ("", "") and caplog.records == []
    assert opened and all(flags & os.O_ACCMODE == os.O_RDONLY for _name, flags in opened)
    # No keeper path, candidate, marker or lock is looked for.
    names = {name for name, _flags in opened}
    keeper = S.KEEPER.rsplit("/", 1)[1]
    assert not names & {S.KEEPER, keeper, S.LOCK_NAME, S.CANDIDATE_NAME, S.MARKER_NAME}


def test_a_retained_review_does_not_show_the_content_in_its_repr(reviewable: World) -> None:
    shown = repr(recover_review())
    assert shown.startswith("RetainedActivationSetReview(") and V.NAME in shown
    assert "files" not in shown and "EvidenceFile" not in shown and "Synthetic" not in shown


# --- containment -----------------------------------------------------------------------


def test_the_module_reads_held_files_only_writes_nothing_and_executes_nothing() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {
        "__future__", "os", "stat", "collections.abc", "dataclasses", "datetime",
        "rp11_evidence_root", "rp11_issuance_observer", "rp11_issuance_policy",
        "rp11_marker_storage_policy",
    }
    imported = {
        a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names
    }
    # No other file reader, parser, semantic judge, identity or writer. The only
    # semantic judges are the two the reviews compose.
    assert not imported & {
        "_read_file", "_read_bounded", "_read_record", "_collect_files", "_list_bundle",
        "observe_issuance", "_set_problems", "_listing", "_manifest", "_approval_problems",
        "activation_problems", "disposal_problems",
        "set_identity", "mutation_authority_problems", "publication_policy_values",
    }
    functions = {f.name: f for f in tree.body if isinstance(f, ast.FunctionDef)}

    def called(function: str) -> list[str]:
        return [
            n.func.id for n in ast.walk(functions[function])
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
        ]

    # Each review calls each of its parts once, in no loop; nothing else judges.
    reviews = {
        "review_evidence_set_pre_publication": (
            "pre_publication_problems", "PrePublicationSetReview",
        ),
        "review_evidence_set_retained_activation": (
            "retained_activation_problems", "RetainedActivationSetReview",
        ),
    }
    judges_and_reviews = {*reviews, *(judge for judge, _kind in reviews.values())}
    for operation, (judge, kind) in reviews.items():
        composed = called(operation)
        for name in ("load_evidence_set", "set_name", "clock", judge, kind):
            assert composed.count(name) == 1, (operation, name)
        assert sorted(composed) == sorted(
            ["load_evidence_set", "set_name", "clock", judge, kind]
        ), operation
        assert not [
            n for n in ast.walk(functions[operation])
            if isinstance(n, (ast.For, ast.While, ast.Try, ast.comprehension))
        ], operation
        assert [name for name in functions if judge in called(name)] == [operation]
    assert not judges_and_reviews & set(
        called("load_evidence_set") + called("observe_evidence_set") + called("_examine")
    )
    # ``os`` lists, reads a held descriptor and closes. Every open goes through the
    # observer helpers.
    assert {
        n.attr for n in ast.walk(tree)
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)
        and n.value.id == "os"
    } == {"scandir", "pread", "close"}
    # ``pread`` is in the one bounded content reader, and nowhere else.
    readers = [
        f.name for f in tree.body if isinstance(f, ast.FunctionDef)
        and any(isinstance(n, ast.Attribute) and n.attr == "pread" for n in ast.walk(f))
    ]
    assert readers == ["_read_content"]
    # The observation never reaches it.
    (observer,) = [
        f for f in tree.body
        if isinstance(f, ast.FunctionDef) and f.name == "observe_evidence_set"
    ]
    assert not {"_read_content", "load_evidence_set"} & {
        n.id for n in ast.walk(observer) if isinstance(n, ast.Name)
    }
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not (names | attributes) & {
        "open", "exec", "eval", "__import__", "environ", "getenv", "read", "read_bytes",
        "read_text", "listdir", "getxattr", "write", "mkdir", "rename", "unlink", "remove",
        "rmdir", "chmod", "chown", "setxattr", "utime", "truncate", "flock", "geteuid",
        "getuid", "system", "popen", "fork", "spawn", "subprocess", "now", "utcnow",
        "sha256", "hashlib", "parse_canonical", "run_pass_a",
    }
    public = [
        n.name for n in tree.body
        if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")
    ]
    assert public == [
        "observe_evidence_set", "load_evidence_set", "review_evidence_set_pre_publication",
        "review_evidence_set_retained_activation", "evidence_set_problems",
    ]
    constants = [
        n.value for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.startswith("/")
        and "\n" not in n.value
    ]
    # The one other is the separator that joins the root and the set name.
    assert [c for c in constants if c != "/"] == ["/proc/self/mountinfo"]


def test_only_the_held_lock_orchestrator_imports_the_module() -> None:
    orchestrator = ROOT / "tools/rp11_evidence_publication.py"
    for relative in ("infra", "tools", "application", "adapters", "domain", "ext", "models",
                     "helpers", "connectors", "main.py", "config.py"):
        target = ROOT / relative
        for path in [target] if target.is_file() else target.rglob("*.py"):
            if path in (MODULE, orchestrator) or "__pycache__" in path.parts:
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
                    assert "rp11_evidence_set" not in ast.dump(node), path
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    assert id(node) in documented or "rp11_evidence_set" not in node.value, path


def test_the_pinned_trust_model_describes_this_module_and_older_records_are_refused() -> None:
    """Codex R1-1: version 4 said no observer or judge covers a set object, which
    this module made untrue. Version 5 said no loader exists, which the content load
    made untrue. Version 6 said the load has no caller, which the pre-publication
    review made untrue. Version 7 said that review is its only caller, which the
    retained review made untrue. Version 8 said no writer exists, which the unwired
    writer precursor made untrue. Version 9 says what is observed, judged, loaded,
    reviewed and written here. Version 9 said that the pre-publication review and the
    writer have no caller, which the unwired held-lock orchestrator made untrue;
    version 10 states it."""
    pin = "44fc5ea476e8999a51aa8367aa32a782542d394b718387648bc815592e724ac2"
    superseded = (
        "1cd5191fbbd0c129ac671f74e9ea7b6fa16fa20464f339a92ed7160cf0757ad3",
        "458cf93e3fe6b1ae08d7fa4196aefc4b1605dd36b25ec335f5d68ade600c7be1",
        "ff39e8a25d0266302f7df86c414ace15063a9c6a13417f335a0176c4121df2b0",
        "98491f3bbdfb5d306a5753c4a83c0024f3e770e198642d1b5cc30712fc4ea2e2",
        "ac1cfe62522e61a38ececc2ba51158379a68d972c6c3f594e0e1f84b6a790d7c",
        "14a92ca8c2623d9523f7e3ffe91c2f854dfd411d7d974109a0035a44b11cb63e",
    )
    assert R.TRUST_MODEL_VERSION == "rp11-mount-residual-trust-model/10"
    assert R.TRUST_MODEL_SHA256 == pin
    assert pin not in superseded
    raw = (ROOT / R.TRUST_MODEL_PATH).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == pin
    text = " ".join(raw.decode("utf-8").split())
    assert "it observes no set directory and no set file" not in text
    assert "nothing observes or judges any of these on a set object" not in text
    assert "No writer or loader exists" not in text
    assert (
        "A separate content load, inert and unwired in the same module as the evidence "
        "set observer, returns the bytes of the files of one selected set whose metadata "
        "passes that judgement; **it verifies nothing they say, removes no blocker and "
        "has read no real host, and its only callers are the two reviews stated next.**"
    ) in text
    assert "**it verifies nothing they say, removes no blocker, has no caller" not in text
    assert "its only caller is the review stated next" not in text
    assert (
        "A retained-activation semantic review, inert and unwired in the same module, "
        "loads one selected set once and gives exactly the loaded files to the pure "
        "retained-activation judgement"
    ) in text
    assert "adopts, recovers and publishes nothing, removes no blocker, has no caller" in text
    assert (
        "A pre-publication semantic review, inert and unwired in the same module, loads "
        "one selected set once and gives exactly the loaded files to the pure "
        "pre-publication judgement"
    ) in text
    assert "publishes nothing, removes no blocker, has no caller" in text
    assert "No writer exists" not in text
    assert (
        "**The only writer is the unwired write-once writer precursor of §2 and the only "
        "loader is the unwired content load of §2; none of these objects is provisioned, "
        "none has been observed on a real host, no real set has been written, and nothing "
        "saves these bytes today.**"
    ) in text
    assert (
        "A write-once storage writer precursor, inert and unwired in its own module "
        "`tools/rp11_evidence_set_writer.py`"
    ) in text
    # What the record now says, each held to the module's own selection.
    assert (
        "The evidence set observer reads, for **one** set that a caller selects by "
        "activation and attempt"
    ) in text
    assert "It reads no file content, looks up no other set and has observed no real host." in (
        text.replace("**", "")
    )
    assert "the names listed in the set directory" in text
    assert "A pure judgement of its facts always ends with blockers" in text
    # The record's TM-8 set is the module's selection, and the module keeps every
    # blocker the record says nothing shows.
    assert len(H.SET_FILES) == 17 == len(S.SET_FILES)
    assert P.HOST_UNATTESTED == ("mount-residual-host-unattested",)
    for blocker in (
        "evidence-set-write-once-history-unproven", "evidence-set-authorship-unauthenticated",
        "evidence-set-content-unverified", "evidence-set-retention-unproven",
        "evidence-set-confirmation-uncovered", "evidence-other-sets-unobserved",
        "mount-residual-host-unattested",
    ):
        assert blocker in H.BLOCKERS


def test_the_largest_observable_mount_text_is_not_called_unbounded(
    world: World, monkeypatch
) -> None:
    """A table filled to the observer's byte limit is read and then judged."""
    accept_this_user(world, monkeypatch)
    text = world.table.read_text()
    prefix, suffix = "999 25 250:250 / /mnt/synthetic rw - ext4 ", " rw\n"
    room = O.MOUNT_TABLE_LIMIT - len(text) - len(prefix) - len(suffix)
    world.table.write_text(f"{text}{prefix}{'a' * room}{suffix}")
    assert world.table.stat().st_size == O.MOUNT_TABLE_LIMIT
    assert judged(world.observe()) == BLOCKERS
