"""The issuance rehearsal contract: its evidence judge, and its call semantics on
``tmp_path`` trees only.

**Nothing here is a rehearsal.** No host path is named by the stand-in and no
result is evidence about ``oracle-test``. The stand-in below is a test helper,
not an executor: its fixture gives it only pytest's ``tmp_path``, and it gives
files the test user's identity where the contract says ``0, 0``."""

from __future__ import annotations

import ast
import ctypes
import errno
import fcntl
import os
import stat
import threading
from pathlib import Path

import pytest

from tools import rp11_issuance_contract as K
from tools import rp11_issuance_policy as P

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_issuance_contract.py"
DOCUMENT = ROOT / "docs/review/rp11-issuance-rehearsal-contract.md"
ACTIVATION = "rp11-act-20270101T110000Z-0123abcd"
STAGING = f".staging-{ACTIVATION}"
CASES = {case.id: case for case in K.CASES}
_RENAME_NOREPLACE = 1


def content(name: str) -> bytes:
    return f"synthetic {name}\n".encode()


# --- the contract as data --------------------------------------------------------------


def test_the_release_cases_follow_every_issue_step_in_order() -> None:
    steps = [case.step for case in K.CASES if case.step is not None]
    assert tuple(dict.fromkeys(steps)) == P.ISSUE_STEPS
    assert steps == sorted(steps, key=P.ISSUE_STEPS.index)
    assert len(CASES) == len(K.CASES)


def test_every_bundle_file_is_created_exclusively_and_synced() -> None:
    for name in P.BUNDLE_FILES:
        calls = CASES[f"bundle-file:{name}"].calls
        assert calls[0] == (
            f"openat(staging, {name}, O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC, 0600)"
        )
        assert calls[-1] == "fsync(file)"


def test_naming_and_swapping_are_ordered_for_sync_and_no_replace() -> None:
    named = CASES["bundle-named"].calls
    assert named == (
        "fchmod(staging, 0755)", "fsync(staging)",
        "renameat2(root, .staging-<id>, root, <id>, RENAME_NOREPLACE)", "fsync(root)",
    )
    assert CASES["record-staged"].calls[-1] == "fsync(file)"
    assert CASES["record-swapped"].calls == (
        f"renameat(keeper, {P.STAGED_NAME}, keeper, {P.CURRENT_NAME})",
    )
    assert CASES["keeper-synced"].calls == ("fsync(keeper)",)
    assert "require-reviewed-publication-returned" in CASES["publication-reverified"].holds
    assert "compared-under-this-lock" in CASES["publication-reverified"].holds
    assert "review-max-lifetime-15-minutes" in CASES["publication-reviewed"].holds
    assert "review-returned-before-lock" in CASES["publication-reviewed"].holds
    ordered = [case.id for case in K.CASES]
    assert ordered.index("publication-reviewed") < ordered.index("lock-acquired")


def test_the_attempt_boundary_and_residual_evidence_are_rehearsal_conditions() -> None:
    ordered = [case.id for case in K.CASES]
    assert ordered.index("bundle-verified") + 1 == ordered.index("attempt-started")
    assert ordered.index("attempt-started") + 1 == ordered.index("publication-reviewed")
    assert CASES["attempt-started"].calls == ()
    for name, condition in (
        ("attempt-started", "attempt-id-new-random-32-hex"),
        ("attempt-started", "earlier-attempts-stated-ended-before-this-start"),
        ("publication-reviewed", "review-made-in-this-attempt"),
        ("layout-observed", "no-open-mount-residual-finding"),
        ("layout-observed",
         "unsupported-mount-residuals-accepted-for-this-table-in-this-attempt"),
        ("publication-reverified", "review-evidence-states-this-attempt-id"),
    ):
        kept = tuple(c for c in CASES[name].holds if c != condition)
        assert K.rehearsal_problems(evidence({name: {"holds": kept}})) == (
            f"unheld:{name}:{condition}",
        )


def test_no_condition_claims_a_cleared_residual_and_the_old_version_is_refused() -> None:
    assert K.CONTRACT_VERSION == "rp11-issuance-rehearsal/2"
    assert not [c for case in K.CASES for c in case.holds if "cleared" in c]
    assert K.rehearsal_problems(
        evidence(contract_version="rp11-issuance-rehearsal/1")
    ) == ("contract-version",)
    old = (
        "observation-not-refused", "no-policy-host-problem",
        "mount-residuals-cleared-for-this-table-in-this-attempt",
    )
    assert "unknown-condition:layout-observed" in K.rehearsal_problems(
        evidence({"layout-observed": {"holds": old}})
    )


