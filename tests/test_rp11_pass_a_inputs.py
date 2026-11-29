"""RP-11 protected input loading, anchored pins and A-3, on synthetic fixtures only.

Every file is written under ``tmp_path``. No process, host, capture session or
``run_pass_a``. Every record, name, digest and instant is invented. **None is an
approval, grant, attestation or current-state record.**

The loader's ownership and ancestor policy is read from the temporary directory's
own ancestors, so these tests establish the checks, not any production layout.
"""

from __future__ import annotations

import ast
import dataclasses
import os
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from application.rp11.canonical import canonical_bytes
from tests.test_rp11_pass_a_expectations import EXPECTED
from tests.test_rp11_pass_a_preflight import ACTIVATION, NOW, OTHER_ACTIVATION, PLAN, build, setting
from tools import rp11_pass_a_inputs as M
from tools import rp11_pass_a_preflight as F
from tools import rp11_protected_files as L
from tools.phase_5_0_evidence.capture_contract import sha256_hex

ROOT = Path(__file__).resolve().parents[1]
LOADER = ROOT / "tools/rp11_protected_files.py"
INPUTS = ROOT / "tools/rp11_pass_a_inputs.py"

PROMPT_ID = "synthetic-prompt-1"
ENVELOPE_ID = "synthetic-envelope-7"
GENERATION = 7
VIEW_ROLES = tuple(M.VIEW_SOURCES)
STATEMENTS = ("a3_snapshot", *(r.value for r in VIEW_ROLES))
WRONG = "ab" * 32
#: The prompt digest the synthetic records themselves bind.
PROMPT_SHA = EXPECTED.prompt_sha256


@dataclasses.dataclass
class Fixture:
    directory: Path
    layout: L.ProtectedLayout
    anchor: M.AuthenticatedAnchor
    files: dict

    def path(self, role: L.Role) -> Path:
        return self.directory / L.FILE_NAMES[role]

    def load(self, **changes):
        arguments = {"now": NOW, "generation_floor": GENERATION, **changes}
        layout = arguments.pop("layout", self.layout)
        anchor = arguments.pop("anchor", self.anchor)
        return M.load_bound_inputs(layout, anchor, PLAN, **arguments)


def layout_for(directory: Path) -> L.ProtectedLayout:
    infos = {str(p): os.stat(p) for p in directory.parents}
    return L.ProtectedLayout(
        directory=str(directory),
        owner_uid=os.geteuid(),
        owner_gid=os.stat(directory).st_gid,
        directory_mode=0o700,
        file_mode=0o400,
        ancestor_uids=frozenset(i.st_uid for i in infos.values()),
        sticky_ancestors=frozenset(
            p for p, i in infos.items() if i.st_mode & 0o022 and i.st_mode & stat.S_ISVTX
        ),
    )


def anchor_for(envelope: bytes, **changes) -> M.AuthenticatedAnchor:
    values = {
        "provenance": M.AnchorProvenance.AUTHENTICATED_CURRENT,
        "envelope_id": ENVELOPE_ID,
        "envelope_sha256": sha256_hex(envelope),
        "generation": GENERATION,
        "activation_id": ACTIVATION,
        **changes,
    }
    return M.AuthenticatedAnchor(**values)


def write(path: Path, data: bytes) -> None:
    if path.exists():
        os.chmod(path, 0o600)
    path.write_bytes(data)
    os.chmod(path, 0o400)


def make(tmp_path: Path, *, edits=None, records=None, name: str = "inputs") -> Fixture:
    """One consistent synthetic input set on disk.

    ``edits[key](body)`` changes the snapshot, a view or the envelope before it is
    serialized; every later digest, and the anchor's, is computed from the changed
    bytes, so a refusal shows the *value* was refused."""
    edits = edits or {}
    edit = lambda key, body: (edits.get(key, lambda _b: None)(body), body)[1]
    record_set, trust = build(**(records or {}))
    files = {L.Role(n): getattr(record_set, n) for n in M.RECORD_NAMES}

    def statement() -> dict:
        return {
            "generation": GENERATION, "state": "active", "prompt_id": PROMPT_ID,
            "prompt_sha256": PROMPT_SHA, "pinned_commit": trust.pinned_commit,
            "authority_sha256": M.authority_digest(trust),
            "scope": {
                "activation_id": trust.activation_id, "pass_id": F.PASS_ID, "host": "oracle-test",
                "capture_root": F.CAPTURE_ROOT, "operator": trust.operator, "bands": ["A0", "A1"],
            },
        }

    for index, (role, source) in enumerate(M.VIEW_SOURCES.items()):
        files[role] = canonical_bytes(edit(role.value, {
            "schema": M.VIEW_SCHEMA, "role": role.value, "source": source,
            "source_sha256": f"{index}" * 64, **statement(),
        }))
    views = {r.value: sha256_hex(files[r]) for r in VIEW_ROLES}
    files[L.Role.A3_SNAPSHOT] = canonical_bytes(edit("a3_snapshot", {
        "schema": M.SNAPSHOT_SCHEMA, **statement(), "issued_utc": "2027-01-01T11:30:00Z",
        "expires_utc": "2027-01-01T13:00:00Z", "views": dict(views),
    }))
    envelope = canonical_bytes(edit("pin_envelope", {
        "schema": M.ENVELOPE_SCHEMA, "envelope_id": ENVELOPE_ID, "generation": GENERATION,
        "prompt_id": PROMPT_ID, "prompt_sha256": PROMPT_SHA, "trust": dataclasses.asdict(trust),
        "a3_snapshot_sha256": sha256_hex(files[L.Role.A3_SNAPSHOT]), "views": dict(views),
    }))
    files[L.Role.PIN_ENVELOPE] = envelope

    directory = tmp_path / name
    directory.mkdir(mode=0o700)
    os.chmod(directory, 0o700)
    for role, data in files.items():
        write(directory / L.FILE_NAMES[role], data)
    return Fixture(directory, layout_for(directory), anchor_for(envelope), files)


