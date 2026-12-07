"""The marker publication procedure, over invented bytes in temporary directories.

**Nothing here publishes a marker of anything.** Every directory is made under
``tmp_path``; every host, identity, outcome and evidence byte is made up; the
clocks and the confirmation step are fakes."""

from __future__ import annotations

import ast
import dataclasses
import errno
import fcntl
import hashlib
import inspect
import os
import stat
from datetime import timedelta
from pathlib import Path

import pytest

from tests.test_rp11_activation_marker import (
    ACTIVATION,
    ATTESTOR,
    CANDIDATE,
    CONFIRMER,
    EVIDENCE,
    HOST,
    LATE_EVIDENCE,
    MARKER,
    MOUNTS,
    OBSERVED_AT,
    PRE_ISSUE,
    READ_AT,
    RESIDUAL,
    canonical,
    marker_document,
    pin_version_3,
    pin_version_4,
    pin_version_5,
    pin_version_6,
    pin_version_7,
    under_version_3,
    under_version_4,
    under_version_5,
    under_version_6,
    under_version_7,
)
from tests.test_rp11_issuance_policy import EXPIRES, attempt
from tools import rp11_activation_marker as M
from tools import rp11_host_attestation_contract as H
from tools import rp11_issuance_policy as P
from tools import rp11_marker_publication as W

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_marker_publication.py"

LOCK, CANDIDATE_NAME, MARKER_NAME = "synthetic.lock", "synthetic-candidate", "synthetic-marker"
NONCE = "5" * 32
TEMP = f".{MARKER_NAME}.publish-{attempt().attempt_id}-{NONCE}"
SECOND = timedelta(seconds=1)
TICK = timedelta(microseconds=1)


# --- fakes -------------------------------------------------------------------------------


class Clock:
    """Wall and monotonic time that move only when told to."""

    def __init__(self) -> None:
        self.now = READ_AT
        self.mono: object = 1_000.0

    def advance(self, delta: timedelta) -> None:
        self.now += delta
        self.mono += delta.total_seconds()


class Calls(W.Syscalls):
    """The real calls, traced, with hooks and one injected fault."""

    def __init__(self) -> None:
        self.trace: list[str] = []
        #: Call name to a function run once, just before the first such call.
        self.before: dict[str, object] = {}
        self.fault: tuple[int, BaseException, bool] | None = None

    def _call(self, kind: str, name: str, real):
        number = len(self.trace)
        self.trace.append(name)
        hook = self.before.pop(kind, None)
        if hook is not None:
            hook()
        if self.fault is None or self.fault[0] != number:
            return real()
        _at, error, after = self.fault
        if kind == "close":
            real()  # Linux releases the descriptor whatever close reports.
        elif after:
            try:
                result = real()
            except FileNotFoundError:
                pass  # The call's own effect; the fault replaces its report.
            else:
                if kind == "open":
                    os.close(result)
        raise error

    def geteuid(self):
        return self._call("geteuid", "geteuid", super().geteuid)

    def open(self, name, flags, mode=0o600, *, dir_fd=None):
        return self._call(
            "open", f"open {name}",
            lambda: W.Syscalls.open(self, name, flags, mode, dir_fd=dir_fd),
        )

    def stat(self, name, *, dir_fd):
        return self._call(
            "stat", f"stat {name}", lambda: W.Syscalls.stat(self, name, dir_fd=dir_fd)
        )

    def fstat(self, fd):
        return self._call("fstat", "fstat", lambda: W.Syscalls.fstat(self, fd))

    def read(self, fd, size):
        return self._call("read", "read", lambda: W.Syscalls.read(self, fd, size))

    def write(self, fd, data):
        return self._call("write", "write", lambda: W.Syscalls.write(self, fd, data))

    def fchown(self, fd, uid, gid):
        return self._call("fchown", "fchown", lambda: W.Syscalls.fchown(self, fd, uid, gid))

    def fchmod(self, fd, mode):
        return self._call("fchmod", "fchmod", lambda: W.Syscalls.fchmod(self, fd, mode))

    def fsync(self, fd):
        kind = "dirsync" if stat.S_ISDIR(os.fstat(fd).st_mode) else "fsync"
        return self._call(kind, kind, lambda: W.Syscalls.fsync(self, fd))

    def flock(self, fd, operation):
        return self._call("flock", "flock", lambda: W.Syscalls.flock(self, fd, operation))

    def rename_noreplace(self, dir_fd, source, target):
        return self._call(
            "rename", "rename",
            lambda: W.Syscalls.rename_noreplace(self, dir_fd, source, target),
        )

    def unlink(self, name, *, dir_fd):
        return self._call(
            "unlink", f"unlink {name}", lambda: W.Syscalls.unlink(self, name, dir_fd=dir_fd)
        )

    def close(self, fd):
        return self._call("close", "close", lambda: W.Syscalls.close(self, fd))


def put(path: Path, data: bytes, mode: int) -> None:
    path.write_bytes(data)
    os.chmod(path, mode)


def rewrite(path: Path, data: bytes) -> None:
    mode = stat.S_IMODE(os.lstat(path).st_mode)
    os.chmod(path, 0o600)
    path.write_bytes(data)
    os.chmod(path, mode)


def replace(path: Path, data: bytes, mode: int = 0o400) -> None:
    """Another inode at the same name."""
    new = path.with_name("replacement")
    put(new, data, mode)
    os.rename(new, path)


