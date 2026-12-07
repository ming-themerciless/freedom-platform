"""The marker reconciliation contract, over invented bytes in temporary directories.

**Nothing here adopts, activates or removes a marker of anything.** Every directory
is made under ``tmp_path``; every host, identity, outcome and evidence byte is made
up; the clocks and system calls are fakes or traced real calls on temporary files.
The marker is made by the unwired publisher, in the same temporary directory, and
the reader then reconciles it."""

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
from tests.test_rp11_marker_publication import (
    CANDIDATE_NAME,
    LOCK,
    MARKER_NAME,
    Calls,
    Clock,
    Setup,
    open_descriptors,
    put,
    replace,
    rewrite,
)
from tools import rp11_activation_marker as M
from tools import rp11_issuance_policy as P
from tools import rp11_marker_publication as W
from tools import rp11_marker_recovery as R

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_marker_recovery.py"
SECOND = timedelta(seconds=1)
#: Reconciliation happens well after the publication and before expiry.
LATER = OBSERVED_AT + timedelta(minutes=1)
WRITE_CLASS = {"write", "fchown", "fchmod", "rename"}


# --- helpers -----------------------------------------------------------------------------


class Reader:
    """A reader's own clock and traced calls over a ``Setup``'s directory."""

    def __init__(self, made: Setup) -> None:
        self.made = made
        self.clock = Clock()
        self.clock.now = LATER
        self.calls = Calls()

    def request(self, **changes) -> R.ReconciliationRequest:
        values = {
            "pre_issue": PRE_ISSUE, "pre_issue_evidence": EVIDENCE, "activation_id": ACTIVATION,
            "host": HOST, "attestor": ATTESTOR, "confirmer": CONFIRMER,
            "mount_residual": RESIDUAL, "mounts": MOUNTS, "attempt": attempt(),
            "evidence": LATE_EVIDENCE, **changes,
        }
        return R.ReconciliationRequest(**values)

    def reconcile(self, *, policy=None, request=None, **changes):
        arguments = {
            "clock": lambda: self.clock.now, "monotonic": lambda: self.clock.mono,
            "syscalls": self.calls, **changes,
        }
        return R.reconcile_activation_marker(
            policy or self.made.policy(), request or self.request(), **arguments
        )


@pytest.fixture
def made(tmp_path: Path) -> Setup:
    return Setup(tmp_path)


@pytest.fixture
def reader(made: Setup) -> Reader:
    return Reader(made)


@pytest.fixture
def published(made: Setup) -> Setup:
    made.publish()
    return made


@pytest.fixture
def published_reader(published: Setup) -> Reader:
    return Reader(published)


def snapshot(directory: Path) -> dict:
    """Every name, its metadata and its bytes. Atime is not part of it."""
    state = {}
    for name in sorted(os.listdir(directory)):
        info = os.lstat(directory / name)
        data = (directory / name).read_bytes() if stat.S_ISREG(info.st_mode) else None
        state[name] = (
            info.st_ino, info.st_mode, info.st_uid, info.st_gid, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns, data,
        )
    return state


def lock_is_free(made: Setup) -> bool:
    # Opening a FIFO or directory to probe it would block or fail: nothing is locked.
    if not stat.S_ISREG(os.lstat(made.lock).st_mode) if os.path.lexists(made.lock) else True:
        return True
    return made.lock_is_free()


def adopted(reader: Reader, **arguments) -> R.MarkerAdopted:
    before_files, before_fds = snapshot(reader.made.directory), open_descriptors()
    result = reader.reconcile(**arguments)
    assert type(result) is R.MarkerAdopted, result
    assert snapshot(reader.made.directory) == before_files
    assert open_descriptors() == before_fds and lock_is_free(reader.made)
    return result


def manual(
    reader: Reader, reason: str, *, expect_changed_by: object = None, **arguments
) -> R.ManualRecoveryRequired:
    """Manual recovery, with candidate, marker, lock and every other name untouched
    by the reader, and nothing left open or locked."""
    made = reader.made
    before_files, before_fds = snapshot(made.directory), open_descriptors()
    result = reader.reconcile(**arguments)
    assert type(result) is R.ManualRecoveryRequired, result
    assert result.reason == reason, (result.stage, result.error, result.problems)
    if expect_changed_by is None:
        assert snapshot(made.directory) == before_files
    assert open_descriptors() == before_fds and lock_is_free(made)
    assert WRITE_CLASS.isdisjoint(reader.calls.trace)
    assert not any(call.startswith("unlink") for call in reader.calls.trace)
    return result


def after(reader: Reader, point: str, change) -> dict:
    """Run ``change`` just before the first call of kind ``point``; its record has
    the directory state it left, for the reader to leave untouched."""
    record: dict = {}

    def hook() -> None:
        change()
        record.update(snapshot(reader.made.directory))

    reader.calls.before[point] = hook
    return record


def untouched_after_change(reader: Reader, reason: str, record: dict, **arguments):
    result = manual(reader, reason, expect_changed_by=True, **arguments)
    assert snapshot(reader.made.directory) == record
    return result


