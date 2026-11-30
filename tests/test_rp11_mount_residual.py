"""The bounded mount residual evidence, over synthetic process trees only.

Every "process" here is files and links under ``tmp_path``. The real ``/proc`` is
never read, no mount is made and no namespace is created or entered. Nothing
here is evidence about any host."""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import json
import os
import shutil
from datetime import timedelta, timezone
from pathlib import Path

import pytest

from tests.test_rp11_issuance_policy import (
    ACQUIRED,
    NOW,
    STARTED,
    attempt,
    host,
    issue,
)
from tools import rp11_issuance_observer as O
from tools import rp11_issuance_policy as P
from tools import rp11_mount_residual as M
from tools import rp11_residual_acceptance as R

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_mount_residual.py"

SELF, OTHER = 100, 200
HOST_NS, OTHER_NS, THIRD_NS = 4026531840, 4026532001, 4026532002

#: Parses to the policy tests' synthetic root mount.
ROOT_LINE = "25 1 0:1 / / rw,relatime - ext4 /dev/synthetic rw"
PROC_LINE = "30 25 0:5 / /proc rw - proc proc rw"
BASE = (ROOT_LINE, PROC_LINE)

BEFORE_LOCK = ACQUIRED - timedelta(seconds=30)


def text(lines) -> str:
    return "".join(f"{line}\n" for line in lines)


def table(lines=BASE) -> tuple[P.MountFacts, ...]:
    return O._mounts(text(lines).encode())


def line(
    mount_id: int, point: str, *, dev: int = 1, root: str = "/", parent: int = 25,
    options: str = "rw", fs: str = "ext4", super_options: str = "rw",
) -> str:
    return f"{mount_id} {parent} 0:{dev} {root} {point} {options} - {fs} src {super_options}"


class Tree:
    """A synthetic ``/proc``."""

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir()
        os.symlink(str(SELF), root / "self")
        (root / "uptime").write_text("synthetic\n")

    def task(
        self, pid: int, tid: int | None = None, *, ns: int = HOST_NS, lines=BASE,
        started: int = 500, comm: str = "synthetic",
    ) -> Path:
        base = self.root / str(pid) / "task" / str(tid or pid)
        for name in ("ns", "fd", "fdinfo"):
            (base / name).mkdir(parents=True)
        fields = " ".join(["S", *["0"] * 18, str(started), "0"])
        (base / "stat").write_text(f"{tid or pid} ({comm}) {fields}\n")
        os.symlink(f"mnt:[{ns}]", base / "ns" / "mnt")
        (base / "mountinfo").write_text(text(lines))
        return base

    def descriptor(self, base: Path, number: int, target: str, mnt_id: int | None = 25) -> None:
        os.symlink(target, base / "fd" / str(number))
        if mnt_id is not None:
            (base / "fdinfo" / str(number)).write_text(
                f"pos:\t0\nflags:\t0100000\nmnt_id:\t{mnt_id}\nino:\t7\n"
            )


@pytest.fixture
def tree(tmp_path: Path) -> Tree:
    """The reader and one other process, in one namespace, with one view."""
    built = Tree(tmp_path / "proc")
    built.task(SELF)
    built.task(OTHER)
    return built


def clock(*instants):
    remaining = list(instants or (BEFORE_LOCK, BEFORE_LOCK + timedelta(seconds=1)))
    return lambda: remaining.pop(0)


def request(tree: Tree, **changes) -> M.ResidualRequest:
    values = {"proc_root": str(tree.root), "mounts": table(), "attempt": attempt(), **changes}
    return M.ResidualRequest(**values)


def collect(tree: Tree, *, at=None, **changes) -> M.RetainedEvidence:
    return M.collect_residual_evidence(request(tree, **changes), clock=at or clock())


def read(retained: M.RetainedEvidence, **changes):
    values = {
        "sha256": retained.sha256, "mounts": table(), "attempt": attempt(), "now": NOW, **changes,
    }
    return M.read_findings(retained.raw, **values)


def findings(tree: Tree, *, lines=BASE) -> dict[str, M.ResidualFinding]:
    retained = collect(tree, mounts=table(lines))
    return {f.residual: f for f in read(retained, mounts=table(lines))}


def reasons(tree: Tree, **changes) -> dict[str, tuple[str, ...]]:
    return {name: f.reasons for name, f in findings(tree, **changes).items()}


OTHER_NAMESPACES, UNLISTED, IDMAPPING, STACKED = P.MOUNT_RESIDUALS


def refused(reason: str, call) -> None:
    with pytest.raises(M.ResidualRefused) as caught:
        call()
    assert caught.value.reason == reason
    assert str(caught.value) == reason


# --- what a clean snapshot says: nothing is cleared -----------------------------------


def test_a_snapshot_with_nothing_seen_is_unsupported_for_every_residual_never_clear(tree) -> None:
    found = findings(tree)
    assert tuple(found) == P.MOUNT_RESIDUALS == tuple(M.LIMITATIONS)
    for name, finding in found.items():
        assert (finding.status, finding.reasons) == (M.UNSUPPORTED, ()), name
        assert finding.limitations == M.LIMITATIONS[name] and finding.limitations, name