class Setup:
    def __init__(self, tmp_path: Path) -> None:
        self.directory = tmp_path / "synthetic-publication"
        self.directory.mkdir()
        os.chmod(self.directory, 0o700)
        self.lock = self.directory / LOCK
        self.candidate = self.directory / CANDIDATE_NAME
        self.marker = self.directory / MARKER_NAME
        self.temp = self.directory / TEMP
        put(self.lock, b"", 0o600)
        put(self.candidate, CANDIDATE, 0o400)
        self.clock = Clock()
        self.calls = Calls()
        self.confirmed: list[object] = []
        #: Run inside the confirmation step, with the lock held.
        self.during = lambda: None
        self.marker_bytes = MARKER
        self.after_observation = SECOND

    def policy(self, **changes) -> W.PublicationPolicy:
        ancestors = [Path(*self.directory.parts[:n]) for n in range(1, len(self.directory.parts))]
        values = {
            "directory": str(self.directory), "lock_name": LOCK,
            "candidate_name": CANDIDATE_NAME, "marker_name": MARKER_NAME,
            "owner_uid": os.geteuid(), "owner_gid": os.getegid(), "directory_mode": 0o700,
            "file_mode": 0o400, "lock_mode": 0o600,
            "ancestor_uids": frozenset(os.lstat(p).st_uid for p in ancestors),
            "sticky_ancestors": frozenset(
                str(p) for p in ancestors if os.lstat(p).st_mode & stat.S_ISVTX
            ),
            "writer_uids": frozenset({os.geteuid()}),
            "attestors": frozenset({(ATTESTOR.identity, ATTESTOR.role)}),
            "confirmers": frozenset({(CONFIRMER.identity, CONFIRMER.role)}),
            "retention": timedelta(days=1), **changes,
        }
        return W.PublicationPolicy(**values)

    def request(self, **changes) -> W.PublicationRequest:
        values = {
            "pre_issue": PRE_ISSUE, "pre_issue_evidence": EVIDENCE, "activation_id": ACTIVATION,
            "host": HOST, "attestor": ATTESTOR, "confirmer": CONFIRMER,
            "mount_residual": RESIDUAL, "mounts": MOUNTS, "attempt": attempt(), **changes,
        }
        return W.PublicationRequest(**values)

    def confirm(self, read_back):
        """The fake observation: it ends at ``OBSERVED_AT``."""
        self.confirmed.append(read_back)
        self.clock.advance(OBSERVED_AT - READ_AT + self.after_observation)
        self.during()
        return W.Confirmation(marker=self.marker_bytes, evidence=LATE_EVIDENCE)

    def publish(self, *, policy=None, request=None, confirm=None, **changes):
        arguments = {
            "clock": lambda: self.clock.now, "monotonic": lambda: self.clock.mono,
            "nonce": lambda: NONCE, "syscalls": self.calls, **changes,
        }
        return W.publish_activation_marker(
            policy or self.policy(), request or self.request(), confirm or self.confirm,
            **arguments,
        )

    def temps(self) -> list[str]:
        return sorted(n for n in os.listdir(self.directory) if n.startswith("."))

    def lock_is_free(self) -> bool:
        fd = os.open(self.lock, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        finally:
            os.close(fd)
        return True


@pytest.fixture
def made(tmp_path: Path) -> Setup:
    return Setup(tmp_path)


def open_descriptors() -> int:
    return len(os.listdir("/proc/self/fd"))


def refused(made: Setup, reason: str, **arguments) -> W.PublicationRefused:
    """Refused before publication: no public marker and no temporary file."""
    before = open_descriptors()
    with pytest.raises(W.PublicationRefused) as caught:
        made.publish(**arguments)
    assert caught.value.reason == reason, (caught.value.stage, caught.value.problems)
    assert not os.path.lexists(made.marker)
    assert made.temps() == [] and not caught.value.temp_retained
    assert open_descriptors() == before
    return caught.value


def recovery(made: Setup, reason: str) -> W.RecoveryRequired:
    before = open_descriptors()
    with pytest.raises(W.RecoveryRequired) as caught:
        made.publish()
    assert caught.value.reason == reason, (caught.value.stage, caught.value.problems)
    assert os.path.lexists(made.marker)
    assert not any(call == f"unlink {MARKER_NAME}" for call in made.calls.trace)
    assert made.calls.trace.count("rename") == 1
    assert open_descriptors() == before
    return caught.value


# --- success -----------------------------------------------------------------------------


def test_the_confirmed_marker_is_published_once_and_read_back(made: Setup) -> None:
    before = open_descriptors()
    result = made.publish()
    assert open_descriptors() == before and made.lock_is_free()
    info = os.lstat(made.marker)
    assert made.marker.read_bytes() == MARKER
    assert stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o400
    assert (info.st_uid, info.st_gid, info.st_nlink) == (os.geteuid(), os.getegid(), 1)
    assert made.temps() == []
    assert made.candidate.read_bytes() == CANDIDATE
    assert result == W.PublicationCompleted(
        marker_sha256=hashlib.sha256(MARKER).hexdigest(),
        marker_size=len(MARKER),
        candidate_sha256=hashlib.sha256(CANDIDATE).hexdigest(),
        candidate_read_utc=READ_AT,
        observed_to_utc=OBSERVED_AT,
        verified_utc=OBSERVED_AT + SECOND,
    )
    assert made.confirmed == [M.CandidateReadBack(raw=CANDIDATE, read_utc=READ_AT)]


def test_the_calls_are_ordered_for_durability_and_the_lock_goes_last(made: Setup) -> None:
    made.publish()
    trace = made.calls.trace
    assert trace.count("write") == 1 and trace.count("rename") == 1
    order = [trace.index(name) for name in (
        "flock", f"open {CANDIDATE_NAME}", f"open {TEMP}", "write", "fchown", "fchmod",
        "fsync", "rename", "dirsync", f"open {MARKER_NAME}",
    )]
    assert order == sorted(order)
    assert not any(name.startswith("unlink") for name in trace)


def test_the_lock_descriptor_is_the_last_one_closed(made: Setup) -> None:
    held: list[bool] = []
    original = made.calls.close

    def close(fd):
        original(fd)
        held.append(not made.lock_is_free())

    made.calls.close = close
    made.publish()
    assert held[-1] is False and all(held[held.index(True):-1])


def test_the_reviewed_judgement_gets_exactly_these_inputs(made: Setup, monkeypatch) -> None:
    seen = []
    real = M.activation_problems

    def spy(marker, **keywords):
        seen.append((marker, keywords))
        return real(marker, **keywords)

    monkeypatch.setattr(M, "activation_problems", spy)
    made.publish()
    request = made.request()
    expected = {
        "candidate": CANDIDATE,
        "candidate_read_back": M.CandidateReadBack(raw=CANDIDATE, read_utc=READ_AT),
        "evidence": LATE_EVIDENCE,
        **{f.name: getattr(request, f.name) for f in dataclasses.fields(request)},
        "now": OBSERVED_AT + SECOND,
    }
    # After the confirmation, immediately before the rename, and after read-back.
    assert seen == [(MARKER, expected)] * 3


def test_a_second_publication_never_overwrites_the_first(made: Setup) -> None:
    made.publish()
    first = os.lstat(made.marker)
    made.clock = Clock()
    with pytest.raises(W.PublicationRefused) as caught:
        made.publish()
    assert caught.value.reason == "marker-exists"
    assert os.lstat(made.marker) == first and len(made.confirmed) == 1


# --- the lock ----------------------------------------------------------------------------


def test_the_keepers_own_hidden_lock_name_publishes_under_that_lock(made: Setup) -> None:
    made.lock = made.lock.rename(made.directory / ".lock")
    policy = made.policy(lock_name=".lock")
    holder = os.open(made.lock, os.O_RDONLY)
    try:
        fcntl.flock(holder, fcntl.LOCK_EX)
        with pytest.raises(W.PublicationRefused) as caught:
            made.publish(policy=policy)
        assert caught.value.reason == "lock-contended" and not made.marker.exists()
    finally:
        os.close(holder)
    made.publish(policy=policy)
    assert made.marker.read_bytes() == MARKER
    # ``temps`` lists every hidden name; the keeper's lock is the only one left.
    assert made.temps() == [".lock"]
    assert "open .lock" in made.calls.trace and made.lock_is_free()


@pytest.mark.parametrize("operation", [fcntl.LOCK_EX, fcntl.LOCK_SH], ids=["writer", "reader"])
def test_a_held_lock_refuses_before_anything_is_read(made: Setup, operation) -> None:
    holder = os.open(made.lock, os.O_RDONLY)
    try:
        fcntl.flock(holder, operation)
        refused(made, "lock-contended")
    finally:
        os.close(holder)
    assert made.confirmed == [] and f"open {CANDIDATE_NAME}" not in made.calls.trace


@pytest.mark.parametrize("point", ["confirmation", "rename"])
def test_a_reader_following_the_contract_is_excluded_while_publishing(made: Setup, point) -> None:
    seen = []

    def read() -> None:
        reader = os.open(made.lock, os.O_RDONLY)
        try:
            with pytest.raises(BlockingIOError):
                fcntl.flock(reader, fcntl.LOCK_SH | fcntl.LOCK_NB)
            seen.append(True)
        finally:
            os.close(reader)

    if point == "rename":
        made.calls.before["rename"] = read
    else:
        made.during = read
    made.publish()
    assert seen == [True] and made.lock_is_free()


def _unlink_then(make):
    def change(path: Path) -> None:
        os.unlink(path)
        make(path)

    return change


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (os.unlink, "lock-missing"),
        (_unlink_then(lambda p: p.symlink_to(CANDIDATE_NAME)), "lock-symlink"),
        (_unlink_then(os.mkfifo), "lock-type"),
        (_unlink_then(Path.mkdir), "lock-type"),
        (lambda p: os.chmod(p, 0o644), "lock-mode"),
        (lambda p: os.link(p, p.with_name("other")), "lock-links"),
        (lambda p: rewrite(p, b"x"), "lock-size"),
    ],
    ids=["missing", "symlink", "fifo", "directory", "mode", "linked", "not-empty"],
)
def test_an_unsound_lock_file_refuses_and_is_not_created(made: Setup, change, reason) -> None:
    change(made.lock)
    refused(made, reason)
    assert made.confirmed == []