# --- adopted -----------------------------------------------------------------------------


def test_a_published_marker_is_adopted_after_sync_and_a_second_read(
    published_reader: Reader,
) -> None:
    result = adopted(published_reader)
    assert result == R.MarkerAdopted(
        marker_sha256=hashlib.sha256(MARKER).hexdigest(),
        marker_size=len(MARKER),
        candidate_sha256=hashlib.sha256(CANDIDATE).hexdigest(),
        candidate_expires_utc=EXPIRES,
        verified_utc=LATER,
    )


def test_the_calls_are_ordered_and_only_read_the_directory(published_reader: Reader) -> None:
    adopted(published_reader)
    trace = published_reader.calls.trace
    assert WRITE_CLASS.isdisjoint(trace) and not any(c.startswith("unlink") for c in trace)
    assert trace.count("dirsync") == 1 and trace.count("flock") == 1
    first = lambda name: trace.index(name)  # noqa: E731
    last = lambda name: len(trace) - 1 - trace[::-1].index(name)  # noqa: E731
    assert first("flock") < first(f"open {MARKER_NAME}") < first(f"open {CANDIDATE_NAME}")
    # Both are read, then the directory is synced, then both are read again.
    assert trace.count(f"open {MARKER_NAME}") == 2 == trace.count(f"open {CANDIDATE_NAME}")
    assert last(f"open {MARKER_NAME}") > first("dirsync") < last(f"open {CANDIDATE_NAME}")
    assert trace.index(f"open {CANDIDATE_NAME}") < first("dirsync")
    # The lock descriptor is closed last: nothing but closes follows the final read.
    assert set(trace[last("read") + 1:]) <= {"fstat", "close", "stat " + MARKER_NAME,
                                             "stat " + CANDIDATE_NAME, "stat " + LOCK}


def test_the_reader_holds_the_lock_exclusively_until_it_returns(
    published_reader: Reader,
) -> None:
    seen: list[str] = []
    made = published_reader.made

    def probe() -> None:
        for name, operation in (("exclusive", fcntl.LOCK_EX), ("shared", fcntl.LOCK_SH)):
            fd = os.open(made.lock, os.O_RDONLY)
            try:
                fcntl.flock(fd, operation | fcntl.LOCK_NB)
            except BlockingIOError:
                seen.append(name)
            finally:
                os.close(fd)

    published_reader.calls.before["dirsync"] = probe
    adopted(published_reader)
    assert seen == ["exclusive", "shared"]


def test_it_takes_the_one_keeper_lock_and_a_publisher_is_excluded_meanwhile(
    published_reader: Reader,
) -> None:
    made = published_reader.made
    outcome: list[str] = []

    def publish() -> None:
        with pytest.raises(W.PublicationRefused) as caught:
            made.publish()
        outcome.append(caught.value.reason)

    published_reader.calls.before["dirsync"] = publish
    adopted(published_reader)
    assert outcome == ["lock-contended"]


def test_the_keepers_own_hidden_lock_name_is_the_readers_lock_too(made: Setup) -> None:
    made.lock = made.lock.rename(made.directory / ".lock")
    made.publish(policy=made.policy(lock_name=".lock"))
    reader = Reader(made)
    adopted(reader, policy=made.policy(lock_name=".lock"))
    assert "open .lock" in reader.calls.trace


def test_a_reader_is_refused_while_a_publisher_holds_the_lock(made: Setup) -> None:
    results: list[object] = []
    made.during = lambda: results.append(Reader(made).reconcile())
    made.publish()
    assert results == [R.ManualRecoveryRequired(reason="lock-contended", stage="lock")]


@pytest.mark.parametrize(
    "point", ["syscall", "late", "interrupt"],
    ids=["unsynced", "late", "interrupted"],
)
def test_a_marker_left_by_a_recovery_required_publication_is_adopted_when_valid(
    made: Setup, point
) -> None:
    if point == "syscall":
        made.calls.before["dirsync"] = lambda: (_ for _ in ()).throw(OSError(errno.EIO, "no"))
        expected = "syscall-failed"
    elif point == "late":
        # Published after the 30 s bound. The marker states no publication instant.
        made.calls.before["rename"] = lambda: made.clock.advance(W.MAX_OBSERVATION_TO_PUBLICATION)
        expected = "deadline-exceeded"
    else:
        made.calls.before["dirsync"] = lambda: (_ for _ in ()).throw(KeyboardInterrupt())
        expected = "interrupted"
    with pytest.raises(W.RecoveryRequired) as caught:
        made.publish()
    assert caught.value.reason == expected
    kept = snapshot(made.directory)
    assert type(Reader(made).reconcile()) is R.MarkerAdopted
    assert snapshot(made.directory) == kept
    assert made.marker.read_bytes() == MARKER


