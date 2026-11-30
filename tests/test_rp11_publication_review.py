"""RP-11 pre-publication review of a proposed record and bundle, synthetic only.

Every file is written under ``tmp_path``. No process, host, capture session or
``run_pass_a``. Every record, name, digest and instant is invented. **None is an
approval, grant, attestation or current-state record.**

The bundle directory is named by the activation id, as at a final path. It is owned
by the test user, so these tests establish the checks, not a production layout.
"""

from __future__ import annotations

import dataclasses
import inspect
import os
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from application.rp11.canonical import canonical_bytes
from tests.test_rp11_current_approval import LIFETIME, body_for, intended, setup
from tests.test_rp11_pass_a_inputs import (
    GENERATION,
    VIEW_ROLES,
    WRONG,
    Fixture,
    after,
    make,
    open_descriptors,
    write,
)
from tests.test_rp11_pass_a_preflight import (
    ACTIVATION,
    NOW,
    OPERATOR,
    OTHER_ACTIVATION,
    PLAN,
    _with_step,
    build,
    setting,
)
from tools import rp11_current_approval as C
from tools import rp11_issuance_observer as O
from tools import rp11_issuance_policy as P
from tools import rp11_pass_a_inputs as M
from tools import rp11_pass_a_preflight as F
from tools import rp11_protected_files as L
from tools.phase_5_0_evidence.capture_contract import sha256_hex

COMMIT = build()[1].pinned_commit
OTHER_COMMIT = "b" * 40
RECORD = "current_approval"
REFUSALS = (C.ApprovalRefused, M.InputsRefused, L.ProtectedReadRefused, F.PreflightRefused)


def bundle(tmp_path: Path, **changes) -> Fixture:
    """A synthetic bundle at a final path. No keeper exists."""
    return make(tmp_path, name=ACTIVATION, **changes)


def proposed(fx: Fixture, **changes) -> bytes:
    return canonical_bytes(body_for(fx, **changes))


def review(fx: Fixture, record: object = None, **changes) -> C.PublicationReview:
    arguments = {
        "layout": fx.layout, "run": intended(), "plan": PLAN, "now": NOW,
        "max_lifetime": LIFETIME, **changes,
    }
    return C.review_proposed_publication(
        proposed(fx) if record is None else record, arguments.pop("layout"),
        arguments.pop("run"), arguments.pop("plan"), **arguments,
    )


def reverified(fx: Fixture) -> tuple:
    """An identity taken without the review: list the final directory and hash it."""
    return tuple(sorted((p.name, sha256_hex(p.read_bytes())) for p in fx.directory.iterdir()))


def refusal(call) -> tuple:
    with pytest.raises(REFUSALS) as caught:
        call()
    return type(caught.value), caught.value.reason, caught.value.record


# --- a valid, unpublished set ----------------------------------------------------------


def test_a_valid_unpublished_bundle_is_reviewed_and_identified(tmp_path: Path, monkeypatch) -> None:
    fx = bundle(tmp_path)
    record = proposed(fx)
    # No keeper is read and no anchor is asserted as current.
    monkeypatch.setattr(M.AuthenticatedAnchor, "__post_init__", lambda _s: pytest.fail("current"))
    monkeypatch.setattr(L.CurrentApprovalDirectory, "__init__", lambda *_a: pytest.fail("keeper"))
    monkeypatch.setattr(C, "load_bound_inputs", lambda *_a, **_k: pytest.fail("startup path"))
    before = open_descriptors()
    result = review(fx, record)
    assert open_descriptors() == before
    assert result == C.PublicationReview(
        record_sha256=sha256_hex(record),
        envelope_sha256=sha256_hex(fx.files[L.Role.PIN_ENVELOPE]),
        a3_snapshot_sha256=sha256_hex(fx.files[L.Role.A3_SNAPSHOT]),
        envelope_id=fx.anchor.envelope_id,
        generation=GENERATION,
        activation_id=ACTIVATION,
        operator=OPERATOR,
        pinned_commit=COMMIT,
        record_issued=NOW - timedelta(minutes=15),
        record_expires=NOW + timedelta(minutes=15),
        reviewed_at=NOW,
        bundle=reverified(fx),
    )
    assert type(result.bundle) is tuple and all(type(entry) is tuple for entry in result.bundle)
    assert [name for name, _digest in result.bundle] == sorted(L.FILE_NAMES.values())
    assert len(result.bundle) == 15


