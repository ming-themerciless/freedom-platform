"""The activation marker contract, over invented bytes only.

**Nothing here is a candidate, marker or attestation of anything.** Every host,
operator, outcome and evidence byte is made up. No host, process tree, mount or
protected directory is read, and nothing is published or activated."""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import inspect
import json
from datetime import timedelta
from pathlib import Path

import pytest

from application.rp11.canonical import canonical_bytes
from tests.test_rp11_host_attestation_contract import (
    ATTESTOR,
    EVIDENCE,
    HOST,
    MOUNTS,
    PRE_ISSUE,
    RESIDUAL,
    SHAPE_IDS,
    SHAPES,
    attestation,
    canonical,
    document as pre_issue_document,
    entry,
    evidence_for,
    paths,
    put,
    remove,
    residual,
    sha,
    stamp,
)
from tests.test_rp11_issuance_policy import (
    COLLECTED,
    EXPIRES,
    ISSUED,
    NOW,
    STARTED,
    attempt,
    issue,
)
from tools import rp11_activation_marker as M
from tools import rp11_current_approval as C
from tools import rp11_host_attestation_contract as H
from tools import rp11_issuance_policy as P
from tools import rp11_protected_files as F
from tools import rp11_residual_acceptance as R

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_activation_marker.py"

ACTIVATION = "rp11-act-20270101T110000Z-0123abcd"
OTHER_ACTIVATION = "rp11-act-20270101T110000Z-89abcdef"
CONFIRMER = H.Attestor(identity="Synthetic Confirmer", role="synthetic-confirming-role")
READ_AT = NOW
OBSERVED_AT = NOW + timedelta(minutes=2)
JUDGED_AT = NOW + timedelta(minutes=3)
TICK = timedelta(microseconds=1)
LATE_EVIDENCE = evidence_for(H.CONFIRMED_ASSUMPTIONS)
RUN = C.IntendedRun(
    activation_id=ACTIVATION, operator="Synthetic Operator", pinned_commit="c" * 40
)


def seconds(instant) -> str:
    return instant.strftime("%Y-%m-%dT%H:%M:%SZ")


def candidate_document() -> dict:
    return {
        "schema": M.CANDIDATE_SCHEMA, "state": "candidate", "generation": 1,
        "envelope_id": "synthetic-envelope", "envelope_sha256": "e" * 64,
        "activation_id": ACTIVATION, "operator": RUN.operator,
        "pinned_commit": RUN.pinned_commit,
        "issued_utc": seconds(ISSUED), "expires_utc": seconds(EXPIRES),
    }


CANDIDATE = canonical(candidate_document())


def read_back(raw: bytes = CANDIDATE, read_utc=READ_AT) -> M.CandidateReadBack:
    return M.CandidateReadBack(raw=raw, read_utc=read_utc)


def marker_document(candidate: bytes = CANDIDATE) -> dict:
    return {
        "schema": M.MARKER_SCHEMA,
        "trust_model_version": R.TRUST_MODEL_VERSION,
        "trust_model_sha256": R.TRUST_MODEL_SHA256,
        "host": dataclasses.asdict(HOST),
        "activation_id": ACTIVATION,
        "attempt_id": attempt().attempt_id,
        "attempt_started_utc": stamp(STARTED),
        "candidate_sha256": sha(candidate),
        "candidate_size": len(candidate),
        "candidate_read_back_utc": stamp(READ_AT),
        "pre_issue_sha256": PRE_ISSUE.sha256,
        "snapshot_sha256": RESIDUAL.snapshot_sha256,
        "acceptance_sha256": RESIDUAL.acceptance_sha256,
        "observed_from_utc": stamp(READ_AT),
        "observed_to_utc": stamp(OBSERVED_AT),
        "attested_utc": stamp(OBSERVED_AT),
        "attestor": dataclasses.asdict(CONFIRMER),
        "confirmed": [
            entry(LATE_EVIDENCE[0], M.HELD_THROUGH_OBSERVATION),
            entry(LATE_EVIDENCE[1], M.HELD_AS_OF_OBSERVATION),
        ],
    }


MARKER = canonical(marker_document())


def judge(marker: object = MARKER, **changes) -> tuple[str, ...]:
    values = {
        "candidate": CANDIDATE, "candidate_read_back": read_back(),
        "evidence": LATE_EVIDENCE, "pre_issue": PRE_ISSUE, "pre_issue_evidence": EVIDENCE,
        "activation_id": ACTIVATION, "host": HOST, "attestor": ATTESTOR,
        "confirmer": CONFIRMER, "mount_residual": RESIDUAL, "mounts": MOUNTS,
        "attempt": attempt(), "now": JUDGED_AT, **changes,
    }
    return M.activation_problems(marker, **values)


def edited(edit) -> tuple[str, ...]:
    changed = marker_document()
    edit(changed)
    return judge(canonical(changed))


def with_candidate(edit) -> tuple[str, ...]:
    """A changed candidate, read back as changed and named by its own marker, so
    that only the candidate itself can be at fault."""
    changed = candidate_document()
    edit(changed)
    raw = canonical(changed)
    return judge(
        canonical(marker_document(raw)), candidate=raw, candidate_read_back=read_back(raw)
    )


# --- the consistent case, and what it does not do ------------------------------------------


