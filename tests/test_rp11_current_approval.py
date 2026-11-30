"""RP-11 local current approval, on synthetic fixtures only.

Every file is written under ``tmp_path``. No process, host, capture session or
``run_pass_a``. Every record, name, digest and instant is invented. **None is an
approval, grant, attestation or current-state record.**

The keeper and input directories here are owned by the test user, so these tests
establish the checks, not a production layout or who may write it.
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
import os
from datetime import timedelta
from pathlib import Path

import pytest

from application.rp11.canonical import canonical_bytes
from tests.test_rp11_pass_a_inputs import (
    ENVELOPE_ID,
    GENERATION,
    STATEMENTS,
    WRONG,
    Fixture,
    layout_for,
    make,
    open_descriptors,
    read_refused,
    write,
)
from tests.test_rp11_pass_a_preflight import (
    ACTIVATION,
    NOW,
    OPERATOR,
    OTHER_ACTIVATION,
    PLAN,
    build,
    setting,
)
from tools import rp11_current_approval as C
from tools import rp11_pass_a_inputs as M
from tools import rp11_protected_files as L
from tools.phase_5_0_evidence.capture_contract import sha256_hex

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_current_approval.py"
LIFETIME = timedelta(hours=1)
COMMIT = build()[1].pinned_commit
RECORD = "current_approval"


def body_for(inputs: Fixture, **changes) -> dict:
    return {
        "schema": C.APPROVAL_SCHEMA, "state": "active", "generation": GENERATION,
        "envelope_id": ENVELOPE_ID, "envelope_sha256": inputs.anchor.envelope_sha256,
        "activation_id": ACTIVATION, "operator": OPERATOR, "pinned_commit": COMMIT,
        "issued_utc": "2027-01-01T11:45:00Z", "expires_utc": "2027-01-01T12:15:00Z", **changes,
    }


def intended(**changes) -> C.IntendedRun:
    values = {
        "activation_id": ACTIVATION, "operator": OPERATOR, "pinned_commit": COMMIT, **changes,
    }
    return C.IntendedRun(**values)


@dataclasses.dataclass
class Setup:
    inputs: Fixture
    keeper: Path
    layout: L.ProtectedLayout

    @property
    def path(self) -> Path:
        return self.keeper / L.CURRENT_APPROVAL_NAME

    def publish(self, data: bytes | None = None, **changes) -> bytes:
        data = canonical_bytes(body_for(self.inputs, **changes)) if data is None else data
        write(self.path, data)
        return data

    def load(self, **changes) -> C.CurrentBoundInputs:
        arguments = {
            "current_layout": self.layout, "inputs_layout": self.inputs.layout,
            "run": intended(), "plan": PLAN, "now": NOW, "max_lifetime": LIFETIME, **changes,
        }
        return C.load_current_inputs(
            arguments.pop("current_layout"), arguments.pop("inputs_layout"),
            arguments.pop("run"), arguments.pop("plan"), **arguments,
        )


def setup(tmp_path: Path, **inputs) -> Setup:
    fx = make(tmp_path, **inputs)
    keeper = tmp_path / "keeper"
    keeper.mkdir(mode=0o700)
    os.chmod(keeper, 0o700)
    made = Setup(fx, keeper, layout_for(keeper))
    made.publish()
    return made


def refused(reason: str, record: str, call) -> None:
    with pytest.raises(C.ApprovalRefused) as caught:
        call()
    assert (caught.value.reason, caught.value.record) == (reason, record)


def inputs_refused(reason: str, record: str, call) -> None:
    with pytest.raises(M.InputsRefused) as caught:
        call()
    assert (caught.value.reason, caught.value.record) == (reason, record)


# --- success ---------------------------------------------------------------------------


def test_a_synthetic_current_approval_composes_with_the_existing_checks(tmp_path: Path) -> None:
    made = setup(tmp_path)
    before = open_descriptors()
    result = made.load()
    assert open_descriptors() == before
    assert result.inputs == made.inputs.load()
    assert result.approval_sha256 == sha256_hex(made.path.read_bytes())
    assert result.approval_expires == NOW + timedelta(minutes=15)
    assert {f.name for f in dataclasses.fields(result)} == {
        "inputs", "approval_sha256", "approval_expires",
    }


def test_the_record_is_read_afresh_on_every_call(tmp_path: Path) -> None:
    made = setup(tmp_path)
    made.load()
    made.publish(state="revoked")
    refused("revoked", RECORD, made.load)
    made.path.unlink()
    read_refused("missing", RECORD, made.load)


# --- the pointer: absent or insecure ---------------------------------------------------


def test_an_absent_record_or_keeper_is_refused(tmp_path: Path) -> None:
    made = setup(tmp_path)
    made.path.unlink()
    before = open_descriptors()
    read_refused("missing", RECORD, made.load)
    made.keeper.rmdir()
    read_refused("missing", "directory", made.load)
    assert open_descriptors() == before


def _symlink(made: Setup, tmp: Path) -> None:
    made.path.rename(tmp / "real")
    made.path.symlink_to(tmp / "real")


def _fifo(made: Setup, _tmp: Path) -> None:
    made.path.unlink()
    os.mkfifo(made.path, 0o400)


def _directory(made: Setup, _tmp: Path) -> None:
    made.path.unlink()
    made.path.mkdir()


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (_symlink, "symlink"),
        (lambda made, tmp: os.link(made.path, tmp / "second-name"), "links"),
        (_fifo, "type"),
        (_directory, "type"),
        (lambda made, _t: os.chmod(made.path, 0o420), "mode"),
        (lambda made, _t: os.chmod(made.path, 0o402), "mode"),
        (lambda made, _t: os.chmod(made.path, 0o600), "mode"),
        (lambda made, _t: made.publish(b""), "size"),
        (lambda made, _t: made.publish(b"x" * (L.CURRENT_APPROVAL_CAP + 1)), "size"),
    ],
    ids=["symlink", "hard-link", "fifo", "directory", "group-write", "world-write",
         "other-mode", "empty", "over-cap"],
)
def test_an_insecure_record_is_refused(tmp_path: Path, change, reason: str) -> None:
    made = setup(tmp_path)
    change(made, tmp_path)
    before = open_descriptors()
    read_refused(reason, RECORD, made.load)
    assert open_descriptors() == before


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda layout: {"owner_uid": layout.owner_uid + 1}, "owner"),
        (lambda layout: {"owner_gid": layout.owner_gid + 1}, "owner"),
        (lambda _l: {"ancestor_uids": frozenset()}, "owner"),
        (lambda _l: {"directory_mode": 0o500}, "mode"),
    ],
    ids=["uid", "gid", "ancestor-uid", "directory-mode"],
)
def test_a_keeper_outside_its_layout_is_refused(tmp_path: Path, change, reason: str) -> None:
    made = setup(tmp_path)
    layout = dataclasses.replace(made.layout, **change(made.layout))
    read_refused(reason, "directory", lambda: made.load(current_layout=layout))


def test_a_writable_or_symlinked_keeper_is_refused(tmp_path: Path) -> None:
    made = setup(tmp_path)
    (tmp_path / "alias").symlink_to(made.keeper)
    alias = dataclasses.replace(made.layout, directory=str(tmp_path / "alias"))
    read_refused("symlink", "directory", lambda: made.load(current_layout=alias))
    os.chmod(made.keeper, 0o720)
    try:
        read_refused("mode", "directory", made.load)
    finally:
        os.chmod(made.keeper, 0o700)


def test_the_keeper_cannot_overlap_the_pass_inputs(tmp_path: Path, monkeypatch) -> None:
    made = setup(tmp_path)
    inside = made.inputs.layout
    monkeypatch.setattr(os, "open", lambda *_a, **_k: pytest.fail("opened"))
    for path in (inside.directory, f"{inside.directory}/keeper", str(tmp_path)):
        current = dataclasses.replace(made.layout, directory=path)
        refused("overlap", "layout", lambda: made.load(current_layout=current))
    for change in ({"current_layout": None}, {"inputs_layout": str(tmp_path)}):
        refused("layout", "layout", lambda: made.load(**change))


# --- the record's form, state and window -----------------------------------------------


@pytest.mark.parametrize(
    "mangle",
    [
        lambda good: good[:-1],
        lambda good: good.replace(b'{"', b'{ "', 1),
        lambda good: good[:-2] + b',"state":"active"}\n',
        lambda good: good + good,
        lambda _good: b"[" * 2000 + b"]" * 2000 + b"\n",
    ],
    ids=["no-lf", "spaced", "duplicate-field", "two-records", "deep"],
)
def test_a_non_canonical_record_is_refused(tmp_path: Path, mangle) -> None:
    made = setup(tmp_path)
    made.publish(mangle(made.path.read_bytes()))
    refused("not-canonical", RECORD, made.load)


@pytest.mark.parametrize("key", C._KEYS)
def test_every_field_is_required(tmp_path: Path, key: str) -> None:
    made = setup(tmp_path)
    body = body_for(made.inputs)
    del body[key]
    made.publish(canonical_bytes(body))
    refused("keys", RECORD, made.load)


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"extra": "x"}, "keys"),
        ({"schema": "rp11-current-approval/2"}, "schema"),
        ({"state": "revoked"}, "revoked"),
        ({"state": "superseded"}, "superseded"),
        ({"state": "narrowed"}, "narrowed"),
        ({"state": "inactive"}, "state"),
        ({"state": True}, "state"),
        ({"generation": 0}, "value"),
        ({"generation": True}, "value"),
        ({"envelope_id": ""}, "value"),
        ({"envelope_sha256": "HEAD"}, "value"),
        ({"issued_utc": "2027-01-01"}, "value"),
        ({"expires_utc": "2027-02-30T00:00:00Z"}, "value"),
        ({"expires_utc": "2027-01-01T11:45:00Z"}, "value"),
        ({"expires_utc": "2027-01-01T12:45:01Z"}, "lifetime"),
        ({"issued_utc": "2027-01-01T12:00:01Z"}, "future"),
        ({"expires_utc": "2027-01-01T12:00:00Z"}, "expired"),
        ({"activation_id": OTHER_ACTIVATION}, "activation"),
        ({"operator": "Another Person"}, "operator"),
        ({"pinned_commit": "b" * 40}, "commit"),
    ],
)
def test_an_inactive_stale_or_mismatched_record_opens_no_input(
    tmp_path: Path, monkeypatch, change: dict, reason: str
) -> None:
    made = setup(tmp_path)
    made.publish(**change)
    monkeypatch.setattr(C, "load_bound_inputs", lambda *_a, **_k: pytest.fail("loaded"))
    before = open_descriptors()
    refused(reason, RECORD, made.load)
    assert open_descriptors() == before


def test_the_window_is_judged_at_the_supplied_instant(tmp_path: Path) -> None:
    made = setup(tmp_path)
    quarter = timedelta(minutes=15)
    tick = timedelta(microseconds=1)
    made.load(now=NOW - quarter)
    made.load(now=NOW + quarter - tick)
    refused("future", RECORD, lambda: made.load(now=NOW - quarter - tick))
    refused("expired", RECORD, lambda: made.load(now=NOW + quarter))
    made.load(max_lifetime=2 * quarter)
    refused("lifetime", RECORD, lambda: made.load(max_lifetime=2 * quarter - tick))


def test_the_owner_maximum_lifetime_is_a_start_by_boundary_the_caller_supplies(
    tmp_path: Path,
) -> None:
    """Owner decision, recorded 2026-11-29: at most 15 minutes (procedure §2).

    **The adapter does not hold that value**; this test supplies it, as any later
    caller must. The inert issuance judgement holds it
    (``test_rp11_issuance_policy.py``); no start path does. Expiry is judged at the one instant given. No pass runs here, so
    what expiry does to a running pass is not exercised: the procedure's statement
    that it stops none is pinned as text. A change that gives the code its own
    default or ceiling must revise this test and the procedure together."""
    owner_maximum = timedelta(minutes=15)
    for function in (C.load_current_inputs, C.review_proposed_publication):
        parameter = inspect.signature(function).parameters["max_lifetime"]
        assert parameter.default is inspect.Parameter.empty, function.__name__

    made = setup(tmp_path)
    expires = NOW + timedelta(minutes=5)
    made.publish(issued_utc="2027-01-01T11:50:00Z", expires_utc="2027-01-01T12:05:00Z")
    # Start-by: one microsecond of the approval left is enough to be judged current.
    result = made.load(now=expires - timedelta(microseconds=1), max_lifetime=owner_maximum)
    assert result.approval_expires == expires
    refused("expired", RECORD, lambda: made.load(now=expires, max_lifetime=owner_maximum))

    made.publish(issued_utc="2027-01-01T11:50:00Z", expires_utc="2027-01-01T12:05:01Z")
    refused("lifetime", RECORD, lambda: made.load(max_lifetime=owner_maximum))
    # No ceiling of its own: a caller that supplies more is given more.
    made.load(max_lifetime=owner_maximum + timedelta(seconds=1))

    procedure = ROOT / "docs/operations/rp11-current-approval-procedure.md"
    section = procedure.read_text(encoding="utf-8").split("\n## 2. ", 1)[1].split("\n## ", 1)[0]
    stated = " ".join(section.split())
    for phrase in (
        "**Maximum lifetime: 15 minutes**",
        "**It is a start-by deadline, checked at startup.**",
        "**Expiry does not stop a pass that is already running.**",
        "which has no default and no ceiling of its own",
        "**No startup code enforces 15 minutes.**",
    ):
        assert phrase in stated, phrase


# --- binding to the run and the inputs -------------------------------------------------


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"activation_id": OTHER_ACTIVATION}, "activation"),
        ({"operator": "Another Person"}, "operator"),
        ({"pinned_commit": "b" * 40}, "commit"),
    ],
)
def test_a_run_the_record_does_not_name_is_refused(tmp_path: Path, change: dict, reason: str) -> None:
    made = setup(tmp_path)
    refused(reason, RECORD, lambda: made.load(run=intended(**change)))


@pytest.mark.parametrize(
    ("change", "reason"), [({"operator": "Another Person"}, "operator"), ({"pinned_commit": "b" * 40}, "commit")]
)
def test_inputs_for_another_operator_or_commit_are_refused(
    tmp_path: Path, change: dict, reason: str
) -> None:
    """The record and the caller agree with each other, but not with the inputs."""
    made = setup(tmp_path)
    made.publish(**change)
    refused(reason, "inputs", lambda: made.load(run=intended(**change)))


def test_inputs_for_another_activation_are_refused(tmp_path: Path) -> None:
    made = setup(tmp_path)
    made.publish(activation_id=OTHER_ACTIVATION)
    inputs_refused(
        "scope", "pin_envelope", lambda: made.load(run=intended(activation_id=OTHER_ACTIVATION))
    )


def test_a_record_naming_other_inputs_is_refused(tmp_path: Path) -> None:
    made = setup(tmp_path)
    made.publish(envelope_sha256=WRONG)
    read_refused("digest", "pin_envelope", made.load)
    made.publish(envelope_id="synthetic-envelope-6")
    inputs_refused("identity", "pin_envelope", made.load)
    made.publish(generation=GENERATION + 1)
    inputs_refused("generation", "pin_envelope", made.load)


def test_changed_inputs_under_an_unchanged_record_are_refused(tmp_path: Path) -> None:
    made = setup(tmp_path)
    path = made.inputs.path(L.Role.A5)
    write(path, path.read_bytes() + b"\n")
    read_refused("digest", "a5", made.load)


def test_an_old_approval_does_not_start_under_a_newer_current_record(tmp_path: Path) -> None:
    made = setup(tmp_path)
    made.load()

    def newer(body: dict) -> None:
        body.update(generation=GENERATION + 1)

    new = make(
        tmp_path, name="newer",
        edits={**{key: newer for key in STATEMENTS},
               "pin_envelope": lambda body: body.update(
                   envelope_id="synthetic-envelope-8", generation=GENERATION + 1)},
    )
    made.publish(canonical_bytes(body_for(
        new, generation=GENERATION + 1, envelope_id="synthetic-envelope-8",
    )))
    # The earlier input set, still complete and self-consistent on disk.
    read_refused("digest", "pin_envelope", made.load)
    assert made.load(inputs_layout=new.layout).inputs.generation == GENERATION + 1


def test_a_view_that_is_revoked_still_refuses(tmp_path: Path) -> None:
    """An active current record does not override the existing A-3 check."""
    made = setup(tmp_path, edits={"view_status": setting("state", value="revoked")})
    inputs_refused("revoked", "view_status", made.load)


# --- changes while the inputs are judged -----------------------------------------------


def after_loading(monkeypatch, action) -> list:
    """Run ``action`` once the inputs are bound, before the load returns."""
    real, ran = C.load_bound_inputs, []

    def wrapped(*args, **kwargs):
        result = real(*args, **kwargs)
        action()
        ran.append(True)
        return result

    monkeypatch.setattr(C, "load_bound_inputs", wrapped)
    return ran


def _replace(made: Setup, tmp: Path, data: bytes) -> None:
    write(tmp / "replacement", data)
    os.replace(tmp / "replacement", made.path)


def _swap_keeper(made: Setup, tmp: Path) -> None:
    made.keeper.rename(tmp / "moved")
    made.keeper.mkdir(mode=0o700)


@pytest.mark.parametrize(
    "action",
    [
        lambda made, _t: made.publish(state="revoked"),
        lambda made, _t: made.publish(generation=GENERATION + 1),
        lambda made, tmp: _replace(made, tmp, made.path.read_bytes()),
        lambda made, tmp: _replace(made, tmp, canonical_bytes(body_for(made.inputs, state="revoked"))),
        lambda made, _t: made.path.unlink(),
        lambda made, tmp: made.path.rename(tmp / "taken"),
        lambda made, _t: os.chmod(made.path, 0o440),
        lambda made, tmp: os.link(made.path, tmp / "late-link"),
        _swap_keeper,
    ],
    ids=["revoked", "edited", "same-bytes", "replaced", "removed", "renamed", "mode", "links",
         "keeper-swapped"],
)
def test_a_record_changed_during_validation_yields_nothing(tmp_path: Path, monkeypatch, action) -> None:
    made = setup(tmp_path)
    ran = after_loading(monkeypatch, lambda: action(made, tmp_path))
    before = open_descriptors()
    with pytest.raises(L.ProtectedReadRefused) as caught:
        made.load()
    assert caught.value.reason == "changed"
    assert ran == [True]
    assert open_descriptors() == before


def test_the_held_record_is_read_again_even_if_its_metadata_looks_the_same(
    tmp_path: Path, monkeypatch
) -> None:
    made = setup(tmp_path)
    changed = canonical_bytes(body_for(made.inputs, generation=GENERATION + 1))
    after_loading(monkeypatch, lambda: monkeypatch.setattr(os, "pread", lambda *_a: changed))
    read_refused("changed", RECORD, made.load)


def test_the_record_descriptor_is_held_during_validation(tmp_path: Path, monkeypatch) -> None:
    made = setup(tmp_path)
    wanted = (made.path.stat().st_dev, made.path.stat().st_ino)
    held = []

    def look() -> None:
        for name in os.listdir("/proc/self/fd"):
            try:
                info = os.fstat(int(name))
            except OSError:
                continue
            if (info.st_dev, info.st_ino) == wanted:
                held.append(name)

    after_loading(monkeypatch, look)
    made.load()
    assert len(held) == 1


@pytest.mark.parametrize("fails", [False, True])
def test_each_descriptor_is_closed_exactly_once(tmp_path: Path, monkeypatch, fails: bool) -> None:
    made = setup(tmp_path)
    if fails:
        made.publish(state="revoked")
    real_open, real_close, live, events = os.open, os.close, set(), []

    def opening(*args, **kwargs):
        fd = real_open(*args, **kwargs)
        live.add(fd)
        events.append(fd)
        return fd

    def closing(fd):
        assert fd in live, "closed twice or never opened"
        live.remove(fd)
        real_close(fd)

    with monkeypatch.context() as patched:
        patched.setattr(os, "open", opening)
        patched.setattr(os, "close", closing)
        if fails:
            refused("revoked", RECORD, made.load)
        else:
            made.load()
    assert events and not live


# --- arguments and the one unpinned read -----------------------------------------------


def test_bad_arguments_are_refused_before_anything_is_opened(tmp_path: Path, monkeypatch) -> None:
    made = setup(tmp_path)
    run = intended()
    monkeypatch.setattr(os, "open", lambda *_a, **_k: pytest.fail("opened"))
    for value in (None, dataclasses.asdict(run)):
        refused("run", "run", lambda: made.load(run=value))
    refused("instant", "now", lambda: made.load(now=NOW.replace(tzinfo=None)))
    for value in (None, 3600, timedelta(0), -LIFETIME):
        refused("lifetime", "max_lifetime", lambda: made.load(max_lifetime=value))


@pytest.mark.parametrize(
    "change",
    [{"activation_id": ""}, {"operator": None}, {"pinned_commit": "HEAD"}],
)
def test_a_malformed_run_is_refused(change: dict) -> None:
    refused("run", "run", lambda: intended(**change))


def test_nothing_has_a_default() -> None:
    assert all(
        f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING
        for f in dataclasses.fields(C.IntendedRun)
    )
    parameters = inspect.signature(C.load_current_inputs).parameters.values()
    assert all(p.default is inspect.Parameter.empty for p in parameters)


def test_the_only_unpinned_read_takes_no_argument_and_reads_one_fixed_file(tmp_path: Path) -> None:
    made = setup(tmp_path)
    assert list(inspect.signature(L.CurrentApprovalDirectory.read_current).parameters) == ["self"]
    assert not hasattr(L.ProtectedDirectory, "read_current")
    digest = inspect.signature(L.ProtectedDirectory.read).parameters["sha256"]
    assert digest.default is inspect.Parameter.empty
    assert L.CURRENT_APPROVAL_NAME not in L.FILE_NAMES.values()
    assert L.CURRENT_APPROVAL not in {role.value for role in L.Role}
    with L.CurrentApprovalDirectory(made.layout) as keeper:
        assert keeper.read_current() == made.path.read_bytes()
        read_refused("repeated", RECORD, keeper.read_current)
        keeper.recheck()
    read_refused("closed", RECORD, keeper.read_current)


# --- the stated limit ------------------------------------------------------------------


def test_limit_a_restored_unexpired_approval_is_accepted(tmp_path: Path) -> None:
    """Restore is handled by the attended procedure, **not** by this code."""
    made = setup(tmp_path)
    snapshot = made.path.read_bytes()
    made.publish(state="revoked")
    refused("revoked", RECORD, made.load)
    made.publish(snapshot)  # as a restore of an earlier disk image would
    made.load()


# --- containment -----------------------------------------------------------------------


def test_the_adapter_is_read_only_and_nothing_imports_it() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {
        "__future__", "re", "dataclasses", "datetime", "application.rp11.canonical",
        "phase_5_0_evidence.capture_contract", "rp11_pass_a_inputs", "rp11_protected_files",
    }
    called = {
        n.func.id if isinstance(n.func, ast.Name) else n.func.attr
        for n in ast.walk(tree)
        if isinstance(n, ast.Call) and isinstance(n.func, (ast.Name, ast.Attribute))
    }
    assert not called & {
        "open", "exec", "eval", "__import__", "environ", "getenv", "expandvars", "write",
        "unlink", "remove", "rename", "mkdir", "chmod", "chown", "system", "now", "utcnow",
        "today", "setuid", "seteuid", "run_pass_a",
    }
    for relative in ("infra", "tools", "application", "adapters", "domain"):
        for path in (ROOT / relative).rglob("*.py"):
            if path != MODULE and "__pycache__" not in path.parts:
                assert "rp11_current_approval" not in path.read_text(encoding="utf-8"), path
