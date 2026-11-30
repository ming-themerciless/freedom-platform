"""The two-phase host attestation contract, over invented bytes only.

**No document here attests anything.** Every host, attestor, outcome and evidence
byte is made up. No host, process tree or mount is read, and no result is evidence about
one."""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import inspect
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from tests.test_rp11_issuance_policy import (
    COLLECTED,
    NOW,
    ROOT_MOUNT,
    STARTED,
    attempt,
    host as host_facts,
    issue,
    mount,
    snapshot_bytes,
)
from tools import rp11_host_attestation_contract as H
from tools import rp11_issuance_policy as P
from tools import rp11_residual_acceptance as R

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_host_attestation_contract.py"
MOUNTS = host_facts().mounts
ACCEPTED = COLLECTED + timedelta(seconds=1)
OBSERVED_FROM = COLLECTED
OBSERVED_TO = ACCEPTED
ATTESTED = ACCEPTED + timedelta(seconds=1)

HOST = H.HostIdentity(
    nodename="synthetic-host", machine_id_sha256="1" * 64, boot_id_sha256="2" * 64
)
ATTESTOR = H.Attestor(identity="Synthetic Attestor", role="synthetic-role")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def stamp(instant: datetime) -> str:
    return instant.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def canonical(document: object) -> bytes:
    return json.dumps(document, sort_keys=True, separators=(",", ":")).encode() + b"\n"


def residual(mounts=MOUNTS, *, collected=COLLECTED) -> P.MountResidualEvidence:
    raw = snapshot_bytes(mounts, attempt(), collected)
    return R.accept_residuals(
        raw, sha256=sha(raw), mounts=mounts, attempt=attempt(),
        now=collected + timedelta(seconds=1),
    )


RESIDUAL = residual()


READ_BACK = NOW
CONFIRMED_AT = NOW + timedelta(minutes=2)
LATER = NOW + timedelta(minutes=3)
CONFIRMER = H.Attestor(identity="Synthetic Confirmer", role="synthetic-confirming-role")


def evidence_for(names) -> tuple[H.Evidence, ...]:
    """Invented, opaque bytes. They are no observation."""
    return tuple(
        H.Evidence(assumption=name, raw=f"synthetic evidence for {name}\n".encode())
        for name in names
    )


EVIDENCE = evidence_for(H.PRE_ISSUE_ASSUMPTIONS)
LATE_EVIDENCE = evidence_for(H.CONFIRMED_ASSUMPTIONS)


def entry(one: H.Evidence, outcome: str) -> dict:
    return {
        "assumption": one.assumption, "outcome": outcome,
        "evidence_sha256": sha(one.raw), "evidence_size": len(one.raw),
    }


def common(attestor: H.Attestor) -> dict:
    return {
        "trust_model_version": R.TRUST_MODEL_VERSION,
        "trust_model_sha256": R.TRUST_MODEL_SHA256,
        "host": dataclasses.asdict(HOST),
        "attempt_id": attempt().attempt_id,
        "attempt_started_utc": stamp(STARTED),
        "snapshot_sha256": RESIDUAL.snapshot_sha256,
        "acceptance_sha256": RESIDUAL.acceptance_sha256,
        "attestor": dataclasses.asdict(attestor),
    }


def document() -> dict:
    """An invented pre-issue document that matches every expected value."""
    return {
        **common(ATTESTOR),
        "schema": H.PRE_ISSUE_SCHEMA,
        "residual_collected_from_utc": stamp(COLLECTED),
        "residual_collected_to_utc": stamp(COLLECTED),
        "observed_from_utc": stamp(OBSERVED_FROM),
        "observed_to_utc": stamp(OBSERVED_TO),
        "attested_utc": stamp(ATTESTED),
        "user_namespaces": {
            "state": "enabled", "restriction": "synthetic", "kernel_release": "0.0-synthetic",
        },
        "observed": [entry(one, H.MET) for one in EVIDENCE],
        "undertaken": [
            {"assumption": name, "status": H.UNDERTAKEN} for name in H.CONFIRMED_ASSUMPTIONS
        ],
    }


def attestation(raw: bytes) -> H.HostAttestation:
    return H.HostAttestation(raw=raw, sha256=sha(raw))


PRE_ISSUE = attestation(canonical(document()))


def confirmation_document() -> dict:
    """An invented confirmation that follows ``PRE_ISSUE``."""
    return {
        **common(CONFIRMER),
        "schema": H.CONFIRMATION_SCHEMA,
        "pre_issue_sha256": PRE_ISSUE.sha256,
        "release_read_back_utc": stamp(READ_BACK),
        "observed_from_utc": stamp(READ_BACK),
        "observed_to_utc": stamp(CONFIRMED_AT),
        "attested_utc": stamp(CONFIRMED_AT),
        "confirmed": [
            entry(LATE_EVIDENCE[0], H.HELD_THROUGH_READ_BACK),
            entry(LATE_EVIDENCE[1], H.HELD_AS_OF_OBSERVATION),
        ],
    }