def test_every_case_that_waits_for_the_lock_releases_it_last() -> None:
    """A refused non-blocking attempt holds nothing; the release cases share one
    acquisition, ended by ``lock-released``."""
    waited = [case for case in K.CASES if "flock(lock, LOCK_EX)" in case.calls]
    assert "revoke-waits-for-issuer" in [case.id for case in waited]
    for case in waited:
        assert case.calls[-1] == "flock(lock, LOCK_UN)", case.id
    assert "released-after-proof" in CASES["revoke-waits-for-issuer"].holds
    assert K.rehearsal_problems(
        evidence({"revoke-waits-for-issuer": {"calls": ("flock(lock, LOCK_EX)",)}})
    ) == ("calls:revoke-waits-for-issuer",)


def test_the_trace_covers_every_path_and_descriptor_call() -> None:
    assert K.TRACE_ARGV[0] == "/usr/bin/strace"
    assert "trace=%file,%desc" in K.TRACE_ARGV
    assert K.FAULT_ARGV == ("-e", "inject=fsync:error=EIO:when=<n>")


def test_the_document_names_every_case_condition_and_bundle_file() -> None:
    text = DOCUMENT.read_text(encoding="utf-8")
    assert K.CONTRACT_VERSION in text
    for case in K.CASES:
        shown = "bundle-file:<name>" if case.id.startswith("bundle-file:") else case.id
        assert f"`{shown}`" in text, case.id
        for condition in case.holds:
            assert condition in text, (case.id, condition)
    for name in P.BUNDLE_FILES:
        assert name in text, name


# --- the evidence judge ----------------------------------------------------------------


def stated(case: K.Case, **changes) -> K.CaseEvidence:
    values = {
        "case": case.id, "outcome": case.outcome, "calls": case.calls, "holds": case.holds,
        "trace_sha256": "0" * 64, **changes,
    }
    return K.CaseEvidence(**values)


def evidence(edits: dict | None = None, *, drop=(), extra=(), **changes) -> K.RehearsalEvidence:
    cases = tuple(
        stated(case, **(edits or {}).get(case.id, {})) for case in K.CASES if case.id not in drop
    )
    values = {
        "contract_version": K.CONTRACT_VERSION, "nodename": K.NODENAME,
        "cases": (*cases, *extra), **changes,
    }
    return K.RehearsalEvidence(**values)


def test_statements_matching_the_contract_raise_no_problem() -> None:
    assert K.rehearsal_problems(evidence()) == ()


@pytest.mark.parametrize("name", list(CASES))
def test_every_case_is_required_with_its_outcome_calls_conditions_and_trace(name: str) -> None:
    case = CASES[name]
    assert K.rehearsal_problems(evidence(drop=(name,))) == (f"missing:{name}",)
    for changes, expected in (
        ({"outcome": "other"}, f"outcome:{name}"),
        ({"calls": (*case.calls, "unlinkat(keeper, x)")}, f"calls:{name}"),
        ({"trace_sha256": ""}, f"trace:{name}"),
        ({"holds": (*case.holds, "invented")}, f"unknown-condition:{name}"),
    ):
        assert K.rehearsal_problems(evidence({name: changes})) == (expected,)
    if case.calls:
        assert K.rehearsal_problems(evidence({name: {"calls": case.calls[:-1]}})) == (
            f"calls:{name}",
        )
    if len(case.calls) > 1:
        assert K.rehearsal_problems(evidence({name: {"calls": case.calls[::-1]}})) == (
            f"calls:{name}",
        )
    for condition in case.holds:
        kept = tuple(c for c in case.holds if c != condition)
        assert K.rehearsal_problems(evidence({name: {"holds": kept}})) == (
            f"unheld:{name}:{condition}",
        )


