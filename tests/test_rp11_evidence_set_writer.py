"""The write-once evidence set writer precursor: its storage contract, over invented
bytes and temporary trees only.

**Nothing here is evidence, approval, identity or authority, and no real path is
touched.** Every test selects a temporary root by patching the module's own constants
and replaces the module's syscall layer, which is traced and made to fail, to swap
objects and to stop the process. The selected ``/var/lib/fb-rp11-activation-evidence``,
``oracle-test``, staging and production are never contacted. The bytes are invented and
carry a marker that no error, repr or log may show."""

from __future__ import annotations

import ast
import errno
import inspect
import os
import shutil
import signal
import stat
import types
from pathlib import Path

import pytest

from tests import test_rp11_evidence_set as ES
from tools import rp11_evidence_root as E
from tools import rp11_evidence_set as H
from tools import rp11_evidence_set_writer as W
from tools import rp11_marker_storage_policy as S

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_evidence_set_writer.py"
#: The real syscall layer, before any test replaces it.
REAL_SYSCALLS = W.Syscalls
ACTIVATION = "rp11-act-20261206T120000Z-0123abcd"
ATTEMPT = "0123456789abcdef0123456789abcdef"
NAME = f"{ACTIVATION}.{ATTEMPT}"
TOKEN = "ab" * 16
STAGING = f".staging-{TOKEN}"
OTHER_TOKEN = "cd" * 16
SECRET = b"SYNTHETIC-SECRET-NEVER-SHOWN"
NAMES = tuple(sorted(S.SET_FILES))
STAT_FIELDS = (
    "st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_size",
    "st_mtime_ns", "st_ctime_ns",
)


def content(name: str) -> bytes:
    return SECRET + b" " + name.encode() + b"\n"


FILES = tuple(S.EvidenceFile(name=name, raw=content(name)) for name in NAMES)
TOTAL = sum(len(content(name)) for name in NAMES)


@pytest.fixture(autouse=True)
def no_descriptor_is_left():
    before = descriptors()
    yield
    assert descriptors() == before


def descriptors() -> int:
    return len(os.listdir("/proc/self/fd"))


# --- the traced, fault-injecting syscall layer --------------------------------------------


def forged(info, **changes):
    """A stat result that differs in the named fields. Only the fields the writer
    reads are carried."""
    values = {name: getattr(info, name) for name in STAT_FIELDS}
    values.update(changes)
    return types.SimpleNamespace(**values)


class Calls(W.Syscalls):
    """The real calls, traced, with hooks, one injected fault and one crash point.
    ``fsync`` is only traced, so that hundreds of runs stay fast."""

    def __init__(self) -> None:
        self.uid: object = 0
        self.token_value: object = TOKEN
        self.trace: list[tuple[str, str]] = []
        self.labels: dict[int, str] = {}
        self.opens: list[tuple[str, str, int, int, object]] = []
        self.modes: dict[str, int] = {}
        self.seen: dict[tuple[str, str], int] = {}
        #: Call number to a function run just before that call.
        self.hooks: dict[int, object] = {}
        #: ``(call number, error, after)``: raised in place of the call's report.
        self.fault: tuple[int, BaseException, bool] | None = None
        #: ``(call number, after)``: the process ends there.
        self.crash: tuple[int, bool] | None = None
        #: ``(op, label, nth)`` to a function of the result.
        self.forge: dict[tuple[str, str, int], object] = {}
        #: ``op`` to a function of the result, for every call of it.
        self.altered: dict[str, object] = {}
        #: Labels whose ``listxattr`` also shows a POSIX ACL.
        self.acl: set[str] = set()
        #: At most this many bytes are written by one call, if not zero.
        self.short = 0
        self.real_fsync = False

    def _call(self, op: str, label: str, real):
        number = len(self.trace)
        self.trace.append((op, label))
        key = (op, label)
        self.seen[key] = self.seen.get(key, 0) + 1
        hook = self.hooks.pop(number, None)
        if hook is not None:
            hook()
        if self.crash == (number, False):
            os._exit(7)
        fault = self.fault if self.fault is not None and self.fault[0] == number else None
        if fault is not None:
            _at, error, after = fault
            if after:
                try:
                    result = real()
                except FileNotFoundError:
                    pass  # The call's own effect; the fault replaces its report.
                else:
                    if op in ("create", "opendir", "open"):
                        os.close(result)
                        self.labels.pop(result, None)
            elif op == "close":
                real()  # Linux releases the descriptor whatever close reports.
            raise error
        result = real()
        if self.crash == (number, True):
            os._exit(7)
        forge = self.forge.get((op, label, self.seen[key]))
        if forge is not None:
            result = forge(result)
        if op in self.altered:
            result = self.altered[op](result)
        return result

    def _label(self, fd) -> str:
        return self.labels.get(fd, "?")

    def geteuid(self):
        return self._call("geteuid", "", lambda: self.uid)

    def token(self):
        return self._call("token", "", lambda: self.token_value)

    def open(self, name, flags, mode=0o600, *, dir_fd=None):
        if flags & os.O_CREAT:
            op = "create"
        elif flags & os.O_DIRECTORY:
            op = "opendir"
        else:
            op = "open"
        self.opens.append((op, name, flags, mode, dir_fd))

        def real():
            fd = REAL_SYSCALLS.open(self, name, flags, mode, dir_fd=dir_fd)
            self.labels[fd] = name
            return fd

        return self._call(op, name, real)

    def mkdir(self, name, mode, *, dir_fd):
        self.modes[name] = mode
        return self._call(
            "mkdir", name, lambda: REAL_SYSCALLS.mkdir(self, name, mode, dir_fd=dir_fd)
        )

    def stat(self, name, *, dir_fd):
        return self._call("stat", name, lambda: REAL_SYSCALLS.stat(self, name, dir_fd=dir_fd))

    def fstat(self, fd):
        return self._call("fstat", self._label(fd), lambda: REAL_SYSCALLS.fstat(self, fd))

    def listxattr(self, fd):
        label = self._label(fd)

        def real():
            names = REAL_SYSCALLS.listxattr(self, fd)
            return [*names, "system.posix_acl_access"] if label in self.acl else names

        return self._call("listxattr", label, real)

    def listdir(self, fd, limit):
        return self._call(
            "listdir", self._label(fd), lambda: REAL_SYSCALLS.listdir(self, fd, limit)
        )

    def write(self, fd, data):
        def real():
            chunk = data[: self.short] if self.short else data
            return REAL_SYSCALLS.write(self, fd, chunk)

        return self._call("write", self._label(fd), real)

    def pread(self, fd, size, offset):
        return self._call(
            "pread", self._label(fd), lambda: REAL_SYSCALLS.pread(self, fd, size, offset)
        )

    def fchown(self, fd, uid, gid):
        return self._call(
            "fchown", self._label(fd), lambda: REAL_SYSCALLS.fchown(self, fd, uid, gid)
        )

    def fchmod(self, fd, mode):
        return self._call(
            "fchmod", self._label(fd), lambda: REAL_SYSCALLS.fchmod(self, fd, mode)
        )

    def fsync(self, fd):
        return self._call(
            "fsync", self._label(fd), (lambda: os.fsync(fd)) if self.real_fsync else (lambda: None)
        )

    def rename_noreplace(self, dir_fd, source, target):
        return self._call(
            "rename", f"{source}>{target}",
            lambda: REAL_SYSCALLS.rename_noreplace(self, dir_fd, source, target),
        )

    def close(self, fd):
        label = self._label(fd)

        def real():
            try:
                REAL_SYSCALLS.close(self, fd)
            finally:
                self.labels.pop(fd, None)

        return self._call("close", label, real)