def judge(stated: object = "default", **changes) -> tuple[str, ...]:
    if stated == "default":
        stated = PRE_ISSUE
    values = {
        "evidence": EVIDENCE, "host": HOST, "attestor": ATTESTOR, "mount_residual": RESIDUAL,
        "mounts": MOUNTS, "attempt": attempt(), "now": NOW, **changes,
    }
    return H.pre_issue_problems(stated, **values)


def confirm(stated: object = "default", **changes) -> tuple[str, ...]:
    if stated == "default":
        stated = attestation(canonical(confirmation_document()))
    values = {
        "evidence": LATE_EVIDENCE, "pre_issue": PRE_ISSUE, "pre_issue_evidence": EVIDENCE,
        "host": HOST, "attestor": ATTESTOR, "confirmer": CONFIRMER,
        "mount_residual": RESIDUAL, "mounts": MOUNTS, "attempt": attempt(),
        "release_read_back_utc": READ_BACK, "now": LATER, **changes,
    }
    return H.confirmation_problems(stated, **values)


def edited(edit) -> tuple[str, ...]:
    """The problems of the document after ``edit``, with its own correct digest."""
    changed = document()
    edit(changed)
    return judge(attestation(canonical(changed)))


def confirmed(edit) -> tuple[str, ...]:
    changed = confirmation_document()
    edit(changed)
    return confirm(attestation(canonical(changed)))


def put(*path, value):
    def edit(changed):
        target = changed
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
    return edit


def remove(*path):
    def edit(changed):
        target = changed
        for key in path[:-1]:
            target = target[key]
        del target[path[-1]]
    return edit


def paths(value, prefix=()):
    """Every key and index of the document, at any depth."""
    items = value.items() if isinstance(value, dict) else enumerate(value)
    for key, item in items:
        yield (*prefix, key)
        if isinstance(item, (dict, list)):
            yield from paths(item, (*prefix, key))


ALL_PATHS = tuple(paths(document()))
IDS = [".".join(map(str, p)) for p in ALL_PATHS]
LATE_PATHS = tuple(paths(confirmation_document()))
LATE_IDS = [".".join(map(str, p)) for p in LATE_PATHS]
LISTS = ("observed", "undertaken", "confirmed")


# --- the consistent case, and what it does not do -----------------------------------------


def test_a_consistent_statement_raises_no_problem() -> None:
    assert judge() == ()
    assert confirm() == ()


def test_the_assumptions_are_those_of_the_pinned_record() -> None:
    text = (ROOT / R.TRUST_MODEL_PATH).read_text(encoding="utf-8")
    assert sha((ROOT / R.TRUST_MODEL_PATH).read_bytes()) == R.TRUST_MODEL_SHA256
    assert tuple(re.findall(r"^\*\*(TM-\d+),", text, re.MULTILINE)) == H.ASSUMPTIONS
    assert H.PRE_ISSUE_ASSUMPTIONS + H.CONFIRMED_ASSUMPTIONS == H.ASSUMPTIONS
    assert H.CONFIRMED_ASSUMPTIONS == ("TM-7", "TM-8")


def test_a_consistent_statement_removes_no_refusal_and_closes_no_gate(monkeypatch) -> None:
    assert judge() == () and confirm() == ()
    assert P.HOST_UNATTESTED == ("mount-residual-host-unattested",)
    facts = issue(mount_residual=RESIDUAL)
    assert P.publication_problems(facts, now=NOW) == ("mount-residual-host-unattested",)
    assert "attestation" not in " ".join(f.name for f in dataclasses.fields(P.IssuanceFacts))


# --- missing and malformed ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("stated", "expected"),
    [
        (None, "host-attestation-missing"),
        (True, "host-attestation-malformed"),
        ((), "host-attestation-malformed"),
        (H.HostAttestation(raw=None, sha256="0" * 64), "host-attestation-malformed"),
        (H.HostAttestation(raw=b"", sha256=sha(b"")), "host-attestation-malformed"),
        (H.HostAttestation(raw=True, sha256="0" * 64), "host-attestation-malformed"),
        (H.HostAttestation(raw=canonical(document()), sha256="0" * 64),
         "host-attestation-digest"),
        (H.HostAttestation(raw=canonical(document()), sha256=True), "host-attestation-digest"),
        (H.HostAttestation(raw=canonical(document()), sha256=None), "host-attestation-digest"),
    ],
    ids=[
        "none", "true", "tuple", "no-bytes", "empty", "bool-bytes", "other-digest",
        "bool-digest", "no-digest",
    ],
)
def test_a_missing_or_unusable_attestation_is_refused(stated, expected) -> None:
    assert judge(stated) == (expected,)