def test_the_result_is_neither_bound_records_nor_a_start_input() -> None:
    for kind in (C.PublicationReview, M.ReviewedInputs):
        names = {f.name for f in dataclasses.fields(kind)}
        assert not names & {"bound", "inputs", "acts", "expectations", "approval_sha256"}
    assert not issubclass(C.PublicationReview, C.CurrentBoundInputs)
    assert not issubclass(M.ReviewedInputs, M.BoundInputs)


def test_a_proposal_cannot_stand_for_a_current_anchor(tmp_path: Path, monkeypatch) -> None:
    fx = bundle(tmp_path)
    values = {f.name: getattr(fx.anchor, f.name) for f in dataclasses.fields(M.ProposedAnchor)}
    proposal = M.ProposedAnchor(**values)
    assert not isinstance(proposal, M.AuthenticatedAnchor)
    assert "provenance" not in values
    envelope = fx.files[L.Role.PIN_ENVELOPE]
    monkeypatch.setattr(os, "open", lambda *_a, **_k: pytest.fail("opened"))
    expected = (M.InputsRefused, "provenance", "anchor")
    assert refusal(lambda: fx.load(anchor=proposal)) == expected
    assert refusal(
        lambda: M.accept_envelope(envelope, proposal, generation_floor=GENERATION)
    ) == expected
    for anchor in (fx.anchor, values, None):
        assert refusal(
            lambda: M.review_proposed_inputs(fx.layout, anchor, PLAN, now=NOW)
        ) == expected


@pytest.mark.parametrize(
    "change",
    [{"envelope_id": ""}, {"envelope_sha256": "HEAD"}, {"generation": True}, {"activation_id": None}],
)
def test_a_malformed_proposal_is_refused(tmp_path: Path, change: dict) -> None:
    fx = bundle(tmp_path)
    values = {f.name: getattr(fx.anchor, f.name) for f in dataclasses.fields(M.ProposedAnchor)}
    assert refusal(lambda: M.ProposedAnchor(**{**values, **change})) == (
        M.InputsRefused, "anchor", "anchor",
    )


def test_a_startup_still_reads_the_keeper_and_decides_for_itself(tmp_path: Path) -> None:
    made = setup(tmp_path, name=ACTIVATION)
    record = made.publish()
    reviewed = review(made.inputs, record)
    started = made.load()
    assert (started.approval_sha256, started.inputs.envelope_sha256) == (
        reviewed.record_sha256, reviewed.envelope_sha256,
    )
    made.publish(state="revoked")
    assert refusal(made.load) == (C.ApprovalRefused, "revoked", RECORD)
    made.publish(record)
    assert refusal(lambda: made.load(now=NOW + timedelta(minutes=15))) == (
        C.ApprovalRefused, "expired", RECORD,
    )
    made.path.unlink()
    assert refusal(made.load) == (L.ProtectedReadRefused, "missing", RECORD)


# --- the same rules as a startup -------------------------------------------------------


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"extra": "x"}, (C.ApprovalRefused, "keys", RECORD)),
        ({"schema": "rp11-current-approval/2"}, (C.ApprovalRefused, "schema", RECORD)),
        ({"state": "revoked"}, (C.ApprovalRefused, "revoked", RECORD)),
        ({"state": "inactive"}, (C.ApprovalRefused, "state", RECORD)),
        ({"issued_utc": "2027-01-01T12:00:01Z"}, (C.ApprovalRefused, "future", RECORD)),
        ({"expires_utc": "2027-01-01T12:00:00Z"}, (C.ApprovalRefused, "expired", RECORD)),
        ({"expires_utc": "2027-01-01T12:45:01Z"}, (C.ApprovalRefused, "lifetime", RECORD)),
        ({"generation": 0}, (C.ApprovalRefused, "value", RECORD)),
        ({"envelope_id": ""}, (C.ApprovalRefused, "value", RECORD)),
        ({"envelope_sha256": "HEAD"}, (C.ApprovalRefused, "value", RECORD)),
        # The record and the intended run disagree.
        ({"activation_id": OTHER_ACTIVATION}, (C.ApprovalRefused, "activation", RECORD)),
        ({"operator": "Another Person"}, (C.ApprovalRefused, "operator", RECORD)),
        ({"pinned_commit": OTHER_COMMIT}, (C.ApprovalRefused, "commit", RECORD)),
        # The record does not name this envelope.
        ({"envelope_sha256": WRONG}, (L.ProtectedReadRefused, "digest", "pin_envelope")),
        ({"envelope_id": "synthetic-envelope-6"}, (M.InputsRefused, "identity", "pin_envelope")),
        ({"generation": GENERATION + 1}, (M.InputsRefused, "generation", "pin_envelope")),
    ],
)
def test_a_mismatched_record_is_refused_as_a_startup_would(
    tmp_path: Path, change: dict, expected: tuple
) -> None:
    made = setup(tmp_path, name=ACTIVATION)
    record = made.publish(**change)
    before = open_descriptors()
    assert refusal(lambda: review(made.inputs, record)) == expected
    assert refusal(made.load) == expected
    assert open_descriptors() == before