@pytest.mark.parametrize(
    ("facts", "expected"),
    [
        (None, ("malformed",)),
        (evidence(contract_version="rp11-issuance-rehearsal/0"), ("contract-version",)),
        (evidence(nodename="production"), ("nodename",)),
        (evidence(extra=(stated(K.Case("invented", None, (), "ok", ())),)), ("unknown-case",)),
        (evidence(extra=(stated(CASES["read-back"]),)), ("duplicate:read-back",)),
        (evidence(extra=(None,)), ("malformed",)),
        (evidence(extra=(stated(CASES["read-back"], calls=[]),)), ("malformed",)),
    ],
    ids=["none", "version", "host", "unknown", "duplicate", "not-evidence", "list-calls"],
)
def test_other_defects_are_refused(facts, expected: tuple) -> None:
    assert K.rehearsal_problems(facts) == expected


# --- the same calls on a temporary tree ------------------------------------------------


class Tree:
    """Performs one call and records the contract's token for it. Test only."""

    def __init__(self, base: Path) -> None:
        """``base`` is a ``tmp_path``. Only two new directories below it are used."""
        self.root_path, self.keeper_path = base / "root", base / "keeper"
        for path in (self.root_path, self.keeper_path):
            path.mkdir()
        self.root = os.open(self.root_path, os.O_RDONLY | os.O_DIRECTORY)
        self.keeper = os.open(self.keeper_path, os.O_RDONLY | os.O_DIRECTORY)
        (self.keeper_path / K.LOCK_NAME).touch(mode=0o600)
        self.opened = [self.root, self.keeper]
        self.calls: list[str] = []

    def close(self) -> None:
        for fd in self.opened:
            os.close(fd)

    def taken(self) -> tuple[str, ...]:
        calls, self.calls = tuple(self.calls), []
        return calls

    def _names(self, name: str) -> str:
        return name.replace(ACTIVATION, "<id>")

    def mkdir(self, label: str, dir_fd: int, name: str, mode: int) -> None:
        self.calls.append(f"mkdirat({label}, {self._names(name)}, {mode:04o})")
        os.mkdir(name, mode, dir_fd=dir_fd)

    def directory(self, dir_fd: int, name: str) -> int:
        fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=dir_fd)
        self.opened.append(fd)
        return fd

    def create(self, label: str, dir_fd: int, name: str) -> int:
        self.calls.append(
            f"openat({label}, {name}, O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC, 0600)"
        )
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
        fd = os.open(name, flags, 0o600, dir_fd=dir_fd)
        self.opened.append(fd)
        return fd

    def write(self, fd: int, data: bytes) -> None:
        self.calls.append("write(file)")
        while data:
            data = data[os.write(fd, data):]

    def owner(self, label: str, fd: int) -> None:
        self.calls.append(f"fchown({label}, 0, 0)")
        os.fchown(fd, os.geteuid(), os.getegid())  # stand-in for 0, 0

    def mode(self, label: str, fd: int, mode: int) -> None:
        self.calls.append(f"fchmod({label}, {mode:04o})")
        os.fchmod(fd, mode)

    def sync(self, label: str, fd: int) -> None:
        self.calls.append(f"fsync({label})")
        os.fsync(fd)

    def name_without_replacing(self, source: str, target: str) -> None:
        self.calls.append(
            f"renameat2(root, {self._names(source)}, root, {self._names(target)}, "
            "RENAME_NOREPLACE)"
        )
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.renameat2(
            self.root, source.encode(), self.root, target.encode(), _RENAME_NOREPLACE
        ):
            number = ctypes.get_errno()
            raise OSError(number, os.strerror(number))

    def rename(self, source: str, target: str) -> None:
        self.calls.append(f"renameat(keeper, {source}, keeper, {target})")
        os.rename(source, target, src_dir_fd=self.keeper, dst_dir_fd=self.keeper)

    def unlink(self, name: str) -> None:
        self.calls.append(f"unlinkat(keeper, {name})")
        os.unlink(name, dir_fd=self.keeper)

    def lock_descriptor(self) -> int:
        fd = os.open(K.LOCK_NAME, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=self.keeper)
        self.opened.append(fd)
        return fd

    def flock(self, fd: int, operation: str) -> None:
        flags = {
            "LOCK_EX|LOCK_NB": fcntl.LOCK_EX | fcntl.LOCK_NB, "LOCK_EX": fcntl.LOCK_EX,
            "LOCK_UN": fcntl.LOCK_UN,
        }
        self.calls.append(f"flock(lock, {operation})")
        fcntl.flock(fd, flags[operation])

    # --- sequences ---------------------------------------------------------------------

    def new_file(self, label: str, dir_fd: int, name: str, data: bytes) -> None:
        fd = self.create(label, dir_fd, name)
        self.write(fd, data)
        self.owner("file", fd)
        self.mode("file", fd, 0o444)
        self.sync("file", fd)

    def stage_bundle(self) -> int:
        """Through ``bundle-synced``, checking each case's calls on the way."""
        self.mkdir("root", self.root, STAGING, 0o700)
        staging = self.directory(self.root, STAGING)
        self.owner("staging", staging)
        assert self.taken() == CASES["bundle-directory-staged"].calls
        for name in P.BUNDLE_FILES:
            self.new_file("staging", staging, name, content(name))
            assert self.taken() == CASES[f"bundle-file:{name}"].calls
        self.sync("staging", staging)
        assert self.taken() == CASES["bundle-synced"].calls
        return staging

    def name_bundle(self, staging: int) -> None:
        self.mode("staging", staging, 0o755)
        self.sync("staging", staging)
        self.name_without_replacing(STAGING, ACTIVATION)
        self.sync("root", self.root)

    def stage_record(self, data: bytes, name: str = P.STAGED_NAME) -> None:
        self.new_file("keeper", self.keeper, name, data)

    def current(self) -> bytes:
        return (self.keeper_path / P.CURRENT_NAME).read_bytes()

    def put_current(self, data: bytes) -> None:
        path = self.keeper_path / P.CURRENT_NAME
        path.write_bytes(data)
        os.chmod(path, 0o444)