@pytest.mark.parametrize(
    "damage",
    [
        lambda raw: raw[:-1],
        lambda raw: raw + b"\n",
        lambda raw: raw.replace(b'":', b'": ', 1),
        lambda raw: raw.replace(b"{", b'{"acceptance_sha256":"x",', 1),
        lambda raw: b"[" * H.MAX_ATTESTATION,
        lambda raw: b"[]\n",
        lambda raw: b"null\n",
        lambda raw: b"true\n",
        lambda raw: b"\xff" + raw,
        lambda raw: raw + b" " * H.MAX_ATTESTATION,
        lambda raw: raw.replace(b'"synthetic-role"', b"NaN"),
        lambda raw: raw.replace(b'"synthetic-role"', b"1" * 5_000),
    ],
    ids=[
        "truncated", "trailing", "spacing", "duplicate-key", "deep", "list", "null", "true",
        "not-ascii", "oversize", "nan", "huge-number",
    ],
)
def test_hostile_bytes_are_refused_with_their_own_digest(damage) -> None:
    raw = damage(canonical(document()))
    assert judge(attestation(raw)) == ("host-attestation-malformed",)


def test_a_bytearray_is_not_bytes() -> None:
    raw = canonical(document())
    assert judge(H.HostAttestation(raw=bytearray(raw), sha256=sha(raw))) == (
        "host-attestation-malformed",
    )


def check_removed(judged, path, prefix: str) -> None:
    problems = judged(remove(*path))
    if path[0] in LISTS and len(path) == 2:
        # A whole entry removed leaves a well-formed list that is not the set.
        assert f"{prefix}-assumptions" in problems
    else:
        assert problems == (f"{prefix}-malformed",)


@pytest.mark.parametrize("path", ALL_PATHS, ids=IDS)
def test_every_field_is_required(path) -> None:
    check_removed(edited, path, "host-attestation")


@pytest.mark.parametrize("path", LATE_PATHS, ids=LATE_IDS)
def test_every_confirmation_field_is_required(path) -> None:
    check_removed(confirmed, path, "host-confirmation")


SHAPES = [True, False, None, 0, 1, "", " padded ", [], {}]
SHAPE_IDS = ["true", "false", "null", "zero", "one", "empty", "padded", "list", "object"]


def check_shape(judged, path, value, prefix: str) -> None:
    problems = judged(put(*path, value=value))
    if len(path) == 1 and path[0] in LISTS and value == []:
        assert f"{prefix}-assumptions" in problems
    elif path[-1] == "evidence_size" and type(value) is int and value == 1:
        # A possible length, so a wrong one and not a wrong shape.
        assert len(problems) == 1 and problems[0].startswith(f"{prefix}-evidence-mismatch:")
    else:
        assert problems == (f"{prefix}-malformed",)


@pytest.mark.parametrize("path", ALL_PATHS, ids=IDS)
@pytest.mark.parametrize("value", SHAPES, ids=SHAPE_IDS)
def test_no_field_accepts_a_boolean_or_another_shape(path, value) -> None:
    check_shape(edited, path, value, "host-attestation")


@pytest.mark.parametrize("path", LATE_PATHS, ids=LATE_IDS)
@pytest.mark.parametrize("value", SHAPES, ids=SHAPE_IDS)
def test_no_confirmation_field_accepts_a_boolean_or_another_shape(path, value) -> None:
    check_shape(confirmed, path, value, "host-confirmation")


@pytest.mark.parametrize(
    "path",
    [(), ("host",), ("attestor",), ("user_namespaces",), ("observed", 0), ("undertaken", 0)],
    ids=["top", "host", "attestor", "namespaces", "observed", "undertaken"],
)
def test_an_extra_field_is_refused(path) -> None:
    assert edited(put(*path, "attested", value="yes")) == ("host-attestation-malformed",)


@pytest.mark.parametrize("path", [(), ("confirmed", 1)], ids=["top", "entry"])
def test_an_extra_confirmation_field_is_refused(path) -> None:
    assert confirmed(put(*path, "attested", value="yes")) == ("host-confirmation-malformed",)


@pytest.mark.parametrize(
    "value",
    ["2027-01-01T11:57:31Z", "2027-01-01T11:57:31.0Z", "2027-01-01T11:57:31.000000+00:00",
     "soon"],
)
def test_an_instant_has_one_spelling(value) -> None:
    assert edited(put("attested_utc", value=value)) == ("host-attestation-malformed",)


# --- what a pre-issue record cannot say about TM-7 and TM-8 ------------------------------------


@pytest.mark.parametrize("index", range(2), ids=H.CONFIRMED_ASSUMPTIONS)
@pytest.mark.parametrize(
    "claim",
    [H.MET, H.HELD_THROUGH_READ_BACK, H.HELD_AS_OF_OBSERVATION, "completed", "confirmed"],
)
def test_a_pre_issue_undertaking_cannot_be_a_completion(index, claim) -> None:
    assert edited(put("undertaken", index, "status", value=claim)) == (
        "host-attestation-malformed",
    )


