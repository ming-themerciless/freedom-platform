"""RP-11 Pass A: bounded evidence about what a mount table cannot show.

**Review precursor. Not wired, not covered, not authority.** Its only importer is
the equally unwired ``rp11_residual_acceptance``. It has no command line and no caller, and no default path or clock. It
only reads, under the ``proc_root`` it is given; it writes, creates, renames,
removes, mounts, enters and executes nothing, and saves nothing. No host has been
read with it.

**It clears nothing.** For each of ``MOUNT_RESIDUALS`` a finding is:

``open``
    the snapshot saw something that is, or may be, such an exposure, or could not
    inspect everything it set out to inspect. ``reasons`` says which.
``unsupported``
    nothing of that kind was seen in what was inspected, and the interfaces read
    cannot establish that there is none. **This is not clearance.**
``clear``
    the residual is ruled out. **No code path produces it**, because none of the
    four negatives can be established from a bounded snapshot (``LIMITATIONS``).
    Retained bytes that claim it are refused.

This module accepts nothing. ``rp11_residual_acceptance`` decides what may be
done with an ``unsupported`` finding; an ``open`` one stops the issuance
judgement.

What is read, under ``proc_root``
    ``self``; for every numeric process, each of ``task/<tid>``: ``stat`` (only
    the start time is kept), the ``ns/mnt`` link, ``mountinfo``, the ``fd`` links
    and, for a descriptor whose link is a path, ``fdinfo`` (only ``mnt_id`` is
    kept). No command line, environment, process name or descriptor target is
    kept, and no link is followed.

What the evidence binds
    The exact complete ``MountFacts`` table it was made for, which the collector's
    own table must equal before and after; the attempt id and start; the start and
    end of collection; the collector's process and mount namespace; every task and
    distinct view inspected; and the findings. ``read_findings`` accepts only the
    exact canonical bytes with the stated digest, recomputes the findings from the
    retained snapshot and requires them to be those retained.

Limits
    A digest and a recomputation show that the bytes are consistent, **not that
    anyone collected them**: a fabricated snapshot is not detected. That
    ``proc_root`` is the real, unfiltered process tree is the caller's statement;
    processes outside the reader's PID namespace are not listed. The snapshot is
    not atomic. A descriptor whose link is a path but whose mount its own task's
    table does not list is reported, whatever other views list under that number.
    That includes a kernel object such as a memfd, a mount outside the task's root
    and one of another namespace, since what is read does not tell these from a
    detached mount. Root directories are not read: paths of two views are taken as
    comparable when both have the same filesystem and directory at ``/``, so a root
    that is itself a bind of that same directory elsewhere is not told apart.
    Retained bytes hold mount tables of other namespaces, whose
    sources and options can name remote hosts, shares or users: keep them
    protected.
"""

from __future__ import annotations

import errno
import hashlib
import json
import os
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Callable

from .rp11_issuance_observer import MOUNT_TABLE_LIMIT, ObservationRefused, _mounts
from .rp11_issuance_policy import (
    _attempt_id,
    _covering,
    _hex64,
    _in_filesystem,
    _is_table,
    _join,
    _normalized,
    _remainder,
    _under,
    _utc,
    CANDIDATE_LAYOUT,
    IDMAPPED_OPTION,
    MOUNT_RESIDUALS,
    SELECTED_CHECKOUT_PARENT,
    Attempt,
    MountFacts,
)

SCHEMA = "rp11-mount-residual/1"

CLEAR = "clear"
OPEN = "open"
UNSUPPORTED = "unsupported"

#: The paths whose objects a view elsewhere must not expose. Fixed, not supplied:
#: those the issuance judgement reads mounts for.
SUBJECTS: tuple[str, ...] = (
    SELECTED_CHECKOUT_PARENT.parent, CANDIDATE_LAYOUT.keeper, CANDIDATE_LAYOUT.bundle_root,
)