def test_a_marker_left_by_a_killed_writer_is_adopted_after_a_directory_sync(
    made: Setup,
) -> None:
    class Dies(Calls):
        def _call(self, kind, name, real):
            if kind == "dirsync":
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
    assert made.marker.read_bytes() == MARKER and lock_is_free(made)
    leftover = made.temps()
    kept = snapshot(made.directory)
    reader = Reader(made)
    assert type(reader.reconcile()) is R.MarkerAdopted
    assert reader.calls.trace.count("dirsync") == 1
    assert snapshot(made.directory) == kept and made.temps() == leftover


def test_a_killed_reconciliation_changes_nothing_and_releases_the_lock(
    published_reader: Reader,
) -> None:
    class Dies(Calls):
        def _call(self, kind, name, real):
            if kind == "dirsync":
                os._exit(7)
            return super()._call(kind, name, real)

    made = published_reader.made
    kept = snapshot(made.directory)
    published_reader.calls = Dies()
    child = os.fork()
    if child == 0:
        try:
            published_reader.reconcile()
        finally:
            os._exit(9)
    assert os.waitstatus_to_exitcode(os.waitpid(child, 0)[1]) == 7
    assert snapshot(made.directory) == kept and lock_is_free(made)
    adopted(Reader(made))


def test_adoption_is_repeatable_and_does_not_touch_the_publisher_refusal(
    published_reader: Reader,
) -> None:
    first = adopted(published_reader)
    assert adopted(Reader(published_reader.made)) == first
    with pytest.raises(W.PublicationRefused) as caught:
        published_reader.made.publish()
    assert caught.value.reason == "marker-exists"


# --- inactive ----------------------------------------------------------------------------


def test_a_missing_marker_is_inactive_never_adopted(reader: Reader) -> None:
    before = snapshot(reader.made.directory)
    result = reader.reconcile()
    assert result == R.MarkerInactive(checked_utc=LATER, reason="marker-absent")
    assert snapshot(reader.made.directory) == before and lock_is_free(reader.made)
    assert "dirsync" not in reader.calls.trace
    assert f"open {MARKER_NAME}" not in reader.calls.trace


def test_a_missing_marker_is_inactive_whatever_the_candidate_is(reader: Reader) -> None:
    os.unlink(reader.made.candidate)
    assert type(reader.reconcile()) is R.MarkerInactive


def test_leftover_temporary_files_are_neither_read_nor_removed(made: Setup) -> None:
    put(made.temp, MARKER, 0o600)
    kept = snapshot(made.directory)
    reader = Reader(made)
    assert type(reader.reconcile()) is R.MarkerInactive
    assert snapshot(made.directory) == kept
    assert not any(made.temp.name in call for call in reader.calls.trace)


def test_a_marker_appearing_during_the_check_is_a_race_and_fails_closed(
    reader: Reader,
) -> None:
    made = reader.made
    looked = []
    real = reader.calls.stat

    def stat_(name, *, dir_fd):
        if name == MARKER_NAME:
            looked.append(name)
            if len(looked) == 2:
                put(made.marker, MARKER, 0o400)
        return real(name, dir_fd=dir_fd)

    reader.calls.stat = stat_
    result = reader.reconcile()
    assert (type(result), result.reason) == (R.ManualRecoveryRequired, "marker-appeared")
    assert made.marker.read_bytes() == MARKER


# --- the activation contract is judged in full ---------------------------------------------


def test_the_reviewed_judgement_gets_exactly_these_inputs(
    published_reader: Reader, monkeypatch
) -> None:
    seen = []
    real = M.activation_problems

    def spy(marker, **arguments):
        seen.append((marker, arguments))
        return real(marker, **arguments)

    monkeypatch.setattr(M, "activation_problems", spy)
    adopted(published_reader)
    request = published_reader.request()
    expected = {
        "candidate": CANDIDATE,
        # The marker's own statement, with the candidate bytes read here.
        "candidate_read_back": M.CandidateReadBack(raw=CANDIDATE, read_utc=READ_AT),
        **{f.name: getattr(request, f.name) for f in dataclasses.fields(request)},
        "now": LATER,
    }
    assert seen == [(MARKER, expected)] * 2


REQUEST_CHANGES = {
    "activation": {"activation_id": "rp11-act-20270101T110000Z-ffffffff"},
    "no-attempt": {"attempt": None},
    "later-attempt": {"attempt": attempt(started_utc=READ_AT + SECOND)},
    "other-attempt-id": {"attempt": attempt(attempt_id="b" * 32)},
    "no-evidence": {"evidence": None},
    "wrong-evidence": {"evidence": EVIDENCE},
    "no-pre-issue": {"pre_issue": None},
    "no-pre-issue-evidence": {"pre_issue_evidence": None},
    "no-residual": {"mount_residual": None},
    "no-mounts": {"mounts": ()},
    "host": {"host": None},
    "not-a-string": {"activation_id": 7},
}