@pytest.mark.parametrize("index", range(2), ids=H.CONFIRMED_ASSUMPTIONS)
@pytest.mark.parametrize(
    ("field", "value"),
    [("outcome", H.MET), ("evidence_sha256", "0" * 64), ("evidence_size", 1)],
)
def test_a_pre_issue_undertaking_carries_no_outcome_or_evidence(index, field, value) -> None:
    assert edited(put("undertaken", index, field, value=value)) == (
        "host-attestation-malformed",
    )


@pytest.mark.parametrize("name", H.CONFIRMED_ASSUMPTIONS)
def test_tm_7_and_tm_8_cannot_be_moved_among_the_observations(name) -> None:
    one = evidence_for((name,))[0]

    def edit(changed):
        changed["observed"].append(entry(one, H.MET))

    changed = document()
    edit(changed)
    for supplied in (EVIDENCE, (*EVIDENCE, one)):
        problems = judge(attestation(canonical(changed)), evidence=supplied)
        assert "host-attestation-assumptions" in problems
        assert any(p.startswith("host-attestation-evidence-") for p in problems)


def test_the_earlier_single_record_is_not_accepted() -> None:
    old = {
        **{k: v for k, v in document().items() if k not in ("observed", "undertaken")},
        "schema": "rp11-host-attestation/1",
        "assumptions": [
            {"assumption": name, "outcome": H.MET, "evidence_sha256": "1" * 64}
            for name in H.ASSUMPTIONS
        ],
    }
    assert judge(attestation(canonical(old))) == ("host-attestation-malformed",)


def test_neither_record_stands_in_for_the_other() -> None:
    late = attestation(canonical(confirmation_document()))
    assert judge(late) == ("host-attestation-malformed",)
    assert confirm(PRE_ISSUE) == ("host-confirmation-malformed",)


@pytest.mark.parametrize("index", range(2), ids=H.CONFIRMED_ASSUMPTIONS)
def test_only_an_undertaking_passes_before_issue(index) -> None:
    assert edited(put("undertaken", index, "status", value=H.NOT_UNDERTAKEN)) == (
        f"host-attestation-not-undertaken:{H.CONFIRMED_ASSUMPTIONS[index]}",
    )


# --- the outcomes --------------------------------------------------------------------------


@pytest.mark.parametrize("index", range(6), ids=H.PRE_ISSUE_ASSUMPTIONS)
@pytest.mark.parametrize("outcome", [H.NOT_MET, H.NOT_DETERMINED])
def test_only_met_passes_for_each_observed_assumption(index, outcome) -> None:
    assert edited(put("observed", index, "outcome", value=outcome)) == (
        f"host-attestation-unmet:{H.PRE_ISSUE_ASSUMPTIONS[index]}",
    )


@pytest.mark.parametrize(
    ("index", "outcome"),
    [
        (0, H.NOT_MET), (0, H.NOT_DETERMINED), (0, H.HELD_AS_OF_OBSERVATION),
        (1, H.NOT_MET), (1, H.NOT_DETERMINED), (1, H.HELD_THROUGH_READ_BACK),
    ],
)
def test_each_confirmed_assumption_has_one_passing_word(index, outcome) -> None:
    assert confirmed(put("confirmed", index, "outcome", value=outcome)) == (
        f"host-confirmation-unmet:{H.CONFIRMED_ASSUMPTIONS[index]}",
    )


@pytest.mark.parametrize("outcome", ["MET", "yes", "true", "clear", "unsupported", H.UNDERTAKEN])
def test_an_unknown_outcome_is_malformed(outcome) -> None:
    assert edited(put("observed", 0, "outcome", value=outcome)) == (
        "host-attestation-malformed",
    )
    assert confirmed(put("confirmed", 0, "outcome", value=outcome)) == (
        "host-confirmation-malformed",
    )


def test_a_plain_met_is_not_a_confirmation_word() -> None:
    assert confirmed(put("confirmed", 1, "outcome", value=H.MET)) == (
        "host-confirmation-malformed",
    )


@pytest.mark.parametrize(
    "edit",
    [
        lambda d: d["observed"].reverse(),
        lambda d: d["observed"].append(dict(d["observed"][0])),
        lambda d: d["observed"].__setitem__(5, dict(d["observed"][0])),
        lambda d: d["observed"][5].update(assumption="TM-9"),
        lambda d: d["undertaken"].reverse(),
        lambda d: d["undertaken"].append(dict(d["undertaken"][0])),
    ],
    ids=["reordered", "duplicated", "substituted", "unknown", "undertaken-reordered",
         "undertaken-duplicated"],
)
def test_each_assumption_of_the_phase_appears_once_in_order(edit) -> None:
    assert "host-attestation-assumptions" in edited(edit)


def test_an_unknown_assumption_name_is_not_repeated_in_a_code() -> None:
    def edit(changed):
        changed["observed"][0].update(assumption="supplied text", outcome=H.NOT_MET)

    assert edited(edit) == ("host-attestation-assumptions", "host-attestation-evidence-mismatch")