def test_a_consistent_statement_raises_no_problem() -> None:
    assert judge() == ()


def test_an_empty_result_removes_no_refusal_and_opens_no_gate() -> None:
    assert judge() == ()
    assert P.HOST_UNATTESTED == ("mount-residual-host-unattested",)
    facts = issue(mount_residual=RESIDUAL)
    assert P.publication_problems(facts, now=NOW) == ("mount-residual-host-unattested",)
    assert not any("marker" in f.name for f in dataclasses.fields(P.IssuanceFacts))
    assert not any("marker" in step or "activat" in step for step in P.ISSUE_STEPS)


# --- missing and partial: fail closed ------------------------------------------------------


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"candidate": None}, ("activation-candidate-missing",)),
        ({"candidate_read_back": None}, ("activation-read-back-missing",)),
        ({"pre_issue": None}, ("activation-marker-pre-issue", "host-attestation-missing")),
        ({"pre_issue_evidence": None},
         ("activation-marker-pre-issue", "host-attestation-evidence-missing")),
        ({"mount_residual": None},
         ("activation-marker-pre-issue", "mount-residual-unevidenced")),
        ({"evidence": None}, ("activation-marker-evidence-missing",)),
        ({"evidence": ()}, ("activation-marker-evidence-set",)),
        ({"evidence": LATE_EVIDENCE[:1]}, ("activation-marker-evidence-set",)),
    ],
    ids=[
        "candidate", "read-back", "pre-issue", "pre-issue-evidence", "residual", "evidence",
        "empty-evidence", "partial-evidence",
    ],
)
def test_each_missing_input_refuses(changes, expected) -> None:
    assert judge(**changes) == expected


def test_a_missing_marker_refuses_however_good_the_rest_is() -> None:
    # The candidate, its read-back, the pre-issue undertakings and the evidence
    # are all in order: that is not activation.
    assert H.pre_issue_problems(
        PRE_ISSUE, evidence=EVIDENCE, host=HOST, attestor=ATTESTOR, mount_residual=RESIDUAL,
        mounts=MOUNTS, attempt=attempt(), now=READ_AT,
    ) == ()
    assert judge(None) == ("activation-marker-missing",)


def test_every_truncation_of_the_marker_refuses() -> None:
    for end in range(len(MARKER)):
        assert judge(MARKER[:end]) == ("activation-marker-malformed",), end


def test_every_truncation_of_the_candidate_refuses() -> None:
    for end in range(len(CANDIDATE)):
        raw = CANDIDATE[:end]
        assert judge(candidate=raw, candidate_read_back=read_back(raw)) == (
            "activation-candidate-malformed",
        ), end


def test_a_partial_read_back_refuses() -> None:
    for end in (0, 1, len(CANDIDATE) - 1):
        assert "activation-read-back-mismatch" in judge(
            candidate_read_back=read_back(CANDIDATE[:end])
        )


@pytest.mark.parametrize(
    "damage",
    [
        lambda raw: raw + b"\n",
        lambda raw: raw + raw,
        lambda raw: raw.replace(b'":', b'": ', 1),
        lambda raw: raw.replace(b"{", b'{"acceptance_sha256":"x",', 1),
        lambda raw: b"[" * H.MAX_ATTESTATION,
        lambda raw: b"null\n",
        lambda raw: b"\x00" * len(raw),
        lambda raw: b"\xff" + raw,
        lambda raw: raw + b" " * H.MAX_ATTESTATION,
        lambda raw: bytearray(raw),
        lambda raw: raw.decode(),
        lambda raw: True,
        lambda raw: H.HostAttestation(raw=raw, sha256=sha(raw)),
    ],
    ids=[
        "trailing", "doubled", "spacing", "duplicate-key", "deep", "null", "zeroed",
        "not-ascii", "oversize", "bytearray", "str", "bool", "wrapped",
    ],
)
def test_a_hostile_marker_is_refused(damage) -> None:
    assert judge(damage(MARKER)) == ("activation-marker-malformed",)


# --- exact fields: no boolean, no future fact, nothing about the marker's own storage -------

PATHS = tuple(paths(marker_document()))
IDS = [".".join(map(str, p)) for p in PATHS]


def test_the_marker_has_exactly_these_fields() -> None:
    assert set(marker_document()) == {
        "schema", "trust_model_version", "trust_model_sha256", "host", "activation_id",
        "attempt_id", "attempt_started_utc", "candidate_sha256", "candidate_size",
        "candidate_read_back_utc", "pre_issue_sha256", "snapshot_sha256", "acceptance_sha256",
        "observed_from_utc", "observed_to_utc", "attested_utc", "attestor", "confirmed",
    }


@pytest.mark.parametrize(
    "field",
    [
        "activated", "activated_utc", "published_utc", "marker_sha256", "marker_read_back_utc",
        "marker_location", "stored", "release_read_back_utc", "expires_utc", "state",
    ],
)
def test_the_marker_cannot_claim_its_publication_or_storage(field) -> None:
    assert edited(put(field, value=stamp(JUDGED_AT))) == ("activation-marker-malformed",)


@pytest.mark.parametrize("path", PATHS, ids=IDS)
def test_every_marker_field_is_required(path) -> None:
    problems = edited(remove(*path))
    if path[0] == "confirmed" and len(path) == 2:
        assert "activation-marker-assumptions" in problems
    else:
        assert problems == ("activation-marker-malformed",)