@pytest.mark.parametrize("kind", ["flock", "confirmation", "rename-recheck"])
def test_a_lock_name_rebound_after_locking_refuses(made: Setup, kind) -> None:
    change = lambda: replace(made.lock, b"", 0o600)  # noqa: E731
    if kind == "flock":
        made.calls.before["flock"] = change
    elif kind == "confirmation":
        made.during = change
    else:
        made.calls.before["fsync"] = change
    refused(made, "lock-changed")


# --- the directory -----------------------------------------------------------------------


def test_a_symlinked_publication_directory_is_not_followed(made: Setup, tmp_path: Path) -> None:
    link = tmp_path / "link"
    link.symlink_to(made.directory)
    refused(made, "directory-symlink", policy=made.policy(directory=str(link)))
    assert made.confirmed == []


def test_a_symlinked_ancestor_is_not_followed(made: Setup, tmp_path: Path) -> None:
    link = tmp_path / "link"
    link.symlink_to(tmp_path)
    policy = made.policy(directory=str(link / made.directory.name))
    refused(made, "directory-symlink", policy=policy)


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"owner_uid": os.geteuid() + 1}, "directory-owner"),
        ({"owner_gid": os.getegid() + 1}, "directory-owner"),
        ({"directory_mode": 0o750}, "directory-mode"),
        ({"ancestor_uids": frozenset()}, "directory-owner"),
        ({"directory": "/nonexistent-synthetic/x"}, "syscall-failed"),
    ],
    ids=["uid", "gid", "mode", "ancestor-owner", "absent"],
)
def test_a_directory_outside_the_policy_refuses(made: Setup, changes, reason) -> None:
    refused(made, reason, policy=made.policy(**changes))


def test_a_writable_ancestor_refuses(made: Setup, tmp_path: Path) -> None:
    os.chmod(tmp_path, 0o770)
    try:
        refused(made, "directory-mode")
    finally:
        os.chmod(tmp_path, 0o700)