@pytest.mark.parametrize(
    ("change", "reason"),
    [({"operator": "Another Person"}, "operator"), ({"pinned_commit": OTHER_COMMIT}, "commit")],
)
def test_a_bundle_for_another_operator_or_commit_is_refused(
    tmp_path: Path, change: dict, reason: str
) -> None:
    """The record and the intended run agree with each other, but not with the bundle."""
    made = setup(tmp_path, name=ACTIVATION)
    record = made.publish(**change)
    run = intended(**change)
    expected = (C.ApprovalRefused, reason, "inputs")
    assert refusal(lambda: review(made.inputs, record, run=run)) == expected
    assert refusal(lambda: made.load(run=run)) == expected


def test_a_bundle_for_another_activation_is_refused(tmp_path: Path) -> None:
    fx = make(tmp_path, name=OTHER_ACTIVATION)
    record = proposed(fx, activation_id=OTHER_ACTIVATION)
    run = intended(activation_id=OTHER_ACTIVATION)
    assert refusal(lambda: review(fx, record, run=run)) == (
        M.InputsRefused, "scope", "pin_envelope",
    )


@pytest.mark.parametrize("role", tuple(L.Role))
def test_every_pinned_input_is_checked(tmp_path: Path, role: L.Role) -> None:
    fx = bundle(tmp_path)
    record = proposed(fx)
    write(fx.path(role), fx.files[role] + b"\n")
    assert refusal(lambda: review(fx, record)) == (L.ProtectedReadRefused, "digest", role.value)
    fx.path(role).unlink()
    assert refusal(lambda: review(fx, record)) == (L.ProtectedReadRefused, "missing", role.value)


@pytest.mark.parametrize("role", VIEW_ROLES)
@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (setting("generation", value=GENERATION - 1), "generation"),
        (setting("state", value="superseded"), "superseded"),
        (setting("pinned_commit", value=OTHER_COMMIT), "commit"),
        (setting("authority_sha256", value=WRONG), "authority"),
    ],
    ids=["older-generation", "superseded", "older-commit", "older-authority"],
)
def test_a_stale_view_is_refused(tmp_path: Path, role: L.Role, change, reason: str) -> None:
    fx = bundle(tmp_path, edits={role.value: change})
    assert refusal(lambda: review(fx)) == (M.InputsRefused, reason, role.value)


def test_an_expired_a3_snapshot_is_refused(tmp_path: Path) -> None:
    change = setting("expires_utc", value="2027-01-01T12:00:00Z")
    fx = bundle(tmp_path, edits={"a3_snapshot": change})
    assert refusal(lambda: review(fx)) == (M.InputsRefused, "expired", "a3_snapshot")


def test_the_records_binding_and_the_plan_are_judged(tmp_path: Path) -> None:
    refused_records = bundle(
        tmp_path, records={"execution_auth": setting("decision", value="refuse")}
    )
    assert refusal(lambda: review(refused_records)) == (
        F.PreflightRefused, "decision", "execution_auth",
    )
    (tmp_path / "second").mkdir(mode=0o700)
    fx = bundle(tmp_path / "second")
    changed = _with_step(0, argv=("/usr/bin/true",))
    assert refusal(lambda: review(fx, plan=changed)) == (F.PreflightRefused, "plan", "pass_config")