def test_collected_evidence_is_accepted_and_the_issue_is_still_refused(tmp_path) -> None:
    """Every residual is ``unsupported``, so the record accepts; the missing host
    attestation still stops the issue."""
    built = Tree(tmp_path / "proc")
    built.task(SELF, lines=(ROOT_LINE,))
    mounts = table((ROOT_LINE,))
    assert mounts == host().mounts
    retained = collect(built, mounts=mounts)
    assert retained.sha256 == hashlib.sha256(retained.raw).hexdigest()
    evidence = R.accept_residuals(
        retained.raw, sha256=retained.sha256, mounts=mounts, attempt=attempt(),
        now=BEFORE_LOCK + timedelta(seconds=2),
    )
    assert (evidence.snapshot, evidence.snapshot_sha256) == (retained.raw, retained.sha256)
    assert P.publication_problems(issue(mount_residual=evidence), now=NOW) == (
        "mount-residual-host-unattested",
    )


def test_the_retained_bytes_bind_table_attempt_timing_namespace_and_processes(tree) -> None:
    document = json.loads(collect(tree).raw)
    assert document["schema"] == M.SCHEMA
    assert [m["point"] for m in document["mounts"]] == ["/", "/proc"]
    assert set(document["mounts"][0]) == {f.name for f in dataclasses.fields(P.MountFacts)}
    assert document["attempt_id"] == attempt().attempt_id
    assert document["attempt_started_utc"] == STARTED.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    assert document["collected_from_utc"] < document["collected_to_utc"]
    assert (document["collector_pid"], document["collector_namespace"]) == (SELF, HOST_NS)
    assert [(t["pid"], t["tid"], t["started"], t["state"], t["namespace"], t["view"])
            for t in document["tasks"]] == [
        (SELF, SELF, 500, "inspected", HOST_NS, 0), (OTHER, OTHER, 500, "inspected", HOST_NS, 0),
    ]
    assert [v["namespace"] for v in document["views"]] == [HOST_NS]
    assert document["subjects"] == list(M.SUBJECTS)
    assert [f["status"] for f in document["findings"]] == ["unsupported"] * 4


def test_the_same_tree_gives_the_same_bytes_and_collection_changes_nothing(tree) -> None:
    def state():
        return sorted(
            (str(p.relative_to(tree.root)), p.lstat().st_mode, p.lstat().st_mtime_ns,
             p.lstat().st_size)
            for p in tree.root.rglob("*")
        )

    before = state()
    assert collect(tree) == collect(tree)
    assert state() == before


def test_no_process_name_or_descriptor_target_is_retained(tree) -> None:
    base = tree.task(300, comm="secret-name) R 9")
    tree.descriptor(base, 3, "/home/someone/secret-target")
    retained = collect(tree)
    assert b"secret" not in retained.raw
    assert [t["started"] for t in json.loads(retained.raw)["tasks"]] == [500, 500, 500]


# --- other mount namespaces -----------------------------------------------------------


@pytest.mark.parametrize(
    "extra,expected",
    [
        (line(40, "/mnt/copy", root="/var/lib/fb-rp11-approval"), ("alias-in-another-view",)),
        (line(40, "/mnt/lib", root="/var/lib"), ("alias-in-another-view",)),
        (line(40, "/mnt/one", root="/var/lib/fb-rp11-inputs/x"), ("alias-in-another-view",)),
        (line(40, "/mnt/all", root="/"), ("alias-in-another-view",)),
        (line(40, "/var/lib", root="/var/lib", options="rw,idmapped"),
         ("idmapped-in-another-view",)),
        (line(40, "/mnt/gone", root="gone"), ("ambiguous-root-in-another-view",)),
        # The same objects at the same paths, and objects that are not judged.
        (line(40, "/var/lib", root="/var/lib"), ()),
        (line(40, "/tmp", root="/tmp/private"), ()),
        (line(40, "/mnt/disk", dev=9), ()),
    ],
)
def test_what_another_namespace_exposes(tree, extra, expected) -> None:
    tree.task(300, ns=OTHER_NS, lines=(*BASE, extra))
    found = findings(tree)[OTHER_NAMESPACES]
    assert found.reasons == expected
    assert found.status == (M.OPEN if expected else M.UNSUPPORTED)


def test_a_second_view_within_the_readers_namespace_is_judged_too(tree) -> None:
    tree.task(300, lines=(*BASE, line(40, "/mnt/lib", root="/var/lib")))
    assert reasons(tree)[OTHER_NAMESPACES] == ("alias-in-another-view",)


def test_a_thread_in_its_own_namespace_is_inspected(tree) -> None:
    tree.task(OTHER, 201, ns=OTHER_NS, lines=(*BASE, line(40, "/mnt/lib", root="/var/lib")))
    document = json.loads(collect(tree).raw)
    assert [v["namespace"] for v in document["views"]] == [HOST_NS, OTHER_NS]
    assert reasons(tree)[OTHER_NAMESPACES] == ("alias-in-another-view",)