def read_refused(reason: str, record: str, call) -> None:
    with pytest.raises(L.ProtectedReadRefused) as caught:
        call()
    assert (caught.value.reason, caught.value.record) == (reason, record)


def refused(reason: str, record: str, call) -> None:
    with pytest.raises(M.InputsRefused) as caught:
        call()
    assert (caught.value.reason, caught.value.record) == (reason, record)


def open_descriptors() -> int:
    return len(os.listdir("/proc/self/fd"))


# --- the complete bound snapshot -------------------------------------------------------


def test_one_complete_synthetic_set_binds(tmp_path: Path) -> None:
    fx = make(tmp_path)
    before = open_descriptors()
    result = fx.load()
    assert open_descriptors() == before
    assert result.bound == F.bind_records(*build(), PLAN, now=NOW)
    assert (result.envelope_id, result.generation) == (ENVELOPE_ID, GENERATION)
    assert result.envelope_sha256 == fx.anchor.envelope_sha256
    assert result.a3_snapshot_sha256 == sha256_hex(fx.files[L.Role.A3_SNAPSHOT])
    assert {f.name for f in dataclasses.fields(M.BoundInputs)} == {
        "bound", "envelope_id", "envelope_sha256", "a3_snapshot_sha256", "generation",
    }


def test_the_roles_are_exactly_the_records_pins_and_four_views() -> None:
    assert set(L.FILE_NAMES) == set(L.SIZE_CAPS) == set(L.Role)
    assert len(set(L.FILE_NAMES.values())) == len(L.Role)
    assert all("/" not in n and n not in (".", "..") for n in L.FILE_NAMES.values())
    assert {r.value for r in L.Role} == {*M.RECORD_NAMES, "pin_envelope", *STATEMENTS}
    assert len(VIEW_ROLES) == 4


# --- layer 1: files and directories ----------------------------------------------------


@pytest.mark.parametrize("role", tuple(L.Role))
def test_every_missing_leaf_is_refused(tmp_path: Path, role: L.Role) -> None:
    fx = make(tmp_path)
    fx.path(role).unlink()
    read_refused("missing", role.value, fx.load)


@pytest.mark.parametrize("role", tuple(L.Role))
def test_every_substituted_leaf_is_refused(tmp_path: Path, role: L.Role) -> None:
    fx = make(tmp_path)
    write(fx.path(role), fx.files[role] + b"\n")
    read_refused("digest", role.value, fx.load)


def test_two_records_swapped_on_disk_are_refused(tmp_path: Path) -> None:
    fx = make(tmp_path)
    write(fx.path(L.Role.A5), fx.files[L.Role.EXECUTION_AUTH])
    read_refused("digest", "a5", fx.load)


def _symlink(fx: Fixture, tmp_path: Path) -> None:
    target = fx.path(L.Role.A1)
    target.rename(tmp_path / "real")
    target.symlink_to(tmp_path / "real")


def _hard_link(fx: Fixture, tmp_path: Path) -> None:
    os.link(fx.path(L.Role.A1), tmp_path / "second-name")


def _fifo(fx: Fixture, _tmp: Path) -> None:
    fx.path(L.Role.A1).unlink()
    os.mkfifo(fx.path(L.Role.A1), 0o400)


def _subdirectory(fx: Fixture, _tmp: Path) -> None:
    fx.path(L.Role.A1).unlink()
    fx.path(L.Role.A1).mkdir()


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (_symlink, "symlink"),
        (_hard_link, "links"),
        (_fifo, "type"),
        (_subdirectory, "type"),
        (lambda fx, _t: os.chmod(fx.path(L.Role.A1), 0o440), "mode"),
        (lambda fx, _t: os.chmod(fx.path(L.Role.A1), 0o600), "mode"),
        (lambda fx, _t: os.chmod(fx.path(L.Role.A1), 0o4400), "mode"),
        (lambda fx, _t: write(fx.path(L.Role.A1), b""), "size"),
        (lambda fx, _t: write(fx.path(L.Role.A1), b"x" * (L.SIZE_CAPS[L.Role.A1] + 1)), "size"),
    ],
    ids=["symlink", "hard-link", "fifo", "directory", "group-read", "owner-write", "setuid",
         "empty", "over-cap"],
)
def test_an_unprotected_leaf_is_refused(tmp_path: Path, change, reason: str) -> None:
    fx = make(tmp_path)
    change(fx, tmp_path)
    before = open_descriptors()
    read_refused(reason, "a1", fx.load)
    assert open_descriptors() == before