def test_user_namespaces_may_be_either_known_state() -> None:
    assert edited(put("user_namespaces", "state", value="disabled")) == ()
    assert edited(put("user_namespaces", "state", value="unknown")) == (
        "host-attestation-malformed",
    )


# --- the evidence bytes ---------------------------------------------------------------------

PHASES = [
    (judge, EVIDENCE, "evidence", "host-attestation"),
    (confirm, LATE_EVIDENCE, "evidence", "host-confirmation"),
]
PHASE_IDS = ["pre-issue", "confirmation"]


@pytest.mark.parametrize("digest", ["0" * 63, "A" * 64, "g" * 64, "0" * 65])
def test_a_stated_evidence_digest_has_a_form(digest) -> None:
    assert edited(put("observed", 5, "evidence_sha256", value=digest)) == (
        "host-attestation-malformed",
    )


@pytest.mark.parametrize("size", [-1, 0, H.MAX_EVIDENCE + 1, 1.0, "1"])
def test_a_stated_evidence_length_has_a_form(size) -> None:
    assert edited(put("observed", 0, "evidence_size", value=size)) == (
        "host-attestation-malformed",
    )


def test_an_arbitrary_digest_does_not_pass() -> None:
    for index, name in enumerate(H.PRE_ISSUE_ASSUMPTIONS):
        assert edited(put("observed", index, "evidence_sha256", value="f" * 64)) == (
            f"host-attestation-evidence-mismatch:{name}",
        )
    for index, name in enumerate(H.CONFIRMED_ASSUMPTIONS):
        assert confirmed(put("confirmed", index, "evidence_sha256", value="f" * 64)) == (
            f"host-confirmation-evidence-mismatch:{name}",
        )


def test_the_stated_length_is_compared_too() -> None:
    size = len(EVIDENCE[2].raw) + 1
    assert edited(put("observed", 2, "evidence_size", value=size)) == (
        "host-attestation-evidence-mismatch:TM-3",
    )


@pytest.mark.parametrize(("call", "good", "argument", "prefix"), PHASES, ids=PHASE_IDS)
def test_absent_evidence_refuses(call, good, argument, prefix) -> None:
    assert call(**{argument: None}) == (f"{prefix}-evidence-missing",)
    assert call(**{argument: ()}) == (f"{prefix}-evidence-set",)


@pytest.mark.parametrize(("call", "good", "argument", "prefix"), PHASES, ids=PHASE_IDS)
def test_changed_bytes_refuse_for_their_assumption(call, good, argument, prefix) -> None:
    for index, one in enumerate(good):
        for raw in (one.raw + b"x", one.raw[:-1], one.raw.upper()):
            supplied = list(good)
            supplied[index] = dataclasses.replace(one, raw=raw)
            assert call(**{argument: tuple(supplied)}) == (
                f"{prefix}-evidence-mismatch:{one.assumption}",
            )


@pytest.mark.parametrize(("call", "good", "argument", "prefix"), PHASES, ids=PHASE_IDS)
@pytest.mark.parametrize(
    "change",
    [
        lambda good: good[:-1],
        lambda good: good[1:],
        lambda good: good + good[:1],
        lambda good: good + (H.Evidence(assumption="TM-9", raw=b"extra"),),
        lambda good: good[::-1],
        lambda good: good[:-1] + good[:1],
    ],
    ids=["last-absent", "first-absent", "duplicate", "extra", "reordered", "substituted"],
)
def test_the_evidence_set_is_compared_whole(call, good, argument, prefix, change) -> None:
    assert call(**{argument: change(good)}) == (f"{prefix}-evidence-set",)


@pytest.mark.parametrize(("call", "good", "argument", "prefix"), PHASES, ids=PHASE_IDS)
@pytest.mark.parametrize(
    "change",
    [
        lambda good: list(good),
        lambda good: True,
        lambda good: good[:-1] + (None,),
        lambda good: good[:-1] + (dataclasses.replace(good[-1], raw=b""),),
        lambda good: good[:-1] + (dataclasses.replace(good[-1], raw=bytearray(good[-1].raw)),),
        lambda good: good[:-1] + (dataclasses.replace(good[-1], raw="text"),),
        lambda good: good[:-1]
        + (dataclasses.replace(good[-1], raw=b"x" * (H.MAX_EVIDENCE + 1)),),
        lambda good: good[:-1] + (dataclasses.replace(good[-1], assumption=None),),
    ],
    ids=["list", "bool", "none-item", "empty", "bytearray", "str", "oversize", "no-name"],
)
def test_malformed_evidence_refuses(call, good, argument, prefix, change) -> None:
    assert call(**{argument: change(good)}) == (f"{prefix}-evidence-malformed",)