def test_a_mount_inside_a_subject_is_an_object_too(tree) -> None:
    inner = line(41, "/var/lib/fb-rp11-inputs/disk", dev=7)
    lines = (*BASE, inner)
    for pid in (SELF, OTHER):
        (tree.root / f"{pid}/task/{pid}/mountinfo").write_text(text(lines))
    tree.task(300, ns=OTHER_NS, lines=(*BASE, line(40, "/mnt/disk", dev=7)))
    assert reasons(tree, lines=lines)[OTHER_NAMESPACES] == ("alias-in-another-view",)


def test_a_subject_that_cannot_be_resolved_in_the_bound_table_is_open(tree) -> None:
    lines = (line(25, "/", root="odd", parent=1), PROC_LINE)
    for pid in (SELF, OTHER):
        (tree.root / f"{pid}/task/{pid}/mountinfo").write_text(text(lines))
    assert reasons(tree, lines=lines)[OTHER_NAMESPACES] == ("subject-unresolved",)


@pytest.mark.parametrize("how", ["descriptor", "nsfs-mount"])
def test_a_namespace_held_without_an_inspected_task_is_open(tree, how) -> None:
    lines = BASE
    if how == "descriptor":
        tree.descriptor(tree.root / "200/task/200", 3, f"mnt:[{THIRD_NS}]", mnt_id=None)
    else:
        lines = (*BASE, line(42, "/run/held", dev=4, root=f"mnt:[{THIRD_NS}]", fs="nsfs"))
        for pid in (SELF, OTHER):
            (tree.root / f"{pid}/task/{pid}/mountinfo").write_text(text(lines))
    found = reasons(tree, lines=lines)
    assert found[OTHER_NAMESPACES] == ("namespace-held-without-inspected-task",)
    # Once a task in it has been read, it is no longer unaccounted for.
    tree.task(300, ns=THIRD_NS, lines=lines)
    assert reasons(tree, lines=lines)[OTHER_NAMESPACES] == ()


# --- detached, unlisted and later mounts ----------------------------------------------


def test_a_descriptor_on_a_mount_no_table_lists_is_open(tree) -> None:
    tree.descriptor(tree.root / "200/task/200", 3, "/", mnt_id=999)
    found = findings(tree)[UNLISTED]
    assert (found.status, found.reasons) == (M.OPEN, ("descriptor-on-unlisted-mount",))


def test_listed_and_anonymous_descriptors_are_not_reported(tree) -> None:
    base = tree.root / "200/task/200"
    tree.descriptor(base, 3, "/var/log/x", mnt_id=25)
    other = tree.task(300, ns=OTHER_NS, lines=(*BASE, line(40, "/mnt/disk", dev=9)))
    tree.descriptor(other, 4, "/mnt/disk/file", mnt_id=40)  # listed in its own view
    for number, target in enumerate(("socket:[1]", "pipe:[2]", "anon_inode:[eventpoll]"), 5):
        tree.descriptor(base, number, target, mnt_id=None)
    found = findings(tree)[UNLISTED]
    assert (found.status, found.reasons) == (M.UNSUPPORTED, ())
    assert "future-mounts-not-observable" in found.limitations


@pytest.mark.parametrize(
    "namespace", [OTHER_NS, HOST_NS], ids=["another-namespace", "another-root-relative-view"]
)
def test_a_mount_id_is_looked_up_only_in_the_tasks_own_view(tree, namespace) -> None:
    # Another view uses the number; the view of the task that holds it does not.
    tree.task(300, ns=namespace, lines=(*BASE, line(40, "/mnt/disk", dev=9)))
    tree.descriptor(tree.root / "200/task/200", 3, "/mnt/disk/file", mnt_id=40)
    found = findings(tree)[UNLISTED]
    assert (found.status, found.reasons) == (M.OPEN, ("descriptor-on-unlisted-mount",))


def test_a_descriptor_of_a_task_with_no_retained_view_is_not_listed(tree, monkeypatch) -> None:
    base = tree.root / "200/task/200"
    tree.descriptor(base, 3, "/var/log/x", mnt_id=25)
    after_descriptors(
        monkeypatch,
        lambda: (base / "stat").write_text((base / "stat").read_text().replace(" 500 ", " 501 ")),
    )
    assert reasons(tree)[UNLISTED] == ("descriptor-on-unlisted-mount", "task-uninspected")


@pytest.mark.parametrize(
    "changes",
    [
        {"view": None},
        {"view": -1},  # would index the last view
        {"view": 1},
        {"namespace": OTHER_NS},
        {"state": "changed"},  # unread, yet with a view
        {"state": "changed", "view": None},  # unread, yet with a namespace
    ],
    ids=["no-view", "negative", "out-of-range", "other-namespace", "unread-view", "unread-namespace"],
)
def test_a_task_at_odds_with_its_view_is_open_and_lends_nothing(tree, changes) -> None:
    tree.descriptor(tree.root / "200/task/200", 3, "/var/log/x", mnt_id=25)
    retained = collect(tree)
    snapshot = M._read(retained.raw, retained.sha256, table(), attempt(), NOW)
    reader, other = snapshot.tasks
    altered = dataclasses.replace(snapshot, tasks=(reader, dataclasses.replace(other, **changes)))
    found = {f.residual: f for f in M.judge(altered)}
    for name, finding in found.items():
        assert finding.status == M.OPEN and "task-view-inconsistent" in finding.reasons, name
    assert "descriptor-on-unlisted-mount" in found[UNLISTED].reasons