class World:
    """A temporary tree shaped like the selected one, and the patches that select it."""

    def __init__(self, base: Path, patch) -> None:
        self.base = base
        self.above = base / "above"
        self.root = self.above / "evidence"
        self.calls = Calls()
        self.reset()
        info = os.lstat(self.root)
        ancestors = [Path(*self.root.parts[:n]) for n in range(1, len(self.root.parts))]
        patch.setattr(W, "EVIDENCE_ROOT", str(self.root))
        patch.setattr(W, "OWNER_UID", info.st_uid)
        patch.setattr(W, "OWNER_GID", info.st_gid)
        patch.setattr(W, "ANCESTOR_UIDS", frozenset(os.lstat(p).st_uid for p in ancestors))
        patch.setattr(
            W, "STICKY_ANCESTORS",
            frozenset(str(p) for p in ancestors if os.lstat(p).st_mode & stat.S_ISVTX),
        )
        patch.setattr(W, "Syscalls", lambda: self.calls)

    def reset(self) -> None:
        """An empty tree and a fresh layer, at the same paths."""
        if os.path.lexists(self.base):
            shutil.rmtree(self.base)
        for path, mode in ((self.base, 0o755), (self.above, 0o755), (self.root, 0o700)):
            path.mkdir()
            os.chmod(path, mode)
        self.calls = Calls()

    def write(self, **changes):
        arguments = {"activation_id": ACTIVATION, "attempt_id": ATTEMPT, "files": FILES}
        return W.write_evidence_set(**{**arguments, **changes})

    @property
    def set_path(self) -> Path:
        return self.root / NAME

    @property
    def staging_path(self) -> Path:
        return self.root / STAGING

    def leftovers(self) -> list[str]:
        return sorted(n for n in os.listdir(self.root) if n.startswith(".staging-"))


@pytest.fixture
def world(tmp_path: Path, monkeypatch) -> World:
    return World(tmp_path / "w", monkeypatch)


_BASELINES: dict[int, list[tuple[str, str]]] = {}


def baseline(tmp_path: Path) -> list[tuple[str, str]]:
    """The trace of one clean run, in a tree of the same depth. The calls of a run are
    the same up to a fault or hook, so its indices say where each step is."""
    depth = len(tmp_path.parts)
    if depth not in _BASELINES:
        with pytest.MonkeyPatch.context() as patch:
            clean = World(tmp_path / "clean", patch)
            clean.write()
            _BASELINES[depth] = list(clean.calls.trace)
    return _BASELINES[depth]


def find(trace, op: str, label: str | None = None, nth: int = 1) -> int:
    """The index of the nth call of ``op`` (with this label), or the last for -1."""
    hits = [
        index for index, (found, name) in enumerate(trace)
        if found == op and (label is None or name == label)
    ]
    return hits[nth - 1] if nth > 0 else hits[nth]


def complete(path: Path) -> bool:
    """A whole set, as written: every file, exactly its bytes, mode ``0400``."""
    if sorted(os.listdir(path)) != list(NAMES):
        return False
    return all(
        (path / name).read_bytes() == content(name)
        and stat.S_IMODE(os.lstat(path / name).st_mode) == 0o400
        for name in NAMES
    )


def refused(world: World, reason: str, *, other: bool = False, **changes) -> W.WriteRefused:
    """Refused before the rename: this invocation made no named set."""
    before = descriptors()
    with pytest.raises(W.WriteRefused) as caught:
        world.write(**changes)
    error = caught.value
    assert error.reason == reason, (error.reason, error.stage, error.error)
    if not other:
        assert not os.path.lexists(world.set_path)
    assert descriptors() == before and world.calls.labels == {}
    assert error.__cause__ is None and error.__context__ is None
    assert "rename" not in [op for op, _label in world.calls.trace]
    return error


def recovered(world: World, reason: str, **changes) -> W.RecoveryRequired:
    """The rename was called: terminal."""
    before = descriptors()
    with pytest.raises(W.RecoveryRequired) as caught:
        world.write(**changes)
    error = caught.value
    assert error.reason == reason, (error.reason, error.stage, error.error)
    assert descriptors() == before and world.calls.labels == {}
    assert error.__cause__ is None and error.__context__ is None
    assert [op for op, _label in world.calls.trace].count("rename") == 1
    return error


# --- the contract is fixed, and selects nothing else ---------------------------------------


def test_the_one_public_operation_takes_two_identifiers_and_the_files_only() -> None:
    parameters = inspect.signature(W.write_evidence_set).parameters
    assert list(parameters) == ["activation_id", "attempt_id", "files"]
    assert all(p.kind is inspect.Parameter.KEYWORD_ONLY for p in parameters.values())
    assert all(p.default is inspect.Parameter.empty for p in parameters.values())


@pytest.mark.parametrize(
    "extra",
    ["root", "path", "directory", "directory_name", "set_name", "names", "caps", "limit",
     "owner", "uid", "gid", "mode", "effective_uid", "overwrite", "replace", "force",
     "relax", "syscalls", "clock", "lock", "staging", "token"],
)
def test_no_other_argument_exists(extra) -> None:
    arguments = {"activation_id": ACTIVATION, "attempt_id": ATTEMPT, "files": FILES}
    with pytest.raises(TypeError):
        W.write_evidence_set(**arguments, **{extra: "x"})
    with pytest.raises(TypeError):
        W.write_evidence_set(ACTIVATION, ATTEMPT, FILES)


def test_the_selection_is_the_policys_and_nothing_else() -> None:
    assert W.EVIDENCE_ROOT is S.EVIDENCE_ROOT
    assert W.SET_FILES is S.SET_FILES and len(S.SET_FILES) == 17
    assert (W.OWNER_UID, W.OWNER_GID) == (S.OWNER_UID, S.OWNER_GID) == (0, 0)
    assert W.EVIDENCE_DIRECTORY_MODE == S.EVIDENCE_DIRECTORY_MODE == 0o700
    assert W.EVIDENCE_FILE_MODE == S.EVIDENCE_FILE_MODE == 0o400
    assert W.ANCESTOR_UIDS is S.ANCESTOR_UIDS and W.STICKY_ANCESTORS is S.STICKY_ANCESTORS
    assert W.EvidenceFile is S.EvidenceFile
    assert W.set_name is S.set_name
    assert W.mutation_authority_problems is S.mutation_authority_problems


def test_the_public_names_are_the_outcomes_the_operation_and_the_layer() -> None:
    assert sorted(W.__all__) == [
        "EvidenceSetWritten", "MAX_READ_CALLS", "MAX_WRITE_CALLS", "RecoveryRequired",
        "Syscalls", "WriteRefused", "write_evidence_set",
    ]
    assert not issubclass(W.WriteRefused, W.RecoveryRequired)
    assert not issubclass(W.RecoveryRequired, W.WriteRefused)
    assert issubclass(W.WriteRefused, Exception) and issubclass(W.RecoveryRequired, Exception)


# --- success -------------------------------------------------------------------------------


def test_a_write_names_exactly_the_selected_set(world: World) -> None:
    """The success path, which the module's absence fails: the set is there, whole."""
    result = world.write()
    assert result == W.EvidenceSetWritten(directory_name=NAME, file_count=17, total_bytes=TOTAL)
    assert os.listdir(world.root) == [NAME]
    info = os.lstat(world.set_path)
    assert stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o700
    assert (info.st_uid, info.st_gid) == (W.OWNER_UID, W.OWNER_GID)
    assert complete(world.set_path)
    for name in NAMES:
        info = os.lstat(world.set_path / name)
        assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1
        assert (info.st_uid, info.st_gid) == (W.OWNER_UID, W.OWNER_GID)
    assert world.calls.labels == {}


def test_the_result_and_the_outcomes_show_no_content(world: World) -> None:
    result = world.write()
    assert SECRET.decode() not in repr(result) and str(world.root) not in repr(result)
    assert {field for field in vars(type(result)) if not field.startswith("_")} >= {
        "directory_name", "file_count", "total_bytes"
    }
    assert not hasattr(result, "__dict__")


def test_the_smallest_and_the_largest_files_are_written(world: World) -> None:
    tiny = tuple(S.EvidenceFile(name=name, raw=b"x") for name in NAMES)
    world.write(files=tiny)
    assert all((world.set_path / n).read_bytes() == b"x" for n in NAMES)
    world.reset()
    full = tuple(
        S.EvidenceFile(name=name, raw=b"y" * S.SET_FILES[name]) if name == S.FACTS_NAME
        else S.EvidenceFile(name=name, raw=b"z")
        for name in NAMES
    )
    world.write(files=full)
    assert (world.set_path / S.FACTS_NAME).read_bytes() == b"y" * S.MAX_FACTS