@pytest.mark.parametrize("path", PATHS, ids=IDS)
@pytest.mark.parametrize("value", SHAPES, ids=SHAPE_IDS)
def test_no_marker_field_accepts_a_boolean_or_another_shape(path, value) -> None:
    problems = edited(put(*path, value=value))
    if path == ("confirmed",) and value == []:
        assert "activation-marker-assumptions" in problems
    elif path[-1] == "evidence_size" and type(value) is int and value == 1:
        assert len(problems) == 1
        assert problems[0].startswith("activation-marker-evidence-mismatch:")
    elif path == ("candidate_size",) and type(value) is int and value == 1:
        assert problems == ("activation-marker-candidate",)
    else:
        assert problems == ("activation-marker-malformed",)


# --- the bindings --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "value", "expected"),
    [
        (("schema",), "rp11-activation-marker/2", "schema"),
        (("trust_model_version",), "rp11-mount-residual-trust-model/2", "model"),
        (("trust_model_sha256",), "0" * 64, "model"),
        (("host", "nodename"), "other-host", "host"),
        (("host", "machine_id_sha256"), "0" * 64, "host"),
        (("host", "boot_id_sha256"), "0" * 64, "host"),
        (("activation_id",), OTHER_ACTIVATION, "activation"),
        (("attempt_id",), "b" * 32, "attempt"),
        (("attempt_started_utc",), stamp(STARTED + TICK), "attempt"),
        (("candidate_sha256",), "0" * 64, "candidate"),
        (("candidate_size",), len(CANDIDATE) + 1, "candidate"),
        (("candidate_read_back_utc",), stamp(READ_AT - TICK), "read-back"),
        (("pre_issue_sha256",), "0" * 64, "pre-issue-identity"),
        (("snapshot_sha256",), "0" * 64, "residual"),
        (("acceptance_sha256",), "0" * 64, "residual"),
        (("attestor", "identity"), ATTESTOR.identity, "attestor"),
        (("attestor", "role"), "another-role", "attestor"),
    ],
)
def test_each_binding_must_match_exactly(path, value, expected) -> None:
    assert edited(put(*path, value=value)) == (f"activation-marker-{expected}",)


def test_a_candidate_changed_after_confirmation_is_not_the_confirmed_one() -> None:
    for field, value in (
        ("generation", 2), ("envelope_sha256", "f" * 64), ("operator", "Other Operator"),
        ("pinned_commit", "d" * 40), ("envelope_id", "other-envelope"),
        ("expires_utc", seconds(EXPIRES - timedelta(seconds=1))),
    ):
        changed = canonical({**candidate_document(), field: value})
        # Read back as changed, under the marker made for the original bytes.
        assert judge(candidate=changed, candidate_read_back=read_back(changed)) == (
            "activation-marker-candidate",
        ), field
        # Or the bytes to activate are no longer the bytes read back.
        assert judge(candidate=changed) == ("activation-read-back-mismatch",), field


def test_a_marker_does_not_carry_to_another_activation_attempt_or_residual() -> None:
    assert judge(activation_id=OTHER_ACTIVATION) == ("activation-candidate-activation",)
    assert judge(attempt=attempt(attempt_id="b" * 32)) == (
        "activation-marker-pre-issue", "mount-residual-refused:other-attempt",
    )
    later = residual(collected=COLLECTED + TICK)
    assert judge(mount_residual=later)[0] == "activation-marker-pre-issue"


def test_a_restart_before_the_judgement_refuses_when_the_current_boot_is_expected() -> None:
    rebooted = dataclasses.replace(HOST, boot_id_sha256="3" * 64)
    assert judge(host=rebooted) == ("activation-marker-pre-issue", "host-attestation-host")


def test_another_passing_pre_issue_record_is_not_the_one_named() -> None:
    changed = pre_issue_document()
    changed["user_namespaces"]["state"] = "disabled"
    assert judge(pre_issue=attestation(canonical(changed))) == (
        "activation-marker-pre-issue-identity",
    )


@pytest.mark.parametrize(
    ("edit", "expected"),
    [
        (put("observed", 0, "outcome", value=H.NOT_MET), "host-attestation-unmet:TM-1"),
        (put("undertaken", 0, "status", value=H.NOT_UNDERTAKEN),
         "host-attestation-not-undertaken:TM-7"),
        (put("attested_utc", value=stamp(READ_AT + TICK)), "host-attestation-order"),
    ],
    ids=["unmet", "not-undertaken", "after-read-back"],
)
def test_the_marker_cannot_cure_the_pre_issue_record(edit, expected) -> None:
    changed = pre_issue_document()
    edit(changed)
    assert judge(pre_issue=attestation(canonical(changed))) == (
        "activation-marker-pre-issue", expected,
    )


# --- old records refuse --------------------------------------------------------------------


def test_the_superseded_post_release_confirmation_is_refused() -> None:
    new = marker_document()
    dropped = ("activation_id", "candidate_sha256", "candidate_size", "candidate_read_back_utc")
    old = {k: v for k, v in new.items() if k not in dropped}
    old["schema"] = "rp11-host-post-release-confirmation/1"
    old["release_read_back_utc"] = stamp(READ_AT)
    old["confirmed"][0]["outcome"] = "held-through-release-read-back"
    assert judge(canonical(old)) == ("activation-marker-malformed",)
    assert not hasattr(H, "confirmation_problems")
    assert not hasattr(H, "CONFIRMATION_SCHEMA")