@pytest.mark.parametrize(
    "namespace", [OTHER_NS, HOST_NS], ids=["another-namespace", "another-root-relative-view"]
)
@pytest.mark.parametrize(
    "root",
    [line(25, "/", dev=9, parent=1), line(25, "/", root="/srv/jail", parent=1)],
    ids=["other-device", "other-directory"],
)
def test_the_same_path_under_another_root_is_not_an_ordinary_copy(tree, namespace, root) -> None:
    copy = line(40, "/var/lib", root="/var/lib")
    tree.task(300, ns=namespace, lines=(root, PROC_LINE, copy))
    found = findings(tree)[OTHER_NAMESPACES]
    assert (found.status, found.reasons) == (M.OPEN, ("same-path-under-another-root",))


@pytest.mark.parametrize("how", ["no-fdinfo", "no-mnt-id", "no-fd-directory"])
def test_descriptors_that_cannot_be_inspected_leave_it_open(tree, how) -> None:
    base = tree.root / "200/task/200"
    if how == "no-fd-directory":
        (base / "fd").rmdir()
    else:
        tree.descriptor(base, 3, "/x", mnt_id=None)
        if how == "no-mnt-id":
            (base / "fdinfo/3").write_text("pos:\t0\n")
    found = reasons(tree)
    assert found[UNLISTED] == found[OTHER_NAMESPACES] == ("descriptors-uninspected",)


def test_a_vanished_descriptor_of_the_readers_own_process_is_its_own_listing(tree) -> None:
    # An fdinfo that is gone: in the reader's process it is the reader's own.
    tree.descriptor(tree.root / "100/task/100", 3, "/x", mnt_id=None)
    assert reasons(tree)[UNLISTED] == ()


# --- id mapping, stacked and exported views -------------------------------------------


@pytest.mark.parametrize("option", ["options", "super_options"])
def test_an_id_mapped_mount_anywhere_is_open_and_its_absence_is_not_clearance(
    tree, option
) -> None:
    before = findings(tree)[IDMAPPING]
    assert (before.status, before.limitations) == (
        M.UNSUPPORTED, ("marking-support-not-established", "mapping-not-reported")
    )
    extra = line(40, "/mnt/x", dev=9, **{option: "rw,idmapped"})
    tree.task(300, ns=OTHER_NS, lines=(*BASE, extra))
    after = findings(tree)[IDMAPPING]
    assert (after.status, after.reasons) == (M.OPEN, ("idmapped-mount-observed",))


@pytest.mark.parametrize(
    "fs,expected",
    [
        ("overlay", ("overlay-present",)),
        ("fuse", ("fuse-present",)),
        ("fuseblk", ("fuse-present",)),
        ("fuse.sshfs", ("fuse-present",)),
        ("nfsd", ("nfs-server-present",)),
        ("fusectl", ()),
        ("tmpfs", ()),
    ],
)
def test_filesystems_that_may_serve_other_objects(tree, fs, expected) -> None:
    tree.task(300, ns=OTHER_NS, lines=(*BASE, line(40, "/mnt/x", dev=9, fs=fs)))
    found = findings(tree)[STACKED]
    assert found.reasons == expected
    assert found.status == (M.OPEN if expected else M.UNSUPPORTED)


# --- an incomplete inspection is open for all four ------------------------------------


def all_open(tree: Tree, code: str, **changes) -> None:
    for name, finding in findings(tree, **changes).items():
        assert finding.status == M.OPEN and code in finding.reasons, (name, finding)


def state_of(tree: Tree, pid: int) -> list[str]:
    return [t["state"] for t in json.loads(collect(tree).raw)["tasks"] if t["pid"] == pid]


@pytest.mark.parametrize(
    "damage,state",
    [
        (lambda base: (base / "ns/mnt").unlink(), "vanished"),
        (lambda base: (base / "mountinfo").unlink(), "vanished"),
        (lambda base: (base / "stat").write_text("200 (x) S 0\n"), "unparsed"),
        (lambda base: (base / "mountinfo").write_text(""), "unparsed"),
        (lambda base: (base / "mountinfo").write_text(text((PROC_LINE,))), "unparsed"),
    ],
    ids=["no-namespace", "no-table", "short-stat", "empty-table", "rootless-table"],
)
def test_a_task_that_cannot_be_read(tree, damage, state) -> None:
    damage(tree.root / "200/task/200")
    assert state_of(tree, OTHER) == [state]
    all_open(tree, "task-uninspected")