def test_a_leaf_at_exactly_its_cap_is_read(tmp_path: Path) -> None:
    fx = make(tmp_path)
    data = b"x" * L.SIZE_CAPS[L.Role.A1]
    write(fx.path(L.Role.A1), data)
    with L.ProtectedDirectory(fx.layout) as directory:
        assert directory.read(L.Role.A1, sha256=sha256_hex(data)) == data
        directory.recheck()


def test_an_inaccessible_leaf_is_refused(tmp_path: Path, monkeypatch) -> None:
    fx = make(tmp_path)
    real = os.open

    def denied(path, *args, **kwargs):
        if path == L.FILE_NAMES[L.Role.A1]:
            raise PermissionError(13, "synthetic")
        return real(path, *args, **kwargs)

    monkeypatch.setattr(os, "open", denied)
    read_refused("inaccessible", "a1", fx.load)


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
def test_a_directory_outside_the_policy_is_refused(tmp_path: Path, change, reason: str) -> None:
    fx = make(tmp_path)
    layout = dataclasses.replace(fx.layout, **change(fx.layout))
    read_refused(reason, "directory", lambda: fx.load(layout=layout))


@pytest.mark.parametrize("mode", [0o720, 0o702, 0o1777])
def test_a_writable_ancestor_is_refused_unless_it_is_a_listed_sticky_one(
    tmp_path: Path, mode: int
) -> None:
    (tmp_path / "above").mkdir(mode=0o700)
    fx = make(tmp_path / "above")
    os.chmod(tmp_path / "above", mode)
    try:
        read_refused("mode", "directory", fx.load)
        listed = dataclasses.replace(
            fx.layout, sticky_ancestors=fx.layout.sticky_ancestors | {str(tmp_path / "above")}
        )
        if mode & stat.S_ISVTX:
            fx.load(layout=listed)
        else:  # listing a path never excuses a missing sticky bit
            read_refused("mode", "directory", lambda: fx.load(layout=listed))
    finally:
        os.chmod(tmp_path / "above", 0o700)


def test_a_symlinked_root_or_ancestor_is_refused(tmp_path: Path) -> None:
    (tmp_path / "above").mkdir(mode=0o700)
    fx = make(tmp_path / "above")
    (tmp_path / "alias").symlink_to(tmp_path / "above")
    (tmp_path / "root-alias").symlink_to(fx.directory)
    for path in (tmp_path / "alias" / "inputs", tmp_path / "root-alias"):
        layout = dataclasses.replace(fx.layout, directory=str(path))
        read_refused("symlink", "directory", lambda: fx.load(layout=layout))


def test_a_renamed_root_is_refused(tmp_path: Path) -> None:
    fx = make(tmp_path)
    fx.directory.rename(tmp_path / "moved")
    read_refused("missing", "directory", fx.load)


@pytest.mark.parametrize(
    "path", ["relative/inputs", "/", "/a//b", "/a/../b", "/a/./b", "/a/", "/a\0b", None]
)
def test_an_ambiguous_directory_is_refused(tmp_path: Path, path) -> None:
    layout = layout_for(make(tmp_path).directory)
    read_refused("layout", "directory", lambda: dataclasses.replace(layout, directory=path))


@pytest.mark.parametrize(
    "change",
    [{"file_mode": 0o422}, {"directory_mode": 0o770}, {"file_mode": 0o4400}, {"owner_uid": -1},
     {"owner_gid": True}, {"ancestor_uids": {0}}, {"sticky_ancestors": frozenset({"tmp"})}],
)
def test_a_weak_or_malformed_layout_is_refused(tmp_path: Path, change) -> None:
    layout = make(tmp_path).layout
    read_refused("layout", "directory", lambda: dataclasses.replace(layout, **change))
    assert all(
        f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING
        for f in dataclasses.fields(L.ProtectedLayout)
    )


def during_read(monkeypatch, target: Path, action) -> list:
    """Run ``action`` once, right after the first ``os.read`` of ``target``'s inode.

    Returns the length of every read of that inode."""
    wanted = (target.stat().st_dev, target.stat().st_ino)
    real, ran = os.read, []

    def read(fd, count):
        data = real(fd, count)
        info = os.fstat(fd)
        if (info.st_dev, info.st_ino) == wanted:
            ran.append(len(data))
            if len(ran) == 1:
                action()
        return data

    monkeypatch.setattr(os, "read", read)
    return ran