def test_no_other_record_stands_in_for_the_marker() -> None:
    for raw in (PRE_ISSUE.raw, CANDIDATE, RESIDUAL.acceptance, RESIDUAL.snapshot):
        assert judge(raw) == ("activation-marker-malformed",)


def test_the_old_confirmation_word_is_not_a_word() -> None:
    assert edited(put("confirmed", 0, "outcome", value="held-through-release-read-back")) == (
        "activation-marker-malformed",
    )


def test_a_pre_issue_record_of_the_superseded_model_is_refused() -> None:
    changed = pre_issue_document()
    changed["schema"] = "rp11-host-pre-issue-attestation/1"
    changed["trust_model_version"] = "rp11-mount-residual-trust-model/2"
    changed["trust_model_sha256"] = (
        "fdbdf5c7d97ba0b435b6c2d2b22ff4ae246846ba2cc5a64410bd940f7445b59a"
    )
    assert judge(pre_issue=attestation(canonical(changed))) == (
        "activation-marker-pre-issue", "host-attestation-schema", "host-attestation-model",
    )


def test_the_current_approval_record_is_not_a_candidate() -> None:
    old = canonical({**candidate_document(), "schema": C.APPROVAL_SCHEMA, "state": "active"})
    assert judge(
        canonical(marker_document(old)), candidate=old, candidate_read_back=read_back(old)
    ) == ("activation-candidate-malformed",)


# --- the superseded version 3 ----------------------------------------------------------

#: Version 3 of the trust-model record, as it was pinned before version 4.
VERSION_3 = (
    "rp11-mount-residual-trust-model/3",
    "dc914c1b3033d9ebb04148be28a00d771647c4447a0af6c6eb315be0ce8f823d",
)


#: Version 4 of the trust-model record, as it was pinned until 2026-12-04. It said no
#: observer or judge covers a set directory or file, which the evidence set observer
#: made untrue (Codex R1); version 5 states what is observed and judged.
VERSION_4 = (
    "rp11-mount-residual-trust-model/4",
    "1cd5191fbbd0c129ac671f74e9ea7b6fa16fa20464f339a92ed7160cf0757ad3",
)


#: Version 5 of the trust-model record, as it was pinned until 2026-12-05. It said no
#: loader exists, which the evidence set content load made untrue; version 6 states it.
VERSION_5 = (
    "rp11-mount-residual-trust-model/5",
    "458cf93e3fe6b1ae08d7fa4196aefc4b1605dd36b25ec335f5d68ade600c7be1",
)


#: Version 6 of the trust-model record, as it was pinned until 2026-12-05. It said the
#: content load has no caller, which the pre-publication set review made untrue;
#: version 7 states it.
VERSION_6 = (
    "rp11-mount-residual-trust-model/6",
    "ff39e8a25d0266302f7df86c414ace15063a9c6a13417f335a0176c4121df2b0",
)


#: Version 7 of the trust-model record, as it was pinned until 2026-12-06. It said the
#: pre-publication set review is the content load's only caller, which the
#: retained-activation set review made untrue; version 8 states it.
VERSION_7 = (
    "rp11-mount-residual-trust-model/7",
    "98491f3bbdfb5d306a5753c4a83c0024f3e770e198642d1b5cc30712fc4ea2e2",
)


#: Version 8 of the trust-model record, as it was pinned until 2026-12-06. It said no
#: writer exists, which the unwired evidence set writer precursor made untrue; version 9
#: states it.
VERSION_8 = (
    "rp11-mount-residual-trust-model/8",
    "ac1cfe62522e61a38ececc2ba51158379a68d972c6c3f594e0e1f84b6a790d7c",
)


#: Version 9 of the trust-model record, as it was pinned until 2026-12-07. It said the
#: pre-publication review and the writer have no caller, which the unwired held-lock
#: evidence publication orchestrator made untrue; version 10 states it.
VERSION_9 = (
    "rp11-mount-residual-trust-model/9",
    "14a92ca8c2623d9523f7e3ffe91c2f854dfd411d7d974109a0035a44b11cb63e",
)


def under_version_3(*, residual=RESIDUAL, pre_issue=PRE_ISSUE, marker=MARKER, layers=3):
    """``(residual evidence, pre-issue record, marker)`` with the oldest ``layers``
    of the chain naming version 3 and every digest that binds them restated, so
    that nothing but the named record differs. 3: all. 2: pre-issue and marker.
    1: the marker alone."""
    return under_version(
        VERSION_3, residual=residual, pre_issue=pre_issue, marker=marker, layers=layers
    )


def under_version_4(*, residual=RESIDUAL, pre_issue=PRE_ISSUE, marker=MARKER, layers=3):
    """As ``under_version_3``, for the superseded version 4."""
    return under_version(
        VERSION_4, residual=residual, pre_issue=pre_issue, marker=marker, layers=layers
    )


