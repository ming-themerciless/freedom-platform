"""Acceptance of ``unsupported`` mount residual findings, over invented bytes only.

No snapshot here was collected: each is encoded from made-up facts. No process
tree, mount or host is read, and nothing here is evidence about one."""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import json
import re
from datetime import timedelta
from pathlib import Path

import pytest

from tests.test_rp11_issuance_policy import (
    ACQUIRED,
    COLLECTED,
    NOW,
    ROOT_MOUNT,
    STARTED,
    attempt,
    host,
    issue,
    keeper_after,
    mount,
    snapshot_bytes,
)
from tools import rp11_issuance_policy as P
from tools import rp11_mount_residual as M
from tools import rp11_residual_acceptance as R

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_residual_acceptance.py"
RECORD = ROOT / R.TRUST_MODEL_PATH
MOUNTS = host().mounts
ACCEPTED = COLLECTED + timedelta(seconds=1)


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def snapshot(mounts=MOUNTS, *, collected=COLLECTED) -> bytes:
    return snapshot_bytes(mounts, attempt(), collected)


def accept(raw: bytes | None = None, *, mounts=MOUNTS, now=ACCEPTED) -> P.MountResidualEvidence:
    raw = snapshot(mounts) if raw is None else raw
    return R.accept_residuals(
        raw, sha256=sha(raw), mounts=mounts, attempt=attempt(), now=now
    )


def assess(evidence: P.MountResidualEvidence, **changes):
    values = {"mounts": MOUNTS, "attempt": attempt(), "now": NOW, **changes}
    return R.assess(evidence, **values)


def problems(evidence: P.MountResidualEvidence, **changes) -> tuple[str, ...]:
    return assess(evidence, **changes)[0]


def restated(evidence: P.MountResidualEvidence, raw: object) -> P.MountResidualEvidence:
    """Other acceptance bytes with their own correct digest."""
    digest = sha(raw) if isinstance(raw, (bytes, bytearray)) else "0" * 64
    return dataclasses.replace(evidence, acceptance=raw, acceptance_sha256=digest)


def canonical(document: object) -> bytes:
    return json.dumps(document, sort_keys=True, separators=(",", ":")).encode() + b"\n"


# --- the written record ----------------------------------------------------------------


def test_the_pin_is_the_written_record_and_the_record_names_its_version() -> None:
    raw = RECORD.read_bytes()
    assert sha(raw) == R.TRUST_MODEL_SHA256
    assert f"**Record version:** `{R.TRUST_MODEL_VERSION}`" in raw.decode("utf-8")


def test_the_record_accepts_exactly_the_limitations_the_code_accepts() -> None:
    text = RECORD.read_text(encoding="utf-8")
    table = text.split("\n## 4. ", 1)[1].split("\n## 5. ", 1)[0]
    rows = re.findall(r"^\| `([^`]+)` \| `([^`]+)` \| ([^|]+)\|$", table, re.MULTILINE)
    stated: dict[str, list[str]] = {}
    for name, code, _because in rows:
        stated.setdefault(name, []).append(code)
    assert {k: tuple(v) for k, v in stated.items()} == dict(R.ACCEPTED_LIMITATIONS)
    # Each rests on assumptions the record states.
    assumptions = set(re.findall(r"^\*\*(TM-\d+),", text, re.MULTILINE))
    assert assumptions == {f"TM-{i}" for i in range(1, 9)}
    for _name, code, because in rows:
        cited = set(re.findall(r"TM-\d+", because))
        assert cited and cited <= assumptions, code


def assumption(number: int) -> str:
    """The text of one assumption, on one line."""
    text = RECORD.read_text(encoding="utf-8")
    found = re.search(rf"^\*\*TM-{number},.*?(?=^\*\*TM-\d+,|^## )", text, re.MULTILINE | re.DOTALL)
    assert found, number
    return " ".join(found.group(0).split())