def _replace(fx: Fixture, path: Path, tmp: Path) -> None:
    write(tmp / "replacement", path.read_bytes())  # identical bytes, another inode
    os.replace(tmp / "replacement", path)


def _rewrite(fx: Fixture, path: Path, _tmp: Path) -> None:
    data = path.read_bytes()
    write(path, data)
    os.utime(path, ns=(1, 1))


def _append(fx: Fixture, path: Path, _tmp: Path) -> None:
    os.chmod(path, 0o600)
    with path.open("ab") as stream:
        stream.write(b"x" * 100_000)


@pytest.mark.parametrize(
    "action",
    [
        _replace,
        _rewrite,
        _append,
        lambda _f, path, _t: os.chmod(path, 0o440),
        lambda _f, path, tmp: os.link(path, tmp / "late-link"),
        lambda _f, path, tmp: path.rename(tmp / "taken"),
    ],
    ids=["replaced", "rewritten", "grown", "mode", "links", "removed"],
)
def test_a_leaf_changed_during_its_bounded_read_is_refused(tmp_path: Path, monkeypatch, action) -> None:
    fx = make(tmp_path)
    path = fx.path(L.Role.A1)
    ran = during_read(monkeypatch, path, lambda: action(fx, path, tmp_path))
    read_refused("changed", "a1", fx.load)
    # Never more than the recorded size plus the one probe byte.
    assert ran and sum(ran) <= len(fx.files[L.Role.A1]) + 1


def test_a_leaf_changed_after_its_read_is_refused_at_the_recheck(tmp_path: Path, monkeypatch) -> None:
    fx = make(tmp_path)
    earlier = fx.path(L.Role.PASS_CONFIG)
    during_read(
        monkeypatch, fx.path(L.Role.VIEW_PLAN_SECTION_20),
        lambda: os.chmod(earlier, 0o440),
    )
    read_refused("changed", "pass_config", fx.load)


def _swap_root(fx: Fixture, tmp: Path) -> None:
    fx.directory.rename(tmp / "moved")
    fx.directory.mkdir(mode=0o700)


def _add_entry(fx: Fixture, _tmp: Path) -> None:
    (fx.directory / "stray").write_bytes(b"x")
    os.utime(fx.directory, ns=(1, 1))


@pytest.mark.parametrize(
    "action",
    [
        lambda fx, tmp: fx.directory.rename(tmp / "moved"),
        _swap_root,
        _add_entry,
        lambda fx, _t: os.chmod(fx.directory, 0o500),
        lambda fx, _t: os.chmod(fx.directory.parent, 0o750),
    ],
    ids=["renamed", "replaced", "entry-added", "root-mode", "ancestor-mode"],
)
def test_a_directory_changed_during_the_load_is_refused(tmp_path: Path, monkeypatch, action) -> None:
    (tmp_path / "above").mkdir(mode=0o700)
    fx = make(tmp_path / "above")
    # The last leaf read, so only the final recheck can see a directory change.
    during_read(monkeypatch, fx.path(L.Role.VIEW_PLAN_SECTION_20), lambda: action(fx, tmp_path))
    try:
        with pytest.raises(L.ProtectedReadRefused) as caught:
            fx.load()
        assert caught.value.reason == "changed"
    finally:
        for path in (fx.directory, tmp_path / "moved"):
            if path.is_dir():
                os.chmod(path, 0o700)


@pytest.mark.parametrize("fails", [False, True])
def test_each_descriptor_is_closed_exactly_once(tmp_path: Path, monkeypatch, fails: bool) -> None:
    fx = make(tmp_path)
    if fails:
        os.chmod(fx.path(L.Role.A5), 0o440)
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
            read_refused("mode", "a5", fx.load)
        else:
            fx.load()
    assert events and not live


def test_a_role_is_read_once_and_only_while_open(tmp_path: Path) -> None:
    fx = make(tmp_path)
    digest = sha256_hex(fx.files[L.Role.A1])
    with L.ProtectedDirectory(fx.layout) as directory:
        read_refused("digest", "a1", lambda: directory.read(L.Role.A1, sha256="short"))
        directory.read(L.Role.A1, sha256=digest)
        read_refused("repeated", "a1", lambda: directory.read(L.Role.A1, sha256=digest))
    read_refused("closed", "a1", lambda: directory.read(L.Role.A1, sha256=digest))
    read_refused("closed", "directory", directory.recheck)
    read_refused("layout", "directory", lambda: L.ProtectedDirectory("/tmp"))


# --- layer 2: the anchor and the envelope ----------------------------------------------


def accept(data: bytes, anchor, floor: int = GENERATION):
    return M.accept_envelope(data, anchor, generation_floor=floor)


def test_the_anchor_has_no_defaults() -> None:
    assert all(
        f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING
        for f in dataclasses.fields(M.AuthenticatedAnchor)
    )


@pytest.mark.parametrize("provenance", [M.AnchorProvenance.UNCONFIRMED, "authenticated-current", None, True])
def test_uncertain_provenance_cannot_make_an_anchor(provenance) -> None:
    refused("provenance", "anchor", lambda: anchor_for(b"x", provenance=provenance))