@pytest.mark.parametrize("role", [L.Role.PIN_ENVELOPE, L.Role.A5, L.Role.VIEW_STATUS])
def test_a_bundle_changed_during_the_review_yields_nothing(
    tmp_path: Path, monkeypatch, role: L.Role
) -> None:
    fx = bundle(tmp_path)
    ran = after(
        monkeypatch, "check_current_state",
        lambda: write(fx.path(role), fx.files[role] + b"\n"),
    )
    before = open_descriptors()
    assert refusal(lambda: review(fx)) == (L.ProtectedReadRefused, "changed", role.value)
    assert ran == ["check_current_state"]
    assert open_descriptors() == before


# --- arguments, bounds and the final path ----------------------------------------------


@pytest.mark.parametrize("name", ["inputs", f".staging-{ACTIVATION}", OTHER_ACTIVATION])
def test_a_bundle_not_at_its_final_path_is_not_opened(tmp_path: Path, monkeypatch, name: str) -> None:
    fx = make(tmp_path, name=name)
    record = proposed(fx)
    monkeypatch.setattr(os, "open", lambda *_a, **_k: pytest.fail("opened"))
    assert refusal(lambda: review(fx, record)) == (C.ApprovalRefused, "path", "inputs")


def test_bad_arguments_and_record_bytes_open_nothing(tmp_path: Path, monkeypatch) -> None:
    fx = bundle(tmp_path)
    good = proposed(fx)
    over = b"x" * (L.CURRENT_APPROVAL_CAP + 1)
    monkeypatch.setattr(os, "open", lambda *_a, **_k: pytest.fail("opened"))
    for value, reason in (
        (good.decode(), "type"), (bytearray(good), "type"), (memoryview(good), "type"),
        (b"", "size"), (over, "size"),
    ):
        assert refusal(lambda: review(fx, value)) == (C.ApprovalRefused, reason, "proposed")
    for value in (b"x" * L.CURRENT_APPROVAL_CAP, good[:-1], good + good):
        assert refusal(lambda: review(fx, value)) == (C.ApprovalRefused, "not-canonical", RECORD)
    revoked = proposed(fx, state="revoked")
    assert refusal(lambda: review(fx, revoked)) == (C.ApprovalRefused, "revoked", RECORD)
    for change, expected in (
        ({"layout": str(fx.directory)}, ("layout", "layout")),
        ({"run": None}, ("run", "run")),
        ({"now": NOW.replace(tzinfo=None)}, ("instant", "now")),
        ({"max_lifetime": timedelta(0)}, ("lifetime", "max_lifetime")),
        ({"max_lifetime": 3600}, ("lifetime", "max_lifetime")),
    ):
        assert refusal(lambda: review(fx, good, **change)) == (C.ApprovalRefused, *expected)


def test_nothing_has_a_default() -> None:
    assert all(
        f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING
        for f in dataclasses.fields(M.ProposedAnchor)
    )
    for function in (
        C.review_proposed_publication, C.require_reviewed_publication, M.review_proposed_inputs,
    ):
        parameters = inspect.signature(function).parameters.values()
        assert all(p.default is inspect.Parameter.empty for p in parameters)


# --- the identity of the reviewed bytes ------------------------------------------------


def reviewed_set(tmp_path: Path) -> tuple[Fixture, bytes, C.PublicationReview]:
    fx = bundle(tmp_path)
    record = proposed(fx)
    return fx, record, review(fx, record)


def compare(reviewed, record: bytes, verified, **changes) -> None:
    arguments = {
        "approved_sha256": reviewed.record_sha256, "staged": record,
        "verified_bundle": verified, **changes,
    }
    C.require_reviewed_publication(reviewed, **arguments)


NOT_THE_BUNDLE = (C.ApprovalRefused, "reviewed", "bundle")


def test_the_reviewed_record_and_bundle_match(tmp_path: Path) -> None:
    fx, record, reviewed = reviewed_set(tmp_path)
    compare(reviewed, record, reverified(fx))