def test_a_second_write_for_the_same_set_never_replaces_it(world: World) -> None:
    world.write()
    before = {n: os.lstat(world.set_path / n).st_ino for n in NAMES}
    world.calls = Calls()
    changed = tuple(S.EvidenceFile(name=n, raw=b"different") for n in NAMES)
    refused(world, "target-exists", other=True, files=changed)
    assert world.calls.trace[-1][0] != "mkdir" and "mkdir" not in [o for o, _ in world.calls.trace]
    assert complete(world.set_path) and os.listdir(world.root) == [NAME]
    assert {n: os.lstat(world.set_path / n).st_ino for n in NAMES} == before


# --- refused before any system call ------------------------------------------------------------


class Text(str):
    pass


class Raw(bytes):
    pass


class Sub(S.EvidenceFile):
    __slots__ = ()


def swap(index: int, **changes) -> tuple:
    items = list(FILES)
    one = items[index]
    items[index] = S.EvidenceFile(**{"name": one.name, "raw": one.raw, **changes})
    return tuple(items)


FACTS_AT = NAMES.index(S.FACTS_NAME)
BAD_REQUESTS = [
    ({"activation_id": "rp11-act-bad"}, "request"),
    ({"activation_id": ""}, "request"),
    ({"activation_id": None}, "request"),
    ({"activation_id": Text(ACTIVATION)}, "request"),
    ({"activation_id": ACTIVATION.encode()}, "request"),
    ({"attempt_id": "0" * 31}, "request"),
    ({"attempt_id": ATTEMPT.upper()}, "request"),
    ({"attempt_id": Text(ATTEMPT)}, "request"),
    ({"attempt_id": None}, "request"),
    ({"files": list(FILES)}, "files-malformed"),
    ({"files": None}, "files-malformed"),
    ({"files": iter(FILES)}, "files-malformed"),
    ({"files": FILES[:-1]}, "files-missing"),
    ({"files": ()}, "files-missing"),
    ({"files": (*FILES, S.EvidenceFile(name="extra.json", raw=b"x"))}, "files-extra"),
    ({"files": (*FILES, FILES[0])}, "files-extra"),
    ({"files": (*FILES[:-1], FILES[0])}, "files-repeated"),
    ({"files": swap(0, name="other.json")}, "files-unexpected"),
    ({"files": swap(0, name="../candidate.json")}, "files-unexpected"),
    ({"files": swap(0, name=NAMES[0] + "/")}, "files-unexpected"),
    ({"files": swap(0, raw=b"")}, "files-size"),
    ({"files": swap(FACTS_AT, raw=b"x" * (S.MAX_FACTS + 1))}, "files-size"),
    ({"files": swap(0, raw=bytearray(b"x"))}, "files-malformed"),
    ({"files": swap(0, raw="text")}, "files-malformed"),
    ({"files": swap(0, raw=None)}, "files-malformed"),
    ({"files": swap(0, raw=Raw(b"x"))}, "files-malformed"),
    ({"files": swap(0, name=Text(NAMES[0]))}, "files-malformed"),
    ({"files": swap(0, name=NAMES[0].encode())}, "files-malformed"),
    ({"files": (*FILES[:-1], (FILES[-1].name, FILES[-1].raw))}, "files-malformed"),
    ({"files": (*FILES[:-1], Sub(name=FILES[-1].name, raw=FILES[-1].raw))}, "files-malformed"),
    ({"files": tuple(reversed(FILES))}, "files-order"),
    ({"files": (*FILES[1:], FILES[0])}, "files-order"),
    ({"files": (FILES[1], FILES[0], *FILES[2:])}, "files-order"),
]


@pytest.mark.parametrize(
    ("changes", "reason"), BAD_REQUESTS, ids=[f"{n}-{r}" for n, (_c, r) in enumerate(BAD_REQUESTS)]
)
def test_a_malformed_request_is_refused_before_any_system_call(
    world: World, changes, reason
) -> None:
    error = refused(world, reason, **changes)
    assert world.calls.trace == []
    assert not error.staging_retained and error.staging_name == ""
    assert os.listdir(world.root) == []


def test_the_input_tuple_is_not_changed_and_nothing_else_is_written(world: World) -> None:
    held = tuple(FILES)
    world.write()
    assert FILES == held and all(a is b for a, b in zip(FILES, held, strict=True))
    assert sorted(os.listdir(world.base)) == ["above"]


# --- the actual effective uid ----------------------------------------------------------------


@pytest.mark.parametrize("uid", [1, 1000, -1, 2**32, True, False, None, "0", 0.0, b"0", (0,)])
def test_only_an_actual_effective_uid_of_zero_may_mutate(world: World, uid) -> None:
    world.calls.uid = uid
    refused(world, "writer-unauthorized")
    assert world.calls.trace == [("geteuid", "")]
    assert os.listdir(world.root) == []


def test_the_uid_is_read_once_from_the_layer_before_anything_is_opened(world: World) -> None:
    world.write()
    assert world.calls.trace[0] == ("geteuid", "")
    assert [op for op, _ in world.calls.trace].count("geteuid") == 1


@pytest.mark.skipif(os.geteuid() == 0, reason="uid 0 is authorized, and would write")
def test_the_real_layer_reports_the_real_uid_and_an_ordinary_user_may_not_write(
    world: World, monkeypatch
) -> None:
    monkeypatch.setattr(W, "Syscalls", REAL_SYSCALLS)
    assert REAL_SYSCALLS().geteuid() == os.geteuid() != 0
    with pytest.raises(W.WriteRefused) as caught:
        world.write()
    assert caught.value.reason == "writer-unauthorized"
    assert os.listdir(world.root) == []


def test_a_staging_token_must_be_32_new_hex_digits_from_the_layer(world: World) -> None:
    for bad in ("", "x" * 32, "A" * 32, "a" * 31, "a" * 33, None, 5, b"a" * 32, "a" * 32 + "\n"):
        world.reset()
        world.calls.token_value = bad
        refused(world, "token")
        assert world.calls.trace == [("geteuid", ""), ("token", "")]
    first, second = REAL_SYSCALLS().token(), REAL_SYSCALLS().token()
    assert len(first) == 32 and all(c in "0123456789abcdef" for c in first) and first != second


# --- the selected root and the chain to it --------------------------------------------------


def no_mutation(world: World) -> None:
    assert "mkdir" not in [op for op, _ in world.calls.trace]
    assert not [op for op, _ in world.calls.trace if op == "create"]


@pytest.mark.parametrize("mode", [0o755, 0o750, 0o710, 0o1700, 0o770])
def test_a_root_of_another_mode_is_refused(world: World, mode) -> None:
    os.chmod(world.root, mode)
    refused(world, "root-mode")
    no_mutation(world)


@pytest.mark.parametrize("field", ["OWNER_UID", "OWNER_GID"])
def test_a_root_of_another_owner_is_refused(world: World, monkeypatch, field) -> None:
    monkeypatch.setattr(W, field, getattr(W, field) + 1)
    refused(world, "root-owner")
    no_mutation(world)


def test_an_ancestor_of_another_owner_is_refused(world: World, monkeypatch) -> None:
    monkeypatch.setattr(W, "ANCESTOR_UIDS", frozenset())
    refused(world, "directory-owner")
    no_mutation(world)


@pytest.mark.parametrize("mode", [0o775, 0o757, 0o777, 0o1777])
def test_a_group_or_world_writable_ancestor_is_refused(world: World, mode) -> None:
    os.chmod(world.above, mode)
    refused(world, "directory-mode")
    no_mutation(world)


def test_the_policys_sticky_list_is_the_only_exception(world: World, monkeypatch) -> None:
    os.chmod(world.above, 0o1777)
    monkeypatch.setattr(W, "STICKY_ANCESTORS", W.STICKY_ANCESTORS | {str(world.above)})
    world.write()
    assert complete(world.set_path)
    world.reset()
    # Listed, but not sticky: still refused.
    os.chmod(world.above, 0o777)
    refused(world, "directory-mode")


def test_a_missing_root_is_refused(world: World) -> None:
    os.rmdir(world.root)
    refused(world, "directory-missing")
    no_mutation(world)


def test_a_root_that_is_a_file_is_refused(world: World) -> None:
    os.rmdir(world.root)
    world.root.write_bytes(b"")
    refused(world, "directory-type")
    no_mutation(world)


def test_a_root_that_is_a_link_is_refused_and_never_followed(world: World) -> None:
    real = world.base / "real"
    real.mkdir()
    os.chmod(real, 0o700)
    os.rmdir(world.root)
    world.root.symlink_to(real)
    refused(world, "directory-symlink")
    assert os.listdir(real) == []