@pytest.fixture
def tree(tmp_path: Path):
    made = Tree(tmp_path)
    yield made
    made.close()


def failed(number: int, call) -> None:
    with pytest.raises(OSError) as caught:
        call()
    assert caught.value.errno == number


def test_a_release_makes_exactly_the_contract_calls(tree: Tree) -> None:
    tree.put_current(b"previous\n")
    staging = tree.stage_bundle()
    inode = os.fstat(staging).st_ino
    tree.name_bundle(staging)
    assert tree.taken() == CASES["bundle-named"].calls
    final = tree.root_path / ACTIVATION
    assert final.stat().st_ino == inode and not (tree.root_path / STAGING).exists()
    assert stat.S_IMODE(final.stat().st_mode) == 0o755
    assert sorted(p.name for p in final.iterdir()) == sorted(P.BUNDLE_FILES)
    for path in final.iterdir():
        info = path.stat()
        assert (stat.S_IMODE(info.st_mode), info.st_nlink) == (0o444, 1)
        assert path.read_bytes() == content(path.name)

    lock = tree.lock_descriptor()
    tree.flock(lock, "LOCK_EX|LOCK_NB")
    assert tree.taken() == CASES["lock-acquired"].calls
    tree.stage_record(b"next\n")
    assert tree.taken() == CASES["record-staged"].calls
    assert tree.current() == b"previous\n"

    staged = (tree.keeper_path / P.STAGED_NAME).stat().st_ino
    with open(tree.keeper_path / P.CURRENT_NAME, "rb") as reader:
        tree.rename(P.STAGED_NAME, P.CURRENT_NAME)
        assert tree.taken() == CASES["record-swapped"].calls
        # A reader that opened before the swap still has the whole old record.
        assert reader.read() == b"previous\n"
    assert tree.current() == b"next\n"
    assert (tree.keeper_path / P.CURRENT_NAME).stat().st_ino == staged
    assert not (tree.keeper_path / P.STAGED_NAME).exists()
    tree.sync("keeper", tree.keeper)
    assert tree.taken() == CASES["keeper-synced"].calls
    tree.flock(lock, "LOCK_UN")
    assert tree.taken() == CASES["lock-released"].calls


def test_naming_refuses_an_existing_empty_directory_that_plain_rename_replaces(
    tree: Tree,
) -> None:
    staging = tree.stage_bundle()
    existing = tree.root_path / ACTIVATION
    existing.mkdir()
    inode = existing.stat().st_ino
    failed(errno.EEXIST, lambda: tree.name_without_replacing(STAGING, ACTIVATION))
    assert tree.taken() == CASES["refuse-existing-bundle-name"].calls
    assert existing.stat().st_ino == inode and list(existing.iterdir()) == []
    assert (tree.root_path / STAGING).stat().st_ino == os.fstat(staging).st_ino
    # Why the flag is required: an ordinary rename would silently take the name.
    os.rename(STAGING, ACTIVATION, src_dir_fd=tree.root, dst_dir_fd=tree.root)
    assert existing.stat().st_ino != inode