def under_version(version, *, residual=RESIDUAL, pre_issue=PRE_ISSUE, marker=MARKER, layers=3):
    def old(raw: bytes) -> bytes:
        document = json.loads(raw)
        document["trust_model_version"], document["trust_model_sha256"] = version
        return canonical(document)

    stated = json.loads(marker)
    if layers == 3:
        acceptance = old(residual.acceptance)
        residual = dataclasses.replace(
            residual, acceptance=acceptance, acceptance_sha256=sha(acceptance)
        )
        earlier = json.loads(pre_issue.raw)
        earlier["acceptance_sha256"] = residual.acceptance_sha256
        pre_issue = attestation(canonical(earlier))
        stated["acceptance_sha256"] = residual.acceptance_sha256
    if layers >= 2:
        pre_issue = attestation(old(pre_issue.raw))
        stated["pre_issue_sha256"] = pre_issue.sha256
    return residual, pre_issue, old(canonical(stated))


def under_version_5(*, residual=RESIDUAL, pre_issue=PRE_ISSUE, marker=MARKER, layers=3):
    """As ``under_version_3``, for the superseded version 5."""
    return under_version(
        VERSION_5, residual=residual, pre_issue=pre_issue, marker=marker, layers=layers
    )


def under_version_6(*, residual=RESIDUAL, pre_issue=PRE_ISSUE, marker=MARKER, layers=3):
    """As ``under_version_3``, for the superseded version 6."""
    return under_version(
        VERSION_6, residual=residual, pre_issue=pre_issue, marker=marker, layers=layers
    )


def under_version_7(*, residual=RESIDUAL, pre_issue=PRE_ISSUE, marker=MARKER, layers=3):
    """As ``under_version_3``, for the superseded version 7."""
    return under_version(
        VERSION_7, residual=residual, pre_issue=pre_issue, marker=marker, layers=layers
    )


def under_version_8(*, residual=RESIDUAL, pre_issue=PRE_ISSUE, marker=MARKER, layers=3):
    """As ``under_version_3``, for the superseded version 8."""
    return under_version(
        VERSION_8, residual=residual, pre_issue=pre_issue, marker=marker, layers=layers
    )


def under_version_9(*, residual=RESIDUAL, pre_issue=PRE_ISSUE, marker=MARKER, layers=3):
    """As ``under_version_3``, for the superseded version 9."""
    return under_version(
        VERSION_9, residual=residual, pre_issue=pre_issue, marker=marker, layers=layers
    )


def pin_version(monkeypatch, version) -> None:
    for module in (R, H):
        monkeypatch.setattr(module, "TRUST_MODEL_VERSION", version[0])
        monkeypatch.setattr(module, "TRUST_MODEL_SHA256", version[1])


def pin_version_3(monkeypatch) -> None:
    """The control: the pin as it was."""
    pin_version(monkeypatch, VERSION_3)


def pin_version_4(monkeypatch) -> None:
    """The control: the pin as it was until 2026-12-04."""
    pin_version(monkeypatch, VERSION_4)


def pin_version_5(monkeypatch) -> None:
    """The control: the pin as it was until 2026-12-05."""
    pin_version(monkeypatch, VERSION_5)


@pytest.mark.parametrize(
    ("layers", "expected"),
    [
        (3, ("activation-marker-pre-issue", "mount-residual-trust-model")),
        (2, ("activation-marker-pre-issue", "host-attestation-model")),
        (1, ("activation-marker-model",)),
    ],
)
def test_a_record_naming_version_3_is_refused_at_every_layer(layers, expected) -> None:
    residual_, pre_issue, marker = under_version_3(layers=layers)
    assert judge(marker, mount_residual=residual_, pre_issue=pre_issue) == expected


def test_the_version_3_chain_is_otherwise_consistent(monkeypatch) -> None:
    residual_, pre_issue, marker = under_version_3()
    pin_version_3(monkeypatch)
    assert judge(marker, mount_residual=residual_, pre_issue=pre_issue) == ()


@pytest.mark.parametrize(
    ("layers", "expected"),
    [
        (3, ("activation-marker-pre-issue", "mount-residual-trust-model")),
        (2, ("activation-marker-pre-issue", "host-attestation-model")),
        (1, ("activation-marker-model",)),
    ],
)
def test_a_record_naming_version_4_is_refused_at_every_layer(layers, expected) -> None:
    residual_, pre_issue, marker = under_version_4(layers=layers)
    assert judge(marker, mount_residual=residual_, pre_issue=pre_issue) == expected


def test_the_version_4_chain_is_otherwise_consistent(monkeypatch) -> None:
    """The control: with the pin as it was, the same chain passes, so the pin is
    the only difference."""
    residual_, pre_issue, marker = under_version_4()
    pin_version_4(monkeypatch)
    assert judge(marker, mount_residual=residual_, pre_issue=pre_issue) == ()


@pytest.mark.parametrize(
    ("layers", "expected"),
    [
        (3, ("activation-marker-pre-issue", "mount-residual-trust-model")),
        (2, ("activation-marker-pre-issue", "host-attestation-model")),
        (1, ("activation-marker-model",)),
    ],
)
def test_a_record_naming_version_5_is_refused_at_every_layer(layers, expected) -> None:
    residual_, pre_issue, marker = under_version_5(layers=layers)
    assert judge(marker, mount_residual=residual_, pre_issue=pre_issue) == expected