def test_an_ancestor_that_is_a_link_is_refused_and_never_followed(world: World) -> None:
    moved = world.base / "moved"
    os.rename(world.above, moved)
    world.above.symlink_to(moved)
    refused(world, "directory-symlink")
    assert os.listdir(moved / "evidence") == []


@pytest.mark.parametrize("label", ["/", "above", "evidence"])
def test_a_posix_acl_on_the_chain_or_the_root_is_refused(world: World, label) -> None:
    world.calls.acl = {label}
    refused(world, "directory-acl")
    no_mutation(world)


def test_an_unlistable_attribute_set_is_an_error_and_not_no_acl(
    tmp_path: Path, world: World
) -> None:
    trace = baseline(tmp_path)
    error = OSError(errno.ENOTSUP, "unsupported")
    world.calls.fault = (find(trace, "listxattr"), error, False)
    caught = refused(world, "syscall-failed")
    assert caught.error == errno.errorcode[errno.ENOTSUP]
    no_mutation(world)


def test_an_unusable_root_constant_is_refused_before_it_is_opened(world: World, monkeypatch) -> None:
    for bad in ("relative", "/a/../b", "/a//b", "/", "", "/a/./b", "/a\0b", None):
        world.reset()
        monkeypatch.setattr(W, "EVIDENCE_ROOT", bad)
        refused(world, "root-path")
        assert world.calls.trace[-1] == ("token", "")


# --- the final name and the staging name -----------------------------------------------------


def appear(path: Path, kind: str) -> None:
    if kind == "dir":
        path.mkdir()
        (path / "sentinel").write_bytes(b"keep")
    elif kind == "file":
        path.write_bytes(b"keep")
    elif kind == "dangling":
        path.symlink_to(path.parent / "nowhere")
    elif kind == "fifo":
        os.mkfifo(path)
    elif kind == "link":
        path.symlink_to(path.parent)
    else:
        raise AssertionError(kind)


def intact(path: Path, kind: str) -> bool:
    if kind == "dir":
        return os.listdir(path) == ["sentinel"] and (path / "sentinel").read_bytes() == b"keep"
    if kind == "file":
        return path.read_bytes() == b"keep"
    if kind == "fifo":
        return stat.S_ISFIFO(os.lstat(path).st_mode)
    return os.path.islink(path)


KINDS = ["dir", "file", "dangling", "fifo", "link"]


@pytest.mark.parametrize("kind", KINDS)
def test_anything_at_the_final_name_is_refused_before_staging(world: World, kind) -> None:
    appear(world.set_path, kind)
    error = refused(world, "target-exists", other=True)
    assert error.stage == "target" and not error.staging_retained
    assert world.leftovers() == [] and intact(world.set_path, kind)
    no_mutation(world)


@pytest.mark.parametrize("kind", KINDS)
def test_a_name_that_appears_before_the_last_recheck_is_never_replaced(
    tmp_path: Path, world: World, kind
) -> None:
    trace = baseline(tmp_path)
    at = find(trace, "stat", NAME, 2)
    world.calls.hooks[at] = lambda: appear(world.set_path, kind)
    error = refused(world, "target-exists", other=True)
    assert error.stage == "recheck" and error.staging_retained
    assert error.staging_name == STAGING and complete(world.staging_path)
    assert intact(world.set_path, kind)


@pytest.mark.parametrize("kind", KINDS)
def test_a_name_that_appears_before_the_rename_is_never_replaced(
    tmp_path: Path, world: World, kind
) -> None:
    trace = baseline(tmp_path)
    world.calls.hooks[find(trace, "rename")] = lambda: appear(world.set_path, kind)
    error = recovered(world, "target-exists")
    assert error.error == "EEXIST" and error.stage == "rename"
    assert error.staging_retained and error.staging_name == STAGING
    assert complete(world.staging_path) and intact(world.set_path, kind)
    assert world.leftovers() == [STAGING]


@pytest.mark.parametrize("kind", ["dir", "file"])
def test_a_taken_staging_name_is_refused_and_left_alone(world: World, kind) -> None:
    if kind == "dir":
        world.staging_path.mkdir()
        (world.staging_path / "sentinel").write_bytes(b"keep")
    else:
        world.staging_path.write_bytes(b"keep")
    error = refused(world, "staging-exists")
    assert not error.staging_retained and error.staging_name == ""
    assert os.listdir(world.root) == [STAGING]
    if kind == "dir":
        assert os.listdir(world.staging_path) == ["sentinel"]
    else:
        assert world.staging_path.read_bytes() == b"keep"


# --- the order, durability barriers and flags --------------------------------------------------


def test_the_calls_are_ordered_for_durability(world: World) -> None:
    world.write()
    trace = world.calls.trace
    ops = [op for op, _ in trace]
    assert trace[0] == ("geteuid", "") and trace[1] == ("token", "")
    assert trace[2] == ("opendir", "/")
    target, make = find(trace, "stat", NAME), find(trace, "mkdir", STAGING)
    assert find(trace, "opendir", "evidence") < target < make < find(trace, "create")
    closes = []
    for name in NAMES:
        steps = [find(trace, op, name) for op in
                 ("create", "write", "fchown", "fchmod", "fsync", "close")]
        assert steps == sorted(steps) and len(set(steps)) == 6, name
        closes.append(steps[-1])
    # One file is closed before the next is created.
    for index, name in enumerate(NAMES[1:]):
        assert closes[index] < find(trace, "create", name)
    staging_sync = find(trace, "fsync", STAGING)
    rename = find(trace, "rename")
    assert trace[rename] == ("rename", f"{STAGING}>{NAME}")
    assert max(closes) < find(trace, "listdir", STAGING, 2) < staging_sync
    # Before the name exists every file is read again, and the listing twice more.
    assert staging_sync < find(trace, "listdir", STAGING, 3) < rename
    assert sorted({label for op, label in trace[:rename] if op == "pread"}) == list(NAMES)
    assert find(trace, "stat", NAME, 2) < rename and trace[rename - 1][0] != "close"
    # The root is synced at once, and only then is the named set reopened.
    assert trace[rename + 1] == ("fsync", "evidence")
    assert trace[rename + 2] == ("stat", NAME)
    assert find(trace, "opendir", NAME) > rename + 1
    assert sorted({label for op, label in trace[rename:] if op == "pread"}) == list(NAMES)
    assert find(trace, "fsync", NAME) > max(find(trace, "pread", n, -1) for n in NAMES)
    assert ops.count("rename") == 1 and ops.count("mkdir") == 1
    assert ops.count("fsync") == 17 + 1 + 1 + 1 and ops.count("create") == 17
    # Only these calls, and no call that removes, links or replaces.
    assert set(ops) <= {
        "geteuid", "token", "opendir", "create", "open", "stat", "fstat", "listxattr",
        "listdir", "mkdir", "write", "pread", "fchown", "fchmod", "fsync", "rename", "close",
    }


def test_descriptors_are_closed_with_the_ancestors_and_then_the_root_last(world: World) -> None:
    world.write()
    trace = world.calls.trace
    last_work = max(i for i, (op, _) in enumerate(trace) if op != "close")
    ancestors = ["/", *world.root.parts[1:-1]]
    assert [label for _op, label in trace[last_work + 1:]] == [
        NAME, STAGING, *reversed(ancestors), "evidence",
    ]
    assert world.calls.labels == {}


def test_a_failure_closes_what_it_holds_and_the_root_last(tmp_path: Path, world: World) -> None:
    trace = baseline(tmp_path)
    world.calls.fault = (find(trace, "write"), OSError(errno.ENOSPC, "full"), False)
    error = refused(world, "syscall-failed")
    assert error.error == "ENOSPC"
    closes = [label for op, label in world.calls.trace if op == "close"]
    assert closes[:2] == [NAMES[0], STAGING] and closes[-2:] == ["/", "evidence"]