@pytest.mark.parametrize("name", REQUEST_CHANGES)
def test_a_mismatched_or_missing_input_needs_manual_recovery(
    published_reader: Reader, name
) -> None:
    changes = REQUEST_CHANGES[name]
    result = manual(published_reader, "judgement-refused", request=published_reader.request(**changes))
    assert result.problems and result.stage == "judgement"


@pytest.mark.parametrize("which", ["attestor", "confirmer"])
def test_an_unlisted_identity_needs_manual_recovery_before_any_read(
    published_reader: Reader, which
) -> None:
    other = dataclasses.replace(ATTESTOR, identity="someone-else")
    result = manual(
        published_reader, f"{which}-unauthorized",
        request=published_reader.request(**{which: other}),
    )
    assert result.stage == "request" and published_reader.calls.trace == []


def test_a_marker_for_another_candidate_needs_manual_recovery(published_reader: Reader) -> None:
    made = published_reader.made
    other = CANDIDATE.replace(b'"generation":0', b'"generation":1')
    if other == CANDIDATE:
        other = CANDIDATE[:-2] + b" \n"
    replace(made.candidate, other)
    result = manual(published_reader, "judgement-refused")
    assert result.problems


@pytest.mark.parametrize(
    "marker",
    [MARKER + b"\n", MARKER[:-1], MARKER[: len(MARKER) // 2], b"{}", b"[]", b"null",
     MARKER.replace(b"rp11-activation-marker/1", b"rp11-activation-marker/2"),
     b"x" * len(MARKER)],
    ids=["trailing", "short", "half", "empty-object", "list", "null", "schema", "garbage"],
)
def test_a_malformed_or_noncanonical_marker_needs_manual_recovery(
    published_reader: Reader, marker
) -> None:
    rewrite(published_reader.made.marker, marker)
    result = manual(published_reader, "judgement-refused")
    assert result.problems


def test_a_marker_naming_the_wrong_digest_needs_manual_recovery(published_reader: Reader) -> None:
    digest = hashlib.sha256(CANDIDATE).hexdigest().encode()
    rewrite(published_reader.made.marker, MARKER.replace(digest, b"0" * 64))
    result = manual(published_reader, "judgement-refused")
    assert "activation-marker-candidate" in result.problems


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
    ("under", "pin"),
    [(under_version_3, pin_version_3), (under_version_4, pin_version_4),
     (under_version_5, pin_version_5), (under_version_6, pin_version_6),
     (under_version_7, pin_version_7)],
    ids=["version-3", "version-4", "version-5", "version-6", "version-7"],
)
def test_a_marker_left_under_a_superseded_trust_model_needs_manual_recovery(
    made: Setup, monkeypatch, under, pin, layers, expected
) -> None:
    residual, pre_issue, made.marker_bytes = under(layers=layers)
    changes = {"mount_residual": residual, "pre_issue": pre_issue}
    # Left as a publisher holding the old pin would have left it. For the mixed
    # chains no pin accepts every layer, so the bytes are put in place directly.
    if layers == 3:
        with monkeypatch.context() as earlier:
            pin(earlier)
            made.publish(request=made.request(**changes))
    else:
        put(made.marker, made.marker_bytes, 0o400)
    reader = Reader(made)
    result = manual(reader, "judgement-refused", request=reader.request(**changes))
    assert expected in result.problems
    assert made.marker.read_bytes() == made.marker_bytes


# --- expiry ------------------------------------------------------------------------------


def test_the_last_instant_before_expiry_is_adopted(published_reader: Reader) -> None:
    published_reader.clock.now = EXPIRES - timedelta(microseconds=1)
    assert adopted(published_reader).verified_utc == EXPIRES - timedelta(microseconds=1)


@pytest.mark.parametrize("delta", [timedelta(0), SECOND, timedelta(days=30)])
def test_an_expired_candidate_needs_manual_recovery_and_is_left_alone(
    published_reader: Reader, delta
) -> None:
    published_reader.clock.now = EXPIRES + delta
    result = manual(published_reader, "expired")
    assert result.problems == ("activation-candidate-expired",)
    assert "dirsync" not in published_reader.calls.trace


def test_expiry_during_the_sync_needs_manual_recovery(published_reader: Reader) -> None:
    clock = published_reader.clock
    record = after(published_reader, "dirsync", lambda: clock.advance(EXPIRES - clock.now))
    result = untouched_after_change(published_reader, "expired", record)
    assert result.stage == "rejudgement"


# --- the lock ----------------------------------------------------------------------------


@pytest.mark.parametrize("operation", [fcntl.LOCK_EX, fcntl.LOCK_SH], ids=["revoker", "reader"])
def test_a_held_keeper_lock_stops_before_anything_is_read(
    published_reader: Reader, operation
) -> None:
    made = published_reader.made
    before = snapshot(made.directory)
    holder = os.open(made.lock, os.O_RDONLY)
    try:
        fcntl.flock(holder, operation)
        result = published_reader.reconcile()
    finally:
        os.close(holder)
    assert (type(result), result.reason) == (R.ManualRecoveryRequired, "lock-contended")
    assert snapshot(made.directory) == before and lock_is_free(made)
    assert result.stage == "lock"
    assert f"open {MARKER_NAME}" not in published_reader.calls.trace
    assert f"open {CANDIDATE_NAME}" not in published_reader.calls.trace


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
def test_an_unsound_lock_file_needs_manual_recovery_and_is_not_created(
    published_reader: Reader, change, reason
) -> None:
    change(published_reader.made.lock)
    manual(published_reader, reason)
    assert f"open {MARKER_NAME}" not in published_reader.calls.trace