def test_no_capability_is_left_out_of_the_privilege_assumption() -> None:
    # Codex R1-1: a list of prohibited names omitted CAP_SETFCAP, which can give the
    # others. The assumption names what is tolerated instead, so nothing is omitted.
    stated = assumption(2)
    tolerated = re.findall(r"any Linux capability except `(CAP_[A-Z_]+)`\.", stated)
    assert tolerated == ["CAP_NET_BIND_SERVICE"]
    assert "Every other capability is prohibited, including any a later kernel adds." in stated
    assert "Among them is `CAP_SETFCAP`" in stated
    assert set(re.findall(r"CAP_[A-Z_]+", stated)) == {"CAP_NET_BIND_SERVICE", "CAP_SETFCAP"}
    # Scoped, or the user namespaces TM-5 permits would contradict it.
    assert "in the initial user namespace" in stated
    assert "TM-5" in stated


def test_the_mount_namespace_reservation_agrees_with_unprivileged_user_namespaces() -> None:
    # Codex R1-2: TM-1 reserved entering any other mount namespace, which a process
    # can do inside a user namespace that TM-5 permits.
    trusted, unprivileged = assumption(1), assumption(5)
    assert "enter another mount namespace" not in trusted
    assert "A **protected mount namespace** is one owned by the initial user namespace" in trusted
    assert "enter a protected mount namespace" in trusted
    assert "made without privilege is not protected" in trusted and "TM-5" in trusted
    assert "may mount in, and enter, a mount namespace owned there" in unprivileged
    assert "not protected in TM-1's sense" in unprivileged


def test_an_acceptance_under_the_superseded_record_is_refused() -> None:
    evidence = accept()
    document = json.loads(evidence.acceptance)
    document.update(
        trust_model_version="rp11-mount-residual-trust-model/1",
        trust_model_sha256="d3c5890dca59fb5f0147da6f98d793af1d813c2f935044c9499198c0f346aa95",
    )
    assert problems(restated(evidence, canonical(document))) == ("mount-residual-trust-model",)


def test_today_the_collector_states_only_accepted_limitations() -> None:
    assert dict(R.ACCEPTED_LIMITATIONS) == M.LIMITATIONS
    assert tuple(R.ACCEPTED_LIMITATIONS) == P.MOUNT_RESIDUALS


@pytest.mark.parametrize("name", P.MOUNT_RESIDUALS)
def test_a_limitation_the_record_does_not_list_is_not_accepted(monkeypatch, name) -> None:
    evidence = accept()
    monkeypatch.setitem(M.LIMITATIONS, name, (*M.LIMITATIONS[name], "a-new-limitation"))
    raw = snapshot()
    with pytest.raises(R.AcceptanceRefused) as caught:
        accept(raw)
    assert caught.value.problems == (f"mount-residual-unaccepted:{name}",)
    later = dataclasses.replace(evidence, snapshot=raw, snapshot_sha256=sha(raw))
    assert problems(later) == (f"mount-residual-unaccepted:{name}",)


# --- what an acceptance holds -----------------------------------------------------------


def test_the_record_binds_the_snapshot_the_model_the_attempt_and_each_limitation() -> None:
    raw = snapshot()
    evidence = accept(raw)
    assert evidence == accept(raw)  # derived, not chosen
    assert evidence.acceptance_sha256 == sha(evidence.acceptance)
    assert canonical(json.loads(evidence.acceptance)) == evidence.acceptance
    instant = "%Y-%m-%dT%H:%M:%S.%fZ"
    assert json.loads(evidence.acceptance) == {
        "schema": R.ACCEPTANCE_SCHEMA,
        "trust_model_version": R.TRUST_MODEL_VERSION,
        "trust_model_sha256": R.TRUST_MODEL_SHA256,
        "snapshot_sha256": sha(raw),
        "attempt_id": attempt().attempt_id,
        "attempt_started_utc": STARTED.strftime(instant),
        "collected_from_utc": COLLECTED.strftime(instant),
        "collected_to_utc": COLLECTED.strftime(instant),
        "accepted_utc": ACCEPTED.strftime(instant),
        "accepted": [
            {"residual": name, "status": "unsupported", "limitations": list(codes)}
            for name, codes in R.ACCEPTED_LIMITATIONS.items()
        ],
    }
    assert assess(evidence) == ((), ACCEPTED)