def test_every_open_follows_no_link_is_relative_and_creation_is_exclusive(world: World) -> None:
    world.write()
    opens = world.calls.opens
    assert opens[0][:2] == ("opendir", "/") and opens[0][4] is None
    for op, name, flags, mode, dir_fd in opens:
        assert flags & os.O_NOFOLLOW and flags & os.O_CLOEXEC, name
        assert op == "opendir" or dir_fd is not None or name == "/"
        if name != "/":
            assert dir_fd is not None, name
        if op == "opendir":
            assert flags & os.O_DIRECTORY and flags & os.O_ACCMODE == os.O_RDONLY
        if op == "open":
            assert flags & os.O_ACCMODE == os.O_RDONLY and not flags & os.O_CREAT
            # A name swapped for a FIFO after its check must not block the open.
            assert flags & os.O_NONBLOCK, name
    created = [one for one in opens if one[0] == "create"]
    assert [one[1] for one in created] == list(NAMES)
    for _op, _name, flags, mode, _dir_fd in created:
        assert flags & os.O_CREAT and flags & os.O_EXCL
        assert flags & os.O_ACCMODE == os.O_WRONLY and mode == 0o400
    assert world.calls.modes == {STAGING: 0o700}


def test_the_syscall_layer_cannot_remove_replace_or_link_anything() -> None:
    for name in ("unlink", "rmdir", "remove", "rename", "replace", "link", "symlink",
                 "truncate", "ftruncate", "utime", "chdir", "flock", "fork", "chroot"):
        assert not hasattr(W.Syscalls, name), name
    assert {n for n in dir(W.Syscalls) if not n.startswith("_")} == {
        "geteuid", "token", "open", "mkdir", "stat", "fstat", "listxattr", "listdir", "write",
        "pread", "fchown", "fchmod", "fsync", "rename_noreplace", "close",
    }


# --- the rename itself -------------------------------------------------------------------------


class FakeLibc:
    def __init__(self, result: int = 0) -> None:
        self.calls: list[tuple] = []
        self.result = result

    def renameat2(self, *arguments):
        self.calls.append(arguments)
        return self.result


def test_the_rename_is_renameat2_with_noreplace_inside_one_directory(monkeypatch) -> None:
    lib = FakeLibc(0)
    monkeypatch.setattr(W.ctypes, "CDLL", lambda *a, **k: lib)
    REAL_SYSCALLS().rename_noreplace(7, "from", "to")
    assert lib.calls == [(7, b"from", 7, b"to", 1)]


def test_a_refused_rename_reports_its_errno(monkeypatch) -> None:
    monkeypatch.setattr(W.ctypes, "CDLL", lambda *a, **k: FakeLibc(-1))
    monkeypatch.setattr(W.ctypes, "get_errno", lambda: errno.EEXIST)
    with pytest.raises(OSError) as caught:
        REAL_SYSCALLS().rename_noreplace(7, "from", "to")
    assert caught.value.errno == errno.EEXIST


def test_without_renameat2_there_is_no_fallback(monkeypatch) -> None:
    monkeypatch.setattr(W.ctypes, "CDLL", lambda *a, **k: object())

    def boom(*a, **k):
        raise AssertionError("a fallback was used")

    with monkeypatch.context() as inner:
        for name in ("rename", "replace", "link", "symlink", "unlink", "renames"):
            inner.setattr(os, name, boom)
        with pytest.raises(OSError) as caught:
            REAL_SYSCALLS().rename_noreplace(7, "from", "to")
    assert caught.value.errno == errno.ENOSYS


@pytest.mark.parametrize("number", [errno.ENOSYS, errno.EXDEV, errno.EINVAL, errno.EIO])
def test_a_failing_rename_ends_in_recovery_and_is_called_once(
    tmp_path: Path, world: World, number
) -> None:
    trace = baseline(tmp_path)
    world.calls.fault = (find(trace, "rename"), OSError(number, "x"), False)
    error = recovered(world, "syscall-failed")
    assert error.error == errno.errorcode[number] and error.stage == "rename"
    assert not os.path.lexists(world.set_path) and complete(world.staging_path)
    assert error.staging_retained and error.staging_name == STAGING


# --- how bytes are written ---------------------------------------------------------------------


def test_a_short_write_is_continued_until_every_byte_is_written(world: World) -> None:
    world.calls.short = 3
    world.write()
    writes = sum(1 for call in world.calls.trace if call == ("write", NAMES[0]))
    assert writes == -(-len(content(NAMES[0])) // 3) > 1
    assert complete(world.set_path)


@pytest.mark.parametrize(
    "result", [lambda n: 0, lambda n: n + 1, lambda n: -1, lambda n: True, lambda n: None,
               lambda n: float(n), lambda n: str(n)],
    ids=["zero", "too-many", "negative", "bool", "none", "float", "str"],
)
def test_a_write_that_claims_no_or_impossible_progress_is_refused(world: World, result) -> None:
    world.calls.altered["write"] = result
    error = refused(world, "write-progress")
    assert error.staging_retained and world.leftovers() == [STAGING]


def test_progress_by_one_byte_per_call_is_bounded(world: World, monkeypatch) -> None:
    monkeypatch.setattr(W, "MAX_WRITE_CALLS", 5)
    world.calls.short = 1
    error = refused(world, "write-stalled")
    assert world.calls.trace.count(("write", NAMES[0])) == 5
    assert error.staging_retained


def test_an_interrupted_write_is_not_retried(tmp_path: Path, world: World) -> None:
    trace = baseline(tmp_path)
    world.calls.fault = (find(trace, "write"), InterruptedError(errno.EINTR, "x"), False)
    error = refused(world, "interrupted")
    assert error.error == "EINTR" and world.calls.trace.count(("write", NAMES[0])) == 1


@pytest.mark.parametrize(
    ("op", "label"),
    [("fsync", NAMES[0]), ("close", NAMES[0]), ("fchown", NAMES[0]), ("fchmod", NAMES[0]),
     ("fsync", STAGING), ("fchmod", STAGING), ("mkdir", STAGING)],
)
def test_a_failed_sync_close_or_setting_before_the_rename_refuses_and_leaves_what_it_made(
    tmp_path: Path, world: World, op, label
) -> None:
    trace = baseline(tmp_path)
    world.calls.fault = (find(trace, op, label), OSError(errno.EIO, "x"), False)
    error = refused(world, "syscall-failed")
    assert error.error == "EIO" and error.staging_retained
    assert not [o for o, _ in world.calls.trace if o == "rename"]


def test_nothing_made_before_a_failure_is_removed(tmp_path: Path, world: World) -> None:
    trace = baseline(tmp_path)
    world.calls.fault = (find(trace, "fsync", NAMES[5]), OSError(errno.EIO, "x"), False)
    refused(world, "syscall-failed")
    kept = sorted(os.listdir(world.staging_path))
    assert kept == list(NAMES[:6])
    assert all((world.staging_path / n).read_bytes() == content(n) for n in NAMES[:5])
    assert stat.S_IMODE(os.lstat(world.staging_path).st_mode) == 0o700


# --- what is checked about what was made ---------------------------------------------------------


def forge_file(world: World, nth: int, field: str, change) -> None:
    world.calls.forge[("fstat", NAMES[0], nth)] = lambda info: forged(
        info, **{field: change(getattr(info, field))}
    )


@pytest.mark.parametrize(
    ("field", "change", "reason"),
    [
        ("st_uid", lambda v: v + 1, "file-owner"),
        ("st_gid", lambda v: v + 1, "file-owner"),
        ("st_mode", lambda v: (v & ~0o7777) | 0o600, "file-mode"),
        ("st_mode", lambda v: v | stat.S_ISUID, "file-mode"),
        ("st_nlink", lambda v: 2, "file-links"),
        ("st_size", lambda v: v + 1, "file-size"),
        ("st_mode", lambda v: stat.S_IFDIR | 0o400, "file-type"),
        ("st_mode", lambda v: stat.S_IFLNK | 0o400, "file-symlink"),
        ("st_dev", lambda v: v + 1, "file-device"),
    ],
)
def test_a_file_that_does_not_show_the_fixed_metadata_is_refused(
    world: World, field, change, reason
) -> None:
    forge_file(world, 2, field, change)
    refused(world, reason)


@pytest.mark.parametrize(
    ("field", "change"),
    [("st_nlink", lambda v: 2), ("st_size", lambda v: 1), ("st_dev", lambda v: v + 1),
     ("st_mode", lambda v: stat.S_IFDIR | 0o700)],
)
def test_a_file_that_is_not_new_and_empty_is_refused(world: World, field, change) -> None:
    forge_file(world, 1, field, change)
    refused(world, "file-new")


@pytest.mark.parametrize(
    ("field", "change", "reason"),
    [
        ("st_uid", lambda v: v + 1, "staging-metadata"),
        ("st_mode", lambda v: stat.S_IFDIR | 0o755, "staging-metadata"),
        ("st_dev", lambda v: v + 1, "staging-metadata"),
    ],
)
def test_a_staging_directory_that_is_not_the_fixed_one_is_refused(
    world: World, field, change, reason
) -> None:
    world.calls.forge[("fstat", STAGING, 2)] = lambda info: forged(
        info, **{field: change(getattr(info, field))}
    )
    error = refused(world, reason)
    assert error.staging_retained


@pytest.mark.parametrize("label", [STAGING, NAMES[3]])
def test_a_posix_acl_on_staging_or_a_file_is_refused(world: World, label) -> None:
    world.calls.acl = {label}
    error = refused(world, "staging-acl" if label == STAGING else "file-acl")
    # Refused where it is made, not only by the later re-check.
    assert error.stage == ("staging" if label == STAGING else "file")
    assert error.staging_retained


@pytest.mark.parametrize(
    ("label", "reason"), [(STAGING, "staging-acl"), (NAMES[3], "file-acl")]
)
def test_an_acl_that_appears_before_the_recheck_is_refused_there(
    tmp_path: Path, world: World, label, reason
) -> None:
    trace = baseline(tmp_path)
    world.calls.hooks[find(trace, "listdir", STAGING, 3)] = lambda: world.calls.acl.add(label)
    error = refused(world, reason)
    assert error.stage == "recheck" and error.staging_retained


@pytest.mark.parametrize(
    ("label", "reason"), [(NAME, "set-acl"), (NAMES[3], "file-acl")]
)
def test_an_acl_on_the_named_set_or_a_file_is_recovery_required(
    tmp_path: Path, world: World, label, reason
) -> None:
    trace = baseline(tmp_path)
    world.calls.hooks[find(trace, "rename") + 2] = lambda: world.calls.acl.add(label)
    error = recovered(world, reason)
    assert error.stage == "readback" and complete(world.set_path)


def test_a_staging_directory_changed_during_its_sync_is_refused_there(
    tmp_path: Path, world: World
) -> None:
    trace = baseline(tmp_path)
    at = find(trace, "fsync", STAGING)
    world.calls.hooks[at] = lambda: os.chmod(world.staging_path, 0o750)
    error = refused(world, "staging-changed")
    assert error.stage == "staging-sync" and error.staging_retained


def test_a_file_swapped_for_a_fifo_at_the_last_moment_is_not_waited_on(
    tmp_path: Path, world: World
) -> None:
    trace = baseline(tmp_path)
    world.calls.hooks[find(trace, "open", NAMES[0])] = lambda: m_fifo(world)

    class Hung(Exception):
        pass

    def give_up(_number, _frame):
        raise Hung

    before = signal.signal(signal.SIGALRM, give_up)
    signal.alarm(20)
    try:
        error = refused(world, "file-changed")
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, before)
    assert error.stage == "recheck" and error.staging_retained