def test_an_existing_staging_directory_is_refused(tree: Tree) -> None:
    (tree.root_path / STAGING).mkdir()
    failed(errno.EEXIST, lambda: tree.mkdir("root", tree.root, STAGING, 0o700))
    assert tree.taken() == CASES["refuse-existing-staging-directory"].calls


@pytest.mark.parametrize("kind", ["file", "link", "dangling"])
def test_record_staging_is_exclusive_and_follows_no_link(tree: Tree, kind: str) -> None:
    tree.put_current(b"previous\n")
    leftover = tree.keeper_path / P.STAGED_NAME
    target = tree.root_path / "target"
    if kind == "file":
        leftover.write_bytes(b"leftover")
    else:
        if kind == "link":
            target.write_bytes(b"untouched")
        leftover.symlink_to(target)
    failed(errno.EEXIST, lambda: tree.stage_record(b"next\n"))
    case = "refuse-existing-record-staging-name" if kind == "file" else (
        "refuse-symlink-record-staging-name"
    )
    assert tree.taken() == CASES[case].calls
    assert tree.current() == b"previous\n"
    if kind == "file":
        assert leftover.read_bytes() == b"leftover"
    elif kind == "link":
        assert target.read_bytes() == b"untouched"
    else:
        assert not target.exists()


def test_a_failed_file_sync_leaves_the_current_record(tree: Tree, monkeypatch) -> None:
    """Injected. Nothing here shows what a real device would keep."""
    tree.put_current(b"previous\n")

    def fail(_fd):
        raise OSError(errno.EIO, "injected")

    monkeypatch.setattr(os, "fsync", fail)
    failed(errno.EIO, lambda: tree.stage_record(b"next\n"))
    assert tree.taken() == CASES["file-sync-failure"].calls
    assert tree.current() == b"previous\n"


def test_a_failed_keeper_sync_leaves_the_new_record_so_it_must_be_revoked(
    tree: Tree, monkeypatch
) -> None:
    tree.put_current(b"previous\n")
    tree.stage_record(b"next\n")
    tree.taken()
    tree.rename(P.STAGED_NAME, P.CURRENT_NAME)

    def fail(_fd):
        raise OSError(errno.EIO, "injected")

    monkeypatch.setattr(os, "fsync", fail)
    failed(errno.EIO, lambda: tree.sync("keeper", tree.keeper))
    assert tree.taken() == CASES["keeper-sync-failure"].calls
    # Readable and current although unconfirmed: waiting is not an answer.
    assert tree.current() == b"next\n"


def test_a_held_lock_refuses_a_second_issuer_and_makes_a_revoker_wait(tree: Tree) -> None:
    holder, other, revoker = (tree.lock_descriptor() for _ in range(3))
    tree.flock(holder, "LOCK_EX|LOCK_NB")
    tree.taken()
    failed(errno.EAGAIN, lambda: tree.flock(other, "LOCK_EX|LOCK_NB"))
    assert tree.taken() == CASES["refuse-held-lock"].calls

    acquired = threading.Event()

    def wait() -> None:
        tree.flock(revoker, "LOCK_EX")
        acquired.set()

    thread = threading.Thread(target=wait, daemon=True)
    thread.start()
    assert not acquired.wait(0.2)
    # The issuer's own release, not one of the revoker's calls.
    fcntl.flock(holder, fcntl.LOCK_UN)
    assert acquired.wait(10)
    thread.join(10)
    # Proven: now held by the revoker.
    failed(errno.EAGAIN, lambda: fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB))
    tree.flock(revoker, "LOCK_UN")
    assert tree.taken() == CASES["revoke-waits-for-issuer"].calls
    # And released: another may take it while the descriptor is still open.
    fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
    fcntl.flock(other, fcntl.LOCK_UN)


def revoke_by_replacement(tree: Tree) -> None:
    lock = tree.lock_descriptor()
    tree.flock(lock, "LOCK_EX")
    tree.stage_record(b"revoked\n", K.REVOKE_STAGED_NAME)
    tree.rename(K.REVOKE_STAGED_NAME, P.CURRENT_NAME)
    tree.sync("keeper", tree.keeper)
    tree.flock(lock, "LOCK_UN")