def test_the_version_5_chain_is_otherwise_consistent(monkeypatch) -> None:
    residual_, pre_issue, marker = under_version_5()
    pin_version_5(monkeypatch)
    assert judge(marker, mount_residual=residual_, pre_issue=pre_issue) == ()


def pin_version_6(monkeypatch) -> None:
    """The control: the pin as it was before the set review."""
    pin_version(monkeypatch, VERSION_6)


@pytest.mark.parametrize(
    ("layers", "expected"),
    [
        (3, ("activation-marker-pre-issue", "mount-residual-trust-model")),
        (2, ("activation-marker-pre-issue", "host-attestation-model")),
        (1, ("activation-marker-model",)),
    ],
)
def test_a_record_naming_version_6_is_refused_at_every_layer(layers, expected) -> None:
    residual_, pre_issue, marker = under_version_6(layers=layers)
    assert judge(marker, mount_residual=residual_, pre_issue=pre_issue) == expected


def test_the_version_6_chain_is_otherwise_consistent(monkeypatch) -> None:
    residual_, pre_issue, marker = under_version_6()
    pin_version_6(monkeypatch)
    assert judge(marker, mount_residual=residual_, pre_issue=pre_issue) == ()


def pin_version_7(monkeypatch) -> None:
    """The control: the pin as it was before the retained set review."""
    pin_version(monkeypatch, VERSION_7)


@pytest.mark.parametrize(
    ("layers", "expected"),
    [
        (3, ("activation-marker-pre-issue", "mount-residual-trust-model")),
        (2, ("activation-marker-pre-issue", "host-attestation-model")),
        (1, ("activation-marker-model",)),
    ],
)
def test_a_record_naming_version_7_is_refused_at_every_layer(layers, expected) -> None:
    residual_, pre_issue, marker = under_version_7(layers=layers)
    assert judge(marker, mount_residual=residual_, pre_issue=pre_issue) == expected


def test_the_version_7_chain_is_otherwise_consistent(monkeypatch) -> None:
    residual_, pre_issue, marker = under_version_7()
    pin_version_7(monkeypatch)
    assert judge(marker, mount_residual=residual_, pre_issue=pre_issue) == ()


def pin_version_8(monkeypatch) -> None:
    """The control: the pin as it was before the evidence set writer precursor."""
    pin_version(monkeypatch, VERSION_8)


@pytest.mark.parametrize(
    ("layers", "expected"),
    [
        (3, ("activation-marker-pre-issue", "mount-residual-trust-model")),
        (2, ("activation-marker-pre-issue", "host-attestation-model")),
        (1, ("activation-marker-model",)),
    ],
)
def test_a_record_naming_version_8_is_refused_at_every_layer(layers, expected) -> None:
    residual_, pre_issue, marker = under_version_8(layers=layers)
    assert judge(marker, mount_residual=residual_, pre_issue=pre_issue) == expected


def test_the_version_8_chain_is_otherwise_consistent(monkeypatch) -> None:
    residual_, pre_issue, marker = under_version_8()
    pin_version_8(monkeypatch)
    assert judge(marker, mount_residual=residual_, pre_issue=pre_issue) == ()


def pin_version_9(monkeypatch) -> None:
    """The control: the pin as it was before the held-lock orchestrator."""
    pin_version(monkeypatch, VERSION_9)


@pytest.mark.parametrize(
    ("layers", "expected"),
    [
        (3, ("activation-marker-pre-issue", "mount-residual-trust-model")),
        (2, ("activation-marker-pre-issue", "host-attestation-model")),
        (1, ("activation-marker-model",)),
    ],
)
def test_a_record_naming_version_9_is_refused_at_every_layer(layers, expected) -> None:
    residual_, pre_issue, marker = under_version_9(layers=layers)
    assert judge(marker, mount_residual=residual_, pre_issue=pre_issue) == expected


def test_the_version_9_chain_is_otherwise_consistent(monkeypatch) -> None:
    residual_, pre_issue, marker = under_version_9()
    pin_version_9(monkeypatch)
    assert judge(marker, mount_residual=residual_, pre_issue=pre_issue) == ()


# --- the candidate is inactive, and startup is unchanged -----------------------------------


def test_the_candidate_is_shaped_like_the_approval_record_but_is_another_one() -> None:
    assert M._CANDIDATE_FIELDS == set(C._KEYS)
    assert M.MAX_CANDIDATE == F.CURRENT_APPROVAL_CAP
    assert M.CANDIDATE_SCHEMA != C.APPROVAL_SCHEMA
    assert M.CANDIDATE_STATE != "active"
    assert CANDIDATE == canonical_bytes(candidate_document())
    assert MARKER == canonical_bytes(marker_document())


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({}, "schema"),
        # Each of the two differences refuses by itself.
        ({"schema": C.APPROVAL_SCHEMA}, "state"),
        ({"state": "active"}, "schema"),
    ],
    ids=["as-is", "relabelled-schema", "relabelled-state"],
)
def test_the_unchanged_approval_judgement_refuses_a_candidate(changes, reason) -> None:
    raw = canonical({**candidate_document(), **changes})
    with pytest.raises(C.ApprovalRefused) as refused:
        C._judge(raw, RUN, NOW, P.MAX_APPROVAL_LIFETIME)
    assert refused.value.reason == reason