# --- changes made between the steps, before the name exists --------------------------------------


def m_extra(w: World) -> None:
    (w.staging_path / "extra.json").write_bytes(b"x")


def m_remove(w: World) -> None:
    os.unlink(w.staging_path / NAMES[0])


def another_inode(directory: Path, name: str) -> None:
    """The same bytes and mode at the same name, made while the old file still
    exists, so that it cannot be the same inode."""
    new = directory.parent / "replacement"
    new.write_bytes(content(name))
    os.chmod(new, 0o400)
    os.rename(new, directory / name)


def m_new_inode(w: World) -> None:
    another_inode(w.staging_path, NAMES[0])


def m_rewrite(w: World) -> None:
    path = w.staging_path / NAMES[0]
    os.chmod(path, 0o600)
    path.write_bytes(b"X" * len(content(NAMES[0])))
    os.chmod(path, 0o400)


def m_link(w: World) -> None:
    os.link(w.staging_path / NAMES[0], w.root / "outside")


def m_mode(w: World) -> None:
    os.chmod(w.staging_path / NAMES[0], 0o440)


def m_symlink(w: World) -> None:
    path = w.staging_path / NAMES[0]
    os.unlink(path)
    path.symlink_to(w.root / "elsewhere")


def m_fifo(w: World) -> None:
    path = w.staging_path / NAMES[0]
    os.unlink(path)
    os.mkfifo(path, 0o400)


def m_staging_swap(w: World) -> None:
    os.rename(w.staging_path, w.root / "aside")
    os.mkdir(w.staging_path, 0o700)


def m_ancestor_swap(w: World) -> None:
    os.rename(w.above, w.base / "moved")
    os.mkdir(w.above, 0o755)


def m_root_swap(w: World) -> None:
    os.rename(w.root, w.above / "aside")
    os.mkdir(w.root, 0o700)


def m_root_mode(w: World) -> None:
    os.chmod(w.root, 0o755)


BEFORE_THE_NAME = [
    (m_extra, {"listing"}),
    (m_remove, {"listing"}),
    (m_new_inode, {"file-changed"}),
    (m_rewrite, {"file-changed", "content-mismatch"}),
    (m_link, {"file-changed"}),
    (m_mode, {"file-changed"}),
    (m_symlink, {"file-symlink"}),
    (m_fifo, {"file-type"}),
    (m_staging_swap, {"staging-changed"}),
    (m_ancestor_swap, {"directory-changed"}),
    (m_root_swap, {"directory-changed"}),
    (m_root_mode, {"directory-changed"}),
]


@pytest.mark.parametrize(
    ("mutate", "reasons"), BEFORE_THE_NAME, ids=[m.__name__ for m, _ in BEFORE_THE_NAME]
)
def test_a_change_before_the_recheck_refuses_and_no_name_is_made(
    tmp_path: Path, world: World, mutate, reasons
) -> None:
    trace = baseline(tmp_path)
    at = find(trace, "listdir", STAGING, 3)
    assert trace[at] == ("listdir", STAGING)
    world.calls.hooks[at] = lambda: mutate(world)
    before = descriptors()
    with pytest.raises(W.WriteRefused) as caught:
        world.write()
    error = caught.value
    assert error.reason in reasons and error.stage == "recheck", (error.reason, error.stage)
    assert error.staging_retained and descriptors() == before
    assert "rename" not in [op for op, _ in world.calls.trace]
    assert not os.path.lexists(world.set_path)
    # The set was never made in the moved tree either.
    assert not os.path.lexists(world.base / "moved" / "evidence" / NAME)
    assert not os.path.lexists(world.above / "aside" / NAME)


@pytest.mark.parametrize(
    ("mutate", "reason"),
    [
        (m_extra, "listing"),
        (m_remove, "listing"),
        (lambda w: os.chmod(w.staging_path, 0o750), "staging-changed"),
    ],
    ids=["extra", "removed", "directory-mode"],
)
def test_the_staging_directory_is_verified_before_it_is_synced(
    tmp_path: Path, world: World, mutate, reason
) -> None:
    trace = baseline(tmp_path)
    at = find(trace, "listdir", STAGING, 2)
    world.calls.hooks[at] = lambda: mutate(world)
    error = refused(world, reason)
    assert error.stage == "staging-check" and error.staging_retained
    assert ("fsync", STAGING) not in world.calls.trace


def test_read_bytes_that_differ_under_unchanged_metadata_are_refused(world: World) -> None:
    """The first pass over a file is the two reads before the rename (its bytes,
    then the end); the next two are the named set's."""
    other = b"X" * len(content(NAMES[0]))
    world.calls.forge[("pread", NAMES[0], 1)] = lambda _chunk: other
    error = refused(world, "content-mismatch")
    assert error.stage == "recheck" and error.staging_retained
    world.reset()
    world.calls.forge[("pread", NAMES[0], 3)] = lambda _chunk: other
    error = recovered(world, "content-mismatch")
    assert error.stage == "readback" and complete(world.set_path)