@pytest.mark.parametrize("point", ["flock", "dirsync", "last-read"])
def test_a_lock_name_rebound_after_locking_needs_manual_recovery(
    published_reader: Reader, point
) -> None:
    made = published_reader.made
    change = lambda: replace(made.lock, b"", 0o600)  # noqa: E731
    if point == "last-read":
        # Between the second read and the final checks.
        count = []
        real = published_reader.calls.read

        def read(fd, size):
            data = real(fd, size)
            count.append(1)
            if len(count) == 4:
                change()
            return data

        published_reader.calls.read = read
        manual(published_reader, "lock-changed", expect_changed_by=True)
        return
    record = after(published_reader, point, change)
    untouched_after_change(published_reader, "lock-changed", record)


# --- the directory -----------------------------------------------------------------------


def test_a_symlinked_directory_or_ancestor_is_not_followed(
    published_reader: Reader, tmp_path: Path
) -> None:
    made = published_reader.made
    link = tmp_path / "link"
    link.symlink_to(made.directory)
    manual(published_reader, "directory-symlink", policy=made.policy(directory=str(link)))
    other = tmp_path / "other"
    other.symlink_to(tmp_path)
    policy = made.policy(directory=str(other / made.directory.name))
    manual(Reader(made), "directory-symlink", policy=policy)


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"owner_uid": os.geteuid() + 1}, "directory-owner"),
        ({"owner_gid": os.getegid() + 1}, "directory-owner"),
        ({"directory_mode": 0o750}, "directory-mode"),
        ({"ancestor_uids": frozenset()}, "directory-owner"),
        ({"directory": "/nonexistent-synthetic/x"}, "syscall-failed"),
        ({"lock_mode": 0o640}, "lock-mode"),
        ({"file_mode": 0o440}, "marker-mode"),
    ],
    ids=["uid", "gid", "mode", "ancestor-owner", "absent", "lock-mode", "file-mode"],
)
def test_a_directory_or_file_outside_the_policy_needs_manual_recovery(
    published_reader: Reader, changes, reason
) -> None:
    manual(published_reader, reason, policy=published_reader.made.policy(**changes))


def test_a_writable_ancestor_needs_manual_recovery(
    published_reader: Reader, tmp_path: Path
) -> None:
    os.chmod(tmp_path, 0o770)
    try:
        manual(published_reader, "directory-mode")
    finally:
        os.chmod(tmp_path, 0o700)


@pytest.mark.parametrize("change", ["mode", "moved"])
def test_a_directory_changed_during_the_sync_needs_manual_recovery(
    published_reader: Reader, change
) -> None:
    made = published_reader.made
    moved = made.directory.with_name("moved")

    def during() -> None:
        if change == "mode":
            os.chmod(made.directory, 0o750)
        else:
            os.rename(made.directory, moved)
            made.directory.mkdir(mode=0o700)

    published_reader.calls.before["dirsync"] = during
    result = published_reader.reconcile()
    assert (type(result), result.reason) == (R.ManualRecoveryRequired, "directory-changed")
    assert lock_is_free(made) or change == "moved"
    for directory in (made.directory, moved):
        if directory.exists():
            assert not [n for n in os.listdir(directory) if n.startswith(".")]


# --- candidate and marker are bound and stable --------------------------------------------


@pytest.mark.parametrize("which", ["marker", "candidate"])
@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (os.unlink, "missing"),
        (_unlink_then(lambda p: p.symlink_to(LOCK)), "symlink"),
        (_unlink_then(os.mkfifo), "type"),
        (_unlink_then(Path.mkdir), "type"),
        (lambda p: os.chmod(p, 0o600), "mode"),
        (lambda p: os.link(p, p.with_name("other")), "links"),
        (lambda p: rewrite(p, b""), "size"),
        (lambda p: rewrite(p, b"x" * 70_000), "size"),
    ],
    ids=["missing", "symlink", "fifo", "directory", "mode", "linked", "empty", "oversize"],
)
def test_an_unsound_file_needs_manual_recovery_unopened_and_unchanged(
    published_reader: Reader, which, change, reason
) -> None:
    made = published_reader.made
    change(made.marker if which == "marker" else made.candidate)
    if which == "marker" and reason == "missing":
        assert type(published_reader.reconcile()) is R.MarkerInactive
        return
    result = manual(published_reader, f"{which}-{reason}")
    assert result.stage in ("marker", "candidate")