def test_the_unchanged_approval_judgement_refuses_a_marker() -> None:
    with pytest.raises(C.ApprovalRefused) as refused:
        C._judge(MARKER, RUN, NOW, P.MAX_APPROVAL_LIFETIME)
    assert refused.value.reason == "keys"


@pytest.mark.parametrize(
    ("edit", "expected"),
    [
        (put("state", value="active"), "activation-candidate-malformed"),
        (put("state", value="revoked"), "activation-candidate-malformed"),
        (put("generation", value=True), "activation-candidate-malformed"),
        (put("generation", value=-1), "activation-candidate-malformed"),
        (put("pinned_commit", value="C" * 40), "activation-candidate-malformed"),
        (put("expires_utc", value=stamp(EXPIRES)), "activation-candidate-malformed"),
        (put("extra", value="x"), "activation-candidate-malformed"),
        (remove("operator"), "activation-candidate-malformed"),
        (put("operator", value="x" * 5_000), "activation-candidate-malformed"),
        (put("activation_id", value=OTHER_ACTIVATION), "activation-candidate-activation"),
        (put("issued_utc", value=seconds(STARTED + timedelta(seconds=1))),
         "activation-candidate-order"),
        (put("expires_utc", value=seconds(EXPIRES + timedelta(seconds=1))),
         "activation-candidate-lifetime"),
        (put("expires_utc", value=seconds(JUDGED_AT)), "activation-candidate-expired"),
    ],
    ids=[
        "active", "revoked", "bool-generation", "negative", "commit", "instant-spelling",
        "extra", "absent", "oversize", "activation", "issued-in-attempt", "lifetime",
        "expired",
    ],
)
def test_a_defective_candidate_is_refused_even_with_a_matching_marker(edit, expected) -> None:
    assert with_candidate(edit) == (expected,)


def test_a_candidate_must_be_unexpired_at_the_judgement() -> None:
    assert judge(now=EXPIRES - TICK) == ()
    for late in (EXPIRES, EXPIRES + timedelta(days=1)):
        assert judge(now=late) == ("activation-candidate-expired",)


# --- time ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "edit",
    [
        put("observed_from_utc", value=stamp(READ_AT - TICK)),
        put("observed_from_utc", value=stamp(OBSERVED_AT + TICK)),
        put("attested_utc", value=stamp(OBSERVED_AT - TICK)),
        put("attested_utc", value=stamp(JUDGED_AT + TICK)),
    ],
    ids=["before-read-back", "reversed", "before-observation-end", "future"],
)
def test_confirmation_is_observed_after_the_candidate_read_back(edit) -> None:
    assert edited(edit) == ("activation-marker-order",)


def test_no_instant_may_lie_after_the_judgement() -> None:
    assert judge(now=OBSERVED_AT) == ()
    assert judge(now=OBSERVED_AT - TICK) == ("activation-marker-order",)


@pytest.mark.parametrize("instant", [STARTED - TICK, JUDGED_AT + TICK], ids=["early", "future"])
def test_the_read_back_lies_within_the_attempt_and_before_now(instant) -> None:
    assert "activation-read-back-order" in judge(candidate_read_back=read_back(read_utc=instant))


@pytest.mark.parametrize(
    "stated",
    [
        True,
        (CANDIDATE, READ_AT),
        M.CandidateReadBack(raw=None, read_utc=READ_AT),
        M.CandidateReadBack(raw=CANDIDATE, read_utc=None),
        M.CandidateReadBack(raw=CANDIDATE, read_utc=READ_AT.replace(tzinfo=None)),
        M.CandidateReadBack(raw=bytearray(CANDIDATE), read_utc=READ_AT),
    ],
    ids=["bool", "tuple", "no-bytes", "no-instant", "naive", "bytearray"],
)
def test_a_malformed_read_back_refuses(stated) -> None:
    assert judge(candidate_read_back=stated) == ("activation-read-back-malformed",)


@pytest.mark.parametrize(
    "changes",
    [
        {"activation_id": None}, {"activation_id": "rp11-act-x"}, {"host": None},
        {"attestor": None}, {"confirmer": None}, {"attempt": None}, {"now": None},
        {"now": NOW.replace(tzinfo=None)},
    ],
    ids=[
        "no-activation", "bad-activation", "host", "attestor", "confirmer", "attempt", "now",
        "naive",
    ],
)
def test_a_malformed_request_refuses(changes) -> None:
    assert judge(**changes) == ("activation-marker-request",)


# --- outcomes and evidence -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("index", "outcome"),
    [
        (0, H.NOT_MET), (0, H.NOT_DETERMINED), (0, M.HELD_AS_OF_OBSERVATION),
        (1, H.NOT_MET), (1, H.NOT_DETERMINED), (1, M.HELD_THROUGH_OBSERVATION),
    ],
)
def test_each_confirmed_assumption_has_one_passing_word(index, outcome) -> None:
    assert edited(put("confirmed", index, "outcome", value=outcome)) == (
        f"activation-marker-unmet:{H.CONFIRMED_ASSUMPTIONS[index]}",
    )


@pytest.mark.parametrize("outcome", [H.MET, H.UNDERTAKEN, "yes", "completed"])
def test_an_undertaking_or_plain_met_is_no_confirmation(outcome) -> None:
    assert edited(put("confirmed", 0, "outcome", value=outcome)) == (
        "activation-marker-malformed",
    )