def test_bytes_changed_between_review_and_staging_are_refused(tmp_path: Path) -> None:
    fx, record, reviewed = reviewed_set(tmp_path)
    # Also a valid record for the same bundle and run: only the reviewed bytes count.
    other = proposed(fx, expires_utc="2027-01-01T12:20:00Z")
    assert review(fx, other).record_sha256 == sha256_hex(other) != reviewed.record_sha256
    verified = reverified(fx)

    def check(approved, staged) -> tuple:
        return refusal(
            lambda: compare(reviewed, record, verified, approved_sha256=approved, staged=staged)
        )

    approved = reviewed.record_sha256
    for staged in (other, record + b"\n", record[:-1]):
        assert check(approved, staged) == (C.ApprovalRefused, "reviewed", "staged")
    # The approval was given for other bytes, which were then staged faithfully.
    for wrong in (sha256_hex(other), None):
        assert check(wrong, other) == (C.ApprovalRefused, "reviewed", "approved")
    assert check(approved, bytearray(record)) == (C.ApprovalRefused, "type", "staged")
    assert check(approved, b"") == (C.ApprovalRefused, "size", "staged")
    assert check(approved, b"x" * (L.CURRENT_APPROVAL_CAP + 1)) == (
        C.ApprovalRefused, "size", "staged",
    )
    for value in (None, dataclasses.asdict(reviewed)):
        assert refusal(
            lambda: C.require_reviewed_publication(
                value, approved_sha256=approved, staged=record, verified_bundle=verified
            )
        ) == (C.ApprovalRefused, "reviewed", "review")


@pytest.mark.parametrize("role", tuple(L.Role))
def test_a_file_changed_or_missing_after_the_review_is_refused(tmp_path: Path, role: L.Role) -> None:
    fx, record, reviewed = reviewed_set(tmp_path)
    write(fx.path(role), fx.files[role] + b"\n")
    assert refusal(lambda: compare(reviewed, record, reverified(fx))) == NOT_THE_BUNDLE
    fx.path(role).unlink()
    assert refusal(lambda: compare(reviewed, record, reverified(fx))) == NOT_THE_BUNDLE


def _extra_file(fx: Fixture) -> None:
    write(fx.directory / "stray", b"x")


def _renamed_file(fx: Fixture) -> None:
    fx.path(L.Role.A5).rename(fx.directory / "a5-copy.md")


def _swapped_files(fx: Fixture) -> None:
    write(fx.path(L.Role.A5), fx.files[L.Role.EXECUTION_AUTH])
    write(fx.path(L.Role.EXECUTION_AUTH), fx.files[L.Role.A5])


@pytest.mark.parametrize("change", [_extra_file, _renamed_file, _swapped_files])
def test_an_extra_or_mislabeled_file_after_the_review_is_refused(tmp_path: Path, change) -> None:
    fx, record, reviewed = reviewed_set(tmp_path)
    change(fx)
    assert refusal(lambda: compare(reviewed, record, reverified(fx))) == NOT_THE_BUNDLE


def test_another_consistent_bundle_is_not_the_reviewed_one(tmp_path: Path) -> None:
    """It would pass a review of its own; it is still not what was reviewed."""
    _fx, record, reviewed = reviewed_set(tmp_path)
    (tmp_path / "second").mkdir(mode=0o700)
    other = bundle(
        tmp_path / "second",
        records={"a5": setting("attested_utc", value="2027-01-01T09:30:01Z")},
    )
    assert review(other).bundle == reverified(other)
    assert refusal(lambda: compare(reviewed, record, reverified(other))) == NOT_THE_BUNDLE


def _relabeled(entries: tuple, index: int, name: str) -> tuple:
    return (*entries[:index], (name, entries[index][1]), *entries[index + 1:])


def _digests_swapped(entries: tuple) -> tuple:
    (first, one), (second, two) = entries[:2]
    return ((first, two), (second, one), *entries[2:])


@pytest.mark.parametrize("index", range(len(L.Role)))
def test_each_changed_missing_or_mislabeled_digest_is_refused(tmp_path: Path, index: int) -> None:
    fx, record, reviewed = reviewed_set(tmp_path)
    good = reverified(fx)
    name = good[index][0]
    for verified in (
        (*good[:index], (name, WRONG), *good[index + 1:]),
        (*good[:index], *good[index + 1:]),
        _relabeled(good, index, "stray"),
        # Another file's real name over this file's digest.
        _relabeled(good, index, good[(index + 1) % len(good)][0]),
    ):
        assert refusal(lambda: compare(reviewed, record, verified)) == NOT_THE_BUNDLE