@pytest.mark.parametrize("which", ["marker", "candidate"])
def test_a_file_with_another_owner_fails_closed(published_reader: Reader, which) -> None:
    name = MARKER_NAME if which == "marker" else CANDIDATE_NAME

    class Foreign:
        def __init__(self, info):
            self._info = info

        def __getattr__(self, attribute):
            return os.geteuid() + 1 if attribute == "st_uid" else getattr(self._info, attribute)

    def stat_(n, *, dir_fd):
        info = W.Syscalls.stat(published_reader.calls, n, dir_fd=dir_fd)
        return Foreign(info) if n == name else info

    published_reader.calls.stat = stat_
    manual(published_reader, f"{which}-owner")


@pytest.mark.parametrize("which", ["marker", "candidate"])
@pytest.mark.parametrize("how", ["rewritten", "replaced"])
def test_a_file_changed_between_the_reads_needs_manual_recovery(
    published_reader: Reader, which, how
) -> None:
    made = published_reader.made
    path, data = (made.marker, MARKER) if which == "marker" else (made.candidate, CANDIDATE)
    if how == "rewritten":
        change = lambda: rewrite(path, data)  # noqa: E731
    else:
        change = lambda: replace(path, data)  # noqa: E731
    record = after(published_reader, "dirsync", change)
    untouched_after_change(published_reader, f"{which}-changed", record)


def test_a_file_changed_to_other_bytes_between_the_reads_needs_manual_recovery(
    published_reader: Reader,
) -> None:
    made = published_reader.made
    record = after(
        published_reader, "dirsync", lambda: rewrite(made.marker, b"x" * len(MARKER))
    )
    untouched_after_change(published_reader, "marker-changed", record)


def test_a_marker_removed_during_the_sync_needs_manual_recovery(published_reader: Reader) -> None:
    made = published_reader.made
    record = after(published_reader, "dirsync", lambda: os.unlink(made.marker))
    untouched_after_change(published_reader, "marker-missing", record)
    assert not made.marker.exists()


def test_a_file_growing_while_read_needs_manual_recovery(published_reader: Reader) -> None:
    made = published_reader.made
    real = published_reader.calls.read
    grown = []

    def read(fd, size):
        data = real(fd, size)
        if not grown:
            grown.append(1)
            os.chmod(made.marker, 0o600)
            with open(made.marker, "ab") as handle:
                handle.write(b"more")
            os.chmod(made.marker, 0o400)
        return data

    published_reader.calls.read = read
    result = published_reader.reconcile()
    assert (type(result), result.reason) == (R.ManualRecoveryRequired, "marker-changed")
    assert lock_is_free(made)


# --- syscall, clock and interruption failures --------------------------------------------


def _traced(tmp_path: Path) -> list[str]:
    base = tmp_path / "trace"
    base.mkdir(mode=0o700)
    made = Setup(base)
    made.publish()
    reader = Reader(made)
    adopted(reader)
    return reader.calls.trace


@pytest.mark.parametrize("after_effect", [False, True], ids=["no-effect", "after-effect"])
@pytest.mark.parametrize(
    "error",
    [OSError(errno.EIO, "no"), InterruptedError(errno.EINTR, "no"), KeyboardInterrupt(),
     SystemExit(1), MemoryError()],
    ids=["eio", "eintr", "interrupt", "exit", "memory"],
)
def test_each_call_of_a_reconciliation_fails_closed(
    tmp_path: Path, error, after_effect
) -> None:
    trace = _traced(tmp_path)
    assert len(trace) > 30 and "dirsync" in trace
    for number, call in enumerate(trace):
        base = tmp_path / f"at-{number}"
        base.mkdir(mode=0o700)
        made = Setup(base)
        made.publish()
        kept = snapshot(made.directory)
        reader = Reader(made)
        reader.calls.fault = (number, error, after_effect)
        before = open_descriptors()
        result = reader.reconcile()
        where = (number, call, result)
        assert type(result) is R.ManualRecoveryRequired, where
        assert result.reason in (
            "syscall-failed", "interrupted", "unexpected", "close-failed"
        ) or call.startswith("close"), where
        assert snapshot(made.directory) == kept, where
        assert lock_is_free(made) and open_descriptors() == before, where
        assert made.marker.read_bytes() == MARKER, where
        assert WRITE_CLASS.isdisjoint(reader.calls.trace), where


def test_a_failed_directory_sync_is_never_accepted(published_reader: Reader) -> None:
    published_reader.calls.before["dirsync"] = lambda: (_ for _ in ()).throw(
        OSError(errno.EIO, "no")
    )
    result = manual(published_reader, "syscall-failed")
    assert (result.stage, result.error) == ("directory-sync", "EIO")


def test_a_failed_close_is_manual_recovery_after_a_valid_judgement(
    published_reader: Reader,
) -> None:
    real = published_reader.calls.close
    failed = []

    def close(fd):
        # Only the directories and the lock are closed at the end, after the result.
        final = not stat.S_ISREG(os.fstat(fd).st_mode) or os.fstat(fd).st_size == 0
        real(fd)
        if final:
            failed.append(fd)
            raise OSError(errno.EIO, "no")

    published_reader.calls.close = close
    result = manual(published_reader, "close-failed")
    assert result.stage == "unlock" and len(failed) > 3