@pytest.mark.parametrize(
    "edit",
    [
        lambda d: d["confirmed"].reverse(),
        lambda d: d["confirmed"].append(dict(d["confirmed"][0])),
        lambda d: d["confirmed"].__delitem__(1),
        lambda d: d["confirmed"][1].update(assumption="TM-6"),
    ],
    ids=["reordered", "duplicated", "one-only", "substituted"],
)
def test_tm_7_and_tm_8_each_appear_once_in_order(edit) -> None:
    assert "activation-marker-assumptions" in edited(edit)


def test_changed_evidence_bytes_refuse_for_their_assumption() -> None:
    for index, one in enumerate(LATE_EVIDENCE):
        for raw in (one.raw + b"x", one.raw[:-1], one.raw.upper()):
            supplied = list(LATE_EVIDENCE)
            supplied[index] = dataclasses.replace(one, raw=raw)
            assert judge(evidence=tuple(supplied)) == (
                f"activation-marker-evidence-mismatch:{one.assumption}",
            )


@pytest.mark.parametrize("source", ["same-phase", "pre-issue"])
def test_evidence_bytes_cannot_be_reused(source) -> None:
    raw = LATE_EVIDENCE[1].raw if source == "same-phase" else EVIDENCE[0].raw
    supplied = (dataclasses.replace(LATE_EVIDENCE[0], raw=raw), LATE_EVIDENCE[1])
    changed = marker_document()
    changed["confirmed"][0] = entry(supplied[0], M.HELD_THROUGH_OBSERVATION)
    assert judge(canonical(changed), evidence=supplied) == (
        "activation-marker-evidence-repeated",
    )


def test_several_defects_are_all_reported() -> None:
    def edit(changed):
        changed["host"]["nodename"] = "other"
        changed["candidate_sha256"] = "0" * 64
        changed["confirmed"][1]["outcome"] = H.NOT_DETERMINED

    assert edited(edit) == (
        "activation-marker-host", "activation-marker-candidate", "activation-marker-unmet:TM-8",
    )


# --- the pinned record says what the code orders -------------------------------------------


def test_the_pinned_record_ends_tm_7_before_the_marker() -> None:
    assert R.TRUST_MODEL_VERSION == "rp11-mount-residual-trust-model/10"
    raw = (ROOT / R.TRUST_MODEL_PATH).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == R.TRUST_MODEL_SHA256
    text = " ".join(raw.decode("utf-8").split())
    seventh = text[text.index("**TM-7,"):text.index("**TM-8,")]
    assert "until the end of the confirmation observation" in seventh
    assert "last observation before the marker is published" in seventh
    assert "does not cover that act" in seventh
    assert "release read-back" not in text
    assert "never shown for the activation marker" in text


# --- containment ---------------------------------------------------------------------------


def test_no_argument_states_a_result_and_none_has_a_default() -> None:
    parameters = inspect.signature(M.activation_problems).parameters
    assert tuple(parameters) == (
        "marker", "candidate", "candidate_read_back", "evidence", "pre_issue",
        "pre_issue_evidence", "activation_id", "host", "attestor", "confirmer",
        "mount_residual", "mounts", "attempt", "now",
    )
    assert all(p.default is inspect.Parameter.empty for p in parameters.values())
    for field in dataclasses.fields(M.CandidateReadBack):
        assert field.type in ("bytes", "datetime")
        assert field.default is dataclasses.MISSING


def test_the_module_is_pure_builds_nothing_and_only_the_writer_and_reader_import_it() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {
        "__future__", "hashlib", "re", "dataclasses", "datetime",
        "rp11_host_attestation_contract", "rp11_issuance_policy",
    }
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not (names | attributes) & {
        "open", "exec", "eval", "__import__", "environ", "utcnow", "today", "run_pass_a",
        "accept_residuals", "HOST_UNATTESTED", "_canonical", "dumps", "write", "rename",
    }
    assert "now" not in attributes
    public = [
        n.name for n in tree.body
        if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")
    ]
    assert public == ["activation_problems"]
    # Its importers are the publication writer, the reconciliation reader, the
    # storage policy and the held-lock orchestrator, which nothing imports (their own
    # tests hold that). No other code, startup or current-policy included, imports
    # it or knows its formats. The policy and the attestation contract name it in
    # documentation only.
    writers = (
        ROOT / "tools/rp11_marker_publication.py", ROOT / "tools/rp11_marker_recovery.py",
        ROOT / "tools/rp11_marker_storage_policy.py",
        ROOT / "tools/rp11_evidence_publication.py",
    )
    documented = (ROOT / "tools/rp11_issuance_policy.py",
                  ROOT / "tools/rp11_host_attestation_contract.py")
    for relative in ("infra", "tools", "application", "adapters", "domain", "ext"):
        for path in (ROOT / relative).rglob("*.py"):
            if path == MODULE or "__pycache__" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            assert M.MARKER_SCHEMA not in text and M.CANDIDATE_SCHEMA not in text, path
            if path in writers:
                continue
            if path not in documented:
                assert "rp11_activation_marker" not in text, path
            assert not [
                node for node in ast.walk(ast.parse(text))
                if isinstance(node, (ast.Import, ast.ImportFrom))
                and "rp11_activation_marker" in ast.dump(node)
            ], path