@pytest.mark.parametrize("change", ["mode", "moved"])
def test_a_directory_changed_during_confirmation_refuses(made: Setup, change) -> None:
    moved = made.directory.with_name("moved")

    def during() -> None:
        if change == "mode":
            os.chmod(made.directory, 0o750)
        else:
            os.rename(made.directory, moved)
            made.directory.mkdir(mode=0o700)

    made.during = during
    with pytest.raises(W.PublicationRefused) as caught:
        made.publish()
    assert caught.value.reason == "directory-changed" and not caught.value.temp_retained
    for directory in (made.directory, moved):
        if directory.exists():
            assert not [n for n in os.listdir(directory) if n in (TEMP, MARKER_NAME)]


# --- the candidate -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (os.unlink, "candidate-missing"),
        (_unlink_then(lambda p: p.symlink_to(LOCK)), "candidate-symlink"),
        (_unlink_then(os.mkfifo), "candidate-type"),
        (lambda p: os.chmod(p, 0o600), "candidate-mode"),
        (lambda p: os.link(p, p.with_name("other")), "candidate-links"),
        (lambda p: rewrite(p, b""), "candidate-size"),
        (lambda p: rewrite(p, b"x" * (M.MAX_CANDIDATE + 1)), "candidate-size"),
    ],
    ids=["missing", "symlink", "fifo", "mode", "linked", "empty", "oversize"],
)
def test_an_unsound_candidate_refuses_before_confirmation(made: Setup, change, reason) -> None:
    change(made.candidate)
    refused(made, reason)
    assert made.confirmed == []


def test_a_malformed_candidate_is_refused_by_the_judgement(made: Setup) -> None:
    rewrite(made.candidate, b"{}\n")
    error = refused(made, "judgement-refused")
    assert error.problems == ("activation-candidate-malformed",)


def test_a_candidate_growing_while_read_refuses(made: Setup) -> None:
    made.calls.before["read"] = lambda: rewrite(made.candidate, CANDIDATE + b" ")
    refused(made, "candidate-changed")


@pytest.mark.parametrize("when", ["during-confirmation", "after-temporary-sync"])
@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda p: rewrite(p, CANDIDATE.replace(b"e", b"f", 1)), "candidate-changed"),
        (lambda p: replace(p, CANDIDATE), "candidate-changed"),
        (lambda p: os.chmod(p, 0o600), "candidate-mode"),
        (lambda p: os.link(p, p.with_name("other")), "candidate-links"),
        (os.unlink, "candidate-missing"),
    ],
    ids=["rewritten", "same-bytes-new-inode", "mode", "linked", "removed"],
)
def test_a_candidate_changed_after_its_read_back_refuses(made: Setup, when, change, reason) -> None:
    if when == "during-confirmation":
        made.during = lambda: change(made.candidate)
    else:
        made.calls.before["fsync"] = lambda: change(made.candidate)
    refused(made, reason)


@pytest.mark.parametrize(
    ("name", "reason"),
    [
        (LOCK, "lock-owner"), (CANDIDATE_NAME, "candidate-owner"),
        (TEMP, "temporary-owner"), (MARKER_NAME, "marker-owner"),
    ],
    ids=["lock", "candidate", "temporary", "marker"],
)
@pytest.mark.parametrize("field", [4, 5], ids=["uid", "gid"])
def test_a_file_with_another_owner_fails_closed(made: Setup, name, reason, field) -> None:
    """An unprivileged test cannot give a file away, so the report is faked."""

    def other(info: os.stat_result) -> os.stat_result:
        values = list(info)
        values[field] += 1
        return os.stat_result(values)

    real_stat, real_fstat = made.calls.stat, made.calls.fstat

    def named(entry, *, dir_fd):
        info = real_stat(entry, dir_fd=dir_fd)
        return other(info) if entry == name else info

    def held(fd):
        info = real_fstat(fd)
        # The temporary file is first examined through its own descriptor.
        if name == TEMP and os.readlink(f"/proc/self/fd/{fd}").endswith(TEMP):
            return other(info)
        return info

    made.calls.stat, made.calls.fstat = named, held
    if name == MARKER_NAME:
        recovery(made, reason)
    else:
        refused(made, reason)


# --- an existing or racing marker --------------------------------------------------------


@pytest.mark.parametrize(
    "make",
    [
        lambda p: put(p, b"other\n", 0o400),
        lambda p: put(p, MARKER, 0o400),
        lambda p: p.symlink_to("nowhere"),
        Path.mkdir,
    ],
    ids=["other", "same-bytes", "dangling-link", "directory"],
)
@pytest.mark.parametrize("when", ["before", "during-confirmation", "after-temp", "at-rename"])
def test_an_existing_or_racing_marker_is_never_replaced(made: Setup, make, when) -> None:
    placed = []

    def place() -> None:
        make(made.marker)
        placed.append(os.lstat(made.marker))

    if when == "before":
        place()
    elif when == "during-confirmation":
        made.during = place
    else:
        made.calls.before["fsync" if when == "after-temp" else "rename"] = place
    with pytest.raises(W.PublicationRefused) as caught:
        made.publish()
    assert caught.value.reason == "marker-exists" and not caught.value.temp_retained
    assert made.temps() == []
    after = os.lstat(made.marker)
    assert (after.st_ino, after.st_mtime_ns) == (placed[0].st_ino, placed[0].st_mtime_ns)