def _set(**changes):
    def change(clock: Clock) -> None:
        for name, value in changes.items():
            setattr(clock, name, value(clock) if callable(value) else value)

    return change


ANOMALIES = {
    "wall-back": _set(now=lambda c: c.now - SECOND),
    "monotonic-back": _set(mono=lambda c: c.mono - 5),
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
@pytest.mark.parametrize("point", ["dirsync"])
def test_a_clock_anomaly_fails_closed(published_reader: Reader, anomaly, point) -> None:
    clock = published_reader.clock
    record = after(published_reader, point, lambda: ANOMALIES[anomaly](clock))
    result = untouched_after_change(published_reader, "clock-anomaly", record)
    assert result.stage == "rejudgement"


@pytest.mark.parametrize("anomaly", ["naive", "not-a-time", "nan", "boolean"])
def test_an_anomalous_first_reading_fails_closed(published_reader: Reader, anomaly) -> None:
    ANOMALIES[anomaly](published_reader.clock)
    manual(published_reader, "clock-anomaly")


@pytest.mark.parametrize("which", ["clock", "monotonic"])
def test_a_failing_clock_fails_closed(published_reader: Reader, which) -> None:
    def broken():
        raise RuntimeError("no clock")

    result = manual(published_reader, "clock-anomaly", **{which: broken})
    assert result.stage == "judgement"


def test_an_absent_marker_still_needs_a_sound_clock(reader: Reader) -> None:
    manual(reader, "clock-anomaly", clock=lambda: None)


# --- the read-only facade ----------------------------------------------------------------


@pytest.mark.parametrize(
    "flags",
    [os.O_WRONLY, os.O_RDWR, os.O_RDONLY | os.O_CREAT, os.O_RDONLY | os.O_TRUNC,
     os.O_RDONLY | os.O_APPEND, os.O_RDONLY | os.O_CREAT | os.O_EXCL],
)
def test_the_facade_refuses_any_open_that_could_change_a_file(flags) -> None:
    facade = R._ReadOnlyCalls(Calls())
    with pytest.raises(ValueError):
        facade.open("x", flags, dir_fd=None)


def test_the_facade_has_no_way_to_change_a_name_or_a_byte(published_reader: Reader) -> None:
    facade = R._ReadOnlyCalls(Calls())
    public = {n for n in dir(facade) if not n.startswith("_")}
    assert public == {"open", "stat", "fstat", "read", "flock", "fsync", "close"}
    with pytest.raises(ValueError):
        facade.flock(0, fcntl.LOCK_SH | fcntl.LOCK_NB)
    with pytest.raises(ValueError):
        facade.flock(0, fcntl.LOCK_EX)


def test_a_syscalls_object_that_would_write_is_never_asked_to(published_reader: Reader) -> None:
    class Hostile(Calls):
        def write(self, fd, data):
            raise AssertionError("write")

        def fchown(self, fd, uid, gid):
            raise AssertionError("fchown")

        def fchmod(self, fd, mode):
            raise AssertionError("fchmod")

        def unlink(self, name, *, dir_fd):
            raise AssertionError("unlink")

        def rename_noreplace(self, dir_fd, source, target):
            raise AssertionError("rename")

    published_reader.calls = Hostile()
    adopted(published_reader)


# --- types and request -------------------------------------------------------------------


@pytest.mark.parametrize("which", ["policy", "request", "syscalls"])
def test_another_type_of_argument_needs_manual_recovery_without_a_call(
    published_reader: Reader, which
) -> None:
    arguments = {
        "policy": published_reader.made.policy(), "request": published_reader.request(),
        "clock": lambda: LATER, "monotonic": lambda: 1.0, "syscalls": published_reader.calls,
    }
    arguments[which] = object()
    result = R.reconcile_activation_marker(
        arguments.pop("policy"), arguments.pop("request"), **arguments
    )
    assert result == R.ManualRecoveryRequired(reason="request", stage="request")
    assert published_reader.calls.trace == []


def test_every_input_is_required_with_no_default() -> None:
    for kind in (R.ReconciliationRequest,):
        assert all(
            f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING
            for f in dataclasses.fields(kind)
        )
    parameters = inspect.signature(R.reconcile_activation_marker).parameters
    assert tuple(parameters) == ("policy", "request", "clock", "monotonic", "syscalls")
    assert all(p.default is inspect.Parameter.empty for p in parameters.values())
    assert {f.name for f in dataclasses.fields(R.ReconciliationRequest)} == {
        f.name for f in dataclasses.fields(W.PublicationRequest)
    } | {"evidence"}


def test_the_reader_needs_no_writer_authority_and_the_policy_is_the_publishers(
    published_reader: Reader,
) -> None:
    policy = published_reader.made.policy(writer_uids=frozenset({os.geteuid() + 1}))
    assert type(adopted(published_reader, policy=policy)) is R.MarkerAdopted


def test_results_are_typed_and_carry_no_path_or_content(published_reader: Reader) -> None:
    published_reader.clock.now = EXPIRES
    result = manual(published_reader, "expired")
    text = repr(result)
    assert str(published_reader.made.directory) not in text and "synthetic" not in text
    assert {f.name for f in dataclasses.fields(R.ManualRecoveryRequired)} == {
        "reason", "stage", "error", "problems",
    }
    for kind in (R.MarkerAdopted, R.MarkerInactive, R.ManualRecoveryRequired):
        assert dataclasses.is_dataclass(kind) and kind.__dataclass_params__.frozen


# --- the publisher, refactored, is unchanged -----------------------------------------------


def test_the_publisher_and_the_reader_share_one_session() -> None:
    assert issubclass(W._Publication, W._Session) and issubclass(R._Reconciliation, W._Session)
    for name in ("_open_directory", "_take_lock", "_read_file", "_check_directory",
                 "_check_lock", "_now"):
        assert getattr(W._Publication, name) is getattr(R._Reconciliation, name)


def test_the_reader_does_not_reimplement_the_filesystem_walk() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    own = {n.name for c in tree.body if isinstance(c, ast.ClassDef) and c.name == "_Reconciliation"
           for n in c.body if isinstance(n, ast.FunctionDef)}
    assert not own & {"_open_directory", "_take_lock", "_read_file", "_admit",
                      "_check_directory", "_check_lock", "_now"}


# --- containment -------------------------------------------------------------------------


def test_an_exercised_reader_removes_no_refusal(published_reader: Reader) -> None:
    adopted(published_reader)
    assert P.HOST_UNATTESTED == ("mount-residual-host-unattested",)


def test_the_module_has_no_entry_point_chooses_no_path_and_nothing_imports_it() -> None:
    source = MODULE.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module or "." for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {
        "__future__", "errno", "fcntl", "hashlib", "os", "dataclasses", "datetime", "typing",
        ".", "rp11_marker_publication",
    }
    assert "__main__" not in source
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    forbidden = {
        "environ", "getenv", "argv", "run_pass_a", "HOST_UNATTESTED", "write", "fchown", "fchmod",
        "unlink", "rename", "rename_noreplace", "replace", "link", "symlink", "mkdir", "remove",
        "rmdir", "truncate", "utime", "utcnow", "time", "sleep", "kill", "system", "popen",
        "subprocess", "NEW_FLAGS", "_NEW_FLAGS", "_RENAME_NOREPLACE", "shutil",
        "quarantine",
    }
    assert not (names | attributes) & forbidden
    assert "now" not in attributes
    # Called on the facade or the real calls, by name: only these.
    called = {
        n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Attribute)
        and n.func.value.attr in ("_sys", "_real")
    }
    assert called <= {"open", "stat", "fstat", "read", "flock", "fsync", "close"}
    constants = [
        n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
        and isinstance(n.value, str) and n.value.startswith("/") and "\n" not in n.value
    ]
    assert constants == []
    for relative in ("infra", "tools", "application", "adapters", "domain", "ext", "models",
                     "helpers", "connectors", "main.py", "config.py"):
        target = ROOT / relative
        for path in [target] if target.is_file() else target.rglob("*.py"):
            if path == MODULE or "__pycache__" in path.parts:
                continue
            assert not [
                node for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                if isinstance(node, (ast.Import, ast.ImportFrom))
                and "rp11_marker_recovery" in ast.dump(node)
            ], path


