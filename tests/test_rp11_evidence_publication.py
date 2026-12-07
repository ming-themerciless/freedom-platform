"""The inert held-lock evidence publication orchestrator, over invented bytes and
temporary synthetic trees only.

**Nothing here is evidence, approval, identity, a marker of anything or authority, and no
real path, host or root is touched.** Every test selects temporary trees by patching the
constants of the modules that bind the selected values, and replaces each syscall layer
with a traced, fault-injecting one. ``/var/lib/fb-rp11-approval``,
``/var/lib/fb-rp11-activation-evidence``, ``oracle-test``, staging and production are
never contacted. The bytes are invented. Contract:
``docs/review/rp11-held-lock-evidence-publication-contract.md`` §9."""

from __future__ import annotations

import ast
import dataclasses
import errno
import fcntl
import hashlib
import inspect
import os
import shutil
import stat
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from application.rp11.canonical import canonical_bytes
from tests import test_rp11_evidence_set as ES
from tests import test_rp11_evidence_set_writer as WT
from tests import test_rp11_marker_storage_policy as V
from tools import rp11_evidence_publication as O
from tools import rp11_evidence_root as E
from tools import rp11_evidence_set as H
from tools import rp11_evidence_set_writer as W
from tools import rp11_marker_publication as P
from tools import rp11_marker_storage_policy as S

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_evidence_publication.py"
#: The real publisher syscall layer, before any test replaces it.
REAL_PUBLISHER_SYSCALLS = P.Syscalls
SECOND = timedelta(seconds=1)
TICK = timedelta(microseconds=1)
NONCE = "5" * 32
LOCK_ID = "7" * 32
ATTEMPT = V.ATTEMPT
NAME = V.NAME
SET_NAMES = tuple(sorted(S.SET_FILES))


def descriptors() -> int:
    return len(os.listdir("/proc/self/fd"))


# --- the traced publisher layer --------------------------------------------------------


class PublisherCalls(REAL_PUBLISHER_SYSCALLS):
    """The publisher's real calls, traced into the rig's one event list, with hooks and
    one injected fault by call number."""

    def __init__(self, rig: "Rig") -> None:
        self.rig = rig
        self.trace: list[str] = []
        self.before: dict[str, object] = {}
        #: Call number to a function run just before that call.
        self.hooks: dict[int, object] = {}
        self.fault: tuple[int, BaseException, bool] | None = None
        #: Call number to a function applied to that call's result.
        self.alter: dict[int, object] = {}
        #: ``(kind, nth, error, after)``: the nth call of a kind, counted from one.
        self.fault_kind: tuple[str, int, BaseException, bool] | None = None
        self.kind_counts: dict[str, int] = {}
        #: ``(call name, nth)`` to a function run just before that call.
        self.on_name: dict[tuple[str, int], object] = {}
        self.name_counts: dict[str, int] = {}

    def _call(self, kind: str, name: str, real):
        number = len(self.trace)
        self.trace.append(name)
        self.rig.events.append(("publisher", name))
        self.kind_counts[kind] = self.kind_counts.get(kind, 0) + 1
        self.name_counts[name] = self.name_counts.get(name, 0) + 1
        hook = self.before.pop(kind, None)
        if hook is not None:
            hook()
        hook = self.hooks.pop(number, None)
        if hook is not None:
            hook()
        hook = self.on_name.pop((name, self.name_counts[name]), None)
        if hook is not None:
            hook()
        fault = self.fault
        if fault is not None and fault[0] != number:
            fault = None
        if fault is None and self.fault_kind is not None and (
            self.fault_kind[0] == kind and self.fault_kind[1] == self.kind_counts[kind]
        ):
            fault = (number, *self.fault_kind[2:])
        if fault is None:
            result = real()
            change = self.alter.pop(number, None)
            return result if change is None else change(result)
        _at, error, after = fault
        if kind == "close":
            real()  # Linux releases the descriptor whatever close reports.
        elif after:
            try:
                result = real()
            except FileNotFoundError:
                pass
            else:
                if kind == "open":
                    os.close(result)
        raise error

    def geteuid(self):
        return self._call("geteuid", "geteuid", super().geteuid)

    def open(self, name, flags, mode=0o600, *, dir_fd=None):
        return self._call(
            "open", f"open {name}",
            lambda: REAL_PUBLISHER_SYSCALLS.open(self, name, flags, mode, dir_fd=dir_fd),
        )

    def stat(self, name, *, dir_fd):
        return self._call(
            "stat", f"stat {name}",
            lambda: REAL_PUBLISHER_SYSCALLS.stat(self, name, dir_fd=dir_fd),
        )

    def fstat(self, fd):
        return self._call("fstat", "fstat", lambda: REAL_PUBLISHER_SYSCALLS.fstat(self, fd))

    def read(self, fd, size):
        return self._call("read", "read", lambda: REAL_PUBLISHER_SYSCALLS.read(self, fd, size))

    def write(self, fd, data):
        return self._call(
            "write", "write", lambda: REAL_PUBLISHER_SYSCALLS.write(self, fd, data)
        )

    def fchown(self, fd, uid, gid):
        return self._call(
            "fchown", "fchown", lambda: REAL_PUBLISHER_SYSCALLS.fchown(self, fd, uid, gid)
        )

    def fchmod(self, fd, mode):
        return self._call(
            "fchmod", "fchmod", lambda: REAL_PUBLISHER_SYSCALLS.fchmod(self, fd, mode)
        )

    def fsync(self, fd):
        kind = "dirsync" if stat.S_ISDIR(os.fstat(fd).st_mode) else "fsync"
        return self._call(kind, kind, lambda: REAL_PUBLISHER_SYSCALLS.fsync(self, fd))

    def flock(self, fd, operation):
        self.rig.flocks.append(operation)
        return self._call(
            "flock", "flock", lambda: REAL_PUBLISHER_SYSCALLS.flock(self, fd, operation)
        )

    def rename_noreplace(self, dir_fd, source, target):
        return self._call(
            "rename", "rename",
            lambda: REAL_PUBLISHER_SYSCALLS.rename_noreplace(self, dir_fd, source, target),
        )

    def unlink(self, name, *, dir_fd):
        return self._call(
            "unlink", f"unlink {name}",
            lambda: REAL_PUBLISHER_SYSCALLS.unlink(self, name, dir_fd=dir_fd),
        )

    def close(self, fd):
        return self._call("close", "close", lambda: REAL_PUBLISHER_SYSCALLS.close(self, fd))


class WriterCalls(WT.Calls):
    """The writer's traced layer, also writing to the rig's one event list."""

    def __init__(self, rig: "Rig") -> None:
        super().__init__()
        self.rig = rig
        self.uid = os.geteuid()

    def _call(self, op, label, real):
        self.rig.events.append(("writer", op, label))
        return super()._call(op, label, real)


class Clock:
    """Wall and monotonic time that move only when told to."""

    def __init__(self) -> None:
        self.now = V.READ_AT
        self.mono = 1_000.0
        self.reads = 0
        self.on_read: dict[int, object] = {}

    def read(self) -> datetime:
        number = self.reads
        self.reads += 1
        hook = self.on_read.pop(number, None)
        if hook is not None:
            hook()
        return self.now

    def advance(self, delta: timedelta) -> None:
        self.now += delta
        self.mono += delta.total_seconds()


# --- the rig ---------------------------------------------------------------------------


def approval_for(subject: O.ApprovalSubject, **changes) -> bytes:
    """An owner approval of exactly this subject, built independently of the module."""
    document = {
        "schema": S.APPROVAL_SCHEMA, "scope": S.APPROVAL_SCOPE,
        "activation_id": subject.activation_id, "attempt_id": subject.attempt_id,
        "attempt_started_utc": V.stamp(subject.attempt_started_utc),
        "candidate_sha256": subject.candidate_sha256, "candidate_size": subject.candidate_size,
        "marker_sha256": subject.marker_sha256, "marker_size": subject.marker_size,
        "core_manifest_sha256": subject.core_manifest_sha256,
        "core_manifest_size": subject.core_manifest_size,
        "owner": {"identity": V.OWNER[0], "role": V.OWNER[1]},
        "lock": {
            "name": subject.lock_name, "acquisition_id": subject.lock_acquisition_id,
            "acquired_utc": V.stamp(subject.lock_acquired_utc),
        },
        "approved_utc": V.stamp(V.OBSERVED_AT), "expires_utc": V.stamp(V.APPROVAL_EXPIRES),
        **changes,
    }
    return canonical_bytes(document)