@pytest.mark.parametrize(
    "change",
    [{"envelope_id": ""}, {"envelope_sha256": "HEAD"}, {"generation": 0}, {"generation": True},
     {"activation_id": None}],
)
def test_a_malformed_anchor_is_refused(change) -> None:
    refused("anchor", "anchor", lambda: anchor_for(b"x", **change))


def test_only_the_exact_anchor_type_is_taken_and_nothing_is_opened_otherwise(
    tmp_path: Path, monkeypatch
) -> None:
    fx = make(tmp_path)

    class Lookalike(M.AuthenticatedAnchor):
        pass

    values = {f.name: getattr(fx.anchor, f.name) for f in dataclasses.fields(fx.anchor)}
    monkeypatch.setattr(os, "open", lambda *_a, **_k: pytest.fail("opened"))
    for anchor in (values, Lookalike(**values), fx.anchor.envelope_sha256, None):
        refused("provenance", "anchor", lambda: fx.load(anchor=anchor))
    refused("rollback", "anchor", lambda: fx.load(generation_floor=GENERATION + 1))
    refused("value", "generation_floor", lambda: fx.load(generation_floor=0))
    refused("instant", "now", lambda: fx.load(now=NOW.replace(tzinfo=None)))


def test_correct_bytes_with_the_wrong_anchor_are_refused(tmp_path: Path) -> None:
    fx = make(tmp_path)
    envelope = fx.files[L.Role.PIN_ENVELOPE]
    wrong = dataclasses.replace(fx.anchor, envelope_sha256=WRONG)
    read_refused("digest", "pin_envelope", lambda: fx.load(anchor=wrong))
    refused("pins", "pin_envelope", lambda: accept(envelope, wrong))
    refused("pins", "pin_envelope", lambda: accept(envelope + b"\n", fx.anchor))
    for change, reason in (
        ({"envelope_id": "synthetic-envelope-6"}, "identity"),
        ({"generation": GENERATION + 1}, "generation"),
        ({"activation_id": OTHER_ACTIVATION}, "scope"),
    ):
        anchor = dataclasses.replace(fx.anchor, **change)
        refused(reason, "pin_envelope", lambda: fx.load(anchor=anchor))


def test_an_old_envelope_does_not_satisfy_a_newer_anchor_or_floor(tmp_path: Path) -> None:
    old = make(tmp_path, name="old")

    def newer(body: dict) -> None:
        body.update(envelope_id="synthetic-envelope-8", generation=GENERATION + 1)

    new = make(tmp_path, name="new", edits={"pin_envelope": newer})
    assert old.anchor.envelope_sha256 != new.anchor.envelope_sha256
    current = dataclasses.replace(
        new.anchor, envelope_id="synthetic-envelope-8", generation=GENERATION + 1
    )
    read_refused("digest", "pin_envelope", lambda: old.load(anchor=current))
    # A valid, older anchor and set, once the newer generation is known.
    refused("rollback", "anchor", lambda: old.load(generation_floor=GENERATION + 1))
    refused("rollback", "anchor", lambda: accept(old.files[L.Role.PIN_ENVELOPE], old.anchor, GENERATION + 1))


def test_an_oversized_envelope_is_refused(tmp_path: Path) -> None:
    fx = make(tmp_path)
    data = b"x" * (L.SIZE_CAPS[L.Role.PIN_ENVELOPE] + 1)
    write(fx.path(L.Role.PIN_ENVELOPE), data)
    read_refused("size", "pin_envelope", lambda: fx.load(anchor=anchor_for(data)))


@pytest.mark.parametrize(
    "mangle",
    [
        lambda good: good[:-1],
        lambda good: good.replace(b'{"', b'{ "', 1),
        lambda good: good[:-2] + b',"schema":"x"}\n',
        lambda good: good[:-2] + b',"z":null}\n',
        lambda good: b"[" * 2000 + b"]" * 2000 + b"\n",
    ],
    ids=["no-lf", "spaced", "duplicate-field", "null", "deep"],
)
def test_malformed_envelope_bytes_are_refused_even_when_anchored(tmp_path: Path, mangle) -> None:
    data = mangle(make(tmp_path).files[L.Role.PIN_ENVELOPE])
    refused("not-canonical", "pin_envelope", lambda: accept(data, anchor_for(data)))