@pytest.mark.parametrize(
    "mangle",
    [
        lambda good: (*good, ("stray", WRONG)),
        lambda good: (*good, good[0]),
        _digests_swapped,
        lambda good: tuple(reversed(good)),
        lambda good: tuple((L.Role.A5.value, d) if n == "a5.md" else (n, d) for n, d in good),
        lambda good: (),
        lambda good: list(good),
        lambda good: dict(good),
        lambda good: None,
    ],
    ids=["extra", "repeated", "digests-swapped", "reordered", "role-for-name", "empty", "list",
         "mapping", "none"],
)
def test_a_bundle_identity_of_another_shape_is_refused(tmp_path: Path, mangle) -> None:
    fx, record, reviewed = reviewed_set(tmp_path)
    verified = mangle(reverified(fx))
    assert refusal(lambda: compare(reviewed, record, verified)) == NOT_THE_BUNDLE


# --- the shape of an identity, before any equality --------------------------------------


class _Claims:
    """Equal to everything. Its equality must never be asked."""

    def __eq__(self, _other: object) -> bool:
        pytest.fail("custom equality was consulted")

    __ne__ = __eq__
    __hash__ = object.__hash__


class _Agrees:
    """Equal to everything, silently: what equality without a shape check accepts."""

    def __eq__(self, _other: object) -> bool:
        return True

    def __ne__(self, _other: object) -> bool:
        return False

    __hash__ = object.__hash__


class _AgreeingStr(str):
    __eq__ = _Agrees.__eq__
    __ne__ = _Agrees.__ne__
    __hash__ = str.__hash__


class _AgreeingTuple(tuple):
    __eq__ = _Agrees.__eq__
    __ne__ = _Agrees.__ne__
    __hash__ = tuple.__hash__


class _PlainStr(str):
    pass


class _PlainTuple(tuple):
    pass


def _entry(entries: tuple, index: int, value: object) -> tuple:
    return (*entries[:index], value, *entries[index + 1:])


def _name(value):
    """The first entry's name replaced by ``value(name)``."""
    return lambda good: _entry(good, 0, (value(good[0][0]), good[0][1]))


def _sha(value):
    """The first entry's digest replaced by ``value(digest)``."""
    return lambda good: _entry(good, 0, (good[0][0], value(good[0][1])))


#: Each is something other than fifteen ordered exact pairs of exact ``str``.
MALFORMED = {
    "outer-claims": lambda good: _Claims(),
    "outer-agrees": lambda good: _Agrees(),
    "outer-tuple-subclass": lambda good: _PlainTuple(good),
    "outer-agreeing-tuple": lambda good: _AgreeingTuple(good),
    "outer-list": lambda good: list(good),
    "outer-mapping": lambda good: dict(good),
    "outer-none": lambda good: None,
    "entry-claims": lambda good: _entry(good, 0, _Claims()),
    "entry-agrees": lambda good: _entry(good, 14, _Agrees()),
    "entries-all-agree": lambda good: tuple(_Agrees() for _ in good),
    "entry-tuple-subclass": lambda good: _entry(good, 0, _PlainTuple(good[0])),
    "entry-agreeing-tuple": lambda good: _entry(good, 0, _AgreeingTuple(("stray", WRONG))),
    "entry-list": lambda good: _entry(good, 0, list(good[0])),
    "entry-none": lambda good: _entry(good, 0, None),
    "entry-short": lambda good: _entry(good, 0, good[0][:1]),
    "entry-long": lambda good: _entry(good, 0, (*good[0], WRONG)),
    "name-claims": _name(lambda _n: _Claims()),
    "name-agrees": _name(lambda _n: _Agrees()),
    "name-agreeing-str": _name(lambda _n: _AgreeingStr("stray")),
    "name-str-subclass": _name(_PlainStr),
    "name-bytes": _name(str.encode),
    "digest-claims": _sha(lambda _d: _Claims()),
    "digest-agrees": _sha(lambda _d: _Agrees()),
    "digest-agreeing-str": _sha(lambda _d: _AgreeingStr(WRONG)),
    "digest-str-subclass": _sha(_PlainStr),
    "digest-bytes": _sha(str.encode),
    "digest-none": _sha(lambda _d: None),
    "digest-empty": _sha(lambda _d: ""),
    "digest-uppercase": _sha(lambda _d: "AB" * 32),
    "digest-short": _sha(lambda d: d[:-1]),
    "digest-long": _sha(lambda d: d + "0"),
    "digest-newline": _sha(lambda d: d + "\n"),
    "digest-not-hex": _sha(lambda d: "g" + d[1:]),
    "empty": lambda good: (),
    "missing": lambda good: good[:-1],
    "extra": lambda good: (*good, ("stray", WRONG)),
    "repeated": lambda good: (*good, good[-1]),
    "duplicate-name": lambda good: _entry(good, 1, (good[0][0], good[1][1])),
    "duplicate-entry": lambda good: _entry(good, 1, good[0]),
    "wrong-name": _name(lambda _n: "stray"),
    "role-for-name": lambda good: tuple(
        (L.Role.A5.value, d) if n == "a5.md" else (n, d) for n, d in good
    ),
    "reordered": lambda good: tuple(reversed(good)),
}