class Rig:
    """Two synthetic trees shaped like the selected ones, and the patches that select
    them. One shared, ordered event list across every fake."""

    def __init__(self, base: Path, patch) -> None:
        self.patch = patch
        self.base = base
        self.above = base / "above"
        self.keeper = self.above / "keeper"
        self.root = self.above / "evidence"
        self.table = base / "mountinfo"
        self.events: list[tuple] = []
        self.flocks: list[int] = []
        self.clock = Clock()
        self.approvals: list[object] = []
        self.confirmed: list[object] = []
        #: Run inside ``confirm``, with the lock held.
        self.during = lambda: None
        self.after_observation = SECOND
        self.marker_bytes = V.MARKER
        self.approval_changes: dict = {}
        self.live = V.MOUNTS
        self.draws: list[str] = []
        self.probed: list[bool] = []
        self.approve_override = None
        self.nonce_override = None
        self.mode = "orchestrated"
        self.actors = V.ACTORS
        self.request_changes: dict = {}
        self.first_nonce: object = None
        self.mono_reads = 0
        self.mono_on_read: dict[int, object] = {}
        self.at_review_clock = None
        #: Named collaborator call to a function run just before it.
        self.hooks: dict[str, object] = {}
        #: Live table reading number to the mounts it returns instead.
        self.live_at: dict[int, tuple] = {}
        self.live_reads = 0
        self.build()

    def build(self) -> None:
        self.build_trees()
        self.select()

    def build_trees(self) -> None:
        for path, mode in (
            (self.base, 0o755), (self.above, 0o755), (self.keeper, 0o700), (self.root, 0o700),
        ):
            path.mkdir()
            os.chmod(path, mode)
        self.lock_file = self.keeper / S.LOCK_NAME
        self.candidate_file = self.keeper / S.CANDIDATE_NAME
        self.marker_file = self.keeper / S.MARKER_NAME
        for path, raw, mode in (
            (self.lock_file, b"", 0o600), (self.candidate_file, V.CANDIDATE, 0o400),
        ):
            path.write_bytes(raw)
            os.chmod(path, mode)
        self.table.write_text(ES.table_for(self.root))
        self.publisher = PublisherCalls(self)
        self.writer = WriterCalls(self)

    def select(self) -> None:
        patch = self.patch
        info = os.lstat(self.keeper)
        chain = [Path(*self.root.parts[:n]) for n in range(1, len(self.root.parts))]
        uids = frozenset(os.lstat(p).st_uid for p in chain)
        sticky = frozenset(str(p) for p in chain if os.lstat(p).st_mode & stat.S_ISVTX)
        for module in (S, W, E, H):
            patch.setattr(module, "EVIDENCE_ROOT", str(self.root))
        patch.setattr(S, "KEEPER", str(self.keeper))
        patch.setattr(S, "KEEPER_MODE", 0o700)
        patch.setattr(S, "PUBLISHED_MODE", 0o400)
        patch.setattr(S, "WRITER_UID", os.geteuid())
        for module in (S, W, E, H):
            patch.setattr(module, "OWNER_UID", info.st_uid)
            patch.setattr(module, "OWNER_GID", info.st_gid)
        for module in (S, W, E):
            patch.setattr(module, "ANCESTOR_UIDS", uids)
            patch.setattr(module, "STICKY_ANCESTORS", sticky | frozenset(str(p) for p in chain))
        patch.setattr(H, "MOUNT_TABLE", str(self.table))
        patch.setattr(P, "Syscalls", lambda: self.publisher)
        patch.setattr(W, "Syscalls", lambda: self.writer)
        # The orchestrator's own live table reading, apart from the one the loader makes.
        patch.setattr(O._observer, "_read_mount_table", self.read_table)
        patch.setattr(O._observer, "_mounts", self.parse_table)
        self.spy("write_evidence_set", O._writer)
        self.spy("review_evidence_set_pre_publication", O._set)
        self.spy("observe_evidence_root", O._root)

    def read_table(self, path):
        self.events.append(("live-table",))
        return "table"

    def parse_table(self, table):
        number = self.live_reads
        self.live_reads += 1
        return self.live_at.get(number, self.live)

    def spy(self, name: str, module) -> None:
        real = getattr(module, name)

        def wrapper(*args, **kwargs):
            self.events.append((name,))
            hook = self.hooks.pop(name, None)
            if hook is not None:
                hook()
            return real(*args, **kwargs)

        self.patch.setattr(module, name, wrapper)

    # ---- the callbacks ---------------------------------------------------------------

    def confirm(self, read_back):
        self.events.append(("confirm",))
        self.confirmed.append(read_back)
        self.clock.advance(V.OBSERVED_AT - V.READ_AT + self.after_observation)
        self.during()
        return P.Confirmation(marker=self.marker_bytes, evidence=V.LATE_EVIDENCE)

    def approve(self, subject):
        self.events.append(("approve",))
        self.approvals.append(subject)
        return approval_for(subject, **self.approval_changes)

    def now(self) -> datetime:
        previous = self.events[-1] if self.events else None
        self.events.append(("clock",))
        if previous == ("review_evidence_set_pre_publication",) and self.at_review_clock:
            self.at_review_clock()
        return self.clock.read()

    def mono(self) -> float:
        number = self.mono_reads
        self.mono_reads += 1
        hook = self.mono_on_read.pop(number, None)
        if hook is not None:
            hook()
        return self.clock.mono

    #: Clock read numbers by name, in each mode: the standalone publisher reads four
    #: times; the orchestrated run adds the acquisition read and the memory and review
    #: reads.
    READS = {
        "standalone": {"read-back": 0, "after-confirm": 1, "recheck": 2, "post": 3},
        "orchestrated": {"read-back": 1, "after-confirm": 2, "recheck": 5, "post": 6},
    }

    def read_fault(self, name: str, exc: BaseException, *, mono: bool = False) -> None:
        index = self.READS[self.mode][name]

        def raise_it():
            raise exc

        (self.mono_on_read if mono else self.clock.on_read)[index] = raise_it

    def nonce(self) -> str:
        """Distinct 32-hex draws: the publisher's first, then the module's."""
        self.events.append(("nonce",))
        value = f"{len(self.draws) + 5:032x}"
        self.draws.append(value)
        if len(self.draws) == 1 and self.first_nonce is not None:
            return self.first_nonce
        return value

    def request(self, **changes) -> P.PublicationRequest:
        values = {
            "pre_issue": V.attestation(V.PRE_ISSUE), "pre_issue_evidence": V.EVIDENCE,
            "activation_id": V.ACTIVATION, "host": V.HOST, "attestor": V.ATTESTOR,
            "confirmer": V.CONFIRMER, "mount_residual": V.RESIDUAL, "mounts": V.MOUNTS,
            "attempt": V.attempt(), **self.request_changes, **changes,
        }
        return P.PublicationRequest(**values)

    def arguments(self, **changes) -> dict:
        values = {
            "request": self.request(), "actors": self.actors, "confirm": self.confirm,
            "approve": self.approve, "clock": self.now, "monotonic": self.mono,
            "nonce": self.nonce,
        }
        return {**values, **changes}

    def publish(self, **changes) -> O.EvidencePublicationCompleted:
        return O.publish_activation_with_evidence(**self.arguments(**changes))

    def standalone(self, **changes) -> P.PublicationCompleted:
        """The publisher alone, on the same fakes, with the same selected policy."""
        policy = P.PublicationPolicy(**S.publication_policy_values(self.actors))
        values = {
            "clock": self.now, "monotonic": self.mono, "nonce": self.nonce,
            "syscalls": self.publisher, **changes,
        }
        return P.publish_activation_marker(policy, self.request(), self.confirm, **values)

    def reset(self) -> None:
        """Empty trees and fresh fakes at the same paths, under the same patches."""
        shutil.rmtree(self.base)
        self.events = []
        self.flocks = []
        self.clock = Clock()
        self.approvals, self.confirmed, self.draws = [], [], []
        self.live_reads = 0
        self.during = lambda: None
        self.mono_reads = 0
        self.mono_on_read = {}
        self.build_trees()

    # ---- what is there ---------------------------------------------------------------

    @property
    def set_path(self) -> Path:
        return self.root / NAME

    def hidden(self) -> list[str]:
        return sorted(n for n in os.listdir(self.keeper) if n.startswith(".") and n != ".lock")

    def lock_is_free(self) -> bool:
        if not os.path.lexists(self.lock_file) or not self.lock_file.is_file():
            return True  # nothing there to hold
        fd = os.open(self.lock_file, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        finally:
            os.close(fd)
        return True

    def snapshot(self) -> dict:
        """Every entry of both trees, with metadata and bytes."""
        found = {}
        for top in (self.keeper, self.root):
            for path in sorted(top.rglob("*")):
                info = os.lstat(path)
                body = path.read_bytes() if stat.S_ISREG(info.st_mode) else None
                found[str(path)] = (info.st_mode, info.st_ino, info.st_size, body)
        return found


@pytest.fixture
def rig(tmp_path: Path, monkeypatch) -> Rig:
    return Rig(tmp_path / "w", monkeypatch)


def fresh(tmp_path: Path, name: str):
    """A new rig, with its own patches, undone on leaving: for loops of runs."""
    context = pytest.MonkeyPatch.context()
    patch = context.__enter__()
    return context, Rig(tmp_path / name, patch)


@pytest.fixture(autouse=True)
def no_descriptor_is_left():
    before = descriptors()
    yield
    assert descriptors() == before


# --- success -----------------------------------------------------------------------------


def test_one_invocation_names_the_set_then_publishes_the_marker(rig: Rig) -> None:
    result = rig.publish()
    assert isinstance(result, O.EvidencePublicationCompleted)
    assert result.directory_name == NAME and result.file_count == 17
    assert result.set_state == "named"
    assert rig.marker_file.read_bytes() == V.MARKER
    assert sorted(os.listdir(rig.set_path)) == list(SET_NAMES)
    assert rig.lock_is_free() and rig.hidden() == []
    assert result.standing_blockers == H.BLOCKERS


# --- shared checks -----------------------------------------------------------------------


KEY_PUBLISHER = ("geteuid", "flock", "rename", "dirsync")
KEY_WRITER = ("geteuid", "token", "mkdir", "rename")
KEY_ACTS = (
    "clock", "nonce", "confirm", "approve", "live-table", "observe_evidence_root",
    "write_evidence_set", "review_evidence_set_pre_publication",
)


def acts(rig: Rig) -> list[str]:
    """The ordered acts of one run, from the one event list every fake writes to."""
    out = []
    for event in rig.events:
        if event[0] == "publisher" and event[1] in KEY_PUBLISHER:
            out.append("p:" + event[1])
        elif event[0] == "writer" and event[1] in KEY_WRITER:
            out.append("w:" + event[1])
        elif event[0] in KEY_ACTS:
            out.append(event[0])
    return out


def nothing_made(rig: Rig) -> None:
    assert not os.path.lexists(rig.marker_file) and rig.hidden() == []
    assert os.listdir(rig.root) == [] and rig.lock_is_free()


def raised(rig: Rig, kind, reason: str, **changes):
    with pytest.raises(kind) as caught:
        rig.publish(**changes)
    error = caught.value
    assert error.reason == reason, (error.reason, error.stage, error.detail)
    assert rig.lock_is_free()
    return error


def refusal(rig: Rig, reason: str, **changes) -> O.EvidencePublicationRefused:
    return raised(rig, O.EvidencePublicationRefused, reason, **changes)


def terminal(rig: Rig, reason: str, **changes) -> O.EvidencePublicationRecoveryRequired:
    return raised(rig, O.EvidencePublicationRecoveryRequired, reason, **changes)


def probe_lock(rig: Rig) -> None:
    """A second descriptor's ``LOCK_EX|LOCK_NB`` must be refused: the lock is held."""
    fd = os.open(rig.lock_file, os.O_RDONLY)
    try:
        with pytest.raises(BlockingIOError):
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rig.probed.append(True)
    finally:
        os.close(fd)


# --- 1. order ----------------------------------------------------------------------------


EXPECTED_ACTS = [
    "p:geteuid", "nonce", "p:flock", "p:geteuid", "clock", "nonce", "observe_evidence_root",
    "clock", "confirm", "clock", "approve", "live-table", "clock", "observe_evidence_root",
    "write_evidence_set", "w:geteuid", "w:token", "w:mkdir", "w:rename", "live-table",
    "review_evidence_set_pre_publication", "clock", "clock", "p:rename", "p:dirsync", "clock",
]


def test_every_act_happens_once_in_the_order_of_the_contract(rig: Rig) -> None:
    rig.publish()
    assert acts(rig) == EXPECTED_ACTS
    # Exactly two renames: the writer's (the set) and the publisher's (the marker).
    assert rig.publisher.trace.count("rename") == 1
    assert [op for op, _l in rig.writer.trace].count("rename") == 1
    assert not any(c.startswith("unlink") for c in rig.publisher.trace)
    assert "unlink" not in [op for op, _l in rig.writer.trace]


def test_the_review_clock_follows_the_load_and_nothing_reads_it_before(rig: Rig) -> None:
    rig.publish()
    events = rig.events
    named = events.index(("writer", "rename", next(
        label for kind, op, label in (e for e in events if len(e) == 3 and e[0] == "writer")
        if op == "rename"
    )))
    review = events.index(("review_evidence_set_pre_publication",))
    assert named < review
    assert not any(e == ("clock",) for e in events[named:review])
    assert events[review + 1] == ("clock",)


def test_the_two_nonces_differ_and_neither_is_the_other(rig: Rig) -> None:
    result = rig.publish()
    assert len(rig.draws) == 2 and rig.draws[0] != rig.draws[1]
    assert result.attempt_id == ATTEMPT


def test_a_repeated_nonce_is_refused_at_acquisition_before_the_set_or_the_marker(
    rig: Rig,
) -> None:
    """Both draws are well formed and equal. The writer is never called and no marker,
    temporary or otherwise, is made."""
    draws = []

    def nonce() -> str:
        draws.append("".join(["5"] * 32))  # equal values, not one shared object
        return draws[-1]

    error = refusal(rig, "acquisition-refused", nonce=nonce)
    assert (error.stage, error.set_state, error.marker_temp_retained) == (
        "acquisition", "none", False,
    )
    assert draws == [NONCE, NONCE]
    assert "write_evidence_set" not in [e[0] for e in rig.events] and rig.writer.trace == []
    assert rig.confirmed == [] and rig.approvals == []
    assert "rename" not in rig.publisher.trace
    assert not any(".publish-" in call for call in rig.publisher.trace)
    nothing_made(rig)


def test_the_standalone_publisher_draws_once_and_accepts_a_constant_nonce(rig: Rig) -> None:
    draws = []
    rig.mode = "standalone"
    rig.standalone(nonce=lambda: (draws.append(NONCE), NONCE)[1])
    assert draws == [NONCE]
    assert rig.marker_file.read_bytes() == V.MARKER and rig.lock_is_free()


# --- 2. one lock -------------------------------------------------------------------------


def test_the_lock_file_is_opened_once_and_flocked_once_exclusively(rig: Rig) -> None:
    rig.publish()
    assert rig.flocks == [fcntl.LOCK_EX | fcntl.LOCK_NB]
    assert rig.publisher.trace.count("open .lock") == 1
    assert fcntl.LOCK_UN not in rig.flocks and fcntl.LOCK_SH not in rig.flocks


@pytest.fixture
def probing(rig: Rig):
    rig.probed = []
    return rig


def at_review_clock(rig: Rig, action) -> None:
    rig.at_review_clock = action


POINTS = [
    "confirm", "approve", "writer-entry", "loader-entry", "review-clock", "rename-2",
]


def install_probe(rig: Rig, point: str, monkeypatch) -> None:
    probe = lambda: probe_lock(rig)
    if point == "confirm":
        rig.during = probe
    elif point == "approve":
        real = rig.approve

        def approve(subject):
            probe()
            return real(subject)

        rig.approve_override = approve
    elif point == "writer-entry":
        rig.writer.hooks[0] = probe
    elif point == "loader-entry":
        real = H.load_evidence_set

        def load(**kwargs):
            probe()
            return real(**kwargs)

        monkeypatch.setattr(H, "load_evidence_set", load)
    elif point == "review-clock":
        rig.at_review_clock = probe
    else:
        rig.publisher.before["rename"] = probe


@pytest.mark.parametrize("point", POINTS)
def test_a_second_descriptor_is_refused_at_every_step_and_free_afterwards(
    rig: Rig, point: str, monkeypatch
) -> None:
    rig.probed = []
    install_probe(rig, point, monkeypatch)
    arguments = {}
    if rig.approve_override is not None:
        arguments["approve"] = rig.approve_override
    rig.publish(**arguments)
    assert rig.probed == [True] and rig.lock_is_free()


# --- 3. no selection ---------------------------------------------------------------------


def test_the_one_function_has_exactly_the_signature_of_the_contract() -> None:
    parameters = inspect.signature(O.publish_activation_with_evidence).parameters
    assert {name: p.annotation for name, p in parameters.items()} == {
        "request": "_pub.PublicationRequest",
        "actors": "_policy.ActorAllowlists",
        "confirm": "Callable[[_marker.CandidateReadBack], _pub.Confirmation]",
        "approve": "Callable[[ApprovalSubject], bytes]",
        "clock": "Callable[[], datetime]",
        "monotonic": "Callable[[], float]",
        "nonce": "Callable[[], str]",
    }
    assert list(parameters) == [
        "request", "actors", "confirm", "approve", "clock", "monotonic", "nonce",
    ]
    assert all(p.kind is inspect.Parameter.KEYWORD_ONLY for p in parameters.values())
    assert all(p.default is inspect.Parameter.empty for p in parameters.values())
    assert inspect.signature(O.publish_activation_with_evidence).return_annotation == (
        "EvidencePublicationCompleted"
    )


@pytest.mark.parametrize(
    "extra",
    ["policy", "directory", "path", "name", "file_name", "owner", "mode", "uid", "gid",
     "syscalls", "root", "evidence_root", "lock", "lock_name", "retention", "writer",
     "writer_uids", "caps", "relax", "overwrite", "force", "effective_uid", "mount_table"],
)
def test_no_other_argument_exists(rig: Rig, extra: str) -> None:
    with pytest.raises(TypeError):
        O.publish_activation_with_evidence(**rig.arguments(), **{extra: "x"})
    assert rig.events == []


def test_a_positional_call_or_a_missing_keyword_is_a_type_error(rig: Rig) -> None:
    values = rig.arguments()
    with pytest.raises(TypeError):
        O.publish_activation_with_evidence(*values.values())
    for name in values:
        with pytest.raises(TypeError):
            O.publish_activation_with_evidence(
                **{k: v for k, v in values.items() if k != name}
            )
    assert rig.events == []


class Subclass(P.PublicationRequest):
    __slots__ = ()


@pytest.mark.parametrize(
    "changes",
    [
        {"request": None}, {"request": object()}, {"request": {}},
        {"actors": None}, {"actors": {"attestors": 1}}, {"actors": object()},
        {"confirm": None}, {"confirm": 1}, {"approve": None}, {"approve": "x"},
        {"clock": None}, {"monotonic": 0}, {"nonce": b"x"},
    ],
)
def test_a_wrong_type_or_a_non_callable_refuses_before_any_system_call(
    rig: Rig, changes: dict
) -> None:
    error = refusal(rig, "request", **changes)
    assert (error.stage, error.set_state, error.marker_temp_retained) == (
        "request", "none", False,
    )
    assert rig.events == [] and rig.publisher.trace == [] and rig.writer.trace == []
    nothing_made(rig)


def test_a_subclass_of_the_request_is_not_the_request(rig: Rig) -> None:
    values = {
        f.name: getattr(rig.request(), f.name) for f in dataclasses.fields(P.PublicationRequest)
    }
    refusal(rig, "request", request=Subclass(**values))
    assert rig.events == []


def test_the_publishers_own_function_is_unchanged_in_signature(rig: Rig) -> None:
    parameters = inspect.signature(P.publish_activation_marker).parameters
    assert list(parameters) == [
        "policy", "request", "confirm", "clock", "monotonic", "nonce", "syscalls",
    ]
    assert [p.kind.name for p in parameters.values()] == [
        "POSITIONAL_OR_KEYWORD", "POSITIONAL_OR_KEYWORD", "POSITIONAL_OR_KEYWORD",
        "KEYWORD_ONLY", "KEYWORD_ONLY", "KEYWORD_ONLY", "KEYWORD_ONLY",
    ]


def test_a_policy_the_publisher_refuses_is_a_refusal_before_any_system_call(
    rig: Rig, monkeypatch
) -> None:
    monkeypatch.setattr(S, "KEEPER", "relative/path")
    error = refusal(rig, "policy")
    assert error.stage == "request" and error.set_state == "none"
    assert rig.events == [] and rig.publisher.trace == []

    def refused_values(actors):
        raise S.PolicyRefused("x")

    monkeypatch.setattr(O._policy, "publication_policy_values", refused_values)
    refusal(rig, "policy")
    assert rig.events == []


# --- 14. authority -----------------------------------------------------------------------


def test_a_non_root_uid_refuses_at_step_1_before_any_directory_is_opened(
    rig: Rig, monkeypatch
) -> None:
    monkeypatch.setattr(S, "WRITER_UID", os.geteuid() + 1)
    error = refusal(rig, "writer-unauthorized")
    assert rig.publisher.trace == ["geteuid"] and rig.writer.trace == []
    assert (error.set_state, error.marker_temp_retained) == ("none", False)
    assert rig.confirmed == [] and rig.approvals == []
    nothing_made(rig)


def test_a_uid_that_changes_between_steps_1_and_3_refuses_at_step_3(rig: Rig) -> None:
    real = rig.publisher.geteuid
    seen = []

    def geteuid():
        seen.append(len(seen))
        value = real()
        return value if len(seen) == 1 else value + 1

    rig.publisher.geteuid = geteuid
    error = refusal(rig, "writer-unauthorized")
    assert error.stage == "acquisition" and error.set_state == "none"
    assert rig.confirmed == [] and rig.approvals == []
    assert "write_evidence_set" not in [e[0] for e in rig.events]
    nothing_made(rig)


# --- 4. the evidence-root gates ------------------------------------------------------------


def add_mount(rig: Rig, point: str, *, root: str = "/", fs: str = "ext4", ident: int = 90) -> None:
    with rig.table.open("a") as table:
        table.write(f"{ident} 25 0:{ident} {root} {point} rw - {fs} /dev/other rw\n")


def add_alias(rig: Rig, ident: int = 90) -> None:
    """A second path to the root's own objects: the same device, the root's own path
    below its mount, mounted again elsewhere."""
    info = os.lstat(rig.root)
    device = f"{os.major(info.st_dev)}:{os.minor(info.st_dev)}"
    best = ""
    for line in rig.table.read_text().splitlines():
        fields = line.split()
        if fields[2] == device and len(fields[4]) >= len(best):
            best = fields[4]
    relative = "/" + os.path.relpath(rig.root, best).lstrip("/")
    with rig.table.open("a") as table:
        table.write(f"{ident} 25 {device} {relative} /mnt rw - ext4 /dev/synthetic rw\n")


def acl_on(rig: Rig, monkeypatch, target: Path) -> None:
    ES.fake_xattrs(monkeypatch, target, lambda: ES.ACLS)


GATE_CASES = {
    "mode": lambda rig, mp: os.chmod(rig.root, 0o755),
    "acl": lambda rig, mp: acl_on(rig, mp, rig.root),
    "ancestor-acl": lambda rig, mp: acl_on(rig, mp, rig.above),
    "alias": lambda rig, mp: add_alias(rig),
    "stacked": lambda rig, mp: (
        add_mount(rig, str(rig.above), ident=91), add_mount(rig, str(rig.above), ident=92)
    ),
    "shadowed": lambda rig, mp: (add_mount(rig, str(rig.above), ident=91), add_mount(rig, str(rig.root), ident=92)),
    "mount-at-root": lambda rig, mp: add_mount(rig, str(rig.root)),
    "mount-inside-root": lambda rig, mp: add_mount(rig, str(rig.root / "inside")),
    "foreign-type": lambda rig, mp: add_mount(rig, str(rig.above), fs="fuse.sshfs"),
}


@pytest.mark.parametrize("case", list(GATE_CASES))
def test_a_bad_root_refuses_at_gate_1_and_nothing_proceeds(rig: Rig, case: str, monkeypatch) -> None:
    GATE_CASES[case](rig, monkeypatch)
    error = refusal(rig, "evidence-root-refused")
    assert error.stage == "gate-1" and error.set_state == "none"
    assert rig.confirmed == [] and rig.approvals == []
    assert "write_evidence_set" not in [e[0] for e in rig.events]
    assert rig.writer.trace == []
    assert error.problems == () and error.detail == ""
    assert str(rig.root) not in repr(error) + str(error) and "/mnt" not in repr(error)
    os.chmod(rig.root, 0o700)
    nothing_made(rig)


def test_a_missing_root_is_refused_as_unobserved_at_gate_1(rig: Rig) -> None:
    rig.root.rmdir()
    error = refusal(rig, "evidence-root-unobserved")
    assert error.stage == "gate-1" and rig.confirmed == [] and rig.approvals == []
    assert not os.path.lexists(rig.marker_file) and rig.hidden() == []


@pytest.mark.parametrize("case", ["mode", "mount-at-root", "alias", "acl"])
def test_a_change_between_the_gates_refuses_at_gate_2_with_nothing_created(
    rig: Rig, case: str, monkeypatch
) -> None:
    real = rig.approve

    def approve(subject):
        result = real(subject)
        GATE_CASES[case](rig, monkeypatch)
        return result

    error = refusal(rig, "evidence-root-refused", approve=approve)
    assert error.stage == "gate-2" and error.set_state == "none"
    assert rig.writer.trace == [] and "write_evidence_set" not in [e[0] for e in rig.events]
    assert len(rig.confirmed) == 1 and len(rig.approvals) == 1
    os.chmod(rig.root, 0o700)
    nothing_made(rig)


@pytest.mark.parametrize(
    ("answer", "ok"),
    [
        (lambda b: b, True),
        (lambda b: b[1:], False),
        (lambda b: b[:-1], False),
        (lambda b: (*b, "extra-problem"), False),
        (lambda b: ("extra-problem", *b), False),
        (lambda b: tuple(reversed(b)), False),
        (lambda b: b + b[:1], False),
        (lambda b: (), False),
    ],
)
def test_the_gate_requires_exactly_the_standing_blockers(rig: Rig, monkeypatch, answer, ok) -> None:
    real = E.evidence_root_problems
    monkeypatch.setattr(O._root, "evidence_root_problems", lambda facts: answer(real(facts)))
    if ok:
        result = rig.publish()
        assert result.standing_blockers == H.BLOCKERS == tuple(E.BLOCKERS) + tuple(
            b for b in H.BLOCKERS if b not in E.BLOCKERS
        ) or result.standing_blockers == H.BLOCKERS
        return
    error = refusal(rig, "evidence-root-refused")
    assert error.stage == "gate-1" and rig.confirmed == []


def test_a_gate_exception_is_unobserved_and_copies_no_text(rig: Rig, monkeypatch) -> None:
    def broken(**kwargs):
        raise RuntimeError("SECRET /mnt/shares/remote-host")

    monkeypatch.setattr(O._root, "observe_evidence_root", broken)
    error = refusal(rig, "evidence-root-unobserved")
    assert "SECRET" not in repr(error) + str(error) and "remote-host" not in repr(error)
    assert error.__cause__ is None and error.__context__ is None


def test_the_completed_result_states_every_standing_blocker(rig: Rig) -> None:
    result = rig.publish()
    assert result.standing_blockers == H.BLOCKERS
    assert "mount-residual-host-unattested" in result.standing_blockers
    assert "evidence-set-content-unverified" in result.standing_blockers
    # A non-field name on a frozen, slotted dataclass is refused by the interpreter
    # itself (``TypeError``), as for the publisher's own result types.
    with pytest.raises((AttributeError, TypeError)):
        result.standing_blockers = ()
    with pytest.raises((AttributeError, TypeError)):
        del result.standing_blockers
    with pytest.raises(AttributeError):
        object.__setattr__(result, "standing_blockers", ())


# --- 5. assembly ---------------------------------------------------------------------------


def expected_files(rig: Rig, subject: O.ApprovalSubject) -> dict[str, bytes]:
    """The 17 files, built independently of the module from the suite's own helpers."""
    facts = V.facts_document()
    facts["lock"] = {
        "name": S.LOCK_NAME, "acquisition_id": subject.lock_acquisition_id,
        "acquired_utc": V.stamp(subject.lock_acquired_utc),
    }
    core = V.core_files(**{S.FACTS_NAME: canonical_bytes(facts)})
    manifest = V.manifest_bytes(core)
    return {**core, S.MANIFEST_NAME: manifest, S.APPROVAL_NAME: approval_for(subject)}


def test_the_seventeen_files_equal_bytes_built_independently(rig: Rig) -> None:
    rig.publish()
    subject = rig.approvals[0]
    expected = expected_files(rig, subject)
    assert sorted(expected) == list(SET_NAMES) and len(expected) == 17
    assert sorted(os.listdir(rig.set_path)) == list(SET_NAMES)
    for name, raw in expected.items():
        assert (rig.set_path / name).read_bytes() == raw, name
    files = tuple(S.EvidenceFile(name=n, raw=expected[n]) for n in SET_NAMES)
    lock = S.LockAcquisition(
        acquisition_id=subject.lock_acquisition_id, acquired_utc=subject.lock_acquired_utc
    )
    assert S.pre_publication_problems(
        files, directory_name=NAME, candidate=V.CANDIDATE, marker=V.MARKER, lock=lock,
        host=V.HOST, mounts=V.MOUNTS, actors=V.ACTORS, effective_uid=os.geteuid(),
        now=V.OBSERVED_AT + SECOND,
    ) == ()


def test_the_lock_block_instants_and_ids_of_the_facts(rig: Rig) -> None:
    rig.publish()
    subject = rig.approvals[0]
    facts = __import__("json").loads((rig.set_path / S.FACTS_NAME).read_bytes())
    assert facts["lock"] == {
        "name": ".lock", "acquisition_id": subject.lock_acquisition_id,
        "acquired_utc": V.stamp(subject.lock_acquired_utc),
    }
    approved = __import__("json").loads((rig.set_path / S.APPROVAL_NAME).read_bytes())
    assert approved["lock"] == facts["lock"]
    # Microsecond spelling, as the contract states.
    assert facts["lock"]["acquired_utc"] == V.stamp(V.READ_AT)
    assert facts["candidate_read_back_utc"] == V.stamp(V.READ_AT)
    assert facts["lock"]["acquisition_id"] != rig.draws[0]
    assert subject.lock_acquisition_id == rig.draws[1]


@pytest.fixture
def lenient(monkeypatch):
    """Let a malformed request through the publisher's own first judgement, so that this
    module's assembly checks are what refuse. The module's checks are exercised, and
    nothing of the publisher or the judgement is edited."""
    monkeypatch.setattr(O._marker, "activation_problems", lambda *a, **k: ())


def evidence_changes() -> dict[str, dict]:
    early = V.EVIDENCE
    return {
        "missing": {"pre_issue_evidence": early[:-1]},
        "repeated": {"pre_issue_evidence": (*early, early[0])},
        "misplaced": {"pre_issue_evidence": (*early[:-1], V.LATE_EVIDENCE[0])},
        "empty": {"pre_issue_evidence": ()},
        "not-a-tuple": {"pre_issue_evidence": list(early)},
        "not-evidence": {"pre_issue_evidence": (*early[:-1], object())},
    }


@pytest.mark.parametrize("case", list(evidence_changes()))
def test_a_wrong_evidence_set_refuses_at_assembly_before_the_writer(
    rig: Rig, lenient, case: str
) -> None:
    error = refusal(rig, "assembly-refused", request=rig.request(**evidence_changes()[case]))
    assert error.stage == "assembly" and error.set_state == "none"
    assert rig.approvals == [] and rig.writer.trace == []
    nothing_made(rig)


@pytest.mark.parametrize(
    "name",
    ["pre_issue", "snapshot", "mounts-empty", "mounts-not-tuple", "pre-issue-oversize"],
)
def test_a_malformed_or_oversize_input_refuses_at_assembly_before_the_writer(
    rig: Rig, lenient, name: str
) -> None:
    request = rig.request()
    cap = S.SET_FILES
    changes = {
        "pre_issue": ({"pre_issue": object()}, {}),
        "snapshot": ({"mount_residual": object()}, {}),
        "mounts-empty": ({"mounts": ()}, {}),
        "mounts-not-tuple": ({"mounts": list(V.MOUNTS)}, {}),
        "pre-issue-oversize": (
            {"pre_issue": dataclasses.replace(
                request.pre_issue, raw=b"x" * (cap[S.PRE_ISSUE_NAME] + 1))},
            {},
        ),
    }[name]
    for key, value in changes[1].items():
        setattr(rig, key, value)
    error = refusal(rig, "assembly-refused", request=rig.request(**changes[0]))
    assert error.stage == "assembly" and error.set_state == "none"
    assert rig.approvals == [] and rig.writer.trace == []
    nothing_made(rig)


@pytest.mark.parametrize(
    ("marker", "reason", "stage"),
    [
        (b"", "judgement-refused", "judgement"),
        ("text", "confirmation-malformed", "confirmation"),
        (None, "confirmation-malformed", "confirmation"),
        (b"x" * (S.SET_FILES[S.MARKER_FILE] + 1), "judgement-refused", "judgement"),
    ],
    ids=["empty", "not-bytes", "none", "oversize"],
)
def test_a_marker_the_publisher_refuses_is_refused_with_the_publishers_own_ending(
    rig: Rig, marker, reason: str, stage: str
) -> None:
    rig.marker_bytes = marker
    error = refusal(rig, reason)
    assert error.stage == stage and error.set_state == "none"
    assert rig.approvals == [] and rig.writer.trace == []
    nothing_made(rig)


# --- 6. approval ---------------------------------------------------------------------------


def test_approve_runs_once_after_the_manifest_with_exactly_one_subject(rig: Rig) -> None:
    rig.publish()
    assert len(rig.approvals) == 1
    subject = rig.approvals[0]
    assert type(subject) is O.ApprovalSubject
    assert acts(rig).count("approve") == 1
    assert acts(rig).index("confirm") < acts(rig).index("approve") < acts(rig).index(
        "write_evidence_set"
    )
    assert (subject.activation_id, subject.attempt_id) == (V.ACTIVATION, ATTEMPT)
    assert subject.lock_name == ".lock" and subject.lock_acquisition_id == rig.draws[1]
    assert subject.attempt_started_utc == V.STARTED and subject.lock_acquired_utc == V.READ_AT


def test_approve_is_never_called_when_confirm_failed(rig: Rig) -> None:
    def confirm(read_back):
        raise RuntimeError("SYNTHETIC")

    error = refusal(rig, "confirmation-failed", confirm=confirm)
    assert error.stage == "confirmation" and rig.approvals == []
    assert "SYNTHETIC" not in repr(error)
    nothing_made(rig)


@pytest.mark.parametrize(
    ("raises", "reason"),
    [
        (RuntimeError("SYNTHETIC-SECRET"), "approval-failed"),
        (O._Fault("approval-malformed"), "approval-malformed"),
        (KeyboardInterrupt(), "interrupted"),
        (SystemExit(3), "interrupted"),
    ],
    ids=["exception", "own-fault-type", "keyboard-interrupt", "system-exit"],
)
def test_a_failing_approve_refuses_before_the_writer(rig: Rig, raises, reason) -> None:
    def approve(subject):
        raise raises

    error = refusal(rig, reason, approve=approve)
    assert error.stage == "approval" and error.set_state == "none"
    assert "SYNTHETIC" not in repr(error) + str(error)
    assert rig.writer.trace == [] and error.__cause__ is None and error.__context__ is None
    nothing_made(rig)


@pytest.mark.parametrize(
    "returned",
    ["text", None, bytearray(b"x"), b"", b"x" * (S.MAX_APPROVAL + 1), 7, [b"x"]],
    ids=["str", "none", "bytearray", "empty", "oversize", "int", "list"],
)
def test_a_malformed_or_oversize_approval_refuses_before_the_writer(rig: Rig, returned) -> None:
    error = refusal(rig, "approval-malformed", approve=lambda subject: returned)
    assert error.stage == "approval" and error.set_state == "none"
    assert rig.writer.trace == []
    nothing_made(rig)


def stamped(delta: timedelta, base: datetime = V.OBSERVED_AT) -> str:
    return V.stamp(base + delta)


WRONG_APPROVALS = {
    "owner": (
        {"owner": {"identity": "Someone Else", "role": V.OWNER[1]}},
        "owner-approval-owner-unauthorized",
    ),
    "role": (
        {"owner": {"identity": V.OWNER[0], "role": "another-role"}},
        "owner-approval-owner-unauthorized",
    ),
    "lock": (
        {"lock": {"name": ".lock", "acquisition_id": "c" * 32, "acquired_utc": V.stamp(V.READ_AT)}},
        "owner-approval-lock",
    ),
    "candidate-digest": ({"candidate_sha256": "0" * 64}, "owner-approval-candidate"),
    "marker-digest": ({"marker_sha256": "0" * 64}, "owner-approval-marker"),
    "manifest-digest": ({"core_manifest_sha256": "0" * 64}, "owner-approval-core-manifest"),
    "early": ({"approved_utc": stamped(-SECOND)}, "owner-approval-before-confirmation"),
    "before-lock": (
        {"approved_utc": stamped(-SECOND, V.READ_AT)}, "owner-approval-before-lock",
    ),
    "future": ({"approved_utc": stamped(2 * SECOND)}, "owner-approval-future"),
    "expired": ({"expires_utc": stamped(SECOND)}, "owner-approval-expired"),
    "overlong": (
        {"expires_utc": V.stamp(V.EXPIRES + SECOND)}, "owner-approval-lifetime",
    ),
    "empty-window": ({"expires_utc": stamped(timedelta(0))}, "owner-approval-window"),
}


@pytest.mark.parametrize("case", list(WRONG_APPROVALS))
def test_a_wrong_approval_is_refused_in_memory_with_no_set_created(rig: Rig, case: str) -> None:
    changes, problem = WRONG_APPROVALS[case]
    rig.approval_changes = changes
    error = refusal(rig, "judgement-refused")
    assert error.stage == "memory-judgement" and error.set_state == "none"
    assert problem in error.problems
    assert rig.writer.trace == [] and "write_evidence_set" not in [e[0] for e in rig.events]
    nothing_made(rig)
    assert len(rig.approvals) == 1


# --- 7. the one window ---------------------------------------------------------------------


WINDOW = P.MAX_OBSERVATION_TO_PUBLICATION
T0 = V.OBSERVED_AT
#: Clock reads, in order: acquired, read-back, after confirm, memory judgement, the
#: review's, the publisher's pre-rename check, its post-verification check.
READ = {"acquired": 0, "memory": 3, "review": 4, "recheck": 5, "verified": 6}


def at_read(rig: Rig, name: str, offset: timedelta) -> None:
    """Set the clock to ``T0 + offset`` for read ``name`` and every read after it."""
    rig.clock.on_read[READ[name]] = lambda: rig.clock.advance(
        T0 + offset - rig.clock.now
    )


@pytest.mark.parametrize("name", ["memory", "review", "recheck", "verified"])
def test_exactly_the_window_passes_at_every_check(rig: Rig, name: str) -> None:
    at_read(rig, name, WINDOW)
    result = rig.publish()
    assert result.verified_utc - result.observed_to_utc <= WINDOW
    assert result.reviewed_utc - result.observed_to_utc <= WINDOW


def test_the_window_is_the_publishers_constant_and_nothing_here_adds_one() -> None:
    assert WINDOW == timedelta(seconds=30) == S.MAX_OBSERVATION_TO_PUBLICATION
    source = MODULE.read_text()
    assert "timedelta(" not in source.replace("timedelta(0)", "")
    assert "monotonic()" not in source.replace("self._monotonic", "")


def test_one_microsecond_past_the_window_refuses_in_memory_before_any_mutation(rig: Rig) -> None:
    at_read(rig, "memory", WINDOW + TICK)
    error = refusal(rig, "judgement-refused")
    assert error.stage == "memory-judgement" and error.set_state == "none"
    assert rig.writer.trace == []
    nothing_made(rig)


def test_one_microsecond_past_the_window_at_the_review_leaves_the_named_set(rig: Rig) -> None:
    at_read(rig, "review", WINDOW + TICK)
    error = refusal(rig, "review-problems")
    assert error.stage == "review" and error.set_state == "named"
    assert not os.path.lexists(rig.marker_file) and rig.hidden() == []
    assert sorted(os.listdir(rig.set_path)) == list(SET_NAMES)


def test_one_microsecond_past_the_window_at_the_recheck_refuses_with_the_set_named(
    rig: Rig,
) -> None:
    at_read(rig, "recheck", WINDOW + TICK)
    error = refusal(rig, "deadline-exceeded")
    assert error.set_state == "named" and not os.path.lexists(rig.marker_file)
    assert error.marker_temp_retained == bool(rig.hidden())
    assert rig.publisher.trace.count("rename") == 0


def test_one_microsecond_past_the_window_after_the_rename_is_terminal(rig: Rig) -> None:
    at_read(rig, "verified", WINDOW + TICK)
    error = terminal(rig, "deadline-exceeded")
    assert (error.set_state, error.marker_state) == ("named", "may-exist")
    assert os.path.lexists(rig.marker_file) and rig.publisher.trace.count("rename") == 1


def test_a_clock_that_goes_backwards_refuses(rig: Rig) -> None:
    rig.clock.on_read[2] = lambda: rig.clock.advance(-timedelta(hours=1))
    error = refusal(rig, "clock-anomaly")
    assert error.set_state == "none" and rig.writer.trace == []
    nothing_made(rig)


# --- shared: nothing is deleted, nothing is retried (§6, test 11) ---------------------------


def entries(rig: Rig) -> dict:
    return rig.snapshot()


def only_added(before: dict, after: dict, *, allowed_changes=()) -> None:
    """Every entry that existed is still there, unchanged, but for the named ones."""
    for path, state in before.items():
        assert path in after, ("deleted", path)
        if path not in allowed_changes:
            assert after[path] == state, ("changed", path)


# --- 8. writer endings, at every writer call -----------------------------------------------

import errno  # noqa: E402
import shutil  # noqa: E402


class Halt(BaseException):
    """An untyped escape that is not an ``Exception``."""


FAULTS = {
    "os-error": (lambda: OSError(errno.EIO, "SYNTHETIC-SECRET"), False, 4),
    "os-error-after": (lambda: OSError(errno.EIO, "SYNTHETIC-SECRET"), True, 5),
    "eintr": (lambda: InterruptedError(errno.EINTR, "SYNTHETIC-SECRET"), False, 6),
    "interrupt": (lambda: KeyboardInterrupt("SYNTHETIC-SECRET"), False, 7),
    "unexpected": (lambda: RuntimeError("SYNTHETIC-SECRET"), False, 6),
}


def clean_writer_trace(tmp_path: Path) -> list:
    context, rig = fresh(tmp_path, "clean")
    try:
        rig.publish()
        return list(rig.writer.trace)
    finally:
        context.__exit__(None, None, None)
        shutil.rmtree(tmp_path / "clean")


def renamed_at(trace: list) -> int:
    return next(i for i, (op, _l) in enumerate(trace) if op == "rename")


@pytest.mark.parametrize("kind", list(FAULTS))
def test_a_writer_fault_at_each_call_is_typed_and_never_downgraded(
    tmp_path: Path, kind: str
) -> None:
    make, after, step = FAULTS[kind]
    trace = clean_writer_trace(tmp_path)
    named_at = renamed_at(trace)
    for index in range(0, len(trace), step):
        context, rig = fresh(tmp_path, f"f{index}")
        try:
            rig.writer.fault = (index, make(), after)
            before = entries(rig)
            held = descriptors()
            with pytest.raises(
                (O.EvidencePublicationRefused, O.EvidencePublicationRecoveryRequired)
            ) as caught:
                rig.publish()
            error = caught.value
            where = (index, trace[index], after, error.reason, error.stage)
            # Before the rename the writer refused; from the rename on it is terminal.
            if index < named_at:
                assert type(error) is O.EvidencePublicationRefused, where
                assert error.reason == "write-refused", where
                leftovers = sorted(n for n in os.listdir(rig.root) if n.startswith(".staging-"))
                assert error.set_state == ("staging-retained" if leftovers else "none"), where
                assert error.staging_name == (leftovers[0] if leftovers else ""), where
                assert not os.path.lexists(rig.set_path), where
            else:
                assert type(error) is O.EvidencePublicationRecoveryRequired, where
                assert error.reason == "write-terminal", where
                assert (error.set_state, error.marker_state) == ("uncertain", "none"), where
            assert error.stage == "write" and "@" in error.detail, where
            assert not os.path.lexists(rig.marker_file) and rig.hidden() == [], where
            assert rig.publisher.trace.count("rename") == 0, where
            assert rig.lock_is_free() and descriptors() == held, where
            assert error.__cause__ is None and error.__context__ is None, where
            shown = f"{error!s}{error!r}{error.args}{sorted(vars(error).items())}"
            assert "SYNTHETIC" not in shown and str(rig.root) not in shown, where
            after_state = entries(rig)
            only_added(before, after_state)
        finally:
            context.__exit__(None, None, None)
            shutil.rmtree(tmp_path / f"f{index}")


def test_an_eexist_race_at_the_first_rename_is_terminal_with_the_set_uncertain(
    tmp_path: Path, rig: Rig
) -> None:
    trace = clean_writer_trace(tmp_path)
    rig.writer.fault = (renamed_at(trace), OSError(errno.EEXIST, "x"), False)
    error = terminal(rig, "write-terminal")
    assert error.error == "EEXIST" and (error.set_state, error.marker_state) == ("uncertain", "none")
    assert not os.path.lexists(rig.marker_file) and rig.hidden() == []


def test_a_root_sync_failure_after_the_first_rename_is_terminal(tmp_path: Path, rig: Rig) -> None:
    trace = clean_writer_trace(tmp_path)
    first_fsync_after = next(
        i for i, (op, _l) in enumerate(trace) if i > renamed_at(trace) and op == "fsync"
    )
    rig.writer.fault = (first_fsync_after, OSError(errno.EIO, "x"), False)
    error = terminal(rig, "write-terminal")
    assert (error.set_state, error.marker_state) == ("uncertain", "none")
    assert os.path.lexists(rig.set_path) and not os.path.lexists(rig.marker_file)


def test_a_read_back_mismatch_after_the_first_rename_is_terminal(tmp_path: Path, rig: Rig) -> None:
    trace = clean_writer_trace(tmp_path)
    reads = [i for i, (op, _l) in enumerate(trace) if op == "pread" and i > renamed_at(trace)]
    target = rig.set_path / S.MARKER_FILE

    def tamper():
        os.chmod(target, 0o600)
        target.write_bytes(b"tampered")
        os.chmod(target, 0o400)

    rig.writer.hooks[reads[0]] = tamper
    error = terminal(rig, "write-terminal")
    assert (error.set_state, error.marker_state) == ("uncertain", "none")
    assert not os.path.lexists(rig.marker_file) and rig.hidden() == []


def test_an_untyped_escape_inside_the_writers_failure_handling_is_terminal(
    tmp_path: Path, rig: Rig, monkeypatch
) -> None:
    trace = clean_writer_trace(tmp_path)
    index = next(i for i, (op, _l) in enumerate(trace) if op == "write")
    rig.writer.fault = (index, OSError(errno.EIO, "x"), False)

    def halt(self):
        raise Halt()

    # The failure handler itself is interrupted: the writer reports nothing at all.
    monkeypatch.setattr(W._Write, "_close_all", halt)
    try:
        error = terminal(rig, "write-untyped")
    finally:
        for fd in list(rig.writer.labels):  # what the interrupted handler left open
            os.close(fd)
            rig.writer.labels.pop(fd)
    assert error.stage == "write" and error.set_state == "uncertain"
    assert error.marker_state == "none"
    assert not os.path.lexists(rig.marker_file) and rig.hidden() == []


@pytest.mark.parametrize("returned", ["wrong-type", "wrong-name", "wrong-count", "wrong-total"])
def test_a_writer_that_returns_the_wrong_thing_leaves_the_set_uncertain(
    rig: Rig, monkeypatch, returned: str
) -> None:
    real = O._writer.write_evidence_set

    def write(**kwargs):
        written = real(**kwargs)
        if returned == "wrong-type":
            return object()
        return dataclasses.replace(written, **{
            "wrong-name": {"directory_name": "other"},
            "wrong-count": {"file_count": 16},
            "wrong-total": {"total_bytes": written.total_bytes + 1},
        }[returned])

    monkeypatch.setattr(O._writer, "write_evidence_set", write)
    error = terminal(rig, "write-untyped")
    assert (error.set_state, error.marker_state) == ("uncertain", "none")
    assert not os.path.lexists(rig.marker_file) and rig.hidden() == []


@pytest.mark.parametrize(
    "bad",
    [
        {"reason": "UPPER"}, {"stage": "has space"}, {"error": "lower"},
        {"staging_retained": 1}, {"staging_name": "x/../y"}, {"reason": 7},
    ],
)
def test_a_typed_writer_error_with_a_malformed_field_is_untyped(rig: Rig, monkeypatch, bad) -> None:
    def forged(**kwargs):
        error = W.WriteRefused.__new__(W.WriteRefused)
        values = {
            "reason": "x-y", "stage": "z", "error": "", "staging_retained": False,
            "staging_name": "", **bad,
        }
        error.args = ("x",)
        for name, value in values.items():
            object.__setattr__(error, name, value)
        raise error

    monkeypatch.setattr(O._writer, "write_evidence_set", forged)
    error = terminal(rig, "write-untyped")
    assert (error.set_state, error.marker_state) == ("uncertain", "none")


# --- 9. after the set is named -------------------------------------------------------------


def rewrite(path: Path, raw: bytes) -> None:
    os.chmod(path.parent, 0o700)
    os.chmod(path, 0o600)
    path.write_bytes(raw)
    os.chmod(path, 0o400)


AFTER_NAMED = {
    "file-changed": lambda rig: rewrite(rig.set_path / S.MARKER_FILE, b"changed"),
    "file-added": lambda rig: (rig.set_path / "extra.bin").write_bytes(b"x"),
    "file-remoded": lambda rig: os.chmod(rig.set_path / S.CANDIDATE_FILE, 0o600),
    "mount-at-the-root": lambda rig: add_mount(rig, str(rig.root)),
    "mount-inside-the-set": lambda rig: add_mount(rig, str(rig.set_path / "inside")),
}


@pytest.mark.parametrize("case", list(AFTER_NAMED))
def test_a_change_after_the_set_is_named_refuses_with_it_named_and_untouched(
    rig: Rig, case: str
) -> None:
    held = {}

    def change():
        os.chmod(rig.set_path, 0o700)
        AFTER_NAMED[case](rig)
        os.chmod(rig.set_path, 0o700)
        held["state"] = entries(rig)

    rig.hooks["review_evidence_set_pre_publication"] = change
    with pytest.raises(O.EvidencePublicationRefused) as caught:
        rig.publish()
    error = caught.value
    assert error.reason in ("review-problems", "review-failed"), (error.reason, error.problems)
    assert error.stage == "review" and error.set_state == "named"
    assert not os.path.lexists(rig.marker_file) and rig.hidden() == []
    assert entries(rig) == held["state"]
    assert rig.publisher.trace.count("rename") == 0 and rig.lock_is_free()


def test_a_problem_from_the_review_is_a_refusal_with_its_codes(rig: Rig, monkeypatch) -> None:
    monkeypatch.setattr(O._set, "pre_publication_problems", lambda *a, **k: ("synthetic-problem",))
    error = refusal(rig, "review-problems")
    assert error.problems == ("synthetic-problem",) and error.set_state == "named"
    assert not os.path.lexists(rig.marker_file) and rig.hidden() == []


def test_reloaded_bytes_unequal_to_the_assembled_tuple_refuse_as_a_mismatch(
    rig: Rig, monkeypatch
) -> None:
    real = O._set.load_evidence_set

    def altered(**kwargs):
        files = real(**kwargs)
        return (dataclasses.replace(files[0], raw=files[0].raw + b" "), *files[1:])

    monkeypatch.setattr(O._set, "load_evidence_set", altered)
    monkeypatch.setattr(O._set, "pre_publication_problems", lambda *a, **k: ())
    error = refusal(rig, "review-mismatch")
    assert error.stage == "review" and error.set_state == "named"
    assert not os.path.lexists(rig.marker_file) and rig.hidden() == []


def test_a_differing_live_table_after_the_write_refuses_with_the_set_named(rig: Rig) -> None:
    other = tuple(dataclasses.replace(m, mount_id=m.mount_id + 1000) for m in V.MOUNTS)
    rig.live_at[1] = other
    error = refusal(rig, "review-problems")
    assert "evidence-mount-table-changed" in error.problems and error.set_state == "named"
    assert not os.path.lexists(rig.marker_file) and rig.hidden() == []


def test_a_differing_live_table_before_the_write_refuses_with_nothing_created(rig: Rig) -> None:
    other = tuple(dataclasses.replace(m, mount_id=m.mount_id + 1000) for m in V.MOUNTS)
    rig.live_at[0] = other
    error = refusal(rig, "judgement-refused")
    assert error.stage == "memory-judgement" and error.set_state == "none"
    assert rig.writer.trace == []
    nothing_made(rig)


@pytest.mark.parametrize("reading", [0, 1])
def test_an_unreadable_live_table_refuses_at_the_mount_table_stage(
    rig: Rig, monkeypatch, reading: int
) -> None:
    seen = {"n": 0}

    def read(path):
        seen["n"] += 1
        if seen["n"] - 1 == reading:
            raise OSError(errno.EIO, "SYNTHETIC-SECRET /proc")
        return "table"

    monkeypatch.setattr(O._observer, "_read_mount_table", read)
    error = refusal(rig, "mount-table-unobserved")
    assert error.stage == "mount-table" and "SYNTHETIC" not in repr(error)
    assert error.set_state == ("none" if reading == 0 else "named")


def test_a_second_call_for_the_same_ids_is_refused_by_the_writer_without_touching_the_set(
    rig: Rig, monkeypatch
) -> None:
    with monkeypatch.context() as inner:
        inner.setattr(O._set, "pre_publication_problems", lambda *a, **k: ("synthetic-problem",))
        refusal(rig, "review-problems")
    held = entries(rig)
    rig.clock = Clock()
    rig.events.clear()
    error = refusal(rig, "write-refused")
    assert error.detail.startswith("target-exists@") and error.set_state == "none"
    assert entries(rig) == held and not os.path.lexists(rig.marker_file)
    assert len(rig.confirmed) == 2  # the caller's own second invocation, not a retry


# --- 10. marker endings --------------------------------------------------------------------


def publisher_index(rig: Rig, name: str, nth: int = 1) -> int:
    context, clean = fresh(rig.base.parent, "probe-" + name.replace(" ", "-") + str(nth))
    try:
        clean.publish()
        trace = clean.publisher.trace
    finally:
        context.__exit__(None, None, None)
        shutil.rmtree(clean.base)
    return [i for i, n in enumerate(trace) if n == name][nth - 1]


def test_a_failed_second_rename_with_the_temporary_file_still_ours_is_a_refusal(rig: Rig) -> None:
    rig.publisher.fault = (publisher_index(rig, "rename"), OSError(errno.EIO, "x"), False)
    error = refusal(rig, "syscall-failed")
    assert error.set_state == "named" and error.error == "EIO"
    assert not os.path.lexists(rig.marker_file)
    assert error.marker_temp_retained == bool(rig.hidden())


def test_marker_exists_at_the_second_rename_is_a_refusal_with_the_set_named(rig: Rig) -> None:
    def appear():
        rig.marker_file.write_bytes(b"SOMEONE-ELSE")
        os.chmod(rig.marker_file, 0o400)

    rig.publisher.before["rename"] = appear
    error = refusal(rig, "marker-exists")
    assert error.set_state == "named" and rig.marker_file.read_bytes() == b"SOMEONE-ELSE"
    assert error.marker_temp_retained == bool(rig.hidden())
    assert sorted(os.listdir(rig.set_path)) == list(SET_NAMES)


def test_a_candidate_changed_after_the_reload_refuses_with_the_set_named(rig: Rig) -> None:
    def change():
        os.chmod(rig.candidate_file, 0o600)
        rig.candidate_file.write_bytes(V.CANDIDATE + b" ")
        os.chmod(rig.candidate_file, 0o400)

    rig.hooks["review_evidence_set_pre_publication"] = change
    error = refusal(rig, "candidate-changed")
    assert error.set_state == "named" and not os.path.lexists(rig.marker_file)


@pytest.mark.parametrize(
    ("name", "after"),
    [("rename", True), ("dirsync", False), ("close", False)],
    ids=["rename-ambiguous", "directory-sync", "success-path-close"],
)
def test_an_ending_at_or_after_the_second_rename_is_terminal_with_the_marker_possible(
    rig: Rig, name: str, after: bool
) -> None:
    kind = {"close": "close"}.get(name, name)
    if name == "close":
        index = len(rig.publisher.trace) + 10_000  # the last close is found by a clean run
        context, clean = fresh(rig.base.parent, "closes")
        try:
            clean.publish()
            index = len(clean.publisher.trace) - 1
        finally:
            context.__exit__(None, None, None)
            shutil.rmtree(clean.base)
    else:
        index = publisher_index(rig, name)
    rig.publisher.fault = (index, OSError(errno.EIO, "SYNTHETIC-SECRET"), after)
    error = terminal(rig, error_reason(name))
    assert (error.set_state, error.marker_state) == ("named", "may-exist")
    assert "SYNTHETIC" not in repr(error) and rig.publisher.trace.count("rename") == 1


def error_reason(name: str) -> str:
    return {"rename": "syscall-failed", "dirsync": "syscall-failed", "close": "close-failed"}[name]


def test_a_read_back_mismatch_of_the_marker_is_terminal(rig: Rig) -> None:
    index = publisher_index(rig, f"open {S.MARKER_NAME}")

    def tamper():
        os.chmod(rig.marker_file, 0o600)
        rig.marker_file.write_bytes(b"tampered")
        os.chmod(rig.marker_file, 0o400)

    rig.publisher.hooks[index] = tamper
    with pytest.raises(O.EvidencePublicationRecoveryRequired) as caught:
        rig.publish()
    error = caught.value
    assert (error.set_state, error.marker_state) == ("named", "may-exist")
    assert error.stage == "read-back"


def test_the_completed_result_carries_the_named_state_and_the_blockers(rig: Rig) -> None:
    result = rig.publish()
    assert (result.set_state, result.file_count) == ("named", 17)
    assert result.total_bytes == sum(len(p.read_bytes()) for p in rig.set_path.iterdir())
    assert result.marker_sha256 == hashlib.sha256(V.MARKER).hexdigest()
    assert result.candidate_sha256 == hashlib.sha256(V.CANDIDATE).hexdigest()
    assert result.standing_blockers == H.BLOCKERS


# --- 11. no deletion, no retry -------------------------------------------------------------


FORBIDDEN_CALLS = (
    "unlink", "rmdir", "rename", "replace", "link", "symlink", "truncate", "ftruncate",
    "chmod", "fchmod", "chown", "fchown", "mkdir", "makedirs", "open", "remove", "removedirs",
    "rmtree", "flock", "lockf", "close", "write", "fsync", "utime", "mkfifo", "mknod",
)


def test_the_module_source_makes_no_filesystem_or_lock_call_of_its_own() -> None:
    tree = ast.parse(MODULE.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            target = node.func
            name = target.attr if isinstance(target, ast.Attribute) else getattr(target, "id", "")
            owner = target.value.id if isinstance(target, ast.Attribute) and isinstance(
                target.value, ast.Name) else ""
            assert not (name in FORBIDDEN_CALLS and owner in ("os", "shutil", "fcntl", "pathlib")), (
                name, node.lineno,
            )
            assert name not in ("unlink", "rmdir", "rmtree", "remove", "removedirs"), node.lineno
    imported = {
        alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names
    }
    assert not imported & {"os", "shutil", "fcntl", "pathlib", "subprocess", "tempfile"}


def test_each_collaborator_is_called_at_most_once_in_every_ending(rig: Rig, monkeypatch) -> None:
    counts = {}
    for module, name in (
        (O._writer, "write_evidence_set"), (O._set, "review_evidence_set_pre_publication"),
    ):
        real = getattr(module, name)

        def counted(*a, _real=real, _name=name, **k):
            counts[_name] = counts.get(_name, 0) + 1
            return _real(*a, **k)

        monkeypatch.setattr(module, name, counted)
    rig.publish()
    assert counts == {"write_evidence_set": 1, "review_evidence_set_pre_publication": 1}
    assert rig.confirmed.__len__() == 1 and len(rig.approvals) == 1 and len(rig.draws) == 2


# --- 12. the publisher is unchanged ----------------------------------------------------------

import contextlib  # noqa: E402
import copy  # noqa: E402
import pickle  # noqa: E402
import re  # noqa: E402
import tempfile  # noqa: E402

from tools import rp11_marker_recovery as RECOVERY  # noqa: E402

#: SHA-256 of ``ast.dump`` of the publisher as committed before this slice (4d390c9),
#: with its module docstring removed. The slice may add the two private no-op hooks and
#: their two calls and nothing else, so the current source, with those removed and the
#: docstring dropped, must give the same digest.
PUBLISHER_BEFORE_THE_SLICE = "5df55bf644f796d9c419945bab85ac0d0774864270f8bb7041687cf4129a3579"
HOOKS = ("_on_locked", "_on_judged")


def publisher_without_the_hooks(source: str) -> str:
    tree = ast.parse(source)
    if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(
        tree.body[0].value, ast.Constant
    ):
        tree.body = tree.body[1:]

    class Strip(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            if node.name in HOOKS:
                return None
            self.generic_visit(node)
            return node

        def visit_Expr(self, node):
            call = node.value
            if (
                isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                and call.func.attr in HOOKS
            ):
                return None
            return node

    stripped = Strip().visit(tree)
    ast.fix_missing_locations(stripped)
    return hashlib.sha256(ast.dump(stripped).encode()).hexdigest()


def test_the_publisher_differs_from_before_the_slice_only_by_the_two_hooks() -> None:
    source = (ROOT / "tools/rp11_marker_publication.py").read_text()
    assert publisher_without_the_hooks(source) == PUBLISHER_BEFORE_THE_SLICE


def test_the_stripping_check_fails_on_any_other_change() -> None:
    source = (ROOT / "tools/rp11_marker_publication.py").read_text()
    for edit in (
        source.replace('"marker-exists"', '"marker-exist"', 1),
        source.replace("self._stage = \"lock\"", "self._stage = \"lock2\"", 1),
        source + "\nEXTRA = 1\n",
    ):
        assert edit != source
        assert publisher_without_the_hooks(edit) != PUBLISHER_BEFORE_THE_SLICE


def test_the_hooks_are_private_no_ops_called_once_each_at_the_pinned_points(
    tmp_path: Path, monkeypatch
) -> None:
    from tests import test_rp11_marker_publication as MP

    made = MP.Setup(tmp_path)
    seen = []
    real_locked, real_judged = P._Publication._on_locked, P._Publication._on_judged

    def locked(self, temp_nonce):
        assert not os.path.lexists(made.marker) and not made.lock_is_free()
        assert made.confirmed == []
        assert type(temp_nonce) is str and re.fullmatch(r"[0-9a-f]{32}", temp_nonce)
        seen.append("locked")
        return real_locked(self, temp_nonce)

    def judged(self, read_back, confirmation, observed_to):
        assert type(read_back) is P._marker.CandidateReadBack
        assert type(confirmation) is P.Confirmation and observed_to == V.OBSERVED_AT
        assert len(made.confirmed) == 1 and made.temps() == []
        seen.append("judged")
        return real_judged(self, read_back, confirmation, observed_to)

    monkeypatch.setattr(P._Publication, "_on_locked", locked)
    monkeypatch.setattr(P._Publication, "_on_judged", judged)
    made.publish()
    assert seen == ["locked", "judged"]
    assert made.marker.read_bytes() == MP.MARKER
    for hook in HOOKS:
        assert inspect.isfunction(getattr(P._Publication, hook))
        assert hook.startswith("_") and hook not in P.__all__
    for hook in (real_locked, real_judged):
        body = ast.parse(inspect.getsource(hook).lstrip().replace("\n    ", "\n")).body[0].body
        assert len(body) == 1 and isinstance(body[0], ast.Expr)  # a docstring and nothing else
        assert isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str)
    assert list(inspect.signature(real_locked).parameters) == ["self", "temp_nonce"]
    assert list(inspect.signature(real_judged).parameters) == [
        "self", "read_back", "confirmation", "observed_to",
    ]


def test_the_standalone_publisher_never_overrides_the_hooks_and_keeps_its_exports() -> None:
    assert P.publish_activation_marker.__module__ == P.__name__
    assert "_on_locked" in vars(P._Publication) and "_on_judged" in vars(P._Publication)
    assert sorted(P.__all__) == [
        "CLOCK_TOLERANCE", "Confirmation", "MAX_OBSERVATION_TO_PUBLICATION",
        "PublicationCompleted", "PublicationPolicy", "PublicationRefused",
        "PublicationRequest", "RecoveryRequired", "Syscalls", "publish_activation_marker",
    ]


def test_the_session_members_shared_with_recovery_are_the_same_objects() -> None:
    assert RECOVERY._Session is P._Session
    assert issubclass(P._Publication, P._Session)
    for name in ("_take_lock", "_require_no_marker", "_read_file", "_close_all"):
        assert getattr(P._Publication, name, None) is not None
        assert getattr(RECOVERY._Session, name, None) is getattr(P._Session, name, None)


def test_a_standalone_publication_still_raises_the_same_types_chained_from_the_cause(
    tmp_path: Path
) -> None:
    from tests import test_rp11_marker_publication as MP

    made = MP.Setup(tmp_path)

    def confirm(read_back):
        raise RuntimeError("SYNTHETIC")

    with pytest.raises(P.PublicationRefused) as caught:
        made.publish(confirm=confirm)
    error = caught.value
    assert (error.reason, error.stage) == ("confirmation-failed", "confirmation")
    # Chained ``from`` the base's own typed stop, exactly as before this slice.
    assert type(error.__cause__).__name__ == "_Stop" and error.temp_retained is False
    assert not os.path.lexists(made.marker) and made.temps() == []


# --- 13. hygiene and immutability (§7.0) ------------------------------------------------------


def subject_kwargs(**changes) -> dict:
    values = dict(
        activation_id=V.ACTIVATION, attempt_id=ATTEMPT, attempt_started_utc=V.STARTED,
        lock_name=".lock", lock_acquisition_id="6" * 32, lock_acquired_utc=V.READ_AT,
        candidate_sha256="a" * 64, marker_sha256="b" * 64, core_manifest_sha256="c" * 64,
        candidate_size=10, marker_size=20, core_manifest_size=30,
    )
    return {**values, **changes}


def completed_kwargs(**changes) -> dict:
    values = dict(
        activation_id=V.ACTIVATION, attempt_id=ATTEMPT, directory_name=NAME,
        set_state="named", file_count=17, total_bytes=1000, marker_sha256="b" * 64,
        candidate_sha256="a" * 64, marker_size=20, candidate_read_utc=V.READ_AT,
        observed_to_utc=V.OBSERVED_AT, reviewed_utc=V.OBSERVED_AT + SECOND,
        verified_utc=V.OBSERVED_AT + 2 * SECOND,
    )
    return {**values, **changes}


def refused_kwargs(**changes) -> dict:
    values = dict(
        reason="review-problems", stage="review", error="", detail="", problems=("a-code",),
        set_state="named", staging_name="", marker_temp_retained=False,
        lock_close_failed=False,
    )
    return {**values, **changes}


def terminal_kwargs(**changes) -> dict:
    values = dict(
        reason="write-terminal", stage="write", error="EIO", detail="x-y@z",
        problems=(), set_state="uncertain", marker_state="none", lock_close_failed=False,
    )
    return {**values, **changes}


VALUE_TYPES = [
    (O.ApprovalSubject, subject_kwargs),
    (O.EvidencePublicationCompleted, completed_kwargs),
]
ERROR_TYPES = [
    (O.EvidencePublicationRefused, refused_kwargs),
    (O.EvidencePublicationRecoveryRequired, terminal_kwargs),
]


@pytest.mark.parametrize(("cls", "make"), VALUE_TYPES, ids=lambda x: getattr(x, "__name__", ""))
def test_a_value_type_is_a_frozen_slotted_keyword_only_dataclass(cls, make) -> None:
    value = cls(**make())
    names = [f.name for f in dataclasses.fields(cls)]
    assert tuple(cls.__slots__) == tuple(names)
    params = cls.__dataclass_params__
    assert (params.frozen, params.eq, params.repr, params.order, params.init) == (
        True, True, True, False, True,
    )
    assert all(f.kw_only and f.default is dataclasses.MISSING for f in dataclasses.fields(cls))
    for name in names:
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(value, name, getattr(value, name))
        with pytest.raises(dataclasses.FrozenInstanceError):
            delattr(value, name)
    with pytest.raises(TypeError):
        vars(value)
    assert not hasattr(value, "__dict__")
    twin = cls(**make())
    assert value == twin and hash(value) == hash(twin) and value is not twin
    assert repr(value).startswith(cls.__name__ + "(") and "standing_blockers" not in repr(value)
    assert repr(value) == f"{cls.__name__}(" + ", ".join(
        f"{n}={getattr(value, n)!r}" for n in names
    ) + ")"
    with pytest.raises(TypeError):
        cls(*make().values())
    for name in names:
        with pytest.raises(TypeError):
            cls(**{k: v for k, v in make().items() if k != name})
    with pytest.raises(TypeError):
        cls(**make(), extra=1)
    assert dataclasses.replace(value) == value


def test_a_value_is_equal_to_the_same_exact_class_with_the_same_fields_only() -> None:
    subject = O.ApprovalSubject(**subject_kwargs())
    assert subject != O.ApprovalSubject(**subject_kwargs(marker_size=21))
    assert subject != O.ApprovalSubject(**subject_kwargs(lock_acquisition_id="7" * 32))
    assert subject != object() and subject != subject_kwargs()
    done = O.EvidencePublicationCompleted(**completed_kwargs())
    assert done != O.EvidencePublicationCompleted(**completed_kwargs(total_bytes=1001))
    assert done != subject and done != completed_kwargs()


@pytest.mark.parametrize(("cls", "make"), ERROR_TYPES, ids=lambda x: getattr(x, "__name__", ""))
def test_an_error_is_attribute_immutable_by_ordinary_syntax(cls, make) -> None:
    error = cls(**make())
    fields = [n for n in dir(cls) if isinstance(getattr(cls, n, None), property)]
    backing = [s for klass in cls.__mro__ for s in getattr(klass, "__slots__", ())]
    assert set(fields) >= {"reason", "stage", "error", "detail", "problems", "set_state"}
    assert len(backing) == len(set(backing))
    for name in (*fields, *backing, "args", "__dict__", "__notes__", "brand_new", "reason_"):
        with pytest.raises(AttributeError):
            setattr(error, name, 1)
        with pytest.raises(AttributeError):
            delattr(error, name)
    with pytest.raises(AttributeError):
        error.add_note("x")
    for name in fields:
        assert getattr(cls, name).fset is None and getattr(cls, name).fdel is None
    assert vars(error) == {}


@pytest.mark.parametrize(("cls", "make"), ERROR_TYPES, ids=lambda x: getattr(x, "__name__", ""))
def test_the_interpreters_own_assignments_to_an_error_are_accepted(cls, make) -> None:
    error = cls(**make())
    other = RuntimeError("x")
    error.__cause__ = other
    error.__context__ = other
    error.__suppress_context__ = True
    error.__traceback__ = None
    assert error.__cause__ is other and error.__context__ is other
    assert vars(error) == {}
    error = cls(**make())

    @contextlib.contextmanager
    def reraises():
        try:
            yield
        except cls as caught:
            raise caught

    with pytest.raises(cls) as caught:
        with reraises():
            raise error
    assert caught.value is error and type(caught.value) is cls
    with pytest.raises(cls):
        with contextlib.ExitStack() as stack:
            stack.callback(lambda: None)
            raise error
    assert vars(error) == {}


@pytest.mark.parametrize(("cls", "make"), ERROR_TYPES, ids=lambda x: getattr(x, "__name__", ""))
def test_an_injected_instance_key_changes_no_promised_value(cls, make) -> None:
    error = cls(**make())
    expected = {n: getattr(error, n) for n in dir(cls) if isinstance(getattr(cls, n), property)}
    args, text, shown = error.args, str(error), repr(error)
    vars(error)["injected"] = 1
    object.__setattr__(error, "injected_too", 2)
    assert error.injected == 1 and error.injected_too == 2
    for name in (*expected, *(f"_{n}" for n in expected), "args"):
        vars(error)[name] = "SHADOW"
    assert {n: getattr(error, n) for n in expected} == expected
    assert error.args == args and str(error) == text and repr(error) == shown
    assert error == error and hash(error) == hash(error)


@pytest.mark.parametrize(("cls", "make"), ERROR_TYPES, ids=lambda x: getattr(x, "__name__", ""))
def test_an_errors_args_str_repr_identity_and_copying(cls, make) -> None:
    error = cls(**make())
    assert error.args == (f"{error.reason} at {error.stage}",)
    assert str(error) == f"{error.reason} at {error.stage}"
    assert repr(error) == f"{cls.__name__}({str(error)!r})"
    twin = cls(**make())
    assert error != twin and hash(error) != hash(twin) and error == error
    assert cls.__eq__ is object.__eq__ and cls.__hash__ is object.__hash__
    for action in (copy.copy, copy.deepcopy, pickle.dumps):
        with pytest.raises(TypeError):
            action(error)
    with pytest.raises(TypeError):
        cls(*make().values())
    for name in make():
        with pytest.raises(TypeError):
            cls(**{k: v for k, v in make().items() if k != name})
    with pytest.raises(TypeError):
        cls(**make(), extra=1)
    assert error.__cause__ is None and error.__context__ is None
    assert error.__suppress_context__ is False
    assert issubclass(cls, Exception) and not issubclass(cls, (P.PublicationRefused, P.RecoveryRequired, W.WriteRefused, W.RecoveryRequired))


@pytest.mark.parametrize(
    ("cls", "make", "bad"),
    [
        (O.ApprovalSubject, subject_kwargs, {"activation_id": "rp11-act-bad"}),
        (O.ApprovalSubject, subject_kwargs, {"attempt_id": "A" * 32}),
        (O.EvidencePublicationCompleted, completed_kwargs, {"set_state": "uncertain"}),
        (O.EvidencePublicationCompleted, completed_kwargs, {"file_count": 16}),
        (O.EvidencePublicationRefused, refused_kwargs, {"reason": "not-a-reason"}),
        (O.EvidencePublicationRefused, refused_kwargs, {"set_state": "uncertain"}),
        (O.EvidencePublicationRecoveryRequired, terminal_kwargs, {"set_state": "staging-retained"}),
        (O.EvidencePublicationRecoveryRequired, terminal_kwargs,
         {"set_state": "none", "marker_state": "may-exist"}),
    ],
)
def test_every_validation_failure_is_a_policy_refusal_named_for_the_type(cls, make, bad) -> None:
    with pytest.raises(S.PolicyRefused) as caught:
        cls(**make(**bad))
    assert str(caught.value) == cls.__name__


def test_no_result_error_repr_or_str_holds_evidence_a_path_or_mount_text(rig: Rig) -> None:
    result = rig.publish()
    subject = rig.approvals[0]
    shown = repr(result) + repr(subject)
    files = [p.read_bytes() for p in rig.set_path.iterdir()]
    for raw in files:
        assert raw.decode(errors="ignore")[:40] not in shown
    assert str(rig.root) not in shown and str(rig.keeper) not in shown
    assert "/dev/synthetic" not in shown and V.HOST.nodename not in shown


def test_a_raised_error_has_no_cause_context_or_exception_local_in_its_traceback(
    rig: Rig, monkeypatch
) -> None:
    def broken(**kwargs):
        raise RuntimeError("SYNTHETIC")

    monkeypatch.setattr(O._root, "observe_evidence_root", broken)
    with pytest.raises(O.EvidencePublicationRefused) as caught:
        rig.publish()
    error = caught.value
    assert error.__cause__ is None and error.__context__ is None
    assert error.__suppress_context__ is False
    trace = error.__traceback__
    while trace is not None:
        for name, value in trace.tb_frame.f_locals.items():
            assert not isinstance(value, BaseException) or value is error, (name, value)
        trace = trace.tb_next


# --- 16. ApprovalSubject (§7.1) ----------------------------------------------------------------


def test_the_subject_has_exactly_these_fields_types_and_order() -> None:
    assert [(f.name, f.type) for f in dataclasses.fields(O.ApprovalSubject)] == [
        ("activation_id", "str"), ("attempt_id", "str"), ("attempt_started_utc", "datetime"),
        ("lock_name", "str"), ("lock_acquisition_id", "str"), ("lock_acquired_utc", "datetime"),
        ("candidate_sha256", "str"), ("marker_sha256", "str"), ("core_manifest_sha256", "str"),
        ("candidate_size", "int"), ("marker_size", "int"), ("core_manifest_size", "int"),
    ]


class Flag(int):
    pass


NAIVE = datetime(2027, 1, 1, 11, 0, 0)
NOT_UTC = datetime(2027, 1, 1, 11, 0, 0, tzinfo=__import__("datetime").timezone(timedelta(hours=1)))
CAPS = {
    "candidate_size": S.SET_FILES[S.CANDIDATE_FILE],
    "marker_size": S.SET_FILES[S.MARKER_FILE],
    "core_manifest_size": S.SET_FILES[S.MANIFEST_NAME],
}
SUBJECT_ROWS = [
    {"activation_id": 1}, {"activation_id": "rp11-act-bad"}, {"activation_id": V.ACTIVATION + " "},
    {"attempt_id": 1}, {"attempt_id": "A" * 32}, {"attempt_id": "a" * 31},
    {"attempt_started_utc": NAIVE}, {"attempt_started_utc": NOT_UTC},
    {"attempt_started_utc": "2027-01-01T11:00:00Z"},
    {"lock_name": "synthetic.lock"}, {"lock_name": ".lock "}, {"lock_name": b".lock"},
    {"lock_acquisition_id": "F" * 32}, {"lock_acquisition_id": "f" * 63},
    {"lock_acquired_utc": NAIVE}, {"lock_acquired_utc": NOT_UTC},
    {"lock_acquired_utc": V.STARTED - TICK},
    {"candidate_sha256": "A" * 64}, {"marker_sha256": "g" * 64},
    {"core_manifest_sha256": "a" * 63}, {"candidate_sha256": b"a" * 64},
    *({name: True} for name in CAPS), *({name: 0} for name in CAPS),
    *({name: -1} for name in CAPS), *({name: cap + 1} for name, cap in CAPS.items()),
    *({name: float(10)} for name in CAPS), *({name: Flag(10)} for name in CAPS),
    *({name: "10"} for name in CAPS),
]


@pytest.mark.parametrize("row", SUBJECT_ROWS, ids=lambda r: "-".join(f"{k}={v!r}"[:40] for k, v in r.items()))
def test_every_subject_validation_row_is_refused(row: dict) -> None:
    with pytest.raises(S.PolicyRefused) as caught:
        O.ApprovalSubject(**subject_kwargs(**row))
    assert str(caught.value) == "ApprovalSubject"


def test_the_subject_accepts_the_limits_themselves_and_the_equal_instants() -> None:
    O.ApprovalSubject(**subject_kwargs(**{name: cap for name, cap in CAPS.items()}))
    O.ApprovalSubject(**subject_kwargs(**{name: 1 for name in CAPS}))
    O.ApprovalSubject(**subject_kwargs(lock_acquired_utc=V.STARTED))


def test_approve_receives_the_exact_type_and_the_digests_of_the_files_the_writer_gets(
    rig: Rig, monkeypatch
) -> None:
    given = {}
    real = O._writer.write_evidence_set

    def spy(**kwargs):
        given["files"] = {f.name: f.raw for f in kwargs["files"]}
        return real(**kwargs)

    monkeypatch.setattr(O._writer, "write_evidence_set", spy)
    rig.publish()
    subject = rig.approvals[0]
    assert type(subject) is O.ApprovalSubject
    files = given["files"]
    for name, field in (
        (S.CANDIDATE_FILE, "candidate"), (S.MARKER_FILE, "marker"),
        (S.MANIFEST_NAME, "core_manifest"),
    ):
        assert getattr(subject, f"{field}_sha256") == hashlib.sha256(files[name]).hexdigest()
        assert getattr(subject, f"{field}_size") == len(files[name])
    independent = json_of(approval_for(subject))
    for field in (
        "candidate_sha256", "marker_sha256", "core_manifest_sha256", "candidate_size",
        "marker_size", "core_manifest_size", "activation_id", "attempt_id",
    ):
        assert independent[field] == getattr(subject, field), field
    assert independent["lock"]["acquisition_id"] == subject.lock_acquisition_id
    assert json_of(files[S.APPROVAL_NAME]) == independent
    for raw in files.values():
        assert raw[:30] not in repr(subject).encode()


def json_of(raw: bytes) -> dict:
    import json

    return json.loads(raw)


# --- 17. public types and vocabularies (§7.2 to §7.4) ----------------------------------------


def test_the_exports_are_exactly_the_five_names() -> None:
    assert O.__all__ == [
        "ApprovalSubject", "EvidencePublicationCompleted", "EvidencePublicationRecoveryRequired",
        "EvidencePublicationRefused", "publish_activation_with_evidence",
    ]
    public = sorted(n for n in vars(O) if not n.startswith("_") and getattr(
        vars(O)[n], "__module__", "") == O.__name__)
    assert public == O.__all__


def test_the_result_and_error_fields_have_exactly_these_names_and_types() -> None:
    assert [(f.name, f.type) for f in dataclasses.fields(O.EvidencePublicationCompleted)] == [
        ("activation_id", "str"), ("attempt_id", "str"), ("directory_name", "str"),
        ("set_state", "str"), ("file_count", "int"), ("total_bytes", "int"),
        ("marker_sha256", "str"), ("candidate_sha256", "str"), ("marker_size", "int"),
        ("candidate_read_utc", "datetime"), ("observed_to_utc", "datetime"),
        ("reviewed_utc", "datetime"), ("verified_utc", "datetime"),
    ]
    common = {"reason", "stage", "error", "detail", "problems", "set_state", "lock_close_failed"}
    for cls, extra in (
        (O.EvidencePublicationRefused, {"staging_name", "marker_temp_retained"}),
        (O.EvidencePublicationRecoveryRequired, {"marker_state"}),
    ):
        names = {n for n in dir(cls) if isinstance(getattr(cls, n, None), property)}
        assert names == common | extra
        init = inspect.signature(cls.__init__).parameters
        assert [p.kind for n, p in init.items() if n != "self"] == (
            [inspect.Parameter.KEYWORD_ONLY] * (len(init) - 1)
        )
        assert {n for n in init if n != "self"} == common | extra
        assert all(p.default is inspect.Parameter.empty for n, p in init.items() if n != "self")
    assert not any(
        issubclass(O.EvidencePublicationRefused, c)
        for c in (P.PublicationRefused, W.WriteRefused, P.RecoveryRequired, W.RecoveryRequired)
    )


COMPLETED_ROWS = [
    {"activation_id": "x"}, {"attempt_id": "A" * 32}, {"directory_name": "other"},
    {"set_state": "named "}, {"set_state": "staging-retained"}, {"file_count": 16},
    {"file_count": True}, {"total_bytes": 0}, {"total_bytes": True}, {"total_bytes": "1"},
    {"marker_sha256": "A" * 64}, {"candidate_sha256": "a" * 63}, {"marker_size": 0},
    {"marker_size": True}, {"candidate_read_utc": NAIVE}, {"observed_to_utc": NOT_UTC},
    {"reviewed_utc": "x"}, {"verified_utc": None},
    {"candidate_read_utc": V.OBSERVED_AT + TICK},
    {"reviewed_utc": V.OBSERVED_AT - TICK},
    {"verified_utc": V.OBSERVED_AT + SECOND - TICK},
    {"reviewed_utc": V.OBSERVED_AT + WINDOW + TICK, "verified_utc": V.OBSERVED_AT + WINDOW + TICK},
    {"verified_utc": V.OBSERVED_AT + WINDOW + TICK},
]


@pytest.mark.parametrize("row", COMPLETED_ROWS, ids=lambda r: "-".join(f"{k}={v!r}"[:30] for k, v in r.items()))
def test_every_completed_result_row_is_refused(row: dict) -> None:
    with pytest.raises(S.PolicyRefused) as caught:
        O.EvidencePublicationCompleted(**completed_kwargs(**row))
    assert str(caught.value) == "EvidencePublicationCompleted"


def test_a_completed_result_at_the_window_edge_is_accepted_and_one_past_is_not() -> None:
    edge = V.OBSERVED_AT + WINDOW
    done = O.EvidencePublicationCompleted(**completed_kwargs(reviewed_utc=edge, verified_utc=edge))
    assert done.standing_blockers == H.BLOCKERS
    with pytest.raises(S.PolicyRefused):
        O.EvidencePublicationCompleted(
            **completed_kwargs(reviewed_utc=edge, verified_utc=edge + TICK)
        )


REFUSED_ROWS = [
    {"reason": "nope"}, {"reason": 7}, {"stage": "nope"}, {"stage": None},
    {"error": "eio"}, {"error": "E" * 33}, {"error": 5}, {"error": "unknown "},
    {"detail": "A@b"}, {"detail": "a@"}, {"detail": "a"}, {"detail": "a@b@c"},
    {"problems": ["a-code"]}, {"problems": ("A",)}, {"problems": ("a",) * 65},
    {"problems": (1,)}, {"set_state": "none "}, {"set_state": "uncertain"},
    {"staging_name": ".staging-" + "a" * 32},
    {"set_state": "staging-retained", "staging_name": "x"},
    {"set_state": "staging-retained", "staging_name": ".staging-" + "A" * 32},
    {"set_state": "named", "staging_name": ".staging-" + "a" * 32},
    {"marker_temp_retained": 1}, {"marker_temp_retained": None},
    {"lock_close_failed": 0}, {"lock_close_failed": "no"},
]


@pytest.mark.parametrize("row", REFUSED_ROWS, ids=lambda r: "-".join(f"{k}={v!r}"[:30] for k, v in r.items()))
def test_every_refused_error_row_is_refused(row: dict) -> None:
    with pytest.raises(S.PolicyRefused) as caught:
        O.EvidencePublicationRefused(**refused_kwargs(**row))
    assert str(caught.value) == "EvidencePublicationRefused"


def test_a_refusal_may_name_a_retained_staging_directory_and_only_then() -> None:
    error = O.EvidencePublicationRefused(**refused_kwargs(
        set_state="staging-retained", staging_name=".staging-" + "a" * 32,
    ))
    assert error.staging_name == ".staging-" + "a" * 32 and error.set_state == "staging-retained"
    assert O.EvidencePublicationRefused(**refused_kwargs(set_state="none")).staging_name == ""


TERMINAL_ROWS = [
    {"reason": "nope"}, {"stage": "nope"}, {"error": "eio"}, {"detail": "x"},
    {"problems": ("A",)}, {"set_state": "staging-retained"}, {"set_state": "refused"},
    {"marker_state": "maybe"}, {"marker_state": None}, {"lock_close_failed": 1},
    {"set_state": "none", "marker_state": "may-exist"},
]


@pytest.mark.parametrize("row", TERMINAL_ROWS, ids=lambda r: "-".join(f"{k}={v!r}"[:30] for k, v in r.items()))
def test_every_terminal_error_row_is_refused(row: dict) -> None:
    with pytest.raises(S.PolicyRefused) as caught:
        O.EvidencePublicationRecoveryRequired(**terminal_kwargs(**row))
    assert str(caught.value) == "EvidencePublicationRecoveryRequired"


def test_a_terminal_error_has_no_staging_attribute_and_no_marker_temp_attribute() -> None:
    error = O.EvidencePublicationRecoveryRequired(**terminal_kwargs())
    assert not hasattr(error, "staging_name") and not hasattr(error, "marker_temp_retained")
    assert not hasattr(O.EvidencePublicationRefused(**refused_kwargs()), "marker_state")


OWN_REASONS = {
    "request", "policy", "writer-unauthorized", "evidence-root-refused",
    "evidence-root-unobserved", "acquisition-refused", "assembly-refused", "approval-failed",
    "approval-malformed", "judgement-refused", "mount-table-unobserved", "write-refused",
    "write-terminal", "write-untyped", "review-failed", "review-problems", "review-mismatch",
    "hook-reentered", "orchestration-inconsistent", "untyped-escape", "unexpected",
    "interrupted",
}
OWN_STAGES = {
    "request", "gate-1", "acquisition", "assembly", "approval", "memory-judgement", "gate-2",
    "mount-table", "write", "review", "unreported",
}
PUBLISHER_REASONS = {
    "request", "writer-unauthorized", "attestor-unauthorized", "confirmer-unauthorized",
    "nonce", "clock-anomaly", "confirmation-failed", "confirmation-malformed",
    "judgement-refused", "short-write", "deadline-exceeded", "close-failed", "marker-exists",
    "lock-contended", "syscall-failed", "interrupted", "unexpected", "directory-symlink",
    "directory-type", "directory-changed", "directory-owner", "directory-mode",
    *(f"{what}-{aspect}" for what in ("lock", "candidate", "temporary", "marker")
      for aspect in ("symlink", "type", "owner", "mode", "links", "missing", "changed", "size")),
}
PUBLISHER_STAGES = {
    "request", "directory", "lock", "candidate", "confirmation", "judgement", "temporary",
    "recheck", "publish", "directory-sync", "read-back", "unlock",
}


def test_the_vocabularies_are_exactly_the_contracts_and_the_union_is_71_and_22() -> None:
    assert (len(OWN_REASONS), len(OWN_STAGES)) == (22, 11)
    assert (len(PUBLISHER_REASONS), len(PUBLISHER_STAGES)) == (54, 12)
    assert set(O._OWN_REASONS) == OWN_REASONS and set(O._OWN_STAGES) == OWN_STAGES
    assert set(O._PUBLISHER_REASONS) == PUBLISHER_REASONS
    assert set(O._PUBLISHER_STAGES) == PUBLISHER_STAGES
    assert all(type(x) is frozenset for x in (
        O._OWN_REASONS, O._OWN_STAGES, O._PUBLISHER_REASONS, O._PUBLISHER_STAGES))
    assert (len(OWN_REASONS | PUBLISHER_REASONS), len(OWN_STAGES | PUBLISHER_STAGES)) == (71, 22)
    assert OWN_REASONS & PUBLISHER_REASONS == {
        "request", "writer-unauthorized", "judgement-refused", "unexpected", "interrupted",
    }
    assert OWN_STAGES & PUBLISHER_STAGES == {"request"}
    assert set(O._REASONS) == OWN_REASONS | PUBLISHER_REASONS
    assert set(O._STAGES) == OWN_STAGES | PUBLISHER_STAGES


class Unscannable(Exception):
    pass


def scan_publisher(source: str) -> tuple[set[str], set[str]]:
    """Every reason and stage the publisher's source can report, read from the syntax
    tree. A reason argument that is neither a literal nor one of the two known
    templates is refused, so that a new form cannot pass unseen."""
    tree = ast.parse(source)
    reasons: set[str] = set()
    stages: set[str] = set()
    templates: dict[str, set[str]] = {}  # function name -> aspects of ``{what}-aspect``
    whats: dict[str, set[str]] = {}  # function name -> ``what`` literals it receives
    unauthorized: set[str] = set()

    def text(node, function: str) -> None:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            reasons.add(node.value)
        elif (
            function == "_fail" and isinstance(node, ast.Attribute) and node.attr == "reason"
            and isinstance(node.value, ast.Name) and node.value.id == "exc"
        ):
            pass  # the reason a ``_Stop`` already carries: scanned where it is raised
        elif isinstance(node, ast.IfExp) and function == "_fail":
            text(node.body, function)
            text(node.orelse, function)
        elif (
            isinstance(node, ast.JoinedStr) and len(node.values) == 2
            and isinstance(node.values[0], ast.FormattedValue)
            and isinstance(node.values[0].value, ast.Name) and node.values[0].value.id == "what"
            and isinstance(node.values[1], ast.Constant)
        ):
            templates.setdefault(function, set()).add(node.values[1].value.removeprefix("-"))
        else:
            raise Unscannable(ast.dump(node))

    class_of: dict[ast.AST, str] = {}
    for cls in [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]:
        for node in ast.walk(cls):
            class_of[node] = cls.name
    functions = [(n.name, n) for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    for name, fn in functions:
        for node in ast.walk(fn):
            if isinstance(node, ast.Call):
                callee = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(
                    node.func, "id", "")
                if callee == "_require" and len(node.args) == 2:
                    text(node.args[1], name)
                elif callee == "_Stop":
                    if name != "_require":  # ``_require`` only passes its own argument on
                        text(node.args[0], name)
                elif callee in ("PublicationRefused", "RecoveryRequired") and node.args:
                    if class_of.get(node) != "PublicationPolicy":
                        text(node.args[0], name)
                elif callee in ("_read_file", "_require_file", "_entry"):
                    position = {"_read_file": 2, "_require_file": 2, "_entry": 1}[callee]
                    argument = node.args[position]
                    if isinstance(argument, ast.Constant):
                        whats.setdefault(callee, set()).add(argument.value)
                    elif isinstance(argument, ast.Name) and argument.id == "what":
                        whats.setdefault(callee, set()).add(f"<from {name}>")
                    else:
                        raise Unscannable(ast.dump(argument))
            elif isinstance(node, ast.Assign) and name == "_fail":
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "reason":
                        text(node.value, name)
                    elif isinstance(target, ast.Tuple) and isinstance(node.value, ast.Tuple):
                        for one, value in zip(target.elts, node.value.elts):
                            if isinstance(one, ast.Name) and one.id == "reason":
                                text(value, name)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if (isinstance(target, ast.Attribute) and target.attr == "_stage"
                            and isinstance(node.value, ast.Constant)):
                        stages.add(node.value.value)
            elif isinstance(node, ast.For) and isinstance(node.iter, ast.Tuple):
                names = [t.id for t in getattr(node.target, "elts", []) if isinstance(t, ast.Name)]
                if "what" in names:
                    index = names.index("what")
                    unauthorized |= {
                        row.elts[index].value for row in node.iter.elts
                        if isinstance(row, ast.Tuple)
                    }
    # ``what`` flows from ``_read_file`` into the two functions it calls.
    for callee in ("_entry", "_require_file"):
        flowing = {w for w in whats.get(callee, set()) if w.startswith("<from")}
        whats[callee] = (whats.get(callee, set()) - flowing) | (
            whats.get("_read_file", set()) if flowing else set()
        )
    for function, aspects in templates.items():
        for what in whats.get(function, set()):
            reasons |= {f"{what}-{aspect}" for aspect in aspects}
    reasons |= {f"{what}-unauthorized" for what in unauthorized}
    reasons.discard("policy")
    return reasons, stages


PUBLISHER_SOURCE = (ROOT / "tools/rp11_marker_publication.py").read_text()


def test_the_scan_of_the_publisher_equals_the_pinned_sets_in_both_directions() -> None:
    reasons, stages = scan_publisher(PUBLISHER_SOURCE)
    assert reasons - {"policy"} == set(O._PUBLISHER_REASONS) - set()
    assert stages == set(O._PUBLISHER_STAGES)
    assert reasons == PUBLISHER_REASONS and stages == PUBLISHER_STAGES


def test_the_scan_fails_on_an_added_reason_an_added_stage_or_an_unreadable_form(
    tmp_path: Path,
) -> None:
    """Run on a mutated copy in a temporary directory; the publisher is not edited."""
    cases = {
        "reason": PUBLISHER_SOURCE.replace(
            'raise _Stop("lock-contended")', 'raise _Stop("lock-contended-or-new")', 1),
        "stage": PUBLISHER_SOURCE.replace('self._stage = "unlock"', 'self._stage = "unlock2"', 1),
        "form": PUBLISHER_SOURCE.replace(
            '_require(self._close_all(), "close-failed")',
            '_require(self._close_all(), "close-" + "failed")', 1),
    }
    for name, source in cases.items():
        assert source != PUBLISHER_SOURCE, name
        copy_path = tmp_path / f"mutated_{name}.py"
        copy_path.write_text(source)
        if name == "form":
            with pytest.raises(Unscannable):
                scan_publisher(copy_path.read_text())
            continue
        reasons, stages = scan_publisher(copy_path.read_text())
        assert (reasons, stages) != (PUBLISHER_REASONS, PUBLISHER_STAGES), name
    assert PUBLISHER_SOURCE == (ROOT / "tools/rp11_marker_publication.py").read_text()


def test_a_reason_or_stage_outside_the_union_cannot_be_constructed() -> None:
    for bad in ({"reason": "lock-new"}, {"reason": "Lock-mode"}, {"stage": "unlock2"},
                {"stage": "policy"}):
        with pytest.raises(S.PolicyRefused):
            O.EvidencePublicationRefused(**refused_kwargs(**bad))
        with pytest.raises(S.PolicyRefused):
            O.EvidencePublicationRecoveryRequired(**terminal_kwargs(**bad))


@pytest.mark.parametrize(
    ("reason", "stage", "error"),
    [
        ("brand-new-reason", "lock", ""), ("lock-mode", "brand-new-stage", ""),
        ("lock-mode", "lock", "lower"), ("lock-mode", "lock", "E" * 40),
        ("lock-mode", "lock", 7), ("Lock-Mode", "lock", ""),
    ],
)
def test_a_publisher_report_outside_the_closed_sets_is_untyped_never_copied(
    rig: Rig, monkeypatch, reason, stage, error
) -> None:
    def fail(self, exc):
        self._close_all()  # the base's own release; only its report is replaced
        raise P.PublicationRefused(reason, stage=stage, error=error)

    monkeypatch.setattr(P._Publication, "_fail", fail)

    def confirm(read_back):
        raise RuntimeError("SYNTHETIC")

    with pytest.raises(O.EvidencePublicationRecoveryRequired) as caught:
        rig.publish(confirm=confirm)
    shown = caught.value
    assert shown.reason == "untyped-escape" and shown.stage == "unreported"
    assert (shown.set_state, shown.marker_state) == ("none", "none")
    assert "brand-new" not in repr(shown) and "lower" not in repr(shown)
    assert rig.lock_is_free()


def test_unknown_and_every_errno_name_are_accepted_from_both_collaborators(
    tmp_path: Path, rig: Rig
) -> None:
    rig.publisher.fault = (1, OSError(9999, "x"), False)  # the walk's first stat
    error = refusal(rig, "syscall-failed")
    assert error.error == "unknown"
    rig.reset()
    trace = clean_writer_trace(tmp_path)
    rig.writer.fault = (next(i for i, (op, _l) in enumerate(trace) if op == "write"),
                        OSError(9999, "x"), False)
    error = refusal(rig, "write-refused")
    assert error.error == "unknown"
    for name in sorted(set(errno.errorcode.values())):
        error = O.EvidencePublicationRefused(**refused_kwargs(error=name))
        assert error.error == name


def test_a_problem_code_failing_its_pattern_becomes_invalid_code_and_over_64_are_cut() -> None:
    assert O._codes(("a-code", "BAD CODE", "x" * 80, "", "9digit")) == (
        "a-code", "invalid-code", "invalid-code", "invalid-code", "invalid-code",
    )
    many = tuple(f"code-{i}" for i in range(100))
    assert O._codes(many) == many[:64] and len(O._codes(many)) == 64
    assert O._codes(["a-code"]) == () and O._codes(None) == () and O._codes("a-code") == ()
    assert O._codes((1, None)) == ("invalid-code", "invalid-code")
    # Any well-formed code passes: the claim is pattern-only, not a closed set.
    assert O._codes(("never-listed-anywhere-123",)) == ("never-listed-anywhere-123",)
    assert O._CODE.fullmatch("invalid-code")


def test_collaborator_strings_failing_the_pattern_are_not_copied_into_a_refusal(
    rig: Rig, monkeypatch
) -> None:
    monkeypatch.setattr(
        O._set, "pre_publication_problems",
        lambda *a, **k: ("BAD CODE /var/lib/x", "good-code", *("c" + str(i) for i in range(80))),
    )
    error = refusal(rig, "review-problems")
    assert error.problems[0] == "invalid-code" and error.problems[1] == "good-code"
    assert len(error.problems) == 64 and "/var" not in repr(error.problems)




# --- 15. the outcome adapter (§5) ----------------------------------------------------------

import itertools  # noqa: E402
import types as _types  # noqa: E402

SETS = ("none", "staging-retained", "named", "uncertain")
STAGING = ".staging-" + "a" * 32
RESULT = object()


def normalized(value: str, marker: str) -> str:
    """§5.2, written out independently: the one terminal normalization."""
    if value == "staging-retained":
        return "uncertain"
    if value == "none" and marker == "may-exist":
        return "uncertain"
    return value


def base_value(writer: str, report) -> str:
    return {
        "not-called": "none", "open": "uncertain", "terminal": "uncertain",
        "returned": "named", "refused": "staging-retained" if report and report[3] else "none",
    }[writer]


def oracle(state: dict, base: tuple) -> tuple:
    """§5.3, first rule that matches decides, written out from the contract alone."""
    writer, report, kind = state["writer"], state["writer_report"], base[0]
    value = base_value(writer, report)
    if kind == "untyped":
        marker = "may-exist" if state["rename_attempted"] else "none"
        return ("terminal", "untyped-escape", normalized(value, marker), marker)
    if writer in ("open", "terminal"):
        marker = "may-exist" if kind in ("terminal", "completed") else "none"
        return (
            "terminal", "write-terminal" if writer == "terminal" else "write-untyped",
            "uncertain", marker,
        )
    if kind == "terminal":
        return ("terminal", base[1], normalized(value, "may-exist"), "may-exist")
    if kind == "completed":
        sound = (
            writer == "returned" and state["reviewed"] and state["entries"] == (1, 1)
            and state["hook_failure"] is None and not state["close_failed"]
        )
        if sound:
            return ("completed",)
        return (
            "terminal", "orchestration-inconsistent", normalized(value, "may-exist"),
            "may-exist",
        )
    failure = state["hook_failure"]
    reason, stage = (failure[0], failure[1]) if failure else (base[1], base[2])
    name = report[4] if report and value == "staging-retained" else ""
    return ("refused", reason, stage, value, name, base[5])


HOOK_FAILURE = ("approval-failed", "approval", "", "", ())
WRITER_REPORTS = {
    "not-called": [None],
    "open": [None, ("x-y", "z", "EIO", False, "")],
    "refused": [
        ("x-y", "z", "EIO", True, STAGING), ("x-y", "z", "", False, ""),
    ],
    "terminal": [("x-y", "z", "EIO", True, STAGING), ("x-y", "z", "", False, "")],
    "returned": [None],
}
BASES = [
    ("completed", RESULT),
    ("refused", "judgement-refused", "recheck", "", (), False),
    ("refused", "syscall-failed", "temporary", "EIO", ("a-code",), True),
    ("terminal", "syscall-failed", "publish", "EIO", (), True),
    ("terminal", "close-failed", "unlock", "", (), False),
    ("untyped",),
]


def every_state():
    for writer, reports in WRITER_REPORTS.items():
        for report, hook, reviewed, closed, renamed, entries in itertools.product(
            reports, (None, HOOK_FAILURE), (False, True), (False, True), (False, True),
            ((1, 1), (1, 0), (2, 1)),
        ):
            yield {
                "writer": writer, "writer_report": report, "hook_failure": hook,
                "reviewed": reviewed, "entries": entries, "close_failed": closed,
                "rename_attempted": renamed,
            }


def test_the_pure_mapper_returns_the_contracts_row_for_every_combination() -> None:
    checked = 0
    for state in every_state():
        for base in BASES:
            kind, fields = O._decide(state, base)
            expected = oracle(state, base)
            assert kind == expected[0], (state, base)
            if kind == "completed":
                assert fields == {"result": RESULT}
            elif kind == "terminal":
                assert (fields["reason"], fields["set_state"], fields["marker_state"]) == (
                    expected[1], expected[2], expected[3]), (state, base)
            else:
                assert (
                    fields["reason"], fields["stage"], fields["set_state"],
                    fields["staging_name"], fields["marker_temp_retained"],
                ) == expected[1:], (state, base)
            # The type is terminal whenever the writer is open or terminal, or the base is
            # terminal or untyped.
            assert (kind == "terminal") == (
                state["writer"] in ("open", "terminal") or base[0] in ("terminal", "untyped")
                or (base[0] == "completed" and expected[0] == "terminal")
            ), (state, base)
            checked += 1
    reports = sum(len(r) for r in WRITER_REPORTS.values())
    assert checked == reports * 2 * 2 * 2 * 2 * 3 * len(BASES) == 2304


def test_every_terminal_result_is_built_through_the_real_constructor_without_refusal() -> None:
    built = 0
    for state in every_state():
        for base in BASES:
            kind, fields = O._decide(state, base)
            if kind != "terminal":
                continue
            record = types_namespace(close_failed=state["close_failed"])
            error = O._terminal_error(record, fields)  # PolicyRefused here is a failure
            assert type(error) is O.EvidencePublicationRecoveryRequired
            assert error.set_state != "staging-retained"
            assert not (error.set_state == "none" and error.marker_state == "may-exist")
            assert error.lock_close_failed is state["close_failed"]
            built += 1
    assert built > 1000


def types_namespace(**values):
    return _types.SimpleNamespace(**values)


def test_the_retained_staging_and_the_impossible_none_are_widened_never_narrowed() -> None:
    for writer, retained in (("refused", True), ("refused", False)):
        report = ("x-y", "z", "EIO", retained, STAGING if retained else "")
        for base, marker in (
            (("terminal", "syscall-failed", "publish", "", (), False), "may-exist"),
            (("untyped",), "none"),
            (("untyped",), "may-exist"),
        ):
            state = {
                "writer": writer, "writer_report": report, "hook_failure": None,
                "reviewed": False, "entries": (1, 1), "close_failed": False,
                "rename_attempted": marker == "may-exist",
            }
            kind, fields = O._decide(state, base)
            expected = (
                "uncertain" if retained or marker == "may-exist" else "none"
            )
            assert (kind, fields["set_state"], fields["marker_state"]) == (
                "terminal", expected, marker), (writer, retained, base, marker)
    # The writer never called, under rules 1, 3 and 4, with each marker state.
    for base in (("untyped",), ("terminal", "close-failed", "unlock", "", (), False)):
        state = {
            "writer": "not-called", "writer_report": None, "hook_failure": None,
            "reviewed": False, "entries": (1, 1), "close_failed": False,
            "rename_attempted": True,
        }
        assert O._decide(state, base)[1]["set_state"] == "uncertain"
        state["rename_attempted"] = False
        if base[0] == "untyped":
            assert O._decide(state, base)[1]["set_state"] == "none"
    completed_open = {
        "writer": "not-called", "writer_report": None, "hook_failure": None, "reviewed": True,
        "entries": (1, 1), "close_failed": False, "rename_attempted": True,
    }
    assert O._decide(completed_open, ("completed", RESULT))[1]["set_state"] == "uncertain"


def test_the_normalization_is_one_function_and_the_refusal_leaves_the_base_unchanged() -> None:
    for value, marker in itertools.product(SETS, ("none", "may-exist")):
        assert O._terminal_set_state(value, marker) == normalized(value, marker)
    assert inspect.signature(O._terminal_set_state).parameters.keys() == {"value", "marker_state"}
    # Rule 5 uses the base value as it is, including a retained staging directory.
    report = ("x-y", "z", "EIO", True, STAGING)
    state = {
        "writer": "refused", "writer_report": report, "hook_failure": HOOK_FAILURE,
        "reviewed": False, "entries": (1, 1), "close_failed": False, "rename_attempted": False,
    }
    kind, fields = O._decide(state, ("refused", "judgement-refused", "recheck", "", (), False))
    assert (kind, fields["set_state"], fields["staging_name"]) == (
        "refused", "staging-retained", STAGING)


def test_the_mapper_runs_after_the_lock_is_free_and_calls_nothing(rig: Rig, monkeypatch) -> None:
    seen = []
    real = O._decide

    def decide(state, base):
        before = len(rig.events)
        free = rig.lock_is_free()
        result = real(state, base)
        seen.append((free, before == len(rig.events)))
        return result

    monkeypatch.setattr(O, "_decide", decide)
    rig.approval_changes = WRONG_APPROVALS["owner"][0]
    refusal(rig, "judgement-refused")
    rig.reset()
    rig.approval_changes = {}
    rig.publish()
    assert seen == [(True, True), (True, True)]
    # And with every filesystem and clock call made impossible, the mapping still runs.
    with monkeypatch.context() as inner:
        for name in ("open", "stat", "fstat", "listdir", "read", "write", "close", "unlink"):
            inner.setattr(os, name, lambda *a, **k: pytest.fail("a filesystem call"))
        for state in list(every_state())[:200]:
            real(state, BASES[2])


def injection(point: str, rig: Rig, monkeypatch, exc: BaseException) -> None:
    """Make the named guarded call raise ``exc``, once."""
    counter = {"n": 0}

    def once(wrapped_name, module, nth=1):
        real = getattr(module, wrapped_name)

        def wrapper(*args, **kwargs):
            counter["n"] += 1
            if counter["n"] == nth:
                raise exc
            return real(*args, **kwargs)

        monkeypatch.setattr(module, wrapped_name, wrapper)

    if point == "gate-1":
        once("observe_evidence_root", O._root)
    elif point == "gate-2":
        once("observe_evidence_root", O._root, nth=2)
    elif point == "acquisition-clock":
        rig.clock.on_read[0] = lambda: (_ for _ in ()).throw(exc)
    elif point == "acquisition-uid":
        real = rig.publisher.geteuid
        seen = []

        def geteuid():
            seen.append(1)
            if len(seen) == 2:
                raise exc
            return real()

        rig.publisher.geteuid = geteuid
    elif point == "acquisition-nonce":
        real = rig.nonce

        def nonce():
            if len(rig.draws) == 1:
                raise exc
            return real()

        rig.nonce_override = nonce
    elif point == "assembly":
        once("_manifest", O._policy)
    elif point == "approval":
        rig.approve_override = lambda subject: (_ for _ in ()).throw(exc)
    elif point == "mount-table-1":
        once("_read_mount_table", O._observer)
    elif point == "mount-table-2":
        once("_read_mount_table", O._observer, nth=2)
    elif point == "memory-judgement":
        once("pre_publication_problems", O._policy)
    elif point == "memory-clock":
        rig.clock.on_read[3] = lambda: (_ for _ in ()).throw(exc)
    elif point == "write":
        once("write_evidence_set", O._writer)
    elif point == "review":
        once("review_evidence_set_pre_publication", O._set)
    elif point == "review-clock":
        rig.clock.on_read[4] = lambda: (_ for _ in ()).throw(exc)
    else:
        raise AssertionError(point)


GUARDED = {
    # point: (stage, set_state of the refusal, reason an ``Exception`` gives)
    "gate-1": ("gate-1", "none", "evidence-root-unobserved"),
    "acquisition-clock": ("acquisition", "none", "acquisition-refused"),
    "acquisition-uid": ("acquisition", "none", "acquisition-refused"),
    "acquisition-nonce": ("acquisition", "none", "acquisition-refused"),
    "assembly": ("assembly", "none", "assembly-refused"),
    "approval": ("approval", "none", "approval-failed"),
    "mount-table-1": ("mount-table", "none", "mount-table-unobserved"),
    "memory-judgement": ("memory-judgement", "none", "unexpected"),
    "memory-clock": ("memory-judgement", "none", "unexpected"),
    "gate-2": ("gate-2", "none", "evidence-root-unobserved"),
    "mount-table-2": ("mount-table", "named", "mount-table-unobserved"),
    "review": ("review", "named", "review-failed"),
    "review-clock": ("review", "named", "review-failed"),
}
FAULT_CLASSES = {
    "exception": (lambda: RuntimeError("SYNTHETIC-SECRET /mnt/x"), None),
    "keyboard-interrupt": (lambda: KeyboardInterrupt("SYNTHETIC-SECRET"), "interrupted"),
    "system-exit": (lambda: SystemExit(7), "interrupted"),
    "own-fault": (lambda: O._Fault("assembly-refused"), "assembly-refused"),
}


@pytest.mark.parametrize("fault", list(FAULT_CLASSES))
@pytest.mark.parametrize("point", list(GUARDED))
def test_a_fault_at_every_guarded_call_gives_the_contracts_type_and_states(
    rig: Rig, monkeypatch, point: str, fault: str
) -> None:
    make, fixed = FAULT_CLASSES[fault]
    stage, set_state, exception_reason = GUARDED[point]
    if point.endswith("clock") and fault == "own-fault":
        # The base's own clock check turns any ``Exception`` into its typed stop, which
        # the wrapper records as an ordinary exception; only an interrupt passes it.
        fixed = None
    rig.nonce_override = None
    injection(point, rig, monkeypatch, make())
    arguments = {}
    if getattr(rig, "approve_override", None) is not None:
        arguments["approve"] = rig.approve_override
    if rig.nonce_override is not None:
        arguments["nonce"] = rig.nonce_override
    with pytest.raises(O.EvidencePublicationRefused) as caught:
        rig.publish(**arguments)
    error = caught.value
    assert error.reason == (fixed or exception_reason), (point, fault, error.reason)
    assert error.stage == stage and error.set_state == set_state
    assert error.marker_temp_retained is False and error.staging_name == ""
    assert "SYNTHETIC" not in repr(error) + str(error) and "/mnt" not in repr(error)
    assert error.__cause__ is None and error.__context__ is None
    assert not os.path.lexists(rig.marker_file) and rig.hidden() == []
    assert rig.lock_is_free() and rig.publisher.trace.count("rename") == 0
    assert (len(os.listdir(rig.root)) == 1) == (set_state == "named")
    if set_state == "none":
        assert rig.writer.trace == []


# --- 17(d), 19(e): the publisher's own endings, unchanged, on identical fakes ------------------


def outcome_of(call) -> tuple:
    """What a publication ended in, in the publisher's own vocabulary, from either entry."""
    try:
        call()
    except (P.PublicationRefused, O.EvidencePublicationRefused) as error:
        kept = getattr(error, "temp_retained", getattr(error, "marker_temp_retained", None))
        return ("refused", error.reason, error.stage, error.error, O._codes(error.problems), kept)
    except (P.RecoveryRequired, O.EvidencePublicationRecoveryRequired) as error:
        return ("terminal", error.reason, error.stage, error.error, O._codes(error.problems))
    return ("completed",)


def same_outcome(rig: Rig, setup) -> tuple[tuple, tuple]:
    """Run the same setup on the publisher alone, then on the orchestrator, from empty
    trees at the same paths. Returns both outcomes."""
    rig.mode = "standalone"
    cleanup = setup(rig)
    standalone = outcome_of(rig.standalone)
    for done in cleanup or ():
        done()
    rig.reset()
    rig.mode = "orchestrated"
    cleanup = setup(rig)
    orchestrated = outcome_of(rig.publish)
    for done in cleanup or ():
        done()
    assert rig.lock_is_free()
    return standalone, orchestrated


def hold_lock(rig: Rig):
    holder = os.open(rig.lock_file, os.O_RDONLY)
    fcntl.flock(holder, fcntl.LOCK_EX)
    return (lambda: os.close(holder),)


def mutate(path_of, action):
    def setup(rig):
        action(path_of(rig))

    return setup


def chmod_to(mode):
    return lambda path: os.chmod(path, mode)


def as_directory(path):
    path.unlink()
    path.mkdir()
    os.chmod(path, 0o700)


def as_symlink(path):
    other = path.with_name("elsewhere")
    path.rename(other)
    path.symlink_to(other)


def add_link(path):
    os.link(path, path.with_name("another-name"))


def set_bytes(raw):
    def action(path):
        os.chmod(path, 0o600)
        path.write_bytes(raw)
        os.chmod(path, 0o400 if path.name != S.LOCK_NAME else 0o600)

    return action


def lock_of(rig):
    return rig.lock_file


def candidate_of(rig):
    return rig.candidate_file


def temp_of(rig):
    return rig.keeper / f".{S.MARKER_NAME}.publish-{ATTEMPT}-{5:032x}"


def on_name(label_of, nth, action):
    def setup(rig):
        rig.publisher.on_name[(label_of(rig), nth)] = lambda: action(rig)

    return setup


def unlink_it(path_of):
    return lambda rig: path_of(rig).unlink()


def rewrite_it(path_of, raw=b"changed"):
    def action(rig):
        set_bytes(raw)(path_of(rig))

    return action


def chmod_it(path_of, mode):
    return lambda rig: os.chmod(path_of(rig), mode)


def marker_of(rig):
    return rig.marker_file


def actors_without(field):
    def setup(rig):
        other = frozenset({("Someone Else", getattr(S, f"{field.upper()}_ROLE"))})
        values = {
            "attestors": V.ACTORS.attestors, "confirmers": V.ACTORS.confirmers,
            "owners": V.ACTORS.owners, field + "s": other,
        }
        rig.actors = S.ActorAllowlists(**values)

    return setup


def raise_in_confirm(exc):
    def setup(rig):
        def confirm(read_back):
            raise exc

        rig.confirm = confirm

    return setup


def faulty(kind, nth, exc, after=False):
    def setup(rig):
        rig.publisher.fault_kind = (kind, nth, exc, after)

    return setup


def short_write(rig):
    rig.publisher.write = lambda fd, data: 0


def patched_policy(name, value):
    def setup(rig):
        rig.patch.setattr(S, name, value)

    return setup


def jump_at(rig, name, offset):
    """From this clock read on, the time is ``T0 + offset``."""
    rig.clock.on_read[Rig.READS[rig.mode][name]] = lambda: rig.clock.advance(
        T0 + offset - rig.clock.now
    )


def bad_nonce(rig):
    rig.first_nonce = "not-hex"


def bad_marker(rig):
    rig.marker_bytes = b"x"


def non_bytes_marker(rig):
    rig.marker_bytes = "text"


def clock_back(rig):
    rig.read_fault("read-back", RuntimeError("x"))


def the_last_close(rig):
    # The success-path close of the keeper lock is the publisher's last syscall.
    rig.publisher.fault_kind = ("close", 11, OSError(errno.EIO, "x"), False)


PUBLISHER_SCENARIOS = {
    "lock-contended": hold_lock,
    "marker-exists-before": lambda rig: set_bytes(b"EXISTING")(
        (rig.marker_file.write_bytes(b"") or rig.marker_file)
    ),
    "directory-mode": mutate(lambda rig: rig.keeper, chmod_to(0o755)),
    "directory-owner": patched_policy("ANCESTOR_UIDS", frozenset({os.geteuid() + 12345})),
    "directory-symlink": mutate(lambda rig: rig.above, as_symlink),
    "lock-missing": lambda rig: rig.lock_file.unlink(),
    "lock-mode": mutate(lock_of, chmod_to(0o644)),
    "lock-type": mutate(lock_of, as_directory),
    "lock-symlink": mutate(lock_of, as_symlink),
    "lock-links": mutate(lock_of, add_link),
    "lock-size": mutate(lock_of, set_bytes(b"x")),
    "candidate-missing": lambda rig: rig.candidate_file.unlink(),
    "candidate-mode": mutate(candidate_of, chmod_to(0o600)),
    "candidate-type": mutate(candidate_of, as_directory),
    "candidate-symlink": mutate(candidate_of, as_symlink),
    "candidate-links": mutate(candidate_of, add_link),
    "candidate-size": mutate(candidate_of, set_bytes(b"")),
    "attestor-unauthorized": actors_without("attestor"),
    "confirmer-unauthorized": actors_without("confirmer"),
    "writer-unauthorized": patched_policy("WRITER_UID", os.geteuid() + 1),
    "request": lambda rig: rig.request_changes.update(
        attempt=dataclasses.replace(V.attempt(), attempt_id="not-hex")),
    "nonce": bad_nonce,
    "clock-anomaly": clock_back,
    "confirmation-failed": raise_in_confirm(RuntimeError("SYNTHETIC")),
    "confirmation-interrupted": raise_in_confirm(KeyboardInterrupt()),
    "confirmation-malformed": non_bytes_marker,
    "judgement-refused": bad_marker,
    "deadline-exceeded": lambda rig: jump_at(rig, "recheck", WINDOW + TICK),
    "short-write": short_write,
    "syscall-failed": faulty("open", 8, OSError(errno.EIO, "x")),
    "syscall-unknown-errno": faulty("open", 8, OSError(9999, "x")),
    "syscall-interrupted": faulty("open", 8, InterruptedError(errno.EINTR, "x")),
    "unexpected": faulty("open", 8, RuntimeError("SYNTHETIC")),
    "interrupted": faulty("open", 8, KeyboardInterrupt()),
    "candidate-changed": lambda rig: setattr(rig, "during", lambda: set_bytes(
        V.CANDIDATE + b" ")(rig.candidate_file)),
    "temporary-missing": on_name(lambda r: f"stat {temp_of(r).name}", 1, unlink_it(temp_of)),
    "temporary-mode": on_name(lambda r: f"stat {temp_of(r).name}", 1, chmod_it(temp_of, 0o600)),
    "temporary-changed": on_name(lambda r: f"open {temp_of(r).name}", 2, rewrite_it(temp_of)),
    "marker-exists-race": on_name(
        lambda r: "rename", 1, lambda r: set_bytes(b"EXISTING")(
            (r.marker_file.write_bytes(b"") or r.marker_file))),
    "marker-missing": on_name(
        lambda r: f"stat {S.MARKER_NAME}", 3, unlink_it(marker_of)),
    "marker-mode": on_name(
        lambda r: f"stat {S.MARKER_NAME}", 3, chmod_it(marker_of, 0o600)),
    "marker-changed": on_name(
        lambda r: f"open {S.MARKER_NAME}", 1, rewrite_it(marker_of, b"changed")),
    "directory-sync-failed": faulty("dirsync", 1, OSError(errno.EIO, "x")),
    "rename-ambiguous": faulty("rename", 1, OSError(errno.EIO, "x"), after=True),
    "rename-fails": faulty("rename", 1, OSError(errno.EIO, "x")),
    "clock-after-confirm-interrupted": lambda rig: rig.read_fault(
        "after-confirm", KeyboardInterrupt()),
    "clock-recheck": lambda rig: rig.read_fault("recheck", RuntimeError("x")),
    "clock-post": lambda rig: rig.read_fault("post", RuntimeError("x")),
    "monotonic-recheck": lambda rig: rig.read_fault("recheck", RuntimeError("x"), mono=True),
    "monotonic-post": lambda rig: rig.read_fault("post", KeyboardInterrupt(), mono=True),
}
#: Every one of the 54 publisher reasons that a synthetic run can produce, by scenario.
EXPECTED_PRODUCED = {
    "lock-contended", "marker-exists", "directory-mode", "directory-owner",
    "directory-symlink", "lock-missing", "lock-mode", "lock-type", "lock-symlink", "lock-links",
    "lock-size", "candidate-missing", "candidate-mode", "candidate-type", "candidate-symlink",
    "candidate-links", "candidate-size", "attestor-unauthorized", "confirmer-unauthorized",
    "writer-unauthorized", "request", "nonce", "clock-anomaly", "confirmation-failed",
    "confirmation-malformed", "judgement-refused", "deadline-exceeded", "short-write",
    "syscall-failed", "interrupted", "unexpected", "candidate-changed", "temporary-missing",
    "temporary-mode", "temporary-changed", "marker-missing", "marker-mode", "marker-changed",
}


@pytest.mark.parametrize("name", list(PUBLISHER_SCENARIOS))
def test_every_publisher_ending_is_unchanged_when_the_orchestrator_runs_it(
    rig: Rig, name: str
) -> None:
    standalone, orchestrated = same_outcome(rig, PUBLISHER_SCENARIOS[name])
    assert orchestrated == standalone, (name, standalone, orchestrated)
    assert standalone[0] != "completed", name
    if standalone[0] == "terminal":
        # A terminal publisher ending is never downgraded by the adapter.
        assert orchestrated[0] == "terminal"
    if standalone[0] != "completed":
        assert standalone[1] in O._PUBLISHER_REASONS and standalone[2] in O._PUBLISHER_STAGES
        PRODUCED.add(standalone[1])


PRODUCED: set[str] = set()


def test_the_scenarios_produce_every_publisher_reason_a_synthetic_run_can() -> None:
    # Collected by the parametrized test above (same module, earlier in order).
    assert PRODUCED >= EXPECTED_PRODUCED, sorted(EXPECTED_PRODUCED - PRODUCED)
    assert PRODUCED <= O._PUBLISHER_REASONS
    assert len(PRODUCED) >= 38


# --- 19. base-owned calls keep the base's ending (§5.1.1) -----------------------------------


def kind_of(name: str) -> str:
    return name.split()[0]


def standalone_points(rig: Rig) -> list[tuple[str, int]]:
    """``(kind, nth)`` of every publisher syscall, from one clean standalone run."""
    rig.mode = "standalone"
    rig.standalone()
    counts: dict[str, int] = {}
    points = []
    for name in rig.publisher.trace:
        kind = kind_of(name)
        counts[kind] = counts.get(kind, 0) + 1
        points.append((kind, counts[kind]))
    rig.reset()
    return points


def phases_of(rig: Rig) -> dict[tuple[str, int], str]:
    """Where in one clean orchestrated run each publisher syscall falls."""
    rig.mode = "orchestrated"
    rig.publish()
    phase, counts, found = "before-writer", {}, {}
    for event in rig.events:
        if event == ("write_evidence_set",):
            phase = "writer"
        elif event == ("review_evidence_set_pre_publication",):
            phase = "after-writer"
        elif event[0] == "publisher":
            kind = kind_of(event[1])
            counts[kind] = counts.get(kind, 0) + 1
            if phase in ("writer", "after-writer") and event[1] == "rename":
                phase = "at-rename"
            found[(kind, counts[kind])] = phase if phase != "writer" else "after-writer"
    rig.reset()
    return found


FAULTS_19 = {
    "exception": (lambda: RuntimeError("SYNTHETIC-SECRET"), "unexpected"),
    "os-error": (lambda: OSError(errno.EIO, "SYNTHETIC-SECRET"), "syscall-failed"),
    "unmapped-errno": (lambda: OSError(9999, "SYNTHETIC-SECRET"), "syscall-failed"),
    "eintr": (lambda: InterruptedError(errno.EINTR, "SYNTHETIC-SECRET"), "interrupted"),
    "keyboard-interrupt": (lambda: KeyboardInterrupt("SYNTHETIC-SECRET"), "interrupted"),
    "system-exit": (lambda: SystemExit(4), "interrupted"),
}
AFTER_KINDS = ("open", "write", "fchown", "fchmod", "fsync", "dirsync", "rename", "close")


def run_orchestrated(rig: Rig):
    try:
        rig.publish()
    except (O.EvidencePublicationRefused, O.EvidencePublicationRecoveryRequired) as error:
        return error
    return None


def as_outcome(error) -> tuple:
    kept = getattr(error, "marker_temp_retained", None)
    if isinstance(error, O.EvidencePublicationRefused):
        return ("refused", error.reason, error.stage, error.error, O._codes(error.problems), kept)
    return ("terminal", error.reason, error.stage, error.error, O._codes(error.problems))


@pytest.mark.parametrize("fault", list(FAULTS_19))
def test_a_fault_at_every_base_owned_syscall_ends_as_the_standalone_publisher_does(
    rig: Rig, fault: str
) -> None:
    make, _reason = FAULTS_19[fault]
    points = standalone_points(rig)
    phases = phases_of(rig)
    assert len(points) > 100 and set(points) <= set(phases)
    covered = set()
    for kind, nth in points:
        for after in (False, True) if kind in AFTER_KINDS else (False,):
            rig.mode = "standalone"
            rig.publisher.fault_kind = (kind, nth, make(), after)
            alone = outcome_of(rig.standalone)
            rig.reset()
            rig.mode = "orchestrated"
            rig.publisher.fault_kind = (kind, nth, make(), after)
            error = run_orchestrated(rig)
            where = (fault, kind, nth, after, phases[(kind, nth)])
            assert error is not None, where
            ours = as_outcome(error)
            assert ours == alone, (where, alone, ours)
            assert "SYNTHETIC" not in repr(error) + str(error) and str(rig.root) not in repr(error)
            assert error.__cause__ is None and error.__context__ is None, where
            assert rig.lock_is_free(), where
            phase = phases[(kind, nth)]
            if phase == "before-writer":
                assert type(error) is O.EvidencePublicationRefused, where
                assert error.set_state == "none" and error.marker_temp_retained is False, where
                assert rig.approvals == [] and rig.writer.trace == [], where
                assert os.listdir(rig.root) == [] and not os.path.lexists(rig.marker_file), where
            elif phase == "after-writer":
                assert type(error) is O.EvidencePublicationRefused, where
                assert error.set_state == "named" and not os.path.lexists(rig.marker_file), where
                assert sorted(os.listdir(rig.set_path)) == list(SET_NAMES), where
            else:
                assert error.set_state == "named", where
                if type(error) is O.EvidencePublicationRecoveryRequired:
                    assert error.marker_state == "may-exist", where
                else:
                    # Only a rename that failed with the temporary file still ours.
                    assert kind == "rename" and not after, where
                    assert not os.path.lexists(rig.marker_file), where
            covered.add(phase)
            rig.reset()
    assert covered == {"before-writer", "after-writer", "at-rename"}


READ_FAULTS = ["read-back", "after-confirm", "recheck", "post"]


@pytest.mark.parametrize("name", READ_FAULTS)
@pytest.mark.parametrize("mono", [False, True], ids=["clock", "monotonic"])
@pytest.mark.parametrize("fault", list(FAULTS_19))
def test_a_clock_or_monotonic_fault_ends_as_the_standalone_publisher_does(
    rig: Rig, name: str, mono: bool, fault: str
) -> None:
    make, _reason = FAULTS_19[fault]
    rig.mode = "standalone"
    rig.read_fault(name, make(), mono=mono)
    alone = outcome_of(rig.standalone)
    rig.reset()
    rig.mode = "orchestrated"
    rig.read_fault(name, make(), mono=mono)
    error = run_orchestrated(rig)
    assert error is not None and as_outcome(error) == alone, (alone, error)
    assert rig.lock_is_free() and "SYNTHETIC" not in repr(error)
    if name in ("read-back", "after-confirm"):
        assert type(error) is O.EvidencePublicationRefused and error.set_state == "none"
        assert rig.approvals == [] and rig.writer.trace == []
    elif name == "recheck":
        assert type(error) is O.EvidencePublicationRefused and error.set_state == "named"
    else:
        assert type(error) is O.EvidencePublicationRecoveryRequired
        assert (error.set_state, error.marker_state) == ("named", "may-exist")


@pytest.mark.parametrize("fault", list(FAULTS_19))
def test_a_confirm_fault_ends_as_the_standalone_publisher_does(rig: Rig, fault: str) -> None:
    make, _reason = FAULTS_19[fault]
    raise_in_confirm(make())(rig)
    alone = outcome_of(rig.standalone)
    rig.reset()
    raise_in_confirm(make())(rig)
    error = run_orchestrated(rig)
    assert as_outcome(error) == alone
    assert error.reason == ("confirmation-failed" if isinstance(make(), Exception) else "interrupted")
    assert error.stage == "confirmation" and error.set_state == "none"
    assert rig.approvals == [] and rig.writer.trace == []


@pytest.mark.parametrize("value", ["raises", "not-hex", "short", 7, b"x" * 32, "G" * 32])
def test_a_nonce_that_raises_or_is_malformed_ends_as_the_standalone_publisher_does(
    rig: Rig, value
) -> None:
    def arrange(rig_):
        if value == "raises":
            rig_.nonce_override = lambda: (_ for _ in ()).throw(RuntimeError("SYNTHETIC"))
        else:
            rig_.first_nonce = value

    def run(entry):
        arguments = {"nonce": rig.nonce_override} if rig.nonce_override else {}
        try:
            entry(**arguments)
        except (P.PublicationRefused, O.EvidencePublicationRefused) as error:
            return (error.reason, error.stage)
        raise AssertionError("not refused")

    arrange(rig)
    alone = run(rig.standalone)
    rig.reset()
    rig.nonce_override = None
    rig.first_nonce = None
    arrange(rig)
    ours = run(rig.publish)
    assert ours == alone and rig.approvals == []
    assert alone[0] == ("unexpected" if value == "raises" else "nonce")


def test_the_base_owned_calls_are_the_callers_own_objects_and_the_bases_own_functions(
    rig: Rig, monkeypatch
) -> None:
    captured = []
    real = O._run

    def run(pub, rec):
        captured.append((pub, rec))
        return real(pub, rec)

    monkeypatch.setattr(O, "_run", run)
    confirm, clock, mono, nonce = rig.confirm, rig.now, rig.mono, rig.nonce
    rig.publish(confirm=confirm, clock=clock, monotonic=mono, nonce=nonce)
    (pub, rec), = captured
    assert pub._confirm is confirm and pub._clock is clock
    assert pub._monotonic is mono and pub._nonce is nonce
    assert pub._sys is rig.publisher and isinstance(pub._sys, REAL_PUBLISHER_SYSCALLS)
    for name in ("_confirm", "_clock", "_monotonic", "_nonce", "_sys", "_now", "run", "_fail",
                 "_publish", "_take_lock", "_require_no_marker", "_read_file", "_judge_in_time"):
        assert name not in vars(O._Orchestrated), name
    assert {n for n in vars(O._Orchestrated) if not n.startswith("__")} >= {
        "_on_locked", "_on_judged", "_close_all", "_guarded",
    }
    inherited = {**vars(P._Session), **vars(P._Publication)}
    overridden = {
        n for n, v in vars(O._Orchestrated).items()
        if callable(v) and n in inherited and n not in ("__init__",)
    }
    assert overridden == {"_close_all", "_on_locked", "_on_judged"}
    assert O._Orchestrated.run is P._Publication.run and O._Orchestrated._fail is P._Publication._fail
    assert O._Orchestrated._publish is P._Publication._publish


def test_record_call_is_none_whenever_a_base_owned_call_runs(rig: Rig, monkeypatch) -> None:
    captured = []
    real = O._run

    def run(pub, rec):
        captured.append(rec)
        return real(pub, rec)

    monkeypatch.setattr(O, "_run", run)
    seen: list[tuple[str, object]] = []

    def note(label):
        def wrapper(real_call):
            def inner(*args, **kwargs):
                seen.append((label, captured[0].call if captured else None))
                return real_call(*args, **kwargs)
            return inner
        return wrapper

    confirm = note("confirm")(rig.confirm)
    for name in ("open", "fstat", "stat", "read", "write", "flock", "rename_noreplace"):
        setattr(rig.publisher, name, note(f"publisher {name}")(getattr(rig.publisher, name)))
    rig.publish(confirm=confirm)
    base_owned = [(label, call) for label, call in seen]
    assert any(label == "confirm" for label, _ in base_owned)
    assert {call for _, call in base_owned} == {None}, base_owned


def test_a_second_interruption_inside_the_bases_own_fail_leaves_no_report_and_is_rule_one(
    rig: Rig, monkeypatch
) -> None:
    pubs = []
    real = O._run
    monkeypatch.setattr(O, "_run", lambda pub, rec: (pubs.append(pub), real(pub, rec))[1])

    def halt(self):
        raise Halt()

    monkeypatch.setattr(P._Publication, "_remove_own_temp", halt)
    try:
        with pytest.raises(O.EvidencePublicationRecoveryRequired) as caught:
            rig.publish(approve=lambda subject: (_ for _ in ()).throw(RuntimeError("x")))
        error = caught.value
        assert error.reason == "untyped-escape" and error.stage == "unreported"
        assert (error.set_state, error.marker_state) == ("none", "none")
    finally:
        pubs[0]._close_all()  # the interrupted ``_fail`` never reached its own
    assert rig.lock_is_free()
    # Rename #2 was attempted and the temporary file was still ours: the marker may exist.
    rig.reset()
    pubs.clear()
    rig.publisher.fault_kind = ("rename", 1, OSError(errno.EIO, "x"), False)
    try:
        with pytest.raises(O.EvidencePublicationRecoveryRequired) as caught:
            rig.publish()
        error = caught.value
        assert error.reason == "untyped-escape"
        assert (error.set_state, error.marker_state) == ("named", "may-exist")
    finally:
        pubs[0]._close_all()
    assert rig.lock_is_free()


def test_a_guarded_fault_is_reported_by_the_wrapper_not_by_the_callers_exception(
    rig: Rig
) -> None:
    """The contrast: the same fault classes at ``approve`` are recorded by the guard, and the
    base's own report is then ``unexpected`` or ``interrupted`` from the handoff."""
    seen = []
    real_fail = P._Publication._fail

    def watching(self, exc):
        seen.append(type(exc).__name__)
        return real_fail(self, exc)

    with pytest.MonkeyPatch.context() as inner:
        inner.setattr(P._Publication, "_fail", watching)
        for exc in (RuntimeError("x"), KeyboardInterrupt()):
            rig.reset()
            error = refusal(rig, "approval-failed" if isinstance(exc, Exception) else "interrupted",
                            approve=lambda subject, _e=exc: (_ for _ in ()).throw(_e))
            assert error.stage == "approval"
    assert seen == ["_Handoff", "_Handoff"]


# --- 15 (c), (f): interrupts around the writer call, and a hook entered twice ------------------


class WriterProxy:
    """The orchestrator's view of the writer module, with one attribute that raises when
    it is read, after the writer has been called if ``after`` says so."""

    def __init__(self, real, name: str, exc: BaseException) -> None:
        self._real, self._name, self._exc = real, name, exc

    def __getattr__(self, name):
        if name == self._name:
            raise self._exc
        return getattr(self._real, name)


def test_an_interrupt_between_setting_open_and_the_call_leaves_the_set_uncertain(
    rig: Rig, monkeypatch
) -> None:
    monkeypatch.setattr(O, "_writer", WriterProxy(O._writer, "write_evidence_set", KeyboardInterrupt()))
    error = terminal(rig, "write-untyped")
    assert (error.set_state, error.marker_state, error.stage) == ("uncertain", "none", "write")
    # Deliberately conservative: nothing was written, and the ending still says "may exist".
    assert rig.writer.trace == [] and os.listdir(rig.root) == []


def test_an_interrupt_between_the_writers_return_and_the_check_leaves_the_set_uncertain(
    rig: Rig, monkeypatch
) -> None:
    monkeypatch.setattr(O, "_writer", WriterProxy(O._writer, "EvidenceSetWritten", KeyboardInterrupt()))
    error = terminal(rig, "write-untyped")
    assert (error.set_state, error.marker_state) == ("uncertain", "none")
    assert os.path.lexists(rig.set_path) and not os.path.lexists(rig.marker_file)
    assert rig.hidden() == [] and rig.publisher.trace.count("rename") == 0


def test_a_hook_entered_twice_raises_hook_reentered_at_the_second_entry(
    rig: Rig, monkeypatch
) -> None:
    real_locked = O._Orchestrated._on_locked

    def twice(self, temp_nonce):
        real_locked(self, temp_nonce)
        real_locked(self, temp_nonce)

    monkeypatch.setattr(O._Orchestrated, "_on_locked", twice)
    error = refusal(rig, "hook-reentered")
    assert error.stage == "acquisition" and error.set_state == "none"
    assert rig.approvals == [] and rig.writer.trace == []
    nothing_made(rig)


def test_the_second_judged_entry_raises_hook_reentered_before_anything_is_assembled_twice(
    rig: Rig, monkeypatch
) -> None:
    real_judged = O._Orchestrated._on_judged

    def twice(self, read_back, confirmation, observed_to):
        real_judged(self, read_back, confirmation, observed_to)

    # The first entry runs the whole procedure; a second must be refused at assembly.
    def reenter(self, read_back, confirmation, observed_to):
        self._rec.judged_entries = 1
        real_judged(self, read_back, confirmation, observed_to)

    monkeypatch.setattr(O._Orchestrated, "_on_judged", reenter)
    error = refusal(rig, "hook-reentered")
    assert error.stage == "assembly" and error.set_state == "none"
    assert rig.approvals == [] and rig.writer.trace == []
    nothing_made(rig)


# --- 18. no retry authority (§5.6) ---------------------------------------------------------


RETRY_WORDS = re.compile(
    r"retry|retries|new[- ]attempt|another attempt|later attempt|further attempt|try again|"
    r"new approval|resume",
    re.IGNORECASE,
)
NEGATION = re.compile(
    r"\bno\b|\bnot\b|never|without|does not|requires the separately decided|open owner decision|"
    r"undesigned|answer", re.IGNORECASE,
)


def module_texts() -> list[str]:
    tree = ast.parse(MODULE.read_text())
    texts = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            texts.append(node.value)
    return texts


def test_nothing_in_the_module_states_or_implies_that_a_later_attempt_is_allowed() -> None:
    for text in module_texts():
        flat = " ".join(text.replace("*", "").split())
        for sentence in re.split(r"(?<=[.;:])\s+", flat):
            if RETRY_WORDS.search(sentence):
                assert NEGATION.search(sentence), sentence


def test_the_module_has_no_retry_or_new_attempt_callable_parameter_or_field() -> None:
    tree = ast.parse(MODULE.read_text())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
        elif isinstance(node, ast.Name):
            names.add(node.id)
    assert not [n for n in names if re.search(r"retry|again|resume|new_attempt|redo", n)]
    for cls in (O.ApprovalSubject, O.EvidencePublicationCompleted):
        assert not [f.name for f in dataclasses.fields(cls) if re.search(r"retry|allowed|may_", f.name)]
    for cls, make in ERROR_TYPES:
        error = cls(**make())
        assert not [n for n in dir(error) if re.search(r"retry|allowed|again|new_attempt", n)]
        assert "retry" not in str(error).lower() and "attempt" not in str(error).lower()


def test_no_ending_is_documented_as_permitting_a_later_attempt() -> None:
    doc = " ".join(O.__doc__.replace("*", "").split())
    assert "has no retry or new-attempt function" in doc
    assert "Whether, when and from what state any further call may follow any ending is an open owner decision" in doc
    # A refusal with nothing left behind is no exception.
    for name in ("EvidencePublicationRefused", "EvidencePublicationRecoveryRequired"):
        text = " ".join((getattr(O, name).__doc__ or "").split())
        assert not RETRY_WORDS.search(text.replace("repeated", "")) or NEGATION.search(text)
    assert "Nothing is deleted, replaced, adopted or repeated" in " ".join(
        O.EvidencePublicationRecoveryRequired.__doc__.split()
    )
    contract = (ROOT / "docs/review/rp11-held-lock-evidence-publication-contract.md").read_text()
    section = contract.split("### 5.6", 1)[1].split("## 6.", 1)[0]
    assert "grants no retry authority" in " ".join(section.split())


# --- scope guards: the module is inert, unwired and narrow ------------------------------------


def test_the_module_imports_exactly_its_stated_set() -> None:
    tree = ast.parse(MODULE.read_text())
    plain = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    froms = {
        (n.module or ".", tuple(sorted(a.name for a in n.names)), n.level)
        for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)
    }
    assert plain == {"dataclasses", "hashlib", "re"}
    assert froms == {
        ("__future__", ("annotations",), 0),
        ("dataclasses", ("dataclass",), 0),
        ("datetime", ("datetime", "timedelta"), 0),
        ("typing", ("Callable",), 0),
        ("application.rp11.canonical", ("canonical_bytes",), 0),
        (".", ("rp11_activation_marker",), 1),
        (".", ("rp11_evidence_root",), 1),
        (".", ("rp11_evidence_set",), 1),
        (".", ("rp11_evidence_set_writer",), 1),
        (".", ("rp11_host_attestation_contract",), 1),
        (".", ("rp11_issuance_observer",), 1),
        (".", ("rp11_issuance_policy",), 1),
        (".", ("rp11_marker_publication",), 1),
        (".", ("rp11_marker_storage_policy",), 1),
        ("rp11_marker_storage_policy", ("PolicyRefused",), 1),
    }


def test_the_module_has_no_entry_point_environment_clock_or_path_of_its_own() -> None:
    source = MODULE.read_text()
    tree = ast.parse(source)
    assert "__main__" not in source
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not (names | attributes) & {
        "argv", "environ", "getenv", "run_pass_a", "time", "utcnow", "now", "today", "sleep",
        "monotonic_ns", "perf_counter", "open", "exec", "eval", "__import__", "system", "popen",
        "subprocess", "os", "fcntl", "shutil", "pathlib", "getuid", "unlink",
        "rename", "mkdir", "rmdir",
    }
    # The one system call the module makes itself is the publisher layer's own uid read,
    # once, at step 3.
    uid_reads = [
        n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
        and n.func.attr == "geteuid"
    ]
    assert len(uid_reads) == 1
    owner = uid_reads[0].func.value
    assert isinstance(owner, ast.Attribute) and owner.attr == "_sys"
    constants = [
        n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
        and isinstance(n.value, str) and n.value.startswith("/") and "\n" not in n.value
    ]
    assert constants == []
    assert "HOST_UNATTESTED" not in names | attributes
    assert "pduscha" not in source.lower() and "duscha" not in source.lower()


def test_the_public_names_equal_all_and_the_function_is_the_only_public_one() -> None:
    tree = ast.parse(MODULE.read_text())
    public = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and not node.name.startswith("_"):
            public.append(node.name)
        elif isinstance(node, ast.Assign):
            public += [t.id for t in node.targets if isinstance(t, ast.Name) and not t.id.startswith("_")
                       and t.id != "__all__"]
    assert sorted(public) == sorted(O.__all__)
    assert sum(
        isinstance(n, ast.FunctionDef) and not n.name.startswith("_") for n in tree.body
    ) == 1


def test_base_exception_is_caught_only_in_the_three_named_functions_and_nothing_cleans_up() -> None:
    tree = ast.parse(MODULE.read_text())
    handlers: list[str] = []
    for function in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
        for node in ast.walk(function):
            if isinstance(node, ast.ExceptHandler) and (
                node.type is None
                or (isinstance(node.type, ast.Name) and node.type.id == "BaseException")
            ):
                handlers.append(function.name)
            if isinstance(node, ast.Try):
                assert node.finalbody == [], function.name  # no ``finally`` calls anything
    assert sorted(handlers) == ["_guarded", "_run", "_write"]
    # And ``_guarded`` is the one place that turns a failure into the handoff, outside it.
    guarded = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_guarded")
    tries = [n for n in ast.walk(guarded) if isinstance(n, ast.Try)]
    assert len(tries) == 1 and not [n for n in ast.walk(tries[0]) if isinstance(n, ast.Raise)]
    assert any(isinstance(n, ast.Raise) for n in ast.walk(guarded))


def test_nothing_imports_or_names_the_orchestrator() -> None:
    for relative in ("infra", "tools", "application", "adapters", "domain", "ext", "models",
                     "helpers", "connectors", "main.py", "config.py"):
        target = ROOT / relative
        for path in [target] if target.is_file() else target.rglob("*.py"):
            if path == MODULE or "__pycache__" in path.parts:
                continue
            source = ast.parse(path.read_text(encoding="utf-8"))
            documented = {
                id(node.body[0].value) for node in ast.walk(source)
                if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                and node.body and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
            }
            for node in ast.walk(source):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    assert "rp11_evidence_publication" not in ast.dump(node), path
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    assert id(node) in documented or "rp11_evidence_publication" not in node.value, path
    for unit in (ROOT / "infra").rglob("*"):
        if unit.is_file() and "__pycache__" not in unit.parts and unit.suffix in (
            ".service", ".tmpl", ".timer", ".conf", ".sh", ".py", ".toml", ".yaml", ".yml",
        ):
            assert "rp11_evidence_publication" not in unit.read_text(errors="ignore"), unit


def test_the_module_carries_no_authority_and_removes_no_refusal(rig: Rig) -> None:
    rig.publish()
    from tools import rp11_issuance_policy as issuance

    assert issuance.HOST_UNATTESTED == ("mount-residual-host-unattested",)
    assert "mount-residual-host-unattested" in H.BLOCKERS
    assert E.BLOCKERS == tuple(E.BLOCKERS) and "evidence-set-objects-unobserved" in E.BLOCKERS
    doc = " ".join(O.__doc__.replace("**", "").split())
    for phrase in (
        "Review precursor. Not wired, not covered, not authority.",
        "Nothing imports this module.",
        "It removes no refusal and none of the evidence set blockers",
        "No owner, attestor or confirmer is authenticated",
    ):
        assert phrase in doc, phrase


# --- 12 (continued). the standalone publisher keeps its endings, chains and directory ----------
#
# Pinned absolutely, not only against the orchestrated run: the hooks add nothing to a
# standalone ``publish_activation_marker``, so each ending below is what it was before.


def standalone_made(tmp_path: Path, name: str, fault=None):
    from tests import test_rp11_marker_publication as MP

    base = tmp_path / name
    base.mkdir(mode=0o700)
    made = MP.Setup(base)
    made.calls.fault = fault
    return MP, made


def standalone_clean_trace(tmp_path: Path) -> list:
    _MP, made = standalone_made(tmp_path, "std-clean")
    made.publish()
    return made.calls.trace


def test_a_standalone_rename_that_fails_before_taking_effect_is_a_refusal_chained_from_it(
    tmp_path: Path
) -> None:
    injected = OSError(errno.EIO, "SYNTHETIC")
    _MP, made = standalone_made(
        tmp_path, "std-before", (standalone_clean_trace(tmp_path).index("rename"), injected, False)
    )
    with pytest.raises(P.PublicationRefused) as caught:
        made.publish()
    error = caught.value
    assert (error.reason, error.stage, error.error, error.problems, error.temp_retained) == (
        "syscall-failed", "publish", "EIO", (), False)
    assert error.__cause__ is injected and error.__context__ is injected
    assert not os.path.lexists(made.marker) and made.temps() == [] and made.lock_is_free()
    assert sorted(os.listdir(made.directory)) == sorted([made.lock.name, made.candidate.name])


def test_a_standalone_rename_that_fails_after_taking_effect_is_terminal_chained_from_it(
    tmp_path: Path
) -> None:
    injected = OSError(errno.EIO, "SYNTHETIC")
    MP, made = standalone_made(
        tmp_path, "std-after", (standalone_clean_trace(tmp_path).index("rename"), injected, True)
    )
    with pytest.raises(P.RecoveryRequired) as caught:
        made.publish()
    error = caught.value
    assert (error.reason, error.stage, error.error, error.problems, error.temp_retained) == (
        "syscall-failed", "publish", "EIO", (), False)
    assert error.__cause__ is injected
    assert made.marker.read_bytes() == MP.MARKER and made.temps() == [] and made.lock_is_free()
    assert sorted(os.listdir(made.directory)) == sorted(
        [made.lock.name, made.candidate.name, made.marker.name])


def test_a_standalone_close_failure_after_verification_is_terminal_with_the_marker_published(
    tmp_path: Path
) -> None:
    injected = OSError(errno.EIO, "SYNTHETIC")
    MP, made = standalone_made(
        tmp_path, "std-close", (len(standalone_clean_trace(tmp_path)) - 1, injected, False)
    )
    with pytest.raises(P.RecoveryRequired) as caught:
        made.publish()
    error = caught.value
    assert (error.reason, error.stage, error.error, error.problems, error.temp_retained) == (
        "close-failed", "unlock", "", (), False)
    assert type(error.__cause__).__name__ == "_Stop" and error.__cause__.reason == "close-failed"
    assert made.marker.read_bytes() == MP.MARKER and made.temps() == [] and made.lock_is_free()


def test_a_standalone_confirm_that_is_interrupted_leaves_the_directory_as_it_was(
    tmp_path: Path
) -> None:
    _MP, made = standalone_made(tmp_path, "std-confirm")
    before = sorted(os.listdir(made.directory))

    def confirm(read_back):
        raise KeyboardInterrupt()

    with pytest.raises(P.PublicationRefused) as caught:
        made.publish(confirm=confirm)
    error = caught.value
    assert (error.reason, error.stage, error.temp_retained) == (
        "interrupted", "confirmation", False)
    # Not an ``Exception``: it is not wrapped in the publisher's stop, so it is the cause itself.
    assert type(error.__cause__) is KeyboardInterrupt
    assert sorted(os.listdir(made.directory)) == before and made.lock_is_free()