def test_accepted_evidence_clears_nothing_and_every_judgement_still_refuses() -> None:
    evidence = accept()
    assert {f.status for f in M.judge(M._read(
        evidence.snapshot, evidence.snapshot_sha256, MOUNTS, attempt(), NOW
    ))} == {M.UNSUPPORTED}
    stop = ("mount-residual-host-unattested",)
    assert P.publication_problems(issue(mount_residual=evidence), now=NOW) == stop
    released = issue(mount_residual=evidence, completed=P.ISSUE_STEPS)
    assert P.release_problems(released, keeper_after(), now=NOW) == stop


# --- open is an unconditional stop ------------------------------------------------------


def _open_tables():
    hidden = mount("/proc", mount_id=28, dev=4, fs_type="proc", super_options=("rw", "hidepid=2"))
    yield "hidden", (ROOT_MOUNT, hidden), P.MOUNT_RESIDUALS
    mapped = mount("/mnt/x", options=("rw", "idmapped"))
    yield "idmapped", (ROOT_MOUNT, mapped), ("id-mapping-report",)
    yield "overlay", (ROOT_MOUNT, mount("/mnt/x", fs_type="overlay")), (
        "stacked-or-exported-views",
    )
    held = mount("/run/ns", fs_type="nsfs", root="mnt:[999]")
    yield "held-namespace", (ROOT_MOUNT, held), ("other-mount-namespaces",)


def forced_record(raw: bytes, mounts) -> bytes:
    """A record that is right in every respect for a snapshot that has open
    findings, as only a caller who bypasses the refusal could make it."""
    found = M._read(raw, sha(raw), mounts, attempt(), NOW)
    return R._record(found, M.judge(found), sha(raw), ACCEPTED)


@pytest.mark.parametrize(
    ("mounts", "names"),
    [(mounts, names) for _id, mounts, names in _open_tables()],
    ids=[name for name, _mounts, _names in _open_tables()],
)
def test_an_open_finding_stops_whatever_record_is_supplied(mounts, names) -> None:
    raw = snapshot(mounts)
    expected = tuple(f"mount-residual-open:{name}" for name in names)
    with pytest.raises(R.AcceptanceRefused) as caught:
        accept(raw, mounts=mounts)
    assert caught.value.problems == expected
    record = forced_record(raw, mounts)
    for acceptance in (record, accept().acceptance, b"{}"):
        evidence = P.MountResidualEvidence(
            snapshot=raw, snapshot_sha256=sha(raw), acceptance=acceptance,
            acceptance_sha256=sha(acceptance),
        )
        assert assess(evidence, mounts=mounts) == (expected, None)
        facts = issue(host=host(mounts=mounts), mount_residual=evidence)
        assert set(expected) <= set(P.publication_problems(facts, now=NOW))


@pytest.mark.parametrize(
    "changes",
    [{"status": "clear"}, {"status": "other"}, {"reasons": ("something",)}],
    ids=["clear", "unknown", "reasoned"],
)
def test_anything_but_a_plain_unsupported_finding_is_treated_as_open(
    monkeypatch, changes
) -> None:
    evidence = accept()
    real = M.judge

    def altered(found):
        first, *rest = real(found)
        return (dataclasses.replace(first, **changes), *rest)

    monkeypatch.setattr(R, "judge", altered)
    assert problems(evidence) == (f"mount-residual-open:{P.MOUNT_RESIDUALS[0]}",)


def test_a_missing_finding_is_not_accepted(monkeypatch) -> None:
    evidence = accept()
    real = M.judge
    monkeypatch.setattr(R, "judge", lambda found: real(found)[1:])
    assert problems(evidence) == ("mount-residual-evidence",)