def test_the_same_bytes_cannot_serve_two_assumptions() -> None:
    # Even where the record states them consistently.
    supplied = (EVIDENCE[0], dataclasses.replace(EVIDENCE[1], raw=EVIDENCE[0].raw), *EVIDENCE[2:])
    changed = document()
    changed["observed"] = [entry(one, H.MET) for one in supplied]
    assert judge(attestation(canonical(changed)), evidence=supplied) == (
        "host-attestation-evidence-repeated",
    )


def test_pre_issue_bytes_cannot_serve_as_confirmation() -> None:
    supplied = (dataclasses.replace(LATE_EVIDENCE[0], raw=EVIDENCE[0].raw), LATE_EVIDENCE[1])
    changed = confirmation_document()
    changed["confirmed"][0] = entry(supplied[0], H.HELD_THROUGH_READ_BACK)
    assert confirm(attestation(canonical(changed)), evidence=supplied) == (
        "host-confirmation-evidence-repeated",
    )


# --- the confirmation follows one pre-issue record and the read-back --------------------------


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"pre_issue": None}, "host-attestation-missing"),
        ({"pre_issue_evidence": None}, "host-attestation-evidence-missing"),
        ({"pre_issue_evidence": EVIDENCE[:-1]}, "host-attestation-evidence-set"),
        ({"mount_residual": None}, "mount-residual-unevidenced"),
    ],
    ids=["no-record", "no-evidence", "partial-evidence", "no-residual"],
)
def test_a_confirmation_needs_a_passing_pre_issue_record(changes, expected) -> None:
    assert confirm(**changes) == ("host-confirmation-pre-issue", expected)


def test_an_unmet_pre_issue_record_cannot_be_confirmed() -> None:
    changed = document()
    changed["observed"][0]["outcome"] = H.NOT_MET
    assert confirm(pre_issue=attestation(canonical(changed))) == (
        "host-confirmation-pre-issue", "host-attestation-unmet:TM-1",
    )


def test_another_passing_pre_issue_record_is_not_the_one_named() -> None:
    changed = document()
    changed["user_namespaces"]["state"] = "disabled"
    assert confirm(pre_issue=attestation(canonical(changed))) == (
        "host-confirmation-pre-issue-identity",
    )


def test_a_pre_issue_record_attested_after_the_read_back_cannot_be_confirmed() -> None:
    changed = document()
    changed["attested_utc"] = stamp(READ_BACK + timedelta(microseconds=1))
    problems = confirm(pre_issue=attestation(canonical(changed)))
    assert problems == ("host-confirmation-pre-issue", "host-attestation-order")


def test_the_pre_issue_record_must_still_be_fresh_at_the_read_back() -> None:
    late = COLLECTED + H.MAX_ATTESTED_AGE + timedelta(microseconds=1)
    assert confirm(release_read_back_utc=late, now=late) == (
        "host-confirmation-pre-issue", "host-attestation-stale",
    )


@pytest.mark.parametrize(
    "edit",
    [
        put("observed_from_utc", value=stamp(READ_BACK - timedelta(microseconds=1))),
        put("observed_from_utc", value=stamp(CONFIRMED_AT + timedelta(microseconds=1))),
        put("attested_utc", value=stamp(CONFIRMED_AT - timedelta(microseconds=1))),
        put("attested_utc", value=stamp(LATER + timedelta(microseconds=1))),
    ],
    ids=["before-read-back", "reversed", "before-observation-end", "future"],
)
def test_a_confirmation_is_observed_after_the_read_back(edit) -> None:
    assert confirmed(edit) == ("host-confirmation-order",)


@pytest.mark.parametrize(
    "changes",
    [
        {"release_read_back_utc": None},
        {"release_read_back_utc": READ_BACK.replace(tzinfo=None)},
        {"release_read_back_utc": LATER + timedelta(microseconds=1)},
        {"release_read_back_utc": STARTED - timedelta(microseconds=1)},
        # No read-back has happened yet at the moment of judgement.
        {"now": READ_BACK - timedelta(microseconds=1)},
        {"confirmer": None},
        {"attestor": None},
    ],
    ids=["none", "naive", "future", "before-attempt", "not-yet", "no-confirmer", "no-attestor"],
)
def test_a_malformed_confirmation_request_refuses(changes) -> None:
    assert confirm(**changes) == ("host-confirmation-request",)


@pytest.mark.parametrize(
    ("path", "value", "expected"),
    [
        (("schema",), H.PRE_ISSUE_SCHEMA, "schema"),
        (("trust_model_sha256",), "0" * 64, "model"),
        (("host", "boot_id_sha256"), "0" * 64, "host"),
        (("attempt_id",), "b" * 32, "attempt"),
        (("attestor", "identity"), "Synthetic Attestor", "attestor"),
        (("snapshot_sha256",), "0" * 64, "residual"),
        (("acceptance_sha256",), "0" * 64, "residual"),
        (("pre_issue_sha256",), "0" * 64, "pre-issue-identity"),
        (("release_read_back_utc",), stamp(READ_BACK - timedelta(microseconds=1)), "read-back"),
    ],
)
def test_each_confirmation_binding_must_match_exactly(path, value, expected) -> None:
    assert confirmed(put(*path, value=value)) == (f"host-confirmation-{expected}",)