def test_the_real_rename_refuses_an_existing_target(made: Setup) -> None:
    put(made.directory / "source", b"new", 0o400)
    put(made.directory / "target", b"old", 0o400)
    fd = os.open(made.directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        with pytest.raises(FileExistsError):
            W.Syscalls().rename_noreplace(fd, "source", "target")
    finally:
        os.close(fd)
    assert (made.directory / "target").read_bytes() == b"old"


@pytest.mark.parametrize("number", [errno.ENOSYS, errno.EINVAL, errno.EPERM, errno.EIO])
def test_an_unsupported_or_failed_rename_has_no_fallback(made: Setup, number) -> None:
    made.calls.before["rename"] = lambda: (_ for _ in ()).throw(OSError(number, "no"))
    error = refused(made, "syscall-failed")
    assert (error.stage, error.error) == ("publish", errno.errorcode[number])


@pytest.mark.parametrize(
    "raised", [OSError(errno.EIO, "no"), InterruptedError(), KeyboardInterrupt()],
    ids=["eio", "eintr", "interrupt"],
)
def test_a_rename_that_happened_and_then_failed_needs_recovery(made: Setup, raised) -> None:
    def rename(dir_fd, source, target):
        made.calls.trace.append("rename")
        W.Syscalls.rename_noreplace(made.calls, dir_fd, source, target)
        raise raised

    made.calls.rename_noreplace = rename
    recovery(made, "syscall-failed" if type(raised) is OSError else "interrupted")
    assert made.marker.read_bytes() == MARKER


def test_a_failed_rename_whose_effect_cannot_be_seen_needs_recovery(made: Setup) -> None:
    def fail() -> None:
        # The rename fails, and so does every look after it.
        def stat_fails(name, *, dir_fd):
            raise OSError(errno.EIO, "no")

        made.calls.stat = stat_fails
        raise OSError(errno.EIO, "no")

    made.calls.before["rename"] = fail
    with pytest.raises(W.RecoveryRequired):
        made.publish()
    # Nothing is removed on an unknown outcome, the temporary file included.
    assert made.temps() == [TEMP] and not any(c.startswith("unlink") for c in made.calls.trace)


# --- the temporary file ------------------------------------------------------------------


def test_an_existing_temporary_name_refuses_and_is_left_alone(made: Setup) -> None:
    put(made.temp, b"someone else", 0o600)
    with pytest.raises(W.PublicationRefused) as caught:
        made.publish()
    assert (caught.value.error, caught.value.temp_retained) == ("EEXIST", False)
    assert made.temp.read_bytes() == b"someone else" and not made.marker.exists()


def test_a_temporary_name_holding_a_symlink_is_not_followed(made: Setup) -> None:
    made.temp.symlink_to(CANDIDATE_NAME)
    with pytest.raises(W.PublicationRefused):
        made.publish()
    assert made.temp.is_symlink() and made.candidate.read_bytes() == CANDIDATE


def test_earlier_leftovers_are_neither_used_nor_removed(made: Setup) -> None:
    leftover = made.directory / f".{MARKER_NAME}.publish-{'a' * 32}-{'b' * 32}"
    put(leftover, b"partial", 0o600)
    made.publish()
    assert leftover.read_bytes() == b"partial" and made.marker.read_bytes() == MARKER


@pytest.mark.parametrize(
    "result", [0, 1, len(MARKER) - 1, len(MARKER) + 1, -1, None, True],
    ids=["zero", "one", "short", "long", "negative", "none", "bool"],
)
def test_a_partial_or_zero_write_refuses_without_retry(made: Setup, result) -> None:
    writes = []

    def write(fd, data):
        writes.append(os.write(fd, data[:1]))
        return result

    made.calls.write = write
    refused(made, "short-write")
    assert len(writes) == 1


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda p: os.chmod(p, 0o600), "temporary-mode"),
        (lambda p: os.link(p, p.with_name("other")), "temporary-links"),
        (lambda p: rewrite(p, MARKER[:-1] + b" "), "temporary-changed"),
        (lambda p: rewrite(p, MARKER[:-1]), "temporary-changed"),
    ],
    ids=["mode", "linked", "rewritten", "truncated"],
)
def test_a_temporary_file_changed_before_publication_refuses(made: Setup, change, reason) -> None:
    made.calls.before["fsync"] = lambda: change(made.temp)
    refused(made, reason)


@pytest.mark.parametrize(
    ("make", "reason"),
    [
        (lambda p: replace(p, MARKER), "temporary-changed"),
        (_unlink_then(lambda p: p.symlink_to(CANDIDATE_NAME)), "temporary-symlink"),
    ],
    ids=["other-inode", "symlink"],
)
def test_another_object_at_the_temporary_name_is_not_removed(made: Setup, make, reason) -> None:
    made.calls.before["fsync"] = lambda: make(made.temp)
    with pytest.raises(W.PublicationRefused) as caught:
        made.publish()
    assert caught.value.temp_retained
    assert caught.value.reason == reason
    assert os.path.lexists(made.temp) and not made.marker.exists()
    assert f"unlink {TEMP}" not in made.calls.trace


def test_a_failed_cleanup_is_reported_not_hidden(made: Setup) -> None:
    made.calls.write = lambda fd, data: 0

    def unlink(name, *, dir_fd):
        raise OSError(errno.EIO, "no")

    made.calls.unlink = unlink
    with pytest.raises(W.PublicationRefused) as caught:
        made.publish()
    assert (caught.value.reason, caught.value.temp_retained) == ("short-write", True)
    assert made.temps() == [TEMP] and not made.marker.exists()


# --- after publication: never delete, never replace --------------------------------------


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda p: os.chmod(p, 0o600), "marker-mode"),
        (lambda p: os.link(p, p.with_name("other")), "marker-links"),
        (lambda p: rewrite(p, b"x" * len(MARKER)), "marker-changed"),
        (lambda p: replace(p, MARKER), "marker-changed"),
        (_unlink_then(lambda p: p.symlink_to(CANDIDATE_NAME)), "marker-symlink"),
        (_unlink_then(Path.mkdir), "marker-type"),
    ],
    ids=["mode", "linked", "rewritten", "replaced", "symlink", "directory"],
)
def test_a_marker_changed_before_read_back_needs_recovery(made: Setup, change, reason) -> None:
    made.calls.before["dirsync"] = lambda: change(made.marker)
    recovery(made, reason)


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda m: replace(m.candidate, CANDIDATE), "candidate-changed"),
        (lambda m: replace(m.lock, b"", 0o600), "lock-changed"),
        (lambda m: os.chmod(m.directory, 0o750), "directory-changed"),
    ],
    ids=["candidate", "lock", "directory"],
)
def test_a_change_around_the_publication_needs_recovery(made: Setup, change, reason) -> None:
    made.calls.before["dirsync"] = lambda: change(made)
    recovery(made, reason)