# --- the bindings ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"mounts": (ROOT_MOUNT, mount("/mnt/x"))}, "mount-residual-refused:other-table"),
        ({"mounts": None}, "mount-residual-refused:table"),
        ({"attempt": attempt(attempt_id="b" * 32)}, "mount-residual-refused:other-attempt"),
        ({"attempt": attempt(started_utc=STARTED + timedelta(microseconds=1))},
         "mount-residual-refused:other-attempt"),
        ({"attempt": None}, "mount-residual-refused:request"),
        ({"now": NOW.replace(tzinfo=None)}, "mount-residual-refused:request"),
        ({"now": COLLECTED - timedelta(seconds=1)}, "mount-residual-refused:timing"),
        ({"now": COLLECTED}, "mount-residual-acceptance-time"),
    ],
)
def test_the_table_attempt_and_instant_must_match(changes, expected) -> None:
    assert assess(accept(), **changes) == ((expected,), None)


def test_acceptance_follows_collection() -> None:
    assert problems(accept(now=COLLECTED)) == ()
    raw = snapshot()
    with pytest.raises(R.AcceptanceRefused) as caught:
        accept(raw, now=COLLECTED - timedelta(seconds=1))
    assert caught.value.problems == ("mount-residual-refused:timing",)
    found = M._read(raw, sha(raw), MOUNTS, attempt(), NOW)
    early = R._record(found, M.judge(found), sha(raw), COLLECTED - timedelta(seconds=1))
    assert problems(restated(accept(raw), early)) == ("mount-residual-acceptance-time",)


def test_an_acceptance_of_one_snapshot_does_not_accept_another() -> None:
    first = accept(snapshot(collected=COLLECTED - timedelta(seconds=1)))
    raw = snapshot()
    other = dataclasses.replace(first, snapshot=raw, snapshot_sha256=sha(raw))
    assert problems(other) == ("mount-residual-acceptance",)


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"snapshot_sha256": "0" * 64}, "mount-residual-refused:digest"),
        ({"snapshot_sha256": None}, "mount-residual-refused:digest"),
        ({"snapshot": None}, "mount-residual-refused:evidence"),
        ({"snapshot": b""}, "mount-residual-refused:evidence"),
        ({"snapshot": b" " * (M.MAX_EVIDENCE + 1)}, "mount-residual-refused:evidence"),
        ({"acceptance_sha256": "0" * 64}, "mount-residual-acceptance"),
        ({"acceptance_sha256": None}, "mount-residual-acceptance"),
        ({"acceptance": None}, "mount-residual-acceptance"),
    ],
)
def test_the_bytes_and_their_digests_must_match(changes, expected) -> None:
    assert problems(dataclasses.replace(accept(), **changes)) == (expected,)


def test_altered_snapshot_bytes_are_refused_even_with_their_own_digest() -> None:
    evidence = accept()
    document = json.loads(evidence.snapshot)
    document["findings"][0]["limitations"] = []
    raw = canonical(document)
    altered = dataclasses.replace(evidence, snapshot=raw, snapshot_sha256=sha(raw))
    assert problems(altered) == ("mount-residual-refused:evidence",)


def _edit(**changes):
    return lambda document: document.update(changes)