#: Why each negative cannot be established. Stated with every finding.
LIMITATIONS: dict[str, tuple[str, ...]] = {
    # A namespace needs no process: a descriptor in flight over a socket or a
    # kernel reference can hold it, and one can be created after the read.
    "other-mount-namespaces": (
        "processless-namespace-not-enumerable",
        "pid-namespace-bounded",
        "later-namespace-not-seen",
    ),
    # A snapshot says nothing about the future, and descriptors are not the only
    # references that keep a detached mount (mappings, cwd, root, in flight).
    "unlisted-or-later-mounts": (
        "future-mounts-not-observable",
        "non-descriptor-references-not-inspected",
    ),
    # The absence of the marker reads the same whether nothing is id-mapped or the
    # kernel does not mark it; mountinfo never states a mapping.
    "id-mapping-report": (
        "marking-support-not-established",
        "mapping-not-reported",
    ),
    # Any process can serve these objects onward without a mount to show for it.
    "stacked-or-exported-views": (
        "userspace-services-not-enumerable",
        "loop-backing-and-export-tables-not-read",
    ),
}

INSPECTED = "inspected"
#: A task that was listed but not completely read.
TASK_STATES: tuple[str, ...] = (INSPECTED, "inaccessible", "vanished", "changed", "unparsed")

# --- bounds. Exceeding any of them refuses: there is no truncated evidence ----------------

MAX_PROC_ENTRIES = 8_192
MAX_TASKS = 8_192
MAX_DESCRIPTORS = 65_536
MAX_VIEWS = 128
MAX_TABLE_MOUNTS = 1_024
MAX_VIEW_MOUNTS = 16_384
MAX_EVIDENCE = 8 << 20
_SMALL_READ = 4_096
MAX_ID = (1 << 64) - 1

_NUMBER = re.compile(r"[1-9][0-9]{0,9}")
_NAMESPACE = re.compile(r"mnt:\[([1-9][0-9]{0,19})\]")
_DESCRIPTOR = re.compile(r"[0-9]{1,10}")
_MNT_ID = re.compile(rb"^mnt_id:\t([0-9]{1,10})$", re.MULTILINE)
_INSTANT = "%Y-%m-%dT%H:%M:%S.%fZ"
_DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
_FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC


class ResidualRefused(ValueError):
    """No evidence, or evidence not accepted. ``reason`` is a fixed code; nothing
    supplied or found is repeated."""

    REASONS = frozenset({
        "request", "table", "proc", "changed", "unbounded", "timing", "collector",
        "evidence", "digest", "other-table", "other-attempt",
    })

    def __init__(self, reason: str) -> None:
        if reason not in self.REASONS:
            raise ValueError("unknown residual refusal")
        self.reason = reason
        super().__init__(reason)


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ResidualRefused(reason)