def test_a_marker_removed_before_read_back_needs_recovery(made: Setup) -> None:
    made.calls.before["dirsync"] = lambda: os.unlink(made.marker)
    with pytest.raises(W.RecoveryRequired) as caught:
        made.publish()
    assert caught.value.reason == "marker-missing" and not made.marker.exists()
    assert made.calls.trace.count("rename") == 1


def test_a_failed_directory_sync_needs_recovery(made: Setup) -> None:
    made.calls.before["dirsync"] = lambda: (_ for _ in ()).throw(OSError(errno.EIO, "no"))
    error = recovery(made, "syscall-failed")
    assert (error.stage, error.error) == ("directory-sync", "EIO")
    assert made.marker.read_bytes() == MARKER


# --- every call fails, one at a time -----------------------------------------------------


def _traced(tmp_path: Path) -> list[str]:
    base = tmp_path / "trace"
    base.mkdir(mode=0o700)
    made = Setup(base)
    made.publish()
    return made.calls.trace


@pytest.mark.parametrize("after", [False, True], ids=["no-effect", "after-effect"])
@pytest.mark.parametrize(
    "error",
    [OSError(errno.EIO, "no"), InterruptedError(errno.EINTR, "no"), KeyboardInterrupt(),
     SystemExit(1), MemoryError()],
    ids=["eio", "eintr", "interrupt", "exit", "memory"],
)
def test_each_call_of_a_publication_fails_closed(tmp_path: Path, error, after) -> None:
    trace = _traced(tmp_path)
    published_from = trace.index("rename")
    assert published_from > 20 and len(trace) - published_from > 10
    for number, call in enumerate(trace):
        base = tmp_path / f"at-{number}"
        base.mkdir(mode=0o700)
        made = Setup(base)
        made.calls.fault = (number, error, after)
        before = open_descriptors()
        with pytest.raises((W.PublicationRefused, W.RecoveryRequired)) as caught:
            made.publish()
        where = (number, call, caught.value.reason)
        published = number > published_from or (number == published_from and after)
        assert type(caught.value) is (
            W.RecoveryRequired if published else W.PublicationRefused
        ), where
        assert os.path.lexists(made.marker) is published, where
        if published:
            assert made.marker.read_bytes() == MARKER, where
            assert made.temps() == [], where
        else:
            # A temporary file is left only when reported. It is reported only
            # for a failure of its creation, which nothing can attribute,
            # whether or not the file was made.
            unknown = number == trace.index(f"open {TEMP}")
            assert caught.value.temp_retained is unknown, where
            assert made.temps() == ([TEMP] if unknown and after else []), where
        assert made.candidate.read_bytes() == CANDIDATE, where
        assert made.lock_is_free() and open_descriptors() == before, where


# --- crash points: the process stops with no handler running -----------------------------


@pytest.mark.parametrize(
    ("stop_before", "marker", "temp"),
    [
        ("write", False, b""),           # C2
        ("fsync", False, MARKER),        # C2/C3
        ("rename", False, MARKER),       # C3
        ("dirsync", True, None),         # C4
        (f"open {MARKER_NAME}", True, None),  # C5
    ],
    ids=["created", "written", "synced", "renamed", "directory-synced"],
)
def test_a_killed_writer_leaves_the_documented_state(made: Setup, stop_before, marker, temp) -> None:
    class Dies(Calls):
        def _call(self, kind, name, real):
            if stop_before in (kind, name):
                os._exit(7)
            return super()._call(kind, name, real)

    made.calls = Dies()
    child = os.fork()
    if child == 0:
        try:
            made.publish()
        finally:
            os._exit(9)
    assert os.waitstatus_to_exitcode(os.waitpid(child, 0)[1]) == 7
    assert made.lock_is_free()
    assert os.path.lexists(made.marker) is marker
    assert made.temps() == ([] if temp is None else [TEMP])
    if temp is not None:
        assert made.temp.read_bytes() == temp
        assert not stat.S_IMODE(os.lstat(made.temp).st_mode) & 0o077
    if marker:
        assert made.marker.read_bytes() == MARKER


# --- clocks and the deadline -------------------------------------------------------------


def test_the_deadline_is_a_short_constant_and_no_parameter() -> None:
    assert W.MAX_OBSERVATION_TO_PUBLICATION == timedelta(seconds=30)
    assert W.MAX_OBSERVATION_TO_PUBLICATION < P.MAX_APPROVAL_LIFETIME
    assert W.CLOCK_TOLERANCE == SECOND
    names = set(inspect.signature(W.publish_activation_marker).parameters)
    names |= {f.name for f in dataclasses.fields(W.PublicationPolicy)}
    assert not {n for n in names if "deadline" in n or "tolerance" in n or "max" in n}


def test_the_marker_size_bound_is_the_judgements_own() -> None:
    assert W._MAX_MARKER == H.MAX_ATTESTATION


def test_publication_at_the_deadline_passes(made: Setup) -> None:
    made.after_observation = W.MAX_OBSERVATION_TO_PUBLICATION
    made.publish()


def test_a_confirmation_too_old_to_publish_refuses(made: Setup) -> None:
    made.after_observation = W.MAX_OBSERVATION_TO_PUBLICATION + TICK
    error = refused(made, "deadline-exceeded")
    assert error.stage == "recheck"


@pytest.mark.parametrize("point", ["write", "fsync"])
def test_a_stall_before_the_rename_is_caught_by_the_recheck(made: Setup, point) -> None:
    made.calls.before[point] = lambda: made.clock.advance(W.MAX_OBSERVATION_TO_PUBLICATION)
    refused(made, "deadline-exceeded")
    assert "rename" not in made.calls.trace


@pytest.mark.parametrize("point", ["rename", "dirsync"])
def test_a_publication_that_finishes_late_needs_recovery(made: Setup, point) -> None:
    made.calls.before[point] = lambda: made.clock.advance(W.MAX_OBSERVATION_TO_PUBLICATION)
    recovery(made, "deadline-exceeded")