def test_a_namespace_link_of_another_form_is_unparsed(tree) -> None:
    link = tree.root / "200/task/200/ns/mnt"
    link.unlink()
    os.symlink("net:[1]", link)
    assert state_of(tree, OTHER) == ["unparsed"]


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads a mode-000 directory")
def test_an_inaccessible_task_is_stated_as_such(tree) -> None:
    base = tree.root / "200/task/200"
    base.chmod(0)
    try:
        assert state_of(tree, OTHER) == ["inaccessible"]
        all_open(tree, "task-uninspected")
    finally:
        base.chmod(0o755)


@pytest.mark.parametrize("empty", [True, False], ids=["empty-task-list", "no-task-directory"])
def test_a_process_with_no_listable_thread_is_not_dropped(tree, empty) -> None:
    shutil.rmtree(tree.root / "200/task")
    if empty:
        (tree.root / "200/task").mkdir()
    document = json.loads(collect(tree).raw)
    assert [(t["pid"], t["tid"], t["state"]) for t in document["tasks"]][1] == (
        OTHER, 0, "inaccessible"
    )
    all_open(tree, "task-uninspected")


def after_descriptors(monkeypatch, action) -> None:
    """Run ``action`` once, in the middle of the first task other than the reader."""
    real, calls = M._descriptors, []

    def hooked(*args):
        result = real(*args)
        calls.append(1)
        if len(calls) == 2:
            action()
        return result

    monkeypatch.setattr(M, "_descriptors", hooked)


@pytest.mark.parametrize("what", ["namespace", "start-time", "table"])
def test_a_task_that_changes_while_read_is_not_used(tree, monkeypatch, what) -> None:
    base = tree.root / "200/task/200"

    def change():
        if what == "namespace":
            (base / "ns/mnt").unlink()
            os.symlink(f"mnt:[{OTHER_NS}]", base / "ns/mnt")
        elif what == "start-time":
            (base / "stat").write_text((base / "stat").read_text().replace(" 500 ", " 501 "))
        else:
            (base / "mountinfo").write_text(text((*BASE, line(40, "/mnt/x", dev=9))))

    after_descriptors(monkeypatch, change)
    task = json.loads(collect(tree).raw)["tasks"][1]
    assert (task["state"], task["namespace"], task["view"]) == ("changed", None, None)


@pytest.mark.parametrize("appears", [True, False])
def test_a_process_appearing_or_going_during_the_read_is_open(tree, monkeypatch, appears) -> None:
    if not appears:
        tree.task(300)
    after_descriptors(
        monkeypatch,
        (lambda: tree.task(300)) if appears else (lambda: shutil.rmtree(tree.root / "300")),
    )
    retained = collect(tree)
    assert json.loads(retained.raw)["listing_changed"] is True
    for finding in read(retained):
        assert finding.status == M.OPEN and "listing-changed" in finding.reasons


@pytest.mark.parametrize(
    "option,filtered",
    [("hidepid=2", True), ("hidepid=invisible", True), ("hidepid=0", False),
     ("hidepid=off", False)],
)
def test_a_proc_that_may_hide_processes_is_open(tmp_path, option, filtered) -> None:
    lines = (ROOT_LINE, f"30 25 0:5 / /proc rw - proc proc rw,{option}")
    built = Tree(tmp_path / "proc")
    built.task(SELF, lines=lines)
    for name, found in reasons(built, lines=lines).items():
        assert ("enumeration-filtered" in found) is filtered, name


# --- refusals: no partial evidence ----------------------------------------------------


@pytest.mark.parametrize(
    "changes,reason",
    [
        ({"proc_root": "proc"}, "request"),
        ({"proc_root": "/a/../b"}, "request"),
        ({"proc_root": "/" + "a" * 5000}, "request"),
        ({"proc_root": None}, "request"),
        ({"mounts": ()}, "table"),
        ({"mounts": list(table())}, "table"),
        ({"mounts": table((ROOT_LINE, ROOT_LINE))}, "table"),
        ({"mounts": table()[1:]}, "table"),
        ({"mounts": table() * 600}, "table"),
        ({"attempt": None}, "request"),
        ({"attempt": attempt(attempt_id="A" * 32)}, "request"),
        ({"attempt": attempt(started_utc=STARTED.replace(tzinfo=None))}, "request"),
    ],
)
def test_a_malformed_request_is_refused(tree, changes, reason) -> None:
    refused(reason, lambda: request(tree, **changes))


def test_the_request_has_no_defaults_and_collection_needs_one_and_a_clock(tree) -> None:
    for field in dataclasses.fields(M.ResidualRequest):
        assert field.default is dataclasses.MISSING, field.name
        assert field.default_factory is dataclasses.MISSING, field.name
    refused("request", lambda: M.collect_residual_evidence(None, clock=clock()))
    with pytest.raises(TypeError):
        M.collect_residual_evidence(request(tree))