def _require_binding(mounts: object, attempt: object) -> None:
    """The table and attempt evidence is made for, or checked against."""
    _require(
        _is_table(mounts) and 0 < len(mounts) <= MAX_TABLE_MOUNTS
        and any(m.point == "/" for m in mounts)
        and len({m.mount_id for m in mounts}) == len(mounts),
        "table",
    )
    _require(
        type(attempt) is Attempt and _attempt_id(attempt.attempt_id)
        and _utc(attempt.started_utc),
        "request",
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class ResidualRequest:
    """Exactly what to read and what to bind it to. No defaults."""

    #: In a deployment ``/proc``.
    proc_root: str
    #: The observed table the evidence is for.
    mounts: tuple[MountFacts, ...]
    attempt: Attempt

    def __post_init__(self) -> None:
        _require(
            _normalized(self.proc_root) and len(self.proc_root) <= _SMALL_READ, "request"
        )
        _require_binding(self.mounts, self.attempt)


@dataclass(frozen=True, slots=True, kw_only=True)
class Task:
    """One thread. ``started`` is its start time in clock ticks, 0 if unread, so a
    reused id is another task. ``namespace`` and ``view`` (an index into the views)
    are set only for a completely read task. ``held`` are mount namespaces its descriptors name;
    ``mount_ids`` the mounts its path descriptors are on."""

    pid: int
    tid: int
    started: int
    state: str
    namespace: int | None
    view: int | None
    descriptors_complete: bool
    held: tuple[int, ...]
    mount_ids: tuple[int, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class View:
    """One distinct table as seen from one namespace: it is relative to a root, so
    one namespace can have several."""

    namespace: int
    mounts: tuple[MountFacts, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class Snapshot:
    attempt_id: str
    attempt_started_utc: datetime
    collected_from_utc: datetime
    collected_to_utc: datetime
    mounts: tuple[MountFacts, ...]
    collector_pid: int
    collector_namespace: int
    #: Whether the processes or threads listed at the end differ from the first.
    listing_changed: bool
    tasks: tuple[Task, ...]
    views: tuple[View, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class ResidualFinding:
    residual: str
    status: str
    #: What was seen or not inspected. Empty exactly when not ``open``.
    reasons: tuple[str, ...]
    limitations: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class RetainedEvidence:
    """The canonical bytes to retain and their SHA-256. **Nothing is saved here.**"""

    raw: bytes
    sha256: str


# --- judging a snapshot. Pure --------------------------------------------------------------


def _objects(mounts: tuple[MountFacts, ...]) -> tuple[list[tuple[int, str, str]], bool]:
    """``(device, location in its filesystem, path)`` for each subject and whatever
    the bound table mounts inside one; and whether any could not be resolved."""
    inside = (m.point for m in mounts if any(_under(m.point, s) for s in SUBJECTS))
    found: list[tuple[int, str, str]] = []
    unresolved = False
    for path in dict.fromkeys((*SUBJECTS, *inside)):
        covering = _covering(mounts, path)
        if covering is None or not _in_filesystem(covering.root):
            unresolved = True
            continue
        location = _join(covering.root, _remainder(path, covering.point))
        found.append((covering.dev, location, path))
    return found, unresolved


def _roots(mounts: tuple[MountFacts, ...]) -> set[tuple[int, str]]:
    """What a table has at ``/``: the filesystem and directory its paths start at."""
    return {(m.dev, m.root) for m in mounts if m.point == "/"}


def _view_exposures(snapshot: Snapshot) -> set[str]:
    """What other views show of the subjects' objects somewhere else, or id-mapped.
    The same object at the same path is the ordinary copy of a namespace, but only
    where that view's paths start where the bound table's do: they are relative to
    a root."""
    objects, unresolved = _objects(snapshot.mounts)
    reasons = {"subject-unresolved"} if unresolved else set()
    for view in snapshot.views:
        if view.namespace == snapshot.collector_namespace and view.mounts == snapshot.mounts:
            continue  # the bound table itself, which the policy judges
        comparable = _roots(view.mounts) == _roots(snapshot.mounts)
        for mount in view.mounts:
            for dev, location, path in objects:
                if mount.dev != dev:
                    continue
                if not _in_filesystem(mount.root):
                    reasons.add("ambiguous-root-in-another-view")
                    continue
                if _under(location, mount.root):
                    elsewhere = _join(mount.point, _remainder(location, mount.root)) != path
                elif _under(mount.root, location):
                    elsewhere = mount.point != _join(path, _remainder(mount.root, location))
                else:
                    continue  # no part of the object
                if elsewhere:
                    reasons.add("alias-in-another-view")
                elif not comparable:
                    reasons.add("same-path-under-another-root")
                if IDMAPPED_OPTION in (*mount.options, *mount.super_options):
                    reasons.add("idmapped-in-another-view")
    return reasons


def _filtered(mounts: tuple[MountFacts, ...]) -> bool:
    """Whether any proc mount asks to hide processes."""
    return any(
        option.startswith("hidepid=") and option not in ("hidepid=0", "hidepid=off")
        for m in mounts if m.fs_type == "proc"
        for option in (*m.options, *m.super_options)
    )


def _own_view(task: Task, views: tuple[View, ...]) -> View | None:
    """The retained view of a completely read task, or ``None``. The index is
    checked here: a negative one would pick another task's view."""
    if task.state != INSPECTED or type(task.view) is not int or not 0 <= task.view < len(views):
        return None
    view = views[task.view]
    return view if view.namespace == task.namespace else None


def judge(snapshot: Snapshot) -> tuple[ResidualFinding, ...]:
    """One finding per residual, in ``MOUNT_RESIDUALS`` order. **Never ``clear``.**"""
    tables = (snapshot.mounts, *(v.mounts for v in snapshot.views))
    every = tuple(m for table in tables for m in table)

    incomplete: set[str] = set()
    inspected: set[int] = set()
    # A mount id means something only in the table of the task that holds it:
    # another namespace or root can use the same number for another mount.
    off_view = False
    for task in snapshot.tasks:
        view = _own_view(task, snapshot.views)
        if view is not None:
            inspected.add(view.namespace)
        elif task.state == INSPECTED or (task.namespace, task.view) != (None, None):
            incomplete.add("task-view-inconsistent")
        own = set() if view is None else {m.mount_id for m in view.mounts}
        off_view = off_view or any(i not in own for i in task.mount_ids)
    if any(t.state != INSPECTED for t in snapshot.tasks):
        incomplete.add("task-uninspected")
    if snapshot.listing_changed:
        incomplete.add("listing-changed")
    if any(_filtered(table) for table in tables):
        incomplete.add("enumeration-filtered")
    descriptors: set[str] = set()
    if not all(t.descriptors_complete for t in snapshot.tasks):
        descriptors.add("descriptors-uninspected")

    other = incomplete | descriptors | _view_exposures(snapshot)
    held = {n for t in snapshot.tasks for n in t.held}
    held |= {
        int(found[1]) for m in every
        if m.fs_type == "nsfs" and (found := _NAMESPACE.fullmatch(m.root))
    }
    if held - inspected:
        other.add("namespace-held-without-inspected-task")

    unlisted = incomplete | descriptors
    if off_view:
        unlisted.add("descriptor-on-unlisted-mount")

    idmapped = set(incomplete)
    if any(IDMAPPED_OPTION in (*m.options, *m.super_options) for m in every):
        idmapped.add("idmapped-mount-observed")

    stacked = set(incomplete)
    for m in every:
        if m.fs_type == "overlay":
            stacked.add("overlay-present")
        elif m.fs_type in ("fuse", "fuseblk") or m.fs_type.startswith("fuse."):
            stacked.add("fuse-present")
        elif m.fs_type == "nfsd":
            stacked.add("nfs-server-present")

    reasons = dict(zip(MOUNT_RESIDUALS, (other, unlisted, idmapped, stacked), strict=True))
    return tuple(
        ResidualFinding(
            residual=name,
            status=OPEN if reasons[name] else UNSUPPORTED,
            reasons=tuple(sorted(reasons[name])),
            limitations=LIMITATIONS[name],
        )
        for name in MOUNT_RESIDUALS
    )


# --- canonical bytes -----------------------------------------------------------------------


def _encode(snapshot: Snapshot) -> bytes:
    document = {
        "schema": SCHEMA,
        **asdict(snapshot),
        "subjects": SUBJECTS,
        "findings": [asdict(f) for f in judge(snapshot)],
    }
    for name in ("attempt_started_utc", "collected_from_utc", "collected_to_utc"):
        document[name] = getattr(snapshot, name).strftime(_INSTANT)
    text = json.dumps(
        document, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    )
    return text.encode("ascii") + b"\n"


def _field(value: object, kind: type) -> object:
    _require(type(value) is kind, "evidence")
    return value


def _identity(value: object) -> int:
    _require(type(value) is int and 0 <= value <= MAX_ID, "evidence")
    return value


def _items(value: object, limit: int) -> list:
    _require(type(value) is list and len(value) <= limit, "evidence")
    return value


def _ordered_ids(value: object) -> tuple[int, ...]:
    found = tuple(_identity(v) for v in _items(value, MAX_DESCRIPTORS))
    _require(all(a < b for a, b in zip(found, found[1:])), "evidence")
    return found


def _instant(value: object) -> datetime:
    parsed = datetime.strptime(_field(value, str), _INSTANT)
    return parsed.replace(tzinfo=timezone.utc)


def _decode_mounts(value: object) -> tuple[MountFacts, ...]:
    mounts = []
    for item in _items(value, MAX_TABLE_MOUNTS):
        words = {
            name: tuple(_field(w, str) for w in _items(item[name], MOUNT_TABLE_LIMIT))
            for name in ("options", "optional", "super_options")
        }
        mounts.append(MountFacts(
            mount_id=_identity(item["mount_id"]), parent_id=_identity(item["parent_id"]),
            dev=_identity(item["dev"]), root=_field(item["root"], str),
            point=_field(item["point"], str), fs_type=_field(item["fs_type"], str),
            source=_field(item["source"], str), **words,
        ))
    found = tuple(mounts)
    _require(_is_table(found) and any(m.point == "/" for m in found), "evidence")
    return found


def _decode(document: dict) -> Snapshot:
    """The snapshot only. Anything else in the document, the findings included, is
    checked by requiring that re-encoding gives the same bytes."""
    views = tuple(
        View(namespace=_identity(v["namespace"]), mounts=_decode_mounts(v["mounts"]))
        for v in _items(document["views"], MAX_VIEWS)
    )
    _require(sum(len(v.mounts) for v in views) <= MAX_VIEW_MOUNTS, "evidence")
    _require(len(set(views)) == len(views), "evidence")
    tasks = []
    for item in _items(document["tasks"], MAX_TASKS):
        state = _field(item["state"], str)
        _require(state in TASK_STATES, "evidence")
        namespace, view = item["namespace"], item["view"]
        if state == INSPECTED:
            namespace, view = _identity(namespace), _identity(view)
            _require(view < len(views) and views[view].namespace == namespace, "evidence")
        else:
            _require(namespace is None and view is None, "evidence")
        tasks.append(Task(
            pid=_identity(item["pid"]), tid=_identity(item["tid"]),
            started=_identity(item["started"]), state=state,
            namespace=namespace, view=view,
            descriptors_complete=_field(item["descriptors_complete"], bool),
            held=_ordered_ids(item["held"]), mount_ids=_ordered_ids(item["mount_ids"]),
        ))
    keys = [(t.pid, t.tid) for t in tasks]
    _require(all(a < b for a, b in zip(keys, keys[1:])), "evidence")
    # Every retained view was seen by a retained task.
    _require({t.view for t in tasks if t.view is not None} == set(range(len(views))), "evidence")
    attempt_id = _field(document["attempt_id"], str)
    _require(_attempt_id(attempt_id), "evidence")
    snapshot = Snapshot(
        attempt_id=attempt_id,
        attempt_started_utc=_instant(document["attempt_started_utc"]),
        collected_from_utc=_instant(document["collected_from_utc"]),
        collected_to_utc=_instant(document["collected_to_utc"]),
        mounts=_decode_mounts(document["mounts"]),
        collector_pid=_identity(document["collector_pid"]),
        collector_namespace=_identity(document["collector_namespace"]),
        listing_changed=_field(document["listing_changed"], bool),
        tasks=tuple(tasks),
        views=views,
    )
    _require(_collector_inspected(snapshot), "evidence")
    return snapshot


def _collector_inspected(snapshot: Snapshot) -> bool:
    """The reader's own task was read, in its namespace, and saw the bound table."""
    return any(
        t.pid == t.tid == snapshot.collector_pid
        and t.state == INSPECTED
        and t.namespace == snapshot.collector_namespace
        and snapshot.views[t.view].mounts == snapshot.mounts
        for t in snapshot.tasks
    )


def read_findings(
    raw: bytes,
    *,
    sha256: str,
    mounts: tuple[MountFacts, ...],
    attempt: Attempt,
    now: datetime,
) -> tuple[ResidualFinding, ...]:
    """The findings of retained evidence, only if the bytes are canonical, have the
    stated digest and were made for this table in this attempt, not after ``now``."""
    return judge(_read(raw, sha256, mounts, attempt, now))


def _read(
    raw: object, sha256: object, mounts: object, attempt: object, now: object
) -> Snapshot:
    _require_binding(mounts, attempt)
    _require(_utc(now), "request")
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_EVIDENCE, "evidence")
    _require(_hex64(sha256) and hashlib.sha256(raw).hexdigest() == sha256, "digest")
    try:
        document = json.loads(raw.decode("ascii"))
        snapshot = _decode(document)
        # Exact keys, order, spacing, subjects, schema and recomputed findings.
        _require(_encode(snapshot) == raw, "evidence")
    except ResidualRefused:
        raise
    except (ValueError, KeyError, TypeError, IndexError, OverflowError, RecursionError):
        raise ResidualRefused("evidence") from None
    _require(snapshot.mounts == mounts, "other-table")
    _require(
        snapshot.attempt_id == attempt.attempt_id
        and snapshot.attempt_started_utc == attempt.started_utc,
        "other-attempt",
    )
    _require(
        attempt.started_utc <= snapshot.collected_from_utc
        <= snapshot.collected_to_utc <= now,
        "timing",
    )
    return snapshot


# --- collection. Reads only ----------------------------------------------------------------


class _Unread(Exception):
    """One task could not be read; ``state`` says how."""

    def __init__(self, state: str) -> None:
        super().__init__(state)
        self.state = state


def _unread(exc: OSError) -> _Unread:
    gone = exc.errno in (errno.ENOENT, errno.ESRCH)
    return _Unread("vanished" if gone else "inaccessible")


def _read_file(dir_fd: int, name: str, limit: int) -> bytes:
    """The whole of a file of at most ``limit`` bytes, never through a link."""
    try:
        fd = os.open(name, _FILE_FLAGS, dir_fd=dir_fd)
        try:
            chunks: list[bytes] = []
            remaining = limit + 1
            while remaining > 0:
                chunk = os.read(fd, min(remaining, 65_536))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
        finally:
            os.close(fd)
    except OSError as exc:
        raise _unread(exc) from None
    _require(remaining > 0, "unbounded")
    return b"".join(chunks)


def _link(dir_fd: int, name: str) -> str:
    try:
        return os.readlink(name, dir_fd=dir_fd)
    except OSError as exc:
        raise _unread(exc) from None


def _directory(dir_fd: int | None, name: str) -> int:
    try:
        return os.open(name, _DIR_FLAGS, dir_fd=dir_fd)
    except OSError as exc:
        raise _unread(exc) from None


def _names(dir_fd: int, pattern: re.Pattern, limit: int) -> tuple[int, ...]:
    """The numeric entries, in order; more than ``limit`` entries refuses."""
    found: list[int] = []
    try:
        with os.scandir(dir_fd) as entries:
            for count, entry in enumerate(entries):
                _require(count < limit, "unbounded")
                if pattern.fullmatch(entry.name):
                    found.append(int(entry.name))
    except OSError as exc:
        raise _unread(exc) from None
    return tuple(sorted(found))


def _table(task_fd: int) -> tuple[MountFacts, ...]:
    raw = _read_file(task_fd, "mountinfo", MOUNT_TABLE_LIMIT)
    try:
        mounts = _mounts(raw)
    except ObservationRefused:
        raise _Unread("unparsed") from None
    _require(len(mounts) <= MAX_TABLE_MOUNTS, "unbounded")
    return mounts


def _namespace(task_fd: int) -> int:
    found = _NAMESPACE.fullmatch(_link(task_fd, "ns/mnt"))
    if found is None:
        raise _Unread("unparsed")
    return int(found[1])


def _start_time(task_fd: int) -> int:
    """Field 22 of ``stat``. The name before it may hold anything, so count from
    the last ``)``."""
    fields = _read_file(task_fd, "stat", _SMALL_READ).rpartition(b")")[2].split()
    if len(fields) < 20 or not fields[19].isdigit() or len(fields[19]) > 19:
        raise _Unread("unparsed")
    return int(fields[19])


def _descriptors(
    task_fd: int, budget: list[int], own: bool
) -> tuple[bool, set[int], set[int]]:
    """``(complete, namespaces held, mounts of path descriptors)``. A socket, pipe
    or anonymous object is on a kernel mount that no table lists and names no path,
    so it is not looked up. In the reader's ``own`` process a descriptor that has
    gone is one the reading itself opened, such as the listing's."""
    held: set[int] = set()
    mount_ids: set[int] = set()
    complete = True
    fd_dir = info_dir = None
    try:
        fd_dir = _directory(task_fd, "fd")
        info_dir = _directory(task_fd, "fdinfo")
        numbers = _names(fd_dir, _DESCRIPTOR, MAX_DESCRIPTORS)
        budget[0] -= len(numbers)
        _require(budget[0] >= 0, "unbounded")
        for number in numbers:
            try:
                target = _link(fd_dir, str(number))
                if found := _NAMESPACE.fullmatch(target):
                    held.add(int(found[1]))
                elif target.startswith("/"):
                    info = _MNT_ID.search(_read_file(info_dir, str(number), _SMALL_READ))
                    if info is None:
                        complete = False
                    else:
                        mount_ids.add(int(info[1]))
            except _Unread as exc:
                if not (own and exc.state == "vanished"):
                    complete = False
    except _Unread:
        complete = False
    finally:
        for fd in (fd_dir, info_dir):
            if fd is not None:
                os.close(fd)
    return complete, held, mount_ids


def _task(
    task_dir: int, pid: int, tid: int, views: dict[View, int], budget: list[int], own: bool
) -> Task:
    state, namespace, view, started = INSPECTED, None, None, 0
    complete, held, mount_ids = False, set(), set()
    fd = None
    try:
        fd = _directory(task_dir, str(tid))
        started = _start_time(fd)
        before = (started, _namespace(fd))
        mounts = _table(fd)
        complete, held, mount_ids = _descriptors(fd, budget, own)
        # Still the same thread in the same namespace, with the same table.
        if (_start_time(fd), _namespace(fd)) != before or _table(fd) != mounts:
            raise _Unread("changed")
        namespace = before[1]
        seen = View(namespace=namespace, mounts=mounts)
        if seen not in views:
            _require(len(views) < MAX_VIEWS, "unbounded")
            _require(
                sum(len(v.mounts) for v in views) + len(mounts) <= MAX_VIEW_MOUNTS, "unbounded"
            )
            views[seen] = len(views)
        view = views[seen]
    except _Unread as exc:
        state = exc.state
    finally:
        if fd is not None:
            os.close(fd)
    return Task(
        pid=pid, tid=tid, started=started, state=state, namespace=namespace, view=view,
        descriptors_complete=complete, held=tuple(sorted(held)),
        mount_ids=tuple(sorted(mount_ids)),
    )


def _threads(root_fd: int, pid: int) -> tuple[int, tuple[int, ...]]:
    """An open ``<pid>/task`` and its thread ids; the caller closes it."""
    process = _directory(root_fd, str(pid))
    try:
        task_dir = _directory(process, "task")
    finally:
        os.close(process)
    try:
        return task_dir, _names(task_dir, _NUMBER, MAX_TASKS + 2)
    except BaseException:
        os.close(task_dir)
        raise


def _unlisted(pid: int, tid: int, state: str) -> Task:
    """A listed task of which nothing was read."""
    return Task(
        pid=pid, tid=tid, started=0, state=state, namespace=None, view=None,
        descriptors_complete=False, held=(), mount_ids=(),
    )


def _listing(root_fd: int) -> tuple[tuple[int, int], ...]:
    """Every ``(pid, tid)`` now listed; ``tid`` 0 for a process of which no thread
    can be listed."""
    found: list[tuple[int, int]] = []
    for pid in _names(root_fd, _NUMBER, MAX_PROC_ENTRIES):
        try:
            task_dir, tids = _threads(root_fd, pid)
        except _Unread:
            found.append((pid, 0))
            continue
        os.close(task_dir)
        found += [(pid, tid) for tid in tids or (0,)]
        _require(len(found) <= MAX_TASKS, "unbounded")
    _require(len(found) <= MAX_TASKS, "unbounded")
    return tuple(found)


def _own(root_fd: int) -> tuple[int, int, tuple[MountFacts, ...]]:
    """The reader's pid, mount namespace and table, or a refusal."""
    target = _link(root_fd, "self")
    _require(_NUMBER.fullmatch(target) is not None, "collector")
    task_dir, _tids = _threads(root_fd, int(target))
    try:
        fd = _directory(task_dir, target)
    finally:
        os.close(task_dir)
    try:
        return int(target), _namespace(fd), _table(fd)
    finally:
        os.close(fd)


def _clock_read(clock: Callable[[], datetime]) -> datetime:
    instant = clock()
    _require(_utc(instant), "timing")
    return instant


def collect_residual_evidence(
    request: ResidualRequest, *, clock: Callable[[], datetime]
) -> RetainedEvidence:
    """Read one bounded snapshot under ``request.proc_root`` and return its canonical
    bytes, or raise ``ResidualRefused``. One pass; nothing is retried or cached."""
    _require(type(request) is ResidualRequest, "request")
    started = _clock_read(clock)
    _require(request.attempt.started_utc <= started, "timing")
    root_fd = None
    try:
        root_fd = _directory(None, request.proc_root)
        pid, namespace, table = _own(root_fd)
        _require(table == request.mounts, "other-table")

        listed = _listing(root_fd)
        views: dict[View, int] = {}
        budget = [MAX_DESCRIPTORS]
        tasks: list[Task] = []
        for process, tid in listed:
            if tid == 0:
                tasks.append(_unlisted(process, tid, "inaccessible"))
                continue
            try:
                task_dir, _tids = _threads(root_fd, process)
            except _Unread as exc:
                tasks.append(_unlisted(process, tid, exc.state))
                continue
            try:
                tasks.append(_task(task_dir, process, tid, views, budget, process == pid))
            finally:
                os.close(task_dir)
        listing_changed = _listing(root_fd) != listed

        # The reader is still where it was and still sees the bound table.
        _require(_own(root_fd) == (pid, namespace, table), "changed")
    except _Unread:
        # Anything about the tree or the reader itself that cannot be read.
        raise ResidualRefused("proc") from None
    finally:
        if root_fd is not None:
            os.close(root_fd)

    finished = _clock_read(clock)
    _require(started <= finished, "timing")
    snapshot = Snapshot(
        attempt_id=request.attempt.attempt_id,
        attempt_started_utc=request.attempt.started_utc,
        collected_from_utc=started,
        collected_to_utc=finished,
        mounts=request.mounts,
        collector_pid=pid,
        collector_namespace=namespace,
        listing_changed=listing_changed,
        tasks=tuple(tasks),
        views=tuple(views),
    )
    _require(_collector_inspected(snapshot), "collector")
    raw = _encode(snapshot)
    _require(len(raw) <= MAX_EVIDENCE, "unbounded")
    return RetainedEvidence(raw=raw, sha256=hashlib.sha256(raw).hexdigest())


__all__ = [
    "CLEAR",
    "LIMITATIONS",
    "OPEN",
    "SCHEMA",
    "SUBJECTS",
    "UNSUPPORTED",
    "ResidualFinding",
    "ResidualRefused",
    "ResidualRequest",
    "RetainedEvidence",
    "Snapshot",
    "Task",
    "View",
    "collect_residual_evidence",
    "judge",
    "read_findings",
]