def test_an_ancestor_swapped_after_the_last_check_is_reported_after_the_rename(
    tmp_path: Path, world: World
) -> None:
    """The documented window: the check and the rename are two operations."""
    trace = baseline(tmp_path)
    world.calls.hooks[find(trace, "rename")] = lambda: m_ancestor_swap(world)
    error = recovered(world, "directory-changed")
    assert error.stage == "readback" and not error.staging_retained
    # The set exists, whole, where the trusted principal moved the tree to.
    assert complete(world.base / "moved" / "evidence" / NAME)


# --- changes made after the rename ------------------------------------------------------------------


def p_set_swap(w: World) -> None:
    os.rename(w.set_path, w.root / "aside")
    os.mkdir(w.set_path, 0o700)


def p_set_link(w: World) -> None:
    os.rename(w.set_path, w.root / "aside")
    w.set_path.symlink_to(w.root / "aside")


def p_set_gone(w: World) -> None:
    os.rename(w.set_path, w.root / "aside")


def p_extra(w: World) -> None:
    (w.set_path / "extra.json").write_bytes(b"x")


def p_remove(w: World) -> None:
    os.unlink(w.set_path / NAMES[0])


def p_rewrite(w: World) -> None:
    path = w.set_path / NAMES[0]
    os.chmod(path, 0o600)
    path.write_bytes(b"X" * len(content(NAMES[0])))
    os.chmod(path, 0o400)


def p_link(w: World) -> None:
    os.link(w.set_path / NAMES[0], w.root / "outside")


def p_new_inode(w: World) -> None:
    another_inode(w.set_path, NAMES[0])


def p_ancestor_swap(w: World) -> None:
    os.rename(w.above, w.base / "moved")
    os.mkdir(w.above, 0o755)


def p_staging_back(w: World) -> None:
    w.staging_path.mkdir()


AFTER_THE_NAME = [
    ("rename+2", p_set_swap, {"set-changed"}),
    ("rename+2", p_set_link, {"set-symlink"}),
    ("rename+2", p_set_gone, {"set-missing"}),
    ("rename+2", p_ancestor_swap, {"directory-changed"}),
    ("listing", p_extra, {"listing"}),
    ("listing", p_remove, {"listing"}),
    ("listing", p_rewrite, {"file-changed", "content-mismatch"}),
    ("listing", p_link, {"file-changed"}),
    ("listing", p_new_inode, {"file-changed"}),
    ("staging", p_staging_back, {"staging-remains"}),
]


@pytest.mark.parametrize(
    ("when", "mutate", "reasons"), AFTER_THE_NAME, ids=[m.__name__ for _w, m, _r in AFTER_THE_NAME]
)
def test_a_change_after_the_rename_is_recovery_required_and_nothing_is_removed(
    tmp_path: Path, world: World, when, mutate, reasons
) -> None:
    trace = baseline(tmp_path)
    if when == "rename+2":
        at = find(trace, "rename") + 2
    elif when == "listing":
        at = find(trace, "listdir", NAME, 1)
    else:
        at = find(trace, "stat", STAGING, -1)
    world.calls.hooks[at] = lambda: mutate(world)
    before = descriptors()
    with pytest.raises(W.RecoveryRequired) as caught:
        world.write()
    error = caught.value
    assert error.reason in reasons and error.stage == "readback", (error.reason, error.stage)
    assert descriptors() == before and world.calls.labels == {}
    assert not error.staging_retained
    assert [op for op, _ in world.calls.trace].count("rename") == 1
    # What this invocation named is still somewhere, whole or as it was left.
    if mutate in (p_set_swap, p_set_link, p_set_gone):
        # The entry is judged first: a swapped name is never opened.
        assert ("opendir", NAME) not in world.calls.trace
    if mutate is p_set_swap:
        assert complete(world.root / "aside") and os.listdir(world.set_path) == []
    if mutate is p_ancestor_swap:
        assert complete(world.base / "moved" / "evidence" / NAME)


def test_an_unlistable_or_failed_readback_is_recovery_required(
    tmp_path: Path, world: World
) -> None:
    trace = baseline(tmp_path)
    at = find(trace, "opendir", NAME)
    world.calls.fault = (at, OSError(errno.EACCES, "x"), False)
    error = recovered(world, "syscall-failed")
    assert error.error == "EACCES" and complete(world.set_path)


def test_a_failed_root_sync_after_the_rename_is_recovery_required(
    tmp_path: Path, world: World
) -> None:
    trace = baseline(tmp_path)
    world.calls.fault = (find(trace, "rename") + 1, OSError(errno.EIO, "x"), False)
    error = recovered(world, "syscall-failed")
    assert error.stage == "root-sync" and error.staging_retained
    assert complete(world.set_path)


def test_a_rename_that_took_effect_but_reported_an_error_is_recovery_required(
    tmp_path: Path, world: World
) -> None:
    trace = baseline(tmp_path)
    world.calls.fault = (find(trace, "rename"), OSError(errno.EIO, "x"), True)
    error = recovered(world, "syscall-failed")
    assert complete(world.set_path) and not os.path.lexists(world.staging_path)
    assert error.staging_retained  # The root was never synced.


def test_an_interruption_at_the_rename_is_recovery_required(
    tmp_path: Path, world: World
) -> None:
    trace = baseline(tmp_path)
    world.calls.fault = (find(trace, "rename"), KeyboardInterrupt(), False)
    error = recovered(world, "interrupted")
    assert error.stage == "rename" and error.staging_retained


def test_a_failed_close_at_the_end_is_recovery_required(tmp_path: Path, world: World) -> None:
    trace = baseline(tmp_path)
    world.calls.fault = (len(trace) - 1, OSError(errno.EIO, "x"), False)
    error = recovered(world, "close-failed")
    assert error.stage == "close" and complete(world.set_path)
    assert not error.staging_retained


# --- every failure class at every step ------------------------------------------------------------


@pytest.mark.parametrize(
    ("make", "after", "step"),
    [
        (lambda: OSError(errno.EIO, "SYNTHETIC-SECRET-NEVER-SHOWN io"), False, 1),
        (lambda: OSError(errno.EIO, "SYNTHETIC-SECRET-NEVER-SHOWN io"), True, 1),
        (lambda: InterruptedError(errno.EINTR, "SYNTHETIC-SECRET-NEVER-SHOWN"), False, 3),
        (lambda: KeyboardInterrupt("SYNTHETIC-SECRET-NEVER-SHOWN"), False, 3),
        (lambda: RuntimeError("SYNTHETIC-SECRET-NEVER-SHOWN"), False, 5),
    ],
    ids=["os-error", "os-error-after", "eintr", "interrupt", "unexpected"],
)
def test_a_failure_at_any_step_is_typed_and_leaves_what_was_made(
    tmp_path: Path, world: World, make, after, step
) -> None:
    trace = baseline(tmp_path)
    renamed_at = find(trace, "rename")
    for index in range(0, len(trace), step):
        world.reset()
        world.calls.fault = (index, make(), after)
        before = descriptors()
        with pytest.raises((W.WriteRefused, W.RecoveryRequired)) as caught:
            world.write()
        error = caught.value
        where = (index, trace[index], after, error.reason, error.stage)
        # From the moment the rename is called, every ending is terminal.
        assert isinstance(error, W.RecoveryRequired) == (index >= renamed_at), where
        published = index > renamed_at or (after and index == renamed_at)
        assert os.path.lexists(world.set_path) == published, where
        if published:
            assert complete(world.set_path), where
        assert descriptors() == before and world.calls.labels == {}, where
        assert error.__cause__ is None and error.__context__ is None, where
        shown = f"{error!s}{error!r}{error.args}{sorted(vars(error).items())}"
        assert SECRET.decode() not in shown and str(world.root) not in shown, where
        assert error.reason != "" and error.stage != "", where
        leftovers = world.leftovers()
        if leftovers:
            assert error.staging_retained and [error.staging_name] == leftovers, where
        if not error.staging_retained:
            assert leftovers == [], where


def test_an_error_never_carries_the_content_a_path_or_the_underlying_text(
    tmp_path: Path, world: World, capsys, caplog
) -> None:
    trace = baseline(tmp_path)
    world.calls.fault = (
        find(trace, "write"), OSError(errno.EIO, f"{SECRET.decode()} {world.root}"), False
    )
    error = refused(world, "syscall-failed")
    shown = f"{error!s} {error!r} {error.args} {sorted(vars(error).items())}"
    assert SECRET.decode() not in shown and str(world.root) not in shown
    assert all(type(value) in (str, bool) for value in vars(error).values())
    world.reset()
    world.write()
    out = capsys.readouterr()
    assert out.out == "" and out.err == "" and caplog.records == []