@pytest.mark.parametrize(
    "instants",
    [
        (STARTED - timedelta(seconds=1), STARTED),
        (BEFORE_LOCK, BEFORE_LOCK - timedelta(seconds=1)),
        (BEFORE_LOCK.replace(tzinfo=None), BEFORE_LOCK),
        (BEFORE_LOCK, BEFORE_LOCK.astimezone(timezone(timedelta(hours=1)))),
        (None, None),
    ],
    ids=["before-attempt", "backwards", "naive", "not-utc", "none"],
)
def test_a_collection_outside_the_attempts_timing_is_refused(tree, instants) -> None:
    refused("timing", lambda: collect(tree, at=clock(*instants)))


def test_the_readers_table_must_be_the_bound_one(tree) -> None:
    refused("other-table", lambda: collect(tree, mounts=table((ROOT_LINE,))))
    refused("other-table", lambda: collect(tree, mounts=tuple(reversed(table()))))


def test_a_readers_table_changing_during_collection_is_refused(tree, monkeypatch) -> None:
    after_descriptors(
        monkeypatch,
        lambda: (tree.root / "100/task/100/mountinfo").write_text(text((ROOT_LINE,))),
    )
    refused("changed", lambda: collect(tree))


@pytest.mark.parametrize("target", ["thread-self", "0", "../x"])
def test_a_self_link_that_is_not_a_pid_is_refused(tree, target) -> None:
    (tree.root / "self").unlink()
    os.symlink(target, tree.root / "self")
    refused("collector", lambda: collect(tree))


def test_an_unreadable_tree_or_reader_is_refused(tree, tmp_path) -> None:
    refused("proc", lambda: collect(tree, proc_root=str(tmp_path / "absent")))
    os.symlink(tree.root, tmp_path / "link")
    refused("proc", lambda: collect(tree, proc_root=str(tmp_path / "link")))
    (tree.root / "100/task/100/mountinfo").unlink()
    refused("proc", lambda: collect(tree))
    (tree.root / "self").unlink()
    refused("proc", lambda: collect(tree))


def test_a_table_or_stat_that_is_a_link_is_not_followed(tree) -> None:
    mountinfo = tree.root / "200/task/200/mountinfo"
    mountinfo.unlink()
    os.symlink(tree.root / "100/task/100/mountinfo", mountinfo)
    assert state_of(tree, OTHER) == ["inaccessible"]


def test_a_reader_whose_own_task_cannot_be_completed_is_refused(tree) -> None:
    (tree.root / "100/task/100/stat").unlink()
    refused("collector", lambda: collect(tree))


@pytest.mark.parametrize(
    "bound,value",
    [
        ("MAX_PROC_ENTRIES", 3), ("MAX_TASKS", 1), ("MAX_VIEWS", 1), ("MAX_VIEW_MOUNTS", 3),
        ("MAX_TABLE_MOUNTS", 2), ("MAX_DESCRIPTORS", 1), ("MOUNT_TABLE_LIMIT", 110),
        ("MAX_EVIDENCE", 500), ("_SMALL_READ", 200),
    ],
)
def test_exceeding_a_bound_refuses_rather_than_truncating(tree, monkeypatch, bound, value) -> None:
    base = tree.task(300, ns=OTHER_NS, lines=(*BASE, line(40, "/mnt/x", dev=9)))
    for number in (3, 4):
        tree.descriptor(base, number, "/x")
    if bound == "_SMALL_READ":
        (base / "fdinfo/3").write_text("x" * 300)
    built = request(tree)
    monkeypatch.setattr(M, bound, value)
    refused("unbounded", lambda: M.collect_residual_evidence(built, clock=clock()))


# --- retained bytes: adversarial reading ----------------------------------------------


def sealed(raw: bytes) -> M.RetainedEvidence:
    """Altered bytes with their own correct digest: the digest alone is not enough."""
    return M.RetainedEvidence(raw=raw, sha256=hashlib.sha256(raw).hexdigest())


def canonical(document: object) -> bytes:
    return json.dumps(document, sort_keys=True, separators=(",", ":")).encode() + b"\n"


@pytest.fixture
def busy(tree) -> M.RetainedEvidence:
    """Evidence with something adverse in it for each residual."""
    base = tree.task(
        300, ns=OTHER_NS,
        lines=(*BASE, line(40, "/mnt/lib", root="/var/lib", options="rw,idmapped"),
               line(41, "/mnt/o", dev=9, fs="overlay")),
    )
    tree.descriptor(base, 3, "/", mnt_id=999)
    retained = collect(tree)
    assert [f.status for f in read(retained)] == [M.OPEN] * 4
    assert canonical(json.loads(retained.raw)) == retained.raw
    return retained


def edit_finding(index: int, **changes):
    def edit(document):
        document["findings"][index].update(changes)

    return edit