def test_a_reviewed_and_a_reverified_identity_are_well_formed(tmp_path: Path) -> None:
    fx, _record, reviewed = reviewed_set(tmp_path)
    assert M.is_bundle_identity(reviewed.bundle) is True
    assert M.is_bundle_identity(reverified(fx)) is True


@pytest.mark.parametrize("mangle", MALFORMED.values(), ids=MALFORMED.keys())
def test_a_malformed_identity_is_not_one(tmp_path: Path, mangle) -> None:
    fx, _record, _reviewed = reviewed_set(tmp_path)
    assert M.is_bundle_identity(mangle(reverified(fx))) is False


@pytest.mark.parametrize("mangle", MALFORMED.values(), ids=MALFORMED.keys())
def test_a_malformed_identity_is_refused_on_either_side(tmp_path: Path, mangle) -> None:
    fx, record, reviewed = reviewed_set(tmp_path)
    good = reverified(fx)
    bad = mangle(good)
    forged = dataclasses.replace(reviewed, bundle=bad)
    not_the_review = (C.ApprovalRefused, "reviewed", "review")
    assert refusal(lambda: compare(reviewed, record, bad)) == NOT_THE_BUNDLE
    assert refusal(lambda: compare(forged, record, good)) == not_the_review
    # The same value on both sides, which equality alone would accept.
    assert refusal(lambda: compare(forged, record, bad)) == not_the_review


#: Each is something other than an exact ``str`` of lowercase 64-hex.
MALFORMED_DIGESTS = {
    "claims": lambda _d: _Claims(),
    "agrees": lambda _d: _Agrees(),
    "agreeing-str": lambda _d: _AgreeingStr(WRONG),
    "str-subclass": _PlainStr,
    "bytes": str.encode,
    "none": lambda _d: None,
    "empty": lambda _d: "",
    "uppercase": lambda _d: "AB" * 32,
    "short": lambda d: d[:-1],
    "long": lambda d: d + "0",
    "newline": lambda d: d + "\n",
    "not-hex": lambda d: "g" + d[1:],
}


@pytest.mark.parametrize("mangle", MALFORMED_DIGESTS.values(), ids=MALFORMED_DIGESTS.keys())
def test_a_malformed_reviewed_record_digest_is_refused(tmp_path: Path, mangle) -> None:
    fx, record, reviewed = reviewed_set(tmp_path)
    good = reverified(fx)
    forged = dataclasses.replace(reviewed, record_sha256=mangle(reviewed.record_sha256))
    # Bytes that were not reviewed: permissive equality alone would accept them
    # under whatever digest was approved.
    other = proposed(fx, expires_utc="2027-01-01T12:20:00Z")
    for approved, staged in (
        (reviewed.record_sha256, record), (sha256_hex(other), other), (WRONG, other),
    ):
        assert refusal(
            lambda: compare(forged, staged, good, approved_sha256=approved)
        ) == (C.ApprovalRefused, "reviewed", "review")


# --- re-use before a swap: rebuilt identity, stated evidence, and startup afterwards ----

START_BY = timedelta(minutes=15)


def short_lived(fx: Fixture) -> bytes:
    """A proposed record within the owner's 15-minute maximum."""
    return proposed(fx, issued_utc="2027-01-01T11:55:00Z", expires_utc="2027-01-01T12:10:00Z")