@pytest.mark.parametrize(
    ("edit", "expected"),
    [
        (_edit(trust_model_version="rp11-mount-residual-trust-model/3"),
         "mount-residual-trust-model"),
        (_edit(trust_model_sha256="0" * 64), "mount-residual-trust-model"),
        (lambda d: d.pop("trust_model_sha256"), "mount-residual-acceptance"),
        (_edit(schema="rp11-mount-residual-acceptance/2"), "mount-residual-acceptance"),
        (_edit(snapshot_sha256="0" * 64), "mount-residual-acceptance"),
        (_edit(attempt_id="b" * 32), "mount-residual-acceptance"),
        (_edit(collected_to_utc="2027-01-01T11:00:00.000000Z"), "mount-residual-acceptance"),
        (_edit(accepted=[]), "mount-residual-acceptance"),
        (lambda d: d["accepted"].pop(), "mount-residual-acceptance"),
        (lambda d: d["accepted"][0]["limitations"].pop(), "mount-residual-acceptance"),
        (lambda d: d["accepted"][0]["limitations"].append("more"), "mount-residual-acceptance"),
        (lambda d: d["accepted"][0].update(status="open"), "mount-residual-acceptance"),
        (_edit(approver="someone"), "mount-residual-acceptance"),
        (_edit(accepted_utc="2027-01-01T11:57:31.0Z"), "mount-residual-acceptance"),
        (_edit(accepted_utc="soon"), "mount-residual-acceptance"),
        (_edit(accepted_utc=0), "mount-residual-acceptance"),
    ],
)
def test_an_altered_acceptance_record_is_refused_with_its_own_digest(edit, expected) -> None:
    evidence = accept()
    document = json.loads(evidence.acceptance)
    edit(document)
    raw = canonical(document)
    assert raw != evidence.acceptance
    assert problems(restated(evidence, raw)) == (expected,)


@pytest.mark.parametrize(
    "damage",
    [
        lambda raw: raw[:-1],
        lambda raw: raw + b"\n",
        lambda raw: raw.replace(b'":', b'": ', 1),
        lambda raw: b'{"schema":"x",' + raw[1:],
        lambda raw: b"[" * R.MAX_ACCEPTANCE,
        lambda raw: b"[]\n",
        lambda raw: b"null\n",
        lambda raw: b'"text"\n',
        lambda raw: b"\xff" + raw,
        lambda raw: b"",
        lambda raw: raw + b" " * R.MAX_ACCEPTANCE,
        lambda raw: bytearray(raw),
        lambda raw: raw.decode(),
    ],
    ids=[
        "truncated", "trailing", "spacing", "duplicate-key", "deep", "list", "null",
        "string", "not-ascii", "empty", "oversize", "bytearray", "text",
    ],
)
def test_hostile_acceptance_bytes_are_refused(damage) -> None:
    evidence = accept()
    assert problems(restated(evidence, damage(evidence.acceptance))) == (
        "mount-residual-acceptance",
    )


def test_a_real_snapshot_record_stays_well_inside_the_bound() -> None:
    assert len(accept().acceptance) < R.MAX_ACCEPTANCE // 2


def test_an_acceptance_after_the_lock_is_stale() -> None:
    late = accept(now=ACQUIRED + timedelta(microseconds=1))
    assert "mount-residual-stale" in P.publication_problems(
        issue(mount_residual=late), now=NOW
    )


# --- containment -----------------------------------------------------------------------


def test_the_module_is_pure_and_only_unwired_modules_import_it() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {
        "__future__", "hashlib", "json", "datetime", "types", "typing",
        "rp11_issuance_policy", "rp11_mount_residual",
    }
    imported = {
        a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names
    }
    # The collector, and so every read of a process tree, is not imported.
    assert "collect_residual_evidence" not in imported
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not (names | attributes) & {
        "open", "exec", "eval", "__import__", "environ", "utcnow", "today", "run_pass_a",
        "collect_residual_evidence",
    }
    assert "now" not in attributes
    # No other production layer names it. The policy and the collector mention it in
    # documentation; only the policy imports it.
    policy = ROOT / "tools/rp11_issuance_policy.py"
    collector = ROOT / "tools/rp11_mount_residual.py"
    # The one other importer, the unwired attestation contract, is itself imported
    # by nothing (its own tests hold that).
    contract = ROOT / "tools/rp11_host_attestation_contract.py"
    permitted = (MODULE, policy, collector, contract)
    for relative in ("infra", "tools", "application", "adapters", "domain", "ext"):
        for path in (ROOT / relative).rglob("*.py"):
            if path not in permitted and "__pycache__" not in path.parts:
                assert "rp11_residual_acceptance" not in path.read_text(encoding="utf-8"), path
    assert not [
        n for n in ast.walk(ast.parse(collector.read_text(encoding="utf-8")))
        if isinstance(n, ast.ImportFrom) and n.module == "rp11_residual_acceptance"
    ]