def test_a_candidate_expiring_before_the_rename_refuses(made: Setup) -> None:
    made.calls.before["fsync"] = lambda: made.clock.advance(EXPIRES - made.clock.now)
    error = refused(made, "judgement-refused")
    assert "activation-candidate-expired" in error.problems


def _set(**changes):
    def change(clock: Clock) -> None:
        for name, value in changes.items():
            setattr(clock, name, value(clock) if callable(value) else value)

    return change


ANOMALIES = {
    # Behind even the read-back, the earliest reading there is.
    "wall-back": _set(now=READ_AT - TICK),
    "monotonic-back": _set(mono=999.0),
    # A wall clock stepped back would otherwise hide the age of the observation.
    "wall-behind-monotonic": _set(mono=lambda c: c.mono + 1.5),
    "wall-ahead-of-monotonic": _set(now=lambda c: c.now + 2 * SECOND),
    "naive": _set(now=lambda c: c.now.replace(tzinfo=None)),
    "not-a-time": _set(now=None),
    "nan": _set(mono=float("nan")),
    "infinite": _set(mono=float("inf")),
    "boolean": _set(mono=True),
    "text": _set(mono="1000"),
}


@pytest.mark.parametrize("anomaly", ANOMALIES)
@pytest.mark.parametrize("point", ["confirmation", "fsync", "dirsync"])
def test_a_clock_anomaly_fails_closed(made: Setup, anomaly, point) -> None:
    change = lambda: ANOMALIES[anomaly](made.clock)  # noqa: E731
    if point == "confirmation":
        made.during = change
        refused(made, "clock-anomaly")
    elif point == "fsync":
        made.calls.before["fsync"] = change
        refused(made, "clock-anomaly")
    else:
        made.calls.before["dirsync"] = change
        recovery(made, "clock-anomaly")


@pytest.mark.parametrize("which", ["clock", "monotonic"])
def test_a_failing_clock_refuses(made: Setup, which) -> None:
    def broken():
        raise OSError("no clock")

    refused(made, "clock-anomaly", **{which: broken})
    assert made.confirmed == []


def test_a_naive_first_reading_refuses(made: Setup) -> None:
    refused(made, "clock-anomaly", clock=lambda: READ_AT.replace(tzinfo=None))


# --- the superseded trust-model record --------------------------------------------------


@pytest.mark.parametrize(
    ("layers", "expected"),
    [
        (3, "mount-residual-trust-model"),
        (2, "host-attestation-model"),
        (1, "activation-marker-model"),
    ],
)
@pytest.mark.parametrize(
    ("under", "_pin"),
    [(under_version_3, pin_version_3), (under_version_4, pin_version_4),
     (under_version_5, pin_version_5), (under_version_6, pin_version_6),
     (under_version_7, pin_version_7)],
    ids=["version-3", "version-4", "version-5", "version-6", "version-7"],
)
def test_nothing_naming_a_superseded_trust_model_is_published(
    made: Setup, under, _pin, layers, expected
) -> None:
    residual, pre_issue, made.marker_bytes = under(layers=layers)
    error = refused(
        made, "judgement-refused",
        request=made.request(mount_residual=residual, pre_issue=pre_issue),
    )
    assert expected in error.problems
    assert "rename" not in made.calls.trace


@pytest.mark.parametrize(
    ("under", "pin"),
    [(under_version_3, pin_version_3), (under_version_4, pin_version_4),
     (under_version_5, pin_version_5), (under_version_6, pin_version_6),
     (under_version_7, pin_version_7)],
    ids=["version-3", "version-4", "version-5", "version-6", "version-7"],
)
def test_a_superseded_publication_differs_in_the_pin_alone(
    made: Setup, monkeypatch, under, pin
) -> None:
    residual, pre_issue, made.marker_bytes = under()
    pin(monkeypatch)
    made.publish(request=made.request(mount_residual=residual, pre_issue=pre_issue))
    assert made.marker.read_bytes() == made.marker_bytes


# --- confirmation and judgement ----------------------------------------------------------


@pytest.mark.parametrize(
    "raised", [ValueError("no"), OSError("no")], ids=["value", "os"]
)
def test_a_failing_confirmation_refuses(made: Setup, raised) -> None:
    def confirm(_read_back):
        raise raised

    refused(made, "confirmation-failed", confirm=confirm)


def test_an_interrupted_confirmation_refuses(made: Setup) -> None:
    def confirm(_read_back):
        raise KeyboardInterrupt

    error = refused(made, "interrupted", confirm=confirm)
    assert type(error.__cause__) is KeyboardInterrupt and made.lock_is_free()


@pytest.mark.parametrize(
    "returned",
    [None, True, MARKER, (MARKER, LATE_EVIDENCE),
     W.Confirmation(marker=None, evidence=LATE_EVIDENCE),
     W.Confirmation(marker=bytearray(MARKER), evidence=LATE_EVIDENCE)],
    ids=["none", "true", "bytes", "tuple", "no-marker", "bytearray"],
)
def test_a_malformed_confirmation_refuses(made: Setup, returned) -> None:
    refused(made, "confirmation-malformed", confirm=lambda _r: returned)


@pytest.mark.parametrize(
    ("marker", "evidence"),
    [
        (MARKER[:-1], LATE_EVIDENCE),
        (b"", LATE_EVIDENCE),
        (canonical({**marker_document(), "candidate_sha256": "0" * 64}), LATE_EVIDENCE),
        (MARKER, ()),
        (MARKER, None),
    ],
    ids=["truncated", "empty", "other-candidate", "no-evidence", "none-evidence"],
)
def test_a_marker_the_judgement_refuses_is_not_published(made: Setup, marker, evidence) -> None:
    def confirm(read_back):
        made.confirm(read_back)
        return W.Confirmation(marker=marker, evidence=evidence)

    error = refused(made, "judgement-refused", confirm=confirm)
    assert error.problems and f"open {TEMP}" not in made.calls.trace


def test_a_marker_made_before_this_read_back_is_refused(made: Setup) -> None:
    made.clock.advance(TICK)
    error = refused(made, "judgement-refused")
    assert "activation-marker-read-back" in error.problems