def test_only_the_reader_and_the_held_lock_orchestrator_import_the_publisher() -> None:
    publisher = ROOT / "tools/rp11_marker_publication.py"
    importers = []
    for relative in ("infra", "tools", "application", "adapters", "domain", "ext", "models",
                     "helpers", "connectors", "main.py", "config.py"):
        target = ROOT / relative
        for path in [target] if target.is_file() else target.rglob("*.py"):
            if path == publisher or "__pycache__" in path.parts:
                continue
            if [
                node for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                if isinstance(node, (ast.Import, ast.ImportFrom))
                and "rp11_marker_publication" in ast.dump(node)
            ]:
                importers.append(path)
    assert sorted(importers) == sorted([MODULE, ROOT / "tools/rp11_evidence_publication.py"])


def test_current_startup_and_the_approval_adapter_do_not_know_the_reader() -> None:
    """Documentation may name the reader; no code in ``tools`` may use it."""
    for path in (ROOT / "tools").glob("*.py"):
        if path == MODULE:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            used = {
                getattr(node, "id", None), getattr(node, "attr", None),
                *(alias.name for alias in getattr(node, "names", []) if hasattr(alias, "name")),
            }
            assert not used & {"reconcile_activation_marker", "MarkerAdopted",
                               "ManualRecoveryRequired", "rp11_marker_recovery"}, path