@pytest.mark.parametrize("leftover", [False, True], ids=["clean", "issue-leftover"])
def test_revocation_by_replacement_is_not_blocked_by_an_issue_leftover(
    tree: Tree, leftover: bool
) -> None:
    tree.put_current(b"active\n")
    path = tree.keeper_path / P.STAGED_NAME
    if leftover:
        path.write_bytes(b"leftover")
    revoke_by_replacement(tree)
    case = "revoke-with-leftover-issue-file" if leftover else "revoke-by-replacement"
    assert tree.taken() == CASES[case].calls
    assert tree.current() == b"revoked\n"
    assert path.exists() is leftover
    if leftover:
        assert path.read_bytes() == b"leftover"


def test_a_leftover_revoke_file_is_removed_under_the_lock_first(tree: Tree) -> None:
    tree.put_current(b"active\n")
    (tree.keeper_path / K.REVOKE_STAGED_NAME).write_bytes(b"leftover")
    lock = tree.lock_descriptor()
    tree.flock(lock, "LOCK_EX")
    tree.unlink(K.REVOKE_STAGED_NAME)
    tree.stage_record(b"revoked\n", K.REVOKE_STAGED_NAME)
    tree.rename(K.REVOKE_STAGED_NAME, P.CURRENT_NAME)
    tree.sync("keeper", tree.keeper)
    tree.flock(lock, "LOCK_UN")
    assert tree.taken() == CASES["revoke-with-leftover-revoke-file"].calls
    assert tree.current() == b"revoked\n"


@pytest.mark.parametrize("present", [True, False], ids=["removal", "already-absent"])
def test_revocation_by_removal_or_of_an_absent_record(tree: Tree, present: bool) -> None:
    if present:
        tree.put_current(b"active\n")
    lock = tree.lock_descriptor()
    tree.flock(lock, "LOCK_EX")
    if present:
        tree.unlink(P.CURRENT_NAME)
    tree.sync("keeper", tree.keeper)
    tree.flock(lock, "LOCK_UN")
    case = "revoke-by-removal" if present else "revoke-already-absent"
    assert tree.taken() == CASES[case].calls
    assert not (tree.keeper_path / P.CURRENT_NAME).exists()


def test_unpublished_staging_is_removed(tree: Tree) -> None:
    tree.put_current(b"previous\n")
    tree.stage_record(b"next\n")
    tree.taken()
    tree.unlink(P.STAGED_NAME)
    tree.sync("keeper", tree.keeper)
    assert tree.taken() == CASES["remove-unpublished-record-staging"].calls
    assert tree.current() == b"previous\n"

    staging = tree.stage_bundle()
    for name in P.BUNDLE_FILES:
        os.unlink(name, dir_fd=staging)
    os.rmdir(STAGING, dir_fd=tree.root)
    assert not (tree.root_path / STAGING).exists()
    assert CASES["remove-failed-bundle-staging"].calls[-1] == (
        "unlinkat(root, .staging-<id>, AT_REMOVEDIR)"
    )


# --- containment -----------------------------------------------------------------------


def test_the_contract_executes_nothing_names_no_host_path_and_nothing_imports_it() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {"__future__", "re", "dataclasses", "rp11_issuance_policy"}
    called = {
        n.func.id if isinstance(n.func, ast.Name) else n.func.attr
        for n in ast.walk(tree)
        if isinstance(n, ast.Call) and isinstance(n.func, (ast.Name, ast.Attribute))
    }
    assert not called & {"open", "exec", "eval", "__import__", "system", "run", "Popen"}
    docstrings = {
        id(n.body[0].value) for n in ast.walk(tree)
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef))
        and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)
    }
    literals = [
        n.value for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docstrings
    ]
    assert [v for v in literals if v.startswith("/")] == ["/usr/bin/strace"]
    # Imports only, read from the syntax tree: the policy's docstring names the module.
    # Limit: a name assembled or passed as a string at run time is not seen.
    for relative in ("infra", "tools", "application", "adapters", "domain"):
        for path in (ROOT / relative).rglob("*.py"):
            if path == MODULE or "__pycache__" in path.parts:
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    named = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    named = [node.module or "", *(a.name for a in node.names)]
                else:
                    continue
                assert not any("rp11_issuance_contract" in n for n in named), path