EDITS = {
    "claims-clear": edit_finding(0, status="clear", reasons=[]),
    "claims-unsupported": edit_finding(1, status="unsupported", reasons=[]),
    "drops-a-reason": edit_finding(0, reasons=["idmapped-in-another-view"]),
    "drops-limitations": edit_finding(2, limitations=[]),
    "drops-a-finding": lambda d: d["findings"].pop(),
    "drops-the-adverse-view": lambda d: d["views"].pop(),
    "drops-the-adverse-task": lambda d: d["tasks"].pop(),
    "drops-unlisted-descriptor": lambda d: d["tasks"][2].update(mount_ids=[]),
    "other-schema": lambda d: d.update(schema="rp11-mount-residual/2"),
    "other-subjects": lambda d: d.update(subjects=["/tmp"]),
    "extra-key": lambda d: d.update(cleared=list(P.MOUNT_RESIDUALS)),
    "extra-task-key": lambda d: d["tasks"][0].update(note="x"),
    "extra-mount-key": lambda d: d["mounts"][0].update(note="x"),
    "missing-key": lambda d: d.pop("listing_changed"),
    "tasks-reordered": lambda d: d["tasks"].reverse(),
    "task-twice": lambda d: d["tasks"].insert(0, d["tasks"][0]),
    "view-twice": lambda d: d["views"].append(d["views"][0]),
    "view-out-of-range": lambda d: d["tasks"][0].update(view=7),
    "view-of-other-namespace": lambda d: d["tasks"][0].update(view=1),
    "unread-task-with-view": lambda d: d["tasks"][0].update(state="vanished"),
    "unknown-state": lambda d: d["tasks"][0].update(state="skipped"),
    "boolean-as-integer": lambda d: d["tasks"][0].update(pid=True),
    "negative-id": lambda d: d["tasks"][0].update(started=-1),
    "huge-id": lambda d: d["mounts"][0].update(mount_id=1 << 70),
    "integer-as-boolean": lambda d: d.update(listing_changed=0),
    "string-as-list": lambda d: d["mounts"][0].update(options="rw"),
    "held-unordered": lambda d: d["tasks"][0].update(held=[2, 1]),
    "relative-point": lambda d: d["views"][0]["mounts"][1].update(point="proc"),
    "rootless-table": lambda d: d["mounts"].pop(0),
    "bad-instant": lambda d: d.update(collected_to_utc="yesterday"),
    "short-instant": lambda d: d.update(collected_to_utc="2027-01-01T11:57:31.0Z"),
    "no-reader": lambda d: d.update(collector_pid=999),
    "reader-elsewhere": lambda d: d.update(collector_namespace=OTHER_NS),
    "bad-attempt": lambda d: d.update(attempt_id="x"),
    "tasks-not-a-list": lambda d: d.update(tasks={}),
    "task-not-an-object": lambda d: d.update(tasks=["x"]),
}


@pytest.mark.parametrize("edit", EDITS.values(), ids=EDITS.keys())
def test_altered_evidence_is_refused_even_with_its_own_digest(busy, edit) -> None:
    document = json.loads(busy.raw)
    edit(document)
    altered = sealed(canonical(document))
    assert altered.raw != busy.raw
    refused("evidence", lambda: read(altered))


@pytest.mark.parametrize(
    "damage",
    [
        lambda raw: raw[:-1],
        lambda raw: raw + b"\n",
        lambda raw: raw.replace(b'":', b'": ', 1),
        lambda raw: b'{"schema":"rp11-mount-residual/1",' + raw[1:],
        lambda raw: raw.replace(b'"collector_pid":100', b'"collector_pid":100.0'),
        lambda raw: raw.replace(b'"collector_pid":100', b'"collector_pid":NaN'),
        lambda raw: raw.replace(b'"collector_pid":100', b'"collector_pid":' + b"9" * 5000),
        lambda raw: b"[" * 200_000,
        lambda raw: b"[]\n",
        lambda raw: b"null\n",
        lambda raw: b"\xff" + raw,
        lambda raw: b"",
        lambda raw: b" " * (M.MAX_EVIDENCE + 1),
    ],
    ids=[
        "truncated", "trailing", "spacing", "duplicate-key", "float", "nan", "huge-number",
        "deep", "list", "null", "not-ascii", "empty", "oversize",
    ],
)
def test_non_canonical_or_hostile_bytes_are_refused(busy, damage) -> None:
    raw = damage(busy.raw)
    assert raw != busy.raw
    refused("evidence", lambda: read(sealed(raw)))


def test_the_digest_table_attempt_and_time_must_all_match(busy) -> None:
    refused("digest", lambda: read(busy, sha256="0" * 64))
    refused("digest", lambda: read(busy, sha256=None))
    refused("digest", lambda: read(busy, sha256=busy.sha256.upper()))
    refused("evidence", lambda: M.read_findings(
        bytearray(busy.raw), sha256=busy.sha256, mounts=table(), attempt=attempt(), now=NOW
    ))
    for mounts in (
        table((ROOT_LINE,)), tuple(reversed(table())),
        (table()[0], dataclasses.replace(table()[1], source="other")),
    ):
        refused("other-table", lambda mounts=mounts: read(busy, mounts=mounts))
    refused("table", lambda: read(busy, mounts=None))
    for other in (
        attempt(attempt_id="b" * 32),
        attempt(started_utc=STARTED + timedelta(microseconds=1)),
    ):
        refused("other-attempt", lambda other=other: read(busy, attempt=other))
    refused("request", lambda: read(busy, now=NOW.replace(tzinfo=None)))
    refused("timing", lambda: read(busy, now=BEFORE_LOCK))