def _drop(*path):
    def apply(body: dict) -> None:
        for key in path[:-1]:
            body = body[key]
        del body[path[-1]]

    return apply


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (setting("extra", value="x"), "keys"),
        (_drop("prompt_id"), "keys"),
        (_drop("trust", "operator"), "keys"),
        (setting("trust", "extra", value="x"), "keys"),
        (_drop("views", "view_status"), "keys"),
        (setting("views", "view_other", value=WRONG), "keys"),
        (setting("schema", value="rp11-pin-envelope/2"), "schema"),
        (setting("prompt_id", value=""), "value"),
        (setting("prompt_sha256", value=5), "value"),
        (setting("a3_snapshot_sha256", value="HEAD"), "value"),
        (setting("views", "view_status", value="HEAD"), "value"),
        (setting("views", "view_status", value=WRONG), "pins"),
    ],
)
def test_the_envelope_is_closed(tmp_path: Path, change, reason: str) -> None:
    fx = make(tmp_path, edits={"pin_envelope": change})
    data = fx.files[L.Role.PIN_ENVELOPE]
    if reason == "pins":  # well-formed, but not the view's digest
        read_refused("digest", "view_status", fx.load)
    else:
        refused(reason, "pin_envelope", lambda: accept(data, fx.anchor))


def test_one_digest_cannot_pin_two_inputs(tmp_path: Path) -> None:
    def duplicate(body: dict) -> None:
        body["views"]["view_status"] = body["views"]["view_handover"]

    refused("not-distinct", "pin_envelope", make(tmp_path, edits={"pin_envelope": duplicate}).load)


def test_a_malformed_trust_value_is_refused(tmp_path: Path) -> None:
    fx = make(tmp_path, edits={"pin_envelope": setting("trust", "pinned_commit", value="HEAD")})
    with pytest.raises(F.PreflightRefused) as caught:
        fx.load()
    assert caught.value.reason == "trust-root"


# --- layer 3: A-3 ----------------------------------------------------------------------


@pytest.mark.parametrize("key", STATEMENTS)
@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (setting("state", value="revoked"), "revoked"),
        (setting("state", value="superseded"), "superseded"),
        (setting("state", value="narrowed"), "narrowed"),
        (setting("state", value="inactive"), "state"),
        (setting("state", value=True), "state"),
        (setting("generation", value=GENERATION - 1), "generation"),
        (setting("generation", value=GENERATION + 1), "generation"),
        (setting("prompt_id", value="synthetic-prompt-2"), "prompt"),
        (setting("prompt_sha256", value=WRONG), "prompt"),
        (setting("pinned_commit", value="b" * 40), "commit"),
        (setting("authority_sha256", value=WRONG), "authority"),
        (setting("scope", "activation_id", value=OTHER_ACTIVATION), "scope"),
        (setting("scope", "bands", value=["A0"]), "scope"),
        (setting("scope", "capture_root", value="/var/lib/fb-rp11/capture-b"), "scope"),
        (setting("scope", "operator", value="Another Person"), "scope"),
        (setting("scope", "host", value="production"), "scope"),
        (setting("scope", "pass_id", value="other"), "scope"),
        (_drop("scope", "bands"), "keys"),
        (_drop("state"), "keys"),
        (setting("revoked_by", value="x"), "keys"),
        (setting("schema", value="rp11-a3-other/1"), "schema"),
    ],
)
def test_each_statement_must_be_current_complete_and_agreeing(tmp_path: Path, key, change, reason) -> None:
    refused(reason, key, make(tmp_path, edits={key: change}).load)


@pytest.mark.parametrize("role", VIEW_ROLES)
def test_a_view_cannot_stand_for_another_role_or_source(tmp_path: Path, role: L.Role) -> None:
    other = VIEW_ROLES[(VIEW_ROLES.index(role) + 1) % 4]
    for index, change in enumerate((
        setting("role", value=other.value),
        setting("source", value=M.VIEW_SOURCES[other]),
        setting("source_sha256", value="HEAD"),
    )):
        refused("role", role.value, make(tmp_path, edits={role.value: change}, name=f"n{index}").load)


@pytest.mark.parametrize("role", VIEW_ROLES)
def test_the_snapshot_must_name_all_four_views_exactly(tmp_path: Path, role: L.Role) -> None:
    missing = make(tmp_path, edits={"a3_snapshot": _drop("views", role.value)}, name="missing")
    refused("keys", "a3_snapshot", missing.load)
    mixed = make(tmp_path, edits={"a3_snapshot": setting("views", role.value, value=WRONG)}, name="mixed")
    refused("pins", "a3_snapshot", mixed.load)


def test_a_duplicate_role_in_the_snapshot_is_refused(tmp_path: Path) -> None:
    fx = make(tmp_path)
    data = fx.files[L.Role.A3_SNAPSHOT].replace(
        b'"view_status":', b'"view_status":"' + WRONG.encode() + b'","view_status":'
    )
    envelope = dataclasses.replace(
        accept(fx.files[L.Role.PIN_ENVELOPE], fx.anchor), a3_snapshot_sha256=sha256_hex(data)
    )
    views = {r: fx.files[r] for r in VIEW_ROLES}
    refused("not-canonical", "a3_snapshot", lambda: M.check_current_state(data, views, envelope, now=NOW))
    del views[L.Role.VIEW_STATUS]
    refused("role", "a3_snapshot", lambda: M.check_current_state(data, views, envelope, now=NOW))