@pytest.mark.parametrize(
    "changes",
    [{"activation_id": "rp11-act-x"}, {"host": None}, {"mounts": ()}, {"pre_issue": None}],
    ids=["activation", "host", "mounts", "pre-issue"],
)
def test_a_malformed_request_input_is_refused_by_the_judgement(made: Setup, changes) -> None:
    refused(made, "judgement-refused", request=made.request(**changes))


# --- identities, policy and other arguments ----------------------------------------------


@pytest.mark.parametrize(
    ("policy", "request_changes", "reason"),
    [
        ({"writer_uids": frozenset({os.geteuid() + 1})}, {}, "writer-unauthorized"),
        ({"attestors": frozenset({("Other", "role")})}, {}, "attestor-unauthorized"),
        ({"confirmers": frozenset({("Other", "role")})}, {}, "confirmer-unauthorized"),
        ({}, {"attestor": None}, "attestor-unauthorized"),
        ({}, {"confirmer": ATTESTOR}, "confirmer-unauthorized"),
        ({}, {"attempt": None}, "request"),
    ],
    ids=["writer", "attestor", "confirmer", "no-attestor", "wrong-confirmer", "no-attempt"],
)
def test_unlisted_identities_refuse_before_the_filesystem(
    made: Setup, policy, request_changes, reason
) -> None:
    refused(
        made, reason, policy=made.policy(**policy), request=made.request(**request_changes)
    )
    assert set(made.calls.trace) <= {"geteuid"}


@pytest.mark.parametrize("nonce", ["", "5" * 31, "G" * 32, "../" + "5" * 29, None, 5])
def test_a_malformed_nonce_refuses(made: Setup, nonce) -> None:
    refused(made, "nonce", nonce=lambda: nonce)


BAD_POLICY = {
    "directory": ["relative", "/", "/a/../b", "/a//b", "/a/", None],
    "lock_name": ["", ".hidden", ".lock.", ".LOCK", "..lock", "a/b", "..", MARKER_NAME, None],
    "candidate_name": ["", ".hidden", ".lock", LOCK, "x" * 65],
    "marker_name": ["", ".hidden", ".lock", CANDIDATE_NAME, "a\0b"],
    "owner_uid": [-1, True, None, 2**32 - 1],
    "owner_gid": [-1, True, None],
    "directory_mode": [0o770, 0o702, 0o500, 0o1700, True],
    "file_mode": [0o620, 0o200, 0o4400, None],
    "lock_mode": [0o666, 0, None],
    "ancestor_uids": [{0}, frozenset({-1}), None],
    "sticky_ancestors": [{"/tmp"}, frozenset({"tmp"}), None],
    "writer_uids": [frozenset(), {0}, None],
    "attestors": [frozenset(), frozenset({"x"}), frozenset({("x", "")}), None],
    "confirmers": [frozenset(), frozenset({("x",)}), None],
    "retention": [timedelta(0), -SECOND, 30, None],
}


@pytest.mark.parametrize(
    ("field", "value"), [(f, v) for f, values in BAD_POLICY.items() for v in values]
)
def test_a_malformed_policy_refuses(made: Setup, field, value) -> None:
    with pytest.raises(W.PublicationRefused) as caught:
        made.policy(**{field: value})
    assert caught.value.reason == "policy"


def test_every_open_decision_is_a_required_input_without_a_default() -> None:
    assert {f.name for f in dataclasses.fields(W.PublicationPolicy)} == set(BAD_POLICY)
    for kind in (W.PublicationPolicy, W.PublicationRequest, W.Confirmation):
        assert all(
            f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING
            for f in dataclasses.fields(kind)
        )
    parameters = inspect.signature(W.publish_activation_marker).parameters
    assert tuple(parameters) == (
        "policy", "request", "confirm", "clock", "monotonic", "nonce", "syscalls",
    )
    assert all(p.default is inspect.Parameter.empty for p in parameters.values())


@pytest.mark.parametrize("which", ["policy", "request"])
def test_another_type_of_policy_or_request_refuses(made: Setup, which) -> None:
    arguments = {"policy": made.policy(), "request": made.request(), which: object()}
    refused(made, "request", **arguments)
    assert made.calls.trace == []


# --- containment -------------------------------------------------------------------------


def test_an_exercised_writer_removes_no_refusal(made: Setup) -> None:
    made.publish()
    assert P.HOST_UNATTESTED == ("mount-residual-host-unattested",)


def test_the_module_has_no_entry_point_chooses_no_path_and_nothing_imports_it() -> None:
    source = MODULE.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module or "." for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {
        "__future__", "ctypes", "errno", "fcntl", "hashlib", "math", "os", "re", "stat",
        "dataclasses", "datetime", "typing", ".",
    }
    assert "__main__" not in source
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not (names | attributes) & {
        "environ", "getenv", "argv", "run_pass_a", "HOST_UNATTESTED", "rename", "replace",
        "link", "mkdir", "utcnow", "time",
    }
    assert "now" not in attributes
    # The only absolute path is the root every walk starts from.
    constants = [
        n.value for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and isinstance(n.value, str)
        and n.value.startswith("/") and "\n" not in n.value
    ]
    assert set(constants) == {"/"}
    # Imports only; a name assembled at run time is not seen.
    for relative in ("infra", "tools", "application", "adapters", "domain", "ext", "models",
                     "helpers", "connectors", "main.py", "config.py"):
        target = ROOT / relative
        for path in [target] if target.is_file() else target.rglob("*.py"):
            if path == MODULE or "__pycache__" in path.parts:
                continue
            # Its importers, the unwired reconciliation reader and the unwired held-lock
            # orchestrator, share its mechanics (their own tests hold that nothing
            # imports either).
            if path in (
                ROOT / "tools/rp11_marker_recovery.py",
                ROOT / "tools/rp11_evidence_publication.py",
            ):
                continue
            assert not [
                node for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                if isinstance(node, (ast.Import, ast.ImportFrom))
                and "rp11_marker_publication" in ast.dump(node)
            ], path