@pytest.mark.parametrize(
    "field,value",
    [
        ("collected_from_utc", STARTED - timedelta(seconds=1)),
        ("collected_to_utc", BEFORE_LOCK - timedelta(seconds=1)),
    ],
)
def test_retained_instants_outside_the_timing_contract_are_refused(busy, field, value) -> None:
    document = json.loads(busy.raw)
    document[field] = value.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    refused("timing", lambda: read(sealed(canonical(document))))


def test_a_time_after_the_lock_is_left_for_the_policy_to_refuse(tmp_path) -> None:
    built = Tree(tmp_path / "proc")
    built.task(SELF, lines=(ROOT_LINE,))
    late = ACQUIRED + timedelta(seconds=1)
    mounts = table((ROOT_LINE,))
    retained = collect(built, mounts=mounts, at=clock(BEFORE_LOCK, late))
    evidence = R.accept_residuals(
        retained.raw, sha256=retained.sha256, mounts=mounts, attempt=attempt(), now=late
    )
    assert "mount-residual-stale" in P.publication_problems(
        issue(mount_residual=evidence), now=NOW
    )


def test_names_that_are_not_utf8_or_not_ascii_round_trip(tree) -> None:
    extra = f"{line(40, '/mnt/é', dev=9)}"
    raw = text((*BASE, extra)).encode() + b"41 25 0:9 / /mnt/\\377 rw - ext4 \xfe rw\n"
    (tree.task(300, ns=OTHER_NS) / "mountinfo").write_bytes(raw)
    retained = collect(tree)
    assert retained.raw.isascii()
    assert [f.status for f in read(retained)] == [M.UNSUPPORTED] * 4


# --- containment -----------------------------------------------------------------------


def test_the_module_only_reads_has_no_default_host_path_and_one_unwired_importer() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {
        "__future__", "errno", "hashlib", "json", "os", "re", "dataclasses", "datetime",
        "typing", "rp11_issuance_observer", "rp11_issuance_policy",
    }
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    assert {a for a in attributes if a.startswith("O_")} == {
        "O_RDONLY", "O_DIRECTORY", "O_NOFOLLOW", "O_CLOEXEC", "O_NONBLOCK",
    }
    assert not (names | attributes) & {
        "exec", "eval", "__import__", "environ", "getenv", "expandvars", "write", "pwrite",
        "unlink", "remove", "rename", "mkdir", "makedirs", "rmdir", "link", "symlink",
        "chmod", "fchmod", "chown", "fchown", "truncate", "ftruncate", "utime", "setxattr",
        "removexattr", "flock", "lockf", "fcntl", "ioctl", "setns", "unshare",
        "system", "popen", "fork", "utcnow", "today", "getpid", "run_pass_a",
    }
    assert not attributes & {"mount", "umount", "now"}
    assert "open" not in {
        n.func.id for n in ast.walk(tree)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
    }
    # No literal names the real process tree: a caller must state it.
    assert not [
        n.value for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value == "/proc"
    ]
    # Its one importer is the residual acceptance, which only the policy imports
    # (``test_rp11_residual_acceptance.py``). No other production layer imports it,
    # or names it outside a docstring or comment.
    # Limit: a name assembled at run time is not seen.
    for relative in ("infra", "tools", "application", "adapters", "domain", "ext"):
        for path in (ROOT / relative).rglob("*.py"):
            if (
                path not in (MODULE, ROOT / "tools/rp11_residual_acceptance.py")
                and "__pycache__" not in path.parts
            ):
                assert not references(path.read_text(encoding="utf-8")), path


def references(source: str) -> list[str]:
    """Imports, names, attributes and non-docstring strings naming the module."""
    tree = ast.parse(source)
    docstrings = {
        id(node.body[0].value)
        for node in ast.walk(tree)
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        and node.body and isinstance(node.body[0], ast.Expr)
        and isinstance(node.body[0].value, ast.Constant)
    }
    name = "rp11_mount_residual"
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [a.name for a in node.names if name in a.name.split(".")]
        elif isinstance(node, ast.ImportFrom):
            if name in (node.module or "").split("."):
                found.append(node.module)
            found += [a.name for a in node.names if a.name == name]
        elif isinstance(node, ast.Name) and node.id == name:
            found.append(node.id)
        elif isinstance(node, ast.Attribute) and node.attr == name:
            found.append(node.attr)
        elif (
            isinstance(node, ast.Constant) and isinstance(node.value, str)
            and name in node.value and id(node) not in docstrings
        ):
            found.append(node.value)
    return found


@pytest.mark.parametrize(
    "source",
    [
        "import tools.rp11_mount_residual",
        "from tools import rp11_mount_residual as r",
        "from .rp11_mount_residual import judge",
        "import importlib\nimportlib.import_module('tools.rp11_mount_residual')",
    ],
)
def test_the_reference_guard_sees_an_import(source: str) -> None:
    assert references(source)
    assert not references('"""See rp11_mount_residual."""\n# rp11_mount_residual\n')