def test_a_snapshot_about_an_earlier_record_set_is_refused(tmp_path: Path) -> None:
    """The records move on; a snapshot that still names the old authority does not follow."""
    _, old_trust = build()
    old = M.authority_digest(old_trust)
    changed = {"a5": setting("attested_utc", value="2027-01-01T09:30:01Z")}
    fx = make(tmp_path, records=changed, edits={"a3_snapshot": setting("authority_sha256", value=old)})
    refused("authority", "a3_snapshot", fx.load)


def test_the_prompt_must_be_the_one_the_records_bind(tmp_path: Path) -> None:
    change = setting("prompt_sha256", value=WRONG)
    fx = make(tmp_path, edits={key: change for key in (*STATEMENTS, "pin_envelope")})
    refused("prompt", "pin_envelope", fx.load)


@pytest.mark.parametrize(
    ("key", "value", "reason"),
    [
        ("issued_utc", "2027-01-01T12:00:01Z", "future"),
        ("expires_utc", "2027-01-01T12:00:00Z", "expired"),
        ("expires_utc", "2027-01-01T11:30:00Z", "value"),
        ("issued_utc", "2027-01-01", "value"),
        ("expires_utc", "2027-02-30T00:00:00Z", "value"),
    ],
)
def test_a_snapshot_outside_its_freshness_is_refused(tmp_path: Path, key, value, reason) -> None:
    refused(reason, "a3_snapshot", make(tmp_path, edits={"a3_snapshot": setting(key, value=value)}).load)


def test_one_instant_judges_both_the_window_and_a3(tmp_path: Path) -> None:
    fx = make(tmp_path)
    issued = datetime(2027, 1, 1, 11, 30, tzinfo=timezone.utc)
    expires = datetime(2027, 1, 1, 13, 0, tzinfo=timezone.utc)
    fx.load(now=issued)
    fx.load(now=expires - timedelta(microseconds=1))
    refused("future", "a3_snapshot", lambda: fx.load(now=issued - timedelta(microseconds=1)))
    refused("expired", "a3_snapshot", lambda: fx.load(now=expires))  # still inside the window
    with pytest.raises(F.PreflightRefused) as caught:
        fx.load(now=datetime(2027, 1, 1, 15, 0, tzinfo=timezone.utc))
    assert caught.value.reason == "window"


def test_a_refused_binding_yields_no_result_despite_good_inputs_and_a3(tmp_path: Path) -> None:
    fx = make(tmp_path, records={"execution_auth": setting("decision", value="refuse")})
    with pytest.raises(F.PreflightRefused) as caught:
        fx.load()
    assert (caught.value.reason, caught.value.record) == ("decision", "execution_auth")


# --- changes while the records and A-3 are judged --------------------------------------


def after(monkeypatch, name: str, action) -> list:
    """Run ``action`` once ``M.<name>`` has succeeded, before the load continues."""
    real, ran = getattr(M, name), []

    def wrapped(*args, **kwargs):
        result = real(*args, **kwargs)
        action()
        ran.append(name)
        return result

    monkeypatch.setattr(M, name, wrapped)
    return ran


@pytest.mark.parametrize("step", ["bind_records", "check_current_state"])
@pytest.mark.parametrize("role", [L.Role.PIN_ENVELOPE, L.Role.A5, L.Role.VIEW_STATUS])
def test_a_leaf_replaced_during_validation_is_refused(
    tmp_path: Path, monkeypatch, step: str, role: L.Role
) -> None:
    fx = make(tmp_path)
    ran = after(monkeypatch, step, lambda: _replace(fx, fx.path(role), tmp_path))
    before = open_descriptors()
    read_refused("changed", role.value, fx.load)
    assert ran == [step]
    assert open_descriptors() == before


@pytest.mark.parametrize("step", ["bind_records", "check_current_state"])
def test_a_directory_replaced_during_validation_is_refused(
    tmp_path: Path, monkeypatch, step: str
) -> None:
    fx = make(tmp_path)
    ran = after(monkeypatch, step, lambda: _swap_root(fx, tmp_path))
    before = open_descriptors()
    with pytest.raises(L.ProtectedReadRefused) as caught:
        fx.load()
    assert caught.value.reason == "changed"
    assert ran == [step]
    assert open_descriptors() == before


# --- caller-supplied bytes -------------------------------------------------------------


class _BytesSubclass(bytes):
    pass


MALFORMED_BYTES = (
    (lambda _good: None, "type"),
    (lambda good: good.decode(), "type"),
    (bytearray, "type"),
    (memoryview, "type"),
    (_BytesSubclass, "type"),
    (lambda _good: b"", "size"),
)


def no_hash_or_parse(monkeypatch) -> None:
    monkeypatch.setattr(M, "sha256_hex", lambda *_a: pytest.fail("hashed"))
    monkeypatch.setattr(M, "parse_canonical", lambda *_a: pytest.fail("parsed"))


def a3_arguments(fx: Fixture):
    envelope = accept(fx.files[L.Role.PIN_ENVELOPE], fx.anchor)
    return fx.files[L.Role.A3_SNAPSHOT], {r: fx.files[r] for r in VIEW_ROLES}, envelope