def test_an_observed_listing_rebuilds_the_identity_the_comparator_and_policy_accept(
    tmp_path: Path,
) -> None:
    fx = bundle(tmp_path)
    keeper, parent = tmp_path / "keeper", tmp_path / "tree"
    keeper.mkdir()
    (parent / "checkout").mkdir(parents=True)
    table = tmp_path / "mountinfo"
    table.write_text("25 1 8:1 / / rw - ext4 /dev/sda1 rw\n")
    record = short_lived(fx)
    reviewed = review(fx, record, max_lifetime=START_BY)
    write(keeper / P.STAGED_NAME, record)
    request = O.ObservationRequest(
        layout=P.IssuanceLayout(
            keeper=str(keeper), bundle_root=str(tmp_path), owner_uid=os.geteuid(),
            owner_gid=os.getegid(), directory_mode=0o755, file_mode=0o444,
        ),
        activation_id=ACTIVATION, checkout_parent=str(parent),
        reserved=(str(parent / "checkout"),), mount_table=str(table),
    )
    observation = O.observe_issuance(request)

    # Taken from a new complete listing, not from the review.
    rebuilt = P.bundle_identity(observation.bundle)
    staged = (keeper / P.STAGED_NAME).read_bytes()
    assert observation.staged_record.sha256 == sha256_hex(staged)
    C.require_reviewed_publication(
        reviewed, approved_sha256=reviewed.record_sha256, staged=staged,
        verified_bundle=rebuilt,
    )

    # Stated: one attempt, begun after the record's issue; the review at NOW within
    # it, the lock and the comparison after it.
    attempt = P.Attempt(attempt_id="a" * 32, started_utc=NOW - timedelta(seconds=1))
    acquired, compared = NOW + timedelta(minutes=1), NOW + timedelta(minutes=2)
    evidence = P.PublicationReviewEvidence(
        attempt_id=attempt.attempt_id,
        record_sha256=reviewed.record_sha256, envelope_sha256=reviewed.envelope_sha256,
        activation_id=reviewed.activation_id, record_issued=reviewed.record_issued,
        record_expires=reviewed.record_expires,
        reviewed_at=reviewed.reviewed_at, bundle=reviewed.bundle,
        approved_sha256=reviewed.record_sha256, staged_sha256=sha256_hex(staged),
        reverified_bundle=rebuilt, reverified_utc=compared, compared_under_lock=True,
        comparison_returned=True,
    )
    approval = P.ApprovalEvidence(
        source=P.ATTENDING_OWNER, activation_id=ACTIVATION,
        envelope_sha256=reviewed.envelope_sha256, record_sha256=reviewed.record_sha256,
        under_lock=True, approved_utc=acquired, issued_utc=NOW - timedelta(minutes=5),
        expires_utc=reviewed.record_expires,
    )
    stated = SimpleNamespace(
        publication_review=evidence, approval=approval, activation_id=ACTIVATION,
        bundle=observation.bundle, lock_acquired_utc=acquired,
        attempt=attempt, earlier_attempts=(),
    )
    assert P._attempt_problems(stated) == []
    assert P._publication_review_problems(stated, compared) == []
    # The same bytes and instants, in another attempt: the review does not carry over.
    stated.attempt = dataclasses.replace(attempt, attempt_id="b" * 32)
    assert P._publication_review_problems(stated, compared) == [
        "publication-review-earlier-attempt"
    ]


def test_the_policy_and_the_comparator_require_the_same_identity_form(tmp_path: Path) -> None:
    _fx, _record, reviewed = reviewed_set(tmp_path)
    assert P._BUNDLE_NAMES == tuple(sorted(L.FILE_NAMES.values()))
    for value in (reviewed.bundle, reviewed.bundle[:-1], list(reviewed.bundle), None):
        assert P._is_identity(value) is M.is_bundle_identity(value)


def test_a_passing_comparison_grants_nothing_and_startup_reads_the_record_again(
    tmp_path: Path,
) -> None:
    made = setup(tmp_path, name=ACTIVATION)
    record = short_lived(made.inputs)
    reviewed = review(made.inputs, record, max_lifetime=START_BY)
    compare(reviewed, record, reverified(made.inputs))
    made.publish(record)
    made.load(max_lifetime=START_BY)
    # Revoked after the comparison passed: the earlier result counts for nothing.
    made.publish(state="revoked")
    assert refusal(lambda: made.load(max_lifetime=START_BY)) == (
        C.ApprovalRefused, "revoked", RECORD,
    )


def test_limit_the_review_does_not_see_a_sixteenth_file(tmp_path: Path) -> None:
    """No directory is listed by the review. The issuer's reverification must list it."""
    fx = bundle(tmp_path)
    _extra_file(fx)
    record = proposed(fx)
    reviewed = review(fx, record)
    assert len(reviewed.bundle) == 15
    assert refusal(lambda: compare(reviewed, record, reverified(fx))) == NOT_THE_BUNDLE