@pytest.mark.parametrize(
    ("stated", "expected"),
    [
        (None, "host-confirmation-missing"),
        (True, "host-confirmation-malformed"),
        (H.HostAttestation(raw=canonical(confirmation_document()), sha256="0" * 64),
         "host-confirmation-digest"),
        (attestation(canonical(confirmation_document())[:-1]), "host-confirmation-malformed"),
    ],
    ids=["none", "true", "digest", "truncated"],
)
def test_a_missing_or_unusable_confirmation_is_refused(stated, expected) -> None:
    assert confirm(stated) == (expected,)


# --- the bindings -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "value", "expected"),
    [
        (("schema",), "rp11-host-attestation/2", "host-attestation-schema"),
        (("trust_model_version",), "rp11-mount-residual-trust-model/1",
         "host-attestation-model"),
        (("trust_model_sha256",), "0" * 64, "host-attestation-model"),
        (("host", "nodename"), "other-host", "host-attestation-host"),
        (("host", "machine_id_sha256"), "0" * 64, "host-attestation-host"),
        (("host", "boot_id_sha256"), "0" * 64, "host-attestation-host"),
        (("attempt_id",), "b" * 32, "host-attestation-attempt"),
        (("attempt_started_utc",), stamp(STARTED + timedelta(microseconds=1)),
         "host-attestation-attempt"),
        (("attestor", "identity"), "Someone Else", "host-attestation-attestor"),
        (("attestor", "role"), "another-role", "host-attestation-attestor"),
        (("snapshot_sha256",), "0" * 64, "host-attestation-residual"),
        (("acceptance_sha256",), "0" * 64, "host-attestation-residual"),
        (("residual_collected_from_utc",), stamp(COLLECTED - timedelta(microseconds=1)),
         "host-attestation-residual"),
        (("residual_collected_to_utc",), stamp(COLLECTED + timedelta(microseconds=1)),
         "host-attestation-residual"),
    ],
)
def test_each_bound_value_must_match_exactly(path, value, expected) -> None:
    assert edited(put(*path, value=value)) == (expected,)


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"host": dataclasses.replace(HOST, nodename="other")}, "host-attestation-host"),
        ({"host": dataclasses.replace(HOST, boot_id_sha256="3" * 64)}, "host-attestation-host"),
        ({"attestor": dataclasses.replace(ATTESTOR, role="other")}, "host-attestation-attestor"),
    ],
    ids=["host", "reboot", "role"],
)
def test_another_expected_host_or_attestor_refuses_the_same_bytes(changes, expected) -> None:
    assert judge(**changes) == (expected,)


@pytest.mark.parametrize(
    "changes",
    [
        {"host": None}, {"host": True},
        {"host": dataclasses.replace(HOST, nodename="")},
        {"host": dataclasses.replace(HOST, machine_id_sha256=True)},
        {"attestor": None},
        {"attestor": dataclasses.replace(ATTESTOR, identity="  ")},
        {"attestor": dataclasses.replace(ATTESTOR, role=True)},
        {"attempt": None},
        {"attempt": attempt(attempt_id="short")},
        {"now": None},
        {"now": NOW.replace(tzinfo=None)},
    ],
    ids=[
        "no-host", "bool-host", "empty-nodename", "bool-machine", "no-attestor",
        "blank-identity", "bool-role", "no-attempt", "short-attempt", "no-now", "naive-now",
    ],
)
def test_a_malformed_expectation_refuses(changes) -> None:
    assert judge(**changes) == ("host-attestation-request",)


def test_no_argument_states_a_result_and_none_has_a_default() -> None:
    assert tuple(inspect.signature(H.pre_issue_problems).parameters) == (
        "attestation", "evidence", "host", "attestor", "mount_residual", "mounts", "attempt",
        "now",
    )
    assert tuple(inspect.signature(H.confirmation_problems).parameters) == (
        "confirmation", "evidence", "pre_issue", "pre_issue_evidence", "host", "attestor",
        "confirmer", "mount_residual", "mounts", "attempt", "release_read_back_utc", "now",
    )
    for function in (H.pre_issue_problems, H.confirmation_problems):
        parameters = inspect.signature(function).parameters
        assert all(p.default is inspect.Parameter.empty for p in parameters.values())
    for kind in (H.HostIdentity, H.Attestor, H.HostAttestation, H.Evidence):
        for field in dataclasses.fields(kind):
            assert field.type in ("str", "bytes")
            assert field.default is dataclasses.MISSING