# --- crash points ---------------------------------------------------------------------------------------


MUTATING = {"mkdir", "create", "write", "fchown", "fchmod", "fsync", "rename"}


def run_to_a_crash(world: World, index: int, after: bool) -> None:
    world.calls.crash = (index, after)
    child = os.fork()
    if child == 0:
        code = 3
        try:
            world.write()
            code = 0
        except BaseException:
            code = 3
        os._exit(code)
    _pid, status = os.waitpid(child, 0)
    assert os.WIFEXITED(status) and os.WEXITSTATUS(status) == 7, (index, after, status)


def test_a_crash_at_any_point_never_leaves_a_partial_public_set(
    tmp_path: Path, world: World
) -> None:
    trace = baseline(tmp_path)
    renamed_at = find(trace, "rename")
    points = [
        (index, after) for index, (op, _label) in enumerate(trace) if op in MUTATING
        for after in (False, True)
    ]
    assert len(points) > 100
    for index, after in points:
        world.reset()
        run_to_a_crash(world, index, after)
        names = sorted(os.listdir(world.root))
        where = (index, after, trace[index], names)
        published = index > renamed_at or (after and index == renamed_at)
        assert (NAME in names) == published, where
        assert all(n in (NAME, STAGING) for n in names), where
        if published:
            assert complete(world.set_path) and STAGING not in names, where
        if STAGING in names:
            assert stat.S_IMODE(os.lstat(world.staging_path).st_mode) == 0o700, where
            for kept in os.listdir(world.staging_path):
                path = world.staging_path / kept
                assert kept in NAMES and stat.S_IMODE(os.lstat(path).st_mode) == 0o400, where
                # A partial file is a prefix of what was to be written.
                assert content(kept).startswith(path.read_bytes()), where
        # A later invocation never reads, reuses or removes what a crash left.
        left = {
            n: sorted(os.listdir(world.root / n)) if n == STAGING else None for n in names
        }
        world.calls = Calls()
        world.calls.token_value = OTHER_TOKEN
        if published:
            refused(world, "target-exists", other=True)
            assert complete(world.set_path), where
        else:
            world.write()
            assert complete(world.set_path), where
            if STAGING in names:
                assert sorted(os.listdir(world.staging_path)) == left[STAGING], where
        assert world.calls.labels == {}


# --- the rest of the tree is untouched ----------------------------------------------------------------


def test_a_written_set_is_loaded_by_the_existing_loader_without_change(
    tmp_path: Path, world: World, monkeypatch
) -> None:
    """The writer's output is what the unchanged observer and loader describe: this
    shows compatibility of storage only, and judges nothing."""
    world.write()
    table = tmp_path / "mountinfo"
    table.write_text(ES.table_for(world.set_path))
    monkeypatch.setattr(H, "EVIDENCE_ROOT", str(world.root))
    monkeypatch.setattr(E, "EVIDENCE_ROOT", str(world.root))
    monkeypatch.setattr(H, "MOUNT_TABLE", str(table))
    ES.accept_this_user(types.SimpleNamespace(root=world.root, directory=world.set_path), monkeypatch)
    loaded = H.load_evidence_set(activation_id=ACTIVATION, attempt_id=ATTEMPT)
    assert loaded == FILES


def test_the_existing_modules_do_not_know_the_writer() -> None:
    for relative in ("rp11_evidence_set.py", "rp11_evidence_root.py", "rp11_marker_storage_policy.py",
                     "rp11_marker_publication.py", "rp11_marker_recovery.py"):
        tree = ast.parse((ROOT / "tools" / relative).read_text(encoding="utf-8"))
        names = {
            *(n.id for n in ast.walk(tree) if isinstance(n, ast.Name)),
            *(n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)),
        }
        assert not names & {"write_evidence_set", "EvidenceSetWritten", "WriteRefused"}, relative
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                assert "rp11_evidence_set_writer" not in ast.dump(node), relative


# --- containment ----------------------------------------------------------------------------------------


def test_the_module_is_inert_unwired_and_calls_no_judgement_loader_or_publisher() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {
        "__future__", "ctypes", "errno", "os", "re", "secrets", "stat", "dataclasses",
        "rp11_marker_storage_policy",
    }
    imported = {
        a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names
    }
    assert imported == {
        "annotations", "dataclass", "ANCESTOR_UIDS", "EVIDENCE_DIRECTORY_MODE",
        "EVIDENCE_FILE_MODE", "EVIDENCE_ROOT", "OWNER_GID", "OWNER_UID", "SET_FILES",
        "STICKY_ANCESTORS", "EvidenceFile", "PolicyRefused", "mutation_authority_problems",
        "set_name",
    }
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not (names | attributes) & {
        "pre_publication_problems", "retained_activation_problems", "disposal_problems",
        "set_identity", "publication_policy_values", "activation_problems", "load_evidence_set",
        "observe_evidence_set", "review_evidence_set_pre_publication",
        "review_evidence_set_retained_activation", "publish_activation_marker",
        "reconcile_activation_marker", "parse_canonical", "canonical_bytes", "hashlib", "sha256",
        "unlink", "rmdir", "rename", "renames", "replace", "link", "symlink",
        "truncate", "ftruncate", "utime", "chdir", "flock", "fork", "system", "popen",
        "environ", "getenv", "subprocess", "print", "logging", "getLogger", "argparse",
        "exec", "eval", "__import__", "__name__", "run_pass_a", "sleep", "time", "now",
    }
    used = {
        n.attr for n in ast.walk(tree)
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "os"
    }
    assert used <= {
        "O_RDONLY", "O_DIRECTORY", "O_NOFOLLOW", "O_CLOEXEC", "O_NONBLOCK", "O_WRONLY",
        "O_CREAT", "O_EXCL", "geteuid", "open", "mkdir", "stat", "fstat", "listxattr",
        "scandir", "write", "pread", "fchown", "fchmod", "fsync", "fsencode", "strerror",
        "close", "stat_result",
    }
    public = [
        n.name for n in tree.body
        if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")
    ]
    assert public == ["write_evidence_set"]
    # The only absolute path is none: the root comes from the policy.
    constants = [
        n.value for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.startswith("/")
        and "\n" not in n.value
    ]
    assert set(constants) == {"/"}


def test_only_the_held_lock_orchestrator_imports_the_module() -> None:
    """The one importer is ``rp11_evidence_publication`` (its own tests hold that nothing
    imports it); no other import or string names the writer."""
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
                    assert "rp11_evidence_set_writer" not in ast.dump(node), path
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    assert id(node) in documented or (
                        "rp11_evidence_set_writer" not in node.value
                    ), path


def test_the_module_has_no_command_line_service_or_startup_hook() -> None:
    text = MODULE.read_text(encoding="utf-8")
    assert "__main__" not in text and "argparse" not in text and "sys.argv" not in text
    for unit in (ROOT / "infra").rglob("*"):
        if unit.is_file() and "__pycache__" not in unit.parts and unit.suffix in (
            ".service", ".tmpl", ".timer", ".conf", ".sh", ".py", ".toml", ".yaml", ".yml",
        ):
            assert "rp11_evidence_set_writer" not in unit.read_text(errors="ignore"), unit


def test_the_boundary_is_stated_where_a_reader_sees_it_first() -> None:
    doc = " ".join(W.__doc__.replace("**", "").split())
    for phrase in (
        "Review precursor. Not wired, not covered, not authority.",
        "It must not be run against the selected evidence root or any host path",
        "It may write syntactically valid but semantically invalid bytes.",
        "This writer does not take or verify the keeper's ``LOCK_EX``.",
        "There is no fallback.",
        "must never be deleted, replaced or retried blindly.",
        "A leftover staging directory is never read, reused or removed by a later invocation.",
        "Mounts and aliases are not judged",
        "``HOST_UNATTESTED`` stands",
        "From the moment the rename is called, every error and interruption ends here",
    ):
        assert phrase in doc, phrase
    assert doc.index("syntactically valid but semantically invalid") < doc.index("The procedure")
    assert W.RecoveryRequired.__doc__ and W.WriteRefused.__doc__
    assert "The rename was never called" in " ".join(W.WriteRefused.__doc__.split())