def pinned_to(envelope: M.PinEnvelope, role: L.Role, data: bytes) -> M.PinEnvelope:
    if role is L.Role.A3_SNAPSHOT:
        return dataclasses.replace(envelope, a3_snapshot_sha256=sha256_hex(data))
    return dataclasses.replace(envelope, views={**envelope.views, role: sha256_hex(data)})


def test_an_oversized_envelope_is_refused_by_the_parser_even_when_anchored(monkeypatch) -> None:
    data = b"x" * (L.SIZE_CAPS[L.Role.PIN_ENVELOPE] + 1)
    anchor = anchor_for(data)
    no_hash_or_parse(monkeypatch)
    refused("size", "pin_envelope", lambda: accept(data, anchor))


@pytest.mark.parametrize("role", (L.Role.A3_SNAPSHOT, *VIEW_ROLES))
def test_an_oversized_statement_is_refused_even_when_pinned(
    tmp_path: Path, monkeypatch, role: L.Role
) -> None:
    snapshot, views, envelope = a3_arguments(make(tmp_path))
    data = b"x" * (L.SIZE_CAPS[role] + 1)
    envelope = pinned_to(envelope, role, data)
    if role is L.Role.A3_SNAPSHOT:
        snapshot = data
    else:
        views[role] = data
    no_hash_or_parse(monkeypatch)
    refused("size", role.value, lambda: M.check_current_state(snapshot, views, envelope, now=NOW))


def test_bytes_at_exactly_the_cap_reach_the_parser(tmp_path: Path) -> None:
    _, views, envelope = a3_arguments(make(tmp_path))
    data = b"x" * L.SIZE_CAPS[L.Role.PIN_ENVELOPE]
    refused("not-canonical", "pin_envelope", lambda: accept(data, anchor_for(data)))
    data = b"x" * L.SIZE_CAPS[L.Role.A3_SNAPSHOT]
    at_cap = pinned_to(envelope, L.Role.A3_SNAPSHOT, data)
    refused("not-canonical", "a3_snapshot", lambda: M.check_current_state(data, views, at_cap, now=NOW))


@pytest.mark.parametrize(("mangle", "reason"), MALFORMED_BYTES)
def test_malformed_input_types_are_refused_before_hashing(
    tmp_path: Path, monkeypatch, mangle, reason: str
) -> None:
    fx = make(tmp_path)
    snapshot, views, envelope = a3_arguments(fx)
    no_hash_or_parse(monkeypatch)
    data = mangle(fx.files[L.Role.PIN_ENVELOPE])
    refused(reason, "pin_envelope", lambda: accept(data, fx.anchor))
    bad_snapshot = mangle(snapshot)
    refused(
        reason, "a3_snapshot",
        lambda: M.check_current_state(bad_snapshot, views, envelope, now=NOW),
    )
    for role in VIEW_ROLES:
        changed = {**views, role: mangle(views[role])}
        refused(
            reason, role.value,
            lambda: M.check_current_state(snapshot, changed, envelope, now=NOW),
        )


# --- containment -----------------------------------------------------------------------


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    return names | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}


def test_the_modules_are_read_only_and_nothing_operational_imports_them() -> None:
    assert _imports(LOADER) == {"__future__", "hashlib", "os", "stat", "dataclasses", "enum", "types"}
    assert _imports(INPUTS) == {
        "__future__", "re", "dataclasses", "datetime", "enum", "types", "typing",
        "application.rp11.canonical", "phase_5_0_evidence.capture_contract",
        "rp11_pass_a_preflight", "rp11_protected_files",
    }
    forbidden = {
        "exec", "eval", "__import__", "environ", "getenv", "expandvars", "listdir", "scandir",
        "walk", "glob", "write", "unlink", "remove", "rename", "mkdir", "rmdir",
        "chmod", "chown", "truncate", "utime", "system", "now", "utcnow", "today", "run_pass_a",
    }
    for module in (LOADER, INPUTS):
        tree = ast.parse(module.read_text(encoding="utf-8"))
        called = {
            n.func.id if isinstance(n.func, ast.Name) else n.func.attr
            for n in ast.walk(tree)
            if isinstance(n, ast.Call) and isinstance(n.func, (ast.Name, ast.Attribute))
        }
        assert not called & forbidden, module
    assert "open" not in {
        n.func.id for n in ast.walk(ast.parse(INPUTS.read_text(encoding="utf-8")))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
    }
    # The one other importer is the current-approval adapter precursor, which is itself
    # imported by nothing (``test_rp11_current_approval.py``).
    adapter = ROOT / "tools/rp11_current_approval.py"
    for relative in ("infra", "tools", "application", "adapters", "domain"):
        for path in (ROOT / relative).rglob("*.py"):
            if path in (LOADER, INPUTS, adapter) or "__pycache__" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            assert "rp11_protected_files" not in text and "rp11_pass_a_inputs" not in text, path