# --- the residual evidence is judged first -----------------------------------------------


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"mount_residual": None}, "mount-residual-unevidenced"),
        ({"mount_residual": True}, "mount-residual-evidence"),
        ({"mounts": (ROOT_MOUNT, mount("/mnt/x"))}, "mount-residual-refused:other-table"),
        ({"mounts": None}, "mount-residual-refused:table"),
        ({"attempt": attempt(attempt_id="b" * 32)}, "mount-residual-refused:other-attempt"),
        ({"mount_residual": dataclasses.replace(RESIDUAL, acceptance=b"{}")},
         "mount-residual-acceptance"),
        ({"mount_residual": dataclasses.replace(RESIDUAL, snapshot_sha256="0" * 64)},
         "mount-residual-refused:digest"),
    ],
)
def test_unaccepted_residual_evidence_cannot_be_attested(changes, expected) -> None:
    assert judge(**changes) == (expected,)


def test_an_open_finding_is_not_overridden_by_an_attestation() -> None:
    mounts = (ROOT_MOUNT, mount("/mnt/x", fs_type="overlay"))
    raw = snapshot_bytes(mounts, attempt(), COLLECTED)
    unaccepted = dataclasses.replace(RESIDUAL, snapshot=raw, snapshot_sha256=sha(raw))
    stated = document()
    stated["snapshot_sha256"] = sha(raw)
    assert judge(
        attestation(canonical(stated)), mount_residual=unaccepted, mounts=mounts
    ) == ("mount-residual-open:stacked-or-exported-views",)


def test_an_attestation_of_one_snapshot_does_not_carry_to_another() -> None:
    later = residual(collected=COLLECTED + timedelta(microseconds=1))
    problems = judge(mount_residual=later)
    assert "host-attestation-residual" in problems


# --- time ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "edit",
    [
        put("observed_from_utc", value=stamp(STARTED - timedelta(microseconds=1))),
        put("observed_from_utc", value=stamp(OBSERVED_TO + timedelta(microseconds=1))),
        put("observed_to_utc", value=stamp(ATTESTED + timedelta(microseconds=1))),
        put("attested_utc", value=stamp(NOW + timedelta(microseconds=1))),
        # Before the acceptance it names existed.
        put("attested_utc", value=stamp(ACCEPTED - timedelta(microseconds=1))),
    ],
    ids=["before-attempt", "reversed", "after-attestation", "future", "before-acceptance"],
)
def test_the_instants_must_be_in_order(edit) -> None:
    def adjusted(changed):
        edit(changed)
        if changed["attested_utc"] < changed["observed_to_utc"] <= stamp(ACCEPTED):
            changed["observed_to_utc"] = changed["observed_from_utc"]

    assert edited(adjusted) == ("host-attestation-order",)


def test_the_age_limit_is_inclusive_and_covers_collection_and_observation() -> None:
    oldest = COLLECTED + H.MAX_ATTESTED_AGE
    assert judge(now=oldest) == ()
    assert judge(now=oldest + timedelta(microseconds=1)) == ("host-attestation-stale",)

    # An observation older than the collection is the one that ages out.
    early = STARTED
    changed = document()
    changed["observed_from_utc"] = stamp(early)
    stated = attestation(canonical(changed))
    assert judge(stated, now=early + H.MAX_ATTESTED_AGE) == ()
    assert judge(stated, now=early + H.MAX_ATTESTED_AGE + timedelta(microseconds=1)) == (
        "host-attestation-stale",
    )
    assert H.MAX_ATTESTED_AGE == timedelta(minutes=15)


def test_several_defects_are_all_reported() -> None:
    def edit(changed):
        changed["host"]["nodename"] = "other"
        changed["observed"][2]["outcome"] = H.NOT_MET
        changed["undertaken"][1]["status"] = H.NOT_UNDERTAKEN

    assert edited(edit) == (
        "host-attestation-host", "host-attestation-unmet:TM-3",
        "host-attestation-not-undertaken:TM-8",
    )


# --- containment -----------------------------------------------------------------------------


def test_the_module_is_pure_mints_nothing_and_is_imported_by_nothing() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {
        "__future__", "hashlib", "json", "re", "dataclasses", "datetime", "typing",
        "rp11_issuance_policy", "rp11_residual_acceptance",
    }
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not (names | attributes) & {
        "open", "exec", "eval", "__import__", "environ", "utcnow", "today", "run_pass_a",
        "accept_residuals", "HOST_UNATTESTED",
    }
    assert "now" not in attributes
    # Not even a boolean annotation on anything public.
    public = [
        n for n in tree.body
        if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")
    ]
    assert [n.name for n in public] == ["pre_issue_problems", "confirmation_problems"]
    for relative in ("infra", "tools", "application", "adapters", "domain", "ext"):
        for path in (ROOT / relative).rglob("*.py"):
            if path != MODULE and "__pycache__" not in path.parts:
                # Docstrings may name it; no import may.
                found = [
                    node for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                    if isinstance(node, (ast.Import, ast.ImportFrom))
                    and "rp11_host_attestation_contract" in ast.dump(node)
                ]
                assert not found, path
