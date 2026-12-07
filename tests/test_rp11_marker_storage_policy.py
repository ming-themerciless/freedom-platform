"""The activation storage-and-authority policy contract, over invented bytes only.

**Nothing here is a candidate, marker, approval, identity or evidence of anything,
and no directory, lock or host exists or is read.** Every name, identity, digest
and instant is made up. Nothing is written, published, disposed of or contacted."""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import inspect
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from application.rp11.canonical import CanonicalError, canonical_bytes
from tests.test_rp11_activation_marker import (
    ACTIVATION,
    CANDIDATE,
    JUDGED_AT,
    LATE_EVIDENCE,
    OBSERVED_AT,
    READ_AT,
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
from tests.test_rp11_host_attestation_contract import (
    EVIDENCE,
    HOST,
    MOUNTS,
    RESIDUAL,
    attestation,
    document as pre_issue_document,
    paths,
    put,
    remove,
    sha,
    stamp,
)
from tests.test_rp11_issuance_policy import ACQUIRED, EXPIRES, NOW, STARTED, attempt
from tools import rp11_activation_marker as M
from tools import rp11_host_attestation_contract as H
from tools import rp11_issuance_policy as P
from tools import rp11_marker_publication as W
from tools import rp11_marker_storage_policy as S
from tools import rp11_mount_residual as MR
from tools import rp11_protected_files as F
from tools import rp11_residual_acceptance as R

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_marker_storage_policy.py"

TICK = timedelta(microseconds=1)
ATTEMPT = attempt().attempt_id
NAME = f"{ACTIVATION}.{ATTEMPT}"
ATTESTOR = H.Attestor(identity="Synthetic Attestor", role=S.ATTESTOR_ROLE)
CONFIRMER = H.Attestor(identity="Synthetic Confirmer", role=S.CONFIRMER_ROLE)
OWNER = ("Synthetic Owner", S.OWNER_ROLE)
ACTORS = S.ActorAllowlists(
    attestors=frozenset({(ATTESTOR.identity, ATTESTOR.role)}),
    confirmers=frozenset({(CONFIRMER.identity, CONFIRMER.role)}),
    owners=frozenset({OWNER}),
)
LOCK = S.LockAcquisition(acquisition_id="c" * 32, acquired_utc=ACQUIRED)
APPROVED_AT = OBSERVED_AT + timedelta(seconds=10)
#: Inside the 30-second window. ``JUDGED_AT``, a later recovery, is outside it.
PUBLISH_AT = OBSERVED_AT + timedelta(seconds=20)
WINDOW_ENDS = OBSERVED_AT + timedelta(seconds=30)
APPROVAL_EXPIRES = EXPIRES - timedelta(minutes=1)


# --- invented bytes, built independently of the module --------------------------------------


def pre_issue_bytes() -> bytes:
    changed = pre_issue_document()
    changed["attestor"] = dataclasses.asdict(ATTESTOR)
    return canonical_bytes(changed)


PRE_ISSUE = pre_issue_bytes()


def marker_bytes() -> bytes:
    changed = marker_document()
    changed["attestor"] = dataclasses.asdict(CONFIRMER)
    changed["pre_issue_sha256"] = sha(PRE_ISSUE)
    return canonical_bytes(changed)


MARKER = marker_bytes()


def table_bytes(mounts=MOUNTS) -> bytes:
    items = []
    for mount in mounts:
        item = dataclasses.asdict(mount)
        items.append({k: list(v) if type(v) is tuple else v for k, v in item.items()})
    return canonical_bytes(items)


def facts_document() -> dict:
    return {
        "schema": S.FACTS_SCHEMA, "activation_id": ACTIVATION, "attempt_id": ATTEMPT,
        "attempt_started_utc": stamp(STARTED), "host": dataclasses.asdict(HOST),
        "attestor": dataclasses.asdict(ATTESTOR), "confirmer": dataclasses.asdict(CONFIRMER),
        "lock": {
            "name": S.LOCK_NAME, "acquisition_id": LOCK.acquisition_id,
            "acquired_utc": stamp(LOCK.acquired_utc),
        },
        "candidate_read_back_utc": stamp(READ_AT),
    }


def core_files(**changes: bytes) -> dict[str, bytes]:
    evidence = {one.assumption: one.raw for one in (*EVIDENCE, *LATE_EVIDENCE)}
    core = {
        S.CANDIDATE_FILE: CANDIDATE,
        S.MARKER_FILE: MARKER,
        S.FACTS_NAME: canonical_bytes(facts_document()),
        S.PRE_ISSUE_NAME: PRE_ISSUE,
        S.MOUNT_TABLE_NAME: table_bytes(),
        S.SNAPSHOT_NAME: RESIDUAL.snapshot,
        S.ACCEPTANCE_NAME: RESIDUAL.acceptance,
        **{S.EVIDENCE_NAMES[a]: evidence[a] for a in H.ASSUMPTIONS},
    }
    return {**core, **changes}


def manifest_bytes(core: dict[str, bytes], **header) -> bytes:
    document = {
        "schema": S.MANIFEST_SCHEMA, "activation_id": ACTIVATION, "attempt_id": ATTEMPT,
        "attempt_started_utc": stamp(STARTED),
        "files": [
            {"name": n, "sha256": sha(core[n]), "size": len(core[n])} for n in sorted(core)
        ],
        **header,
    }
    return canonical_bytes(document)


def approval_document(core: dict[str, bytes], manifest: bytes) -> dict:
    return {
        "schema": S.APPROVAL_SCHEMA, "scope": S.APPROVAL_SCOPE, "activation_id": ACTIVATION,
        "attempt_id": ATTEMPT, "attempt_started_utc": stamp(STARTED),
        "candidate_sha256": sha(core[S.CANDIDATE_FILE]),
        "candidate_size": len(core[S.CANDIDATE_FILE]),
        "marker_sha256": sha(core[S.MARKER_FILE]), "marker_size": len(core[S.MARKER_FILE]),
        "core_manifest_sha256": sha(manifest), "core_manifest_size": len(manifest),
        "owner": {"identity": OWNER[0], "role": OWNER[1]},
        "lock": facts_document()["lock"],
        "approved_utc": stamp(APPROVED_AT), "expires_utc": stamp(APPROVAL_EXPIRES),
    }


def sealed(core=None, edit=None, *, manifest=None, approval=None) -> dict[str, bytes]:
    """A complete set. ``manifest`` and ``approval`` override the rebuilt bytes."""
    core = core or core_files()
    manifest = manifest if manifest is not None else manifest_bytes(core)
    if approval is None:
        document = approval_document(core, manifest)
        if edit:
            edit(document)
        try:
            approval = canonical_bytes(document)
        except CanonicalError:
            # A value no canonical document admits (null, a float): still bytes.
            approval = json.dumps(document, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    return {**core, S.MANIFEST_NAME: manifest, S.APPROVAL_NAME: approval}


def listing(files: dict[str, bytes]) -> tuple[S.EvidenceFile, ...]:
    return tuple(S.EvidenceFile(name=n, raw=r) for n, r in files.items())


_DEFAULT = object()


def retained(files=_DEFAULT, **changes) -> tuple[str, ...]:
    values = {
        "directory_name": NAME, "candidate": CANDIDATE, "marker": MARKER, "host": HOST,
        "actors": ACTORS, "effective_uid": 0, "now": JUDGED_AT, **changes,
    }
    return S.retained_activation_problems(
        listing(sealed()) if files is _DEFAULT else files, **values
    )


def pre_publication(files=_DEFAULT, **changes) -> tuple[str, ...]:
    values = {
        "directory_name": NAME, "candidate": CANDIDATE, "marker": MARKER, "lock": LOCK,
        "host": HOST, "mounts": MOUNTS, "actors": ACTORS, "effective_uid": 0,
        "now": PUBLISH_AT, **changes,
    }
    return S.pre_publication_problems(
        listing(sealed()) if files is _DEFAULT else files, **values
    )


def approval_edited(edit) -> tuple[str, ...]:
    return pre_publication(listing(sealed(edit=edit)))


def facts_edited(edit) -> dict[str, bytes]:
    changed = facts_document()
    edit(changed)
    return sealed(core_files(**{S.FACTS_NAME: canonical_bytes(changed)}))


# --- the consistent case, and what it does not do -------------------------------------------


def test_a_consistent_set_raises_no_problem() -> None:
    assert pre_publication() == ()
    assert retained() == ()


def test_the_invented_set_passes_the_unchanged_activation_judgement_on_its_own_bytes() -> None:
    assert M.activation_problems(
        MARKER, candidate=CANDIDATE, candidate_read_back=M.CandidateReadBack(
            raw=CANDIDATE, read_utc=READ_AT),
        evidence=LATE_EVIDENCE, pre_issue=attestation(PRE_ISSUE), pre_issue_evidence=EVIDENCE,
        activation_id=ACTIVATION, host=HOST, attestor=ATTESTOR, confirmer=CONFIRMER,
        mount_residual=RESIDUAL, mounts=MOUNTS, attempt=attempt(), now=JUDGED_AT,
    ) == ()


def test_an_empty_result_removes_no_refusal_and_opens_no_gate() -> None:
    assert pre_publication() == ()
    assert P.HOST_UNATTESTED == ("mount-residual-host-unattested",)
    assert P.publication_problems(
        __import__("tests.test_rp11_issuance_policy", fromlist=["issue"]).issue(
            mount_residual=RESIDUAL), now=NOW,
    ) == ("mount-residual-host-unattested",)
    assert not any("approval" in step or "evidence" in step for step in P.ISSUE_STEPS)


# --- the selected policy: storage ------------------------------------------------------------


def test_the_keeper_is_the_reviewed_one_and_its_lock_is_the_only_lock() -> None:
    assert S.KEEPER == P.CANDIDATE_LAYOUT.keeper == "/var/lib/fb-rp11-approval"
    assert S.LOCK_NAME == ".lock"
    # The issuance candidate's lock (§2 of the layout candidate), and no other name.
    assert S.LOCK_NAME not in {S.CANDIDATE_NAME, S.MARKER_NAME, P.CURRENT_NAME, P.STAGED_NAME}
    assert not hasattr(S, "EVIDENCE_LOCK_NAME")
    assert (S.OWNER_UID, S.OWNER_GID) == (P.CANDIDATE_LAYOUT.owner_uid, P.CANDIDATE_LAYOUT.owner_gid)
    assert S.KEEPER_MODE == P.CANDIDATE_LAYOUT.directory_mode == 0o755
    assert S.PUBLISHED_MODE == P.CANDIDATE_LAYOUT.file_mode == 0o444
    assert S.LOCK_MODE == 0o600


def test_the_leaf_names_replace_neither_the_current_record_nor_each_other() -> None:
    names = (S.LOCK_NAME, S.CANDIDATE_NAME, S.MARKER_NAME, P.CURRENT_NAME, P.STAGED_NAME)
    assert len(set(names)) == len(names)
    assert S.CANDIDATE_NAME != F.CURRENT_APPROVAL_NAME
    assert S.MARKER_NAME != F.CURRENT_APPROVAL_NAME
    # Neither name can be a bundle file or a temporary name of the publisher.
    assert not {S.CANDIDATE_NAME, S.MARKER_NAME} & set(P.BUNDLE_FILES)
    assert not S.CANDIDATE_NAME.startswith(".") and not S.MARKER_NAME.startswith(".")


def test_the_evidence_root_is_a_separate_protected_sibling() -> None:
    root = S.EVIDENCE_ROOT
    assert root == "/var/lib/fb-rp11-activation-evidence"
    assert root.rsplit("/", 1)[0] == P.PARENT
    others = (
        S.KEEPER, P.CANDIDATE_LAYOUT.bundle_root, *P.RESERVED_TREES, "/etc", "/usr", "/opt",
    )
    for other in others:
        assert not P._under(root, other), other
        assert not P._under(other, root), other
    # Not public: it can hold other namespaces' mount tables (TM-8).
    assert (S.EVIDENCE_DIRECTORY_MODE, S.EVIDENCE_FILE_MODE) == (0o700, 0o400)
    assert S.ANCESTOR_UIDS == {0}
    assert S.STICKY_ANCESTORS == frozenset()


def test_the_selected_values_instantiate_the_publisher_policy_with_the_keepers_lock() -> None:
    values = S.publication_policy_values(ACTORS)
    policy = W.PublicationPolicy(**values)
    assert (policy.directory, policy.lock_name) == (S.KEEPER, ".lock")
    assert (policy.candidate_name, policy.marker_name) == (S.CANDIDATE_NAME, S.MARKER_NAME)
    assert (policy.owner_uid, policy.owner_gid) == (0, 0)
    assert (policy.directory_mode, policy.file_mode, policy.lock_mode) == (0o755, 0o444, 0o600)
    assert policy.ancestor_uids == {0} and policy.sticky_ancestors == frozenset()
    assert policy.writer_uids == {0}
    assert policy.retention == timedelta(days=90)
    assert (policy.attestors, policy.confirmers) == (ACTORS.attestors, ACTORS.confirmers)
    assert type(values) is dict
    with pytest.raises(S.PolicyRefused):
        S.publication_policy_values(None)


class _AnyName(str):
    def __eq__(self, other):
        return True

    __hash__ = str.__hash__


@pytest.mark.parametrize(
    "name",
    [
        ".", "..", ".lock ", " .lock", ".lock\n", ".lock\0", ".lock.", ".lockx", ".loc",
        ".LOCK", ".Lock", "..lock", "...lock", ".lock/x", "x/.lock", "./.lock", "/.lock",
        ".other", ".keeper.lock", ".hidden", f".{S.MARKER_NAME}.publish-x", "", None, b".lock",
        _AnyName(".lock"), _AnyName(".other"),
    ],
)
def test_no_other_hidden_or_arbitrary_lock_name_is_admitted(name) -> None:
    with pytest.raises(W.PublicationRefused) as caught:
        W.PublicationPolicy(**{**S.publication_policy_values(ACTORS), "lock_name": name})
    assert caught.value.reason == "policy"


@pytest.mark.parametrize("field", ["candidate_name", "marker_name"])
@pytest.mark.parametrize("name", [".lock", ".candidate", ".marker", f".{S.MARKER_NAME}"])
def test_the_admission_is_the_lock_names_alone(field, name) -> None:
    values = S.publication_policy_values(ACTORS)
    # Also with a plain lock name, so no collision of names is what refuses.
    for lock in (S.LOCK_NAME, "keeper-lock"):
        with pytest.raises(W.PublicationRefused) as caught:
            W.PublicationPolicy(**{**values, "lock_name": lock, field: name})
        assert caught.value.reason == "policy"


def test_the_lock_name_is_the_issuance_contracts_one_and_there_is_no_other() -> None:
    from tools import rp11_issuance_contract as C

    assert S.LOCK_NAME == C.LOCK_NAME == ".lock"


def test_the_published_file_caps_are_the_existing_ones() -> None:
    assert S.CORE_FILES[S.CANDIDATE_FILE] == M.MAX_CANDIDATE == F.CURRENT_APPROVAL_CAP
    assert S.MAX_MARKER == W._MAX_MARKER == H.MAX_ATTESTATION
    assert S.MAX_ACCEPTANCE == R.MAX_ACCEPTANCE
    assert S.MAX_SNAPSHOT == MR.MAX_EVIDENCE
    assert S.MAX_TABLE_MOUNTS == MR.MAX_TABLE_MOUNTS
    assert S.CORE_FILES[S.PRE_ISSUE_NAME] == H.MAX_ATTESTATION
    for name in S.EVIDENCE_NAMES.values():
        assert S.CORE_FILES[name] == H.MAX_EVIDENCE


def test_the_set_has_exactly_the_named_files() -> None:
    assert tuple(S.EVIDENCE_NAMES) == H.ASSUMPTIONS
    assert len(S.EVIDENCE_NAMES) == 8 and len(set(S.EVIDENCE_NAMES.values())) == 8
    assert len(S.CORE_FILES) == 15 and len(S.SET_FILES) == 17
    assert set(S.SET_FILES) == set(S.CORE_FILES) | {S.MANIFEST_NAME, S.APPROVAL_NAME}
    assert S.MANIFEST_NAME not in S.CORE_FILES and S.APPROVAL_NAME not in S.CORE_FILES
    assert set(sealed()) == set(S.SET_FILES)
    # Plain names: no path, no hidden or temporary name.
    for name in S.SET_FILES:
        assert "/" not in name and not name.startswith(".")


# --- the pinned trust-model record states the same selection ----------------------------------


def tm_8() -> str:
    text = (ROOT / R.TRUST_MODEL_PATH).read_text(encoding="utf-8")
    return text[text.index("**TM-8,"):text.index("\n## 4. ")]


def bullets() -> list[str]:
    block = tm_8().split("\n\n* ", 1)[1].split("\n\n", 1)[0]
    return [" ".join(item.split()) for item in block.split("\n* ")]


def test_the_record_names_exactly_the_selected_set_files_and_no_other() -> None:
    (listed,) = [b for b in bullets() if b.startswith("a set directory holds exactly")]
    names = re.findall(r"`([^`]+)`", listed)
    assert len(names) == len(set(names)) == 17
    assert set(names) == set(S.SET_FILES)


def test_the_record_states_the_selected_paths_owners_modes_and_object_rules() -> None:
    root, directory_, _files, objects, written, authority, kept = bullets()
    assert (S.OWNER_UID, S.OWNER_GID) == (0, 0)
    assert root == (
        f"the evidence root is `{S.EVIDENCE_ROOT}`, a `root:root` "
        f"`{S.EVIDENCE_DIRECTORY_MODE:04o}` directory with no POSIX access or default ACL;"
    )
    assert directory_ == (
        "each evidence set is one directory directly below it, named "
        f"`<activation id>.<attempt id>`, `root:root` `{S.EVIDENCE_DIRECTORY_MODE:04o}`, "
        "with no POSIX access or default ACL;"
    )
    # A fixed link count is a rule for the regular files only.
    assert "hard link" not in root + directory_
    assert objects == (
        f"each of these is a regular file, `root:root` `{S.EVIDENCE_FILE_MODE:04o}`, with no "
        "POSIX ACL and exactly one hard link;"
    )
    # Write-once is the selected rule on the writer, not a filesystem attribute.
    for phrase in (
        "**immutable and written once**", "private staging directory, synced and named without "
        "replacing", "a correction never changes a named set", "is never authority",
        "no file attribute enforces it or is assumed",
    ):
        assert phrase in written, phrase
    assert S.WRITER_UID == 0 and "effective uid 0 only, which is not approval" in authority
    assert f"at least {S.MIN_RETENTION.days} days" in kept
    assert all(f"{hold}" in kept for hold in ("manual-recovery", "incident"))
    assert "no deletion or disposal procedure exists" in kept


def test_the_record_states_policy_and_claims_no_observation_or_confirmation() -> None:
    stated = " ".join(tm_8().split())
    for phrase in (
        "**The only writer is the unwired write-once writer precursor of §2 and the only "
        "loader is the unwired content load of §2; none of these objects is provisioned, "
        "none has been observed on a real host, no real set has been written, and nothing "
        "saves these bytes today.**",
        "confirmed only as of the confirmation observation, for bytes already kept then",
        "**no confirmation covers a named set directory or its files**",
        "it is never shown for the activation marker",
        "A mode does not exclude an ACL that lets another identity in.",
        "The unwired observers of §2 and their judges cover, as those facts show them: the "
        "presence of such an ACL on the evidence root and, for the one selected set, on its "
        "directory and each of its files; the exact names in that directory; the type, owner "
        "and mode of that directory and those files; and the link count of those files.",
        "They cover nothing else of TM-8: not who wrote a set, that it was written once and "
        "never changed or replaced, what it holds, that it is retained, or any set other "
        "than the one selected, and **neither has observed a real host**.",
        "No hard-link count is stated for a directory.",
    ):
        assert phrase in stated, phrase
    assert "not decided" not in stated
    # Version 4's sentences, which the evidence set observer made untrue.
    assert "nothing observes or judges any of these on a set object" not in stated
    assert "cover an ACL on the root only" not in stated


# --- the superseded trust-model record ----------------------------------------------------


def version_3_set(layers: int, under=under_version_3) -> tuple[dict[str, bytes], bytes]:
    residual, pre_issue, marker = under(
        pre_issue=attestation(PRE_ISSUE), marker=MARKER, layers=layers
    )
    files = sealed(core_files(**{
        S.ACCEPTANCE_NAME: residual.acceptance, S.PRE_ISSUE_NAME: pre_issue.raw,
        S.MARKER_FILE: marker,
    }))
    return files, marker


@pytest.mark.parametrize(
    ("layers", "expected"),
    [
        (3, ("activation-marker-pre-issue", "mount-residual-trust-model")),
        (2, ("activation-marker-pre-issue", "host-attestation-model")),
        (1, ("activation-marker-model",)),
    ],
)
@pytest.mark.parametrize("judgement", [retained, pre_publication])
@pytest.mark.parametrize(
    "under",
    [under_version_3, under_version_4, under_version_5, under_version_6, under_version_7],
    ids=["version-3", "version-4", "version-5", "version-6", "version-7"],
)
def test_a_set_naming_a_superseded_trust_model_is_refused(
    judgement, under, layers, expected
) -> None:
    files, marker = version_3_set(layers, under)
    assert judgement(listing(files), marker=marker) == ("evidence-activation", *expected)


@pytest.mark.parametrize("judgement", [retained, pre_publication])
@pytest.mark.parametrize(
    ("under", "pin"),
    [(under_version_3, pin_version_3), (under_version_4, pin_version_4),
     (under_version_5, pin_version_5), (under_version_6, pin_version_6),
     (under_version_7, pin_version_7)],
    ids=["version-3", "version-4", "version-5", "version-6", "version-7"],
)
def test_a_superseded_set_differs_in_the_pin_alone(judgement, monkeypatch, under, pin) -> None:
    files, marker = version_3_set(3, under)
    pin(monkeypatch)
    assert judgement(listing(files), marker=marker) == ()


# --- the set name, and an identity without a cycle -------------------------------------------


def test_the_set_is_named_for_its_activation_and_attempt() -> None:
    assert S.set_name(ACTIVATION, ATTEMPT) == NAME
    for activation, attempt_id in (
        ("rp11-act-x", ATTEMPT), (ACTIVATION, "short"), (ACTIVATION, "A" * 32),
        (ACTIVATION + "/../x", ATTEMPT), (None, ATTEMPT), (ACTIVATION, None),
    ):
        with pytest.raises(S.PolicyRefused):
            S.set_name(activation, attempt_id)


def test_a_set_named_for_another_attempt_or_activation_refuses() -> None:
    for name in (
        f"{ACTIVATION}.{'b' * 32}", f"rp11-act-20270101T110000Z-89abcdef.{ATTEMPT}", ATTEMPT,
        "", f".{NAME}", NAME + "x", None, NAME.encode(),
    ):
        assert "evidence-set-name" in retained(directory_name=name), name


def test_the_set_identity_has_no_cycle_and_follows_every_change() -> None:
    files = sealed()
    identity = S.set_identity(files[S.MANIFEST_NAME], files[S.APPROVAL_NAME])
    assert len(identity) == 64 and identity == identity.lower()
    # Stored nowhere in the set, and the manifest lists neither itself nor the approval.
    assert not any(identity.encode() in raw for raw in files.values())
    listed = {e["name"] for e in json.loads(files[S.MANIFEST_NAME])["files"]}
    assert listed == set(S.CORE_FILES)
    assert sha(files[S.MANIFEST_NAME]).encode() in files[S.APPROVAL_NAME]
    other = sealed(edit=lambda d: d["owner"].update(identity="Another Owner"))
    assert S.set_identity(other[S.MANIFEST_NAME], other[S.APPROVAL_NAME]) != identity
    changed = sealed(core_files(**{S.ACCEPTANCE_NAME: RESIDUAL.acceptance + b" "}))
    assert S.set_identity(changed[S.MANIFEST_NAME], changed[S.APPROVAL_NAME]) != identity
    for bad in ((None, b"x"), (b"x", None), ("x", b"x"), (bytearray(b"x"), b"x")):
        with pytest.raises(S.PolicyRefused):
            S.set_identity(*bad)


# --- completeness: fail closed ---------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(S.SET_FILES))
def test_every_missing_file_refuses_by_name(name) -> None:
    files = sealed()
    del files[name]
    expected = (f"evidence-set-missing:{name}",)
    assert pre_publication(listing(files)) == expected
    assert retained(listing(files)) == expected


@pytest.mark.parametrize("name", sorted(S.SET_FILES))
def test_every_empty_or_oversize_file_refuses_by_name(name) -> None:
    for raw in (b"", b"x" * (S.SET_FILES[name] + 1)):
        files = sealed()
        files[name] = raw
        assert pre_publication(listing(files)) == (f"evidence-set-size:{name}",)


def test_an_extra_repeated_or_malformed_listing_refuses() -> None:
    files = listing(sealed())
    assert pre_publication((*files, S.EvidenceFile(name="notes.txt", raw=b"x"))) == (
        "evidence-set-unexpected",
    )
    assert pre_publication((*files, S.EvidenceFile(name=".tmp", raw=b"x"))) == (
        "evidence-set-unexpected",
    )
    assert pre_publication((*files, files[0])) == ("evidence-set-repeated",)
    for bad in (
        None, list(files), files[1:] + (None,), (*files[:-1], "x"),
        (*files[:-1], S.EvidenceFile(name=None, raw=b"x")),
        (*files[:-1], S.EvidenceFile(name=files[-1].name, raw=bytearray(files[-1].raw))),
        (*files[:-1], S.EvidenceFile(name=files[-1].name, raw=files[-1].raw.decode())),
        True,
    ):
        assert pre_publication(bad) == ("evidence-set-malformed",), bad


def test_a_leftover_private_or_staging_name_is_never_part_of_a_set() -> None:
    files = listing(sealed())
    for name in (f".staging-{NAME}", f".{S.MARKER_FILE}.publish-x", "core-manifest.json.tmp"):
        problems = pre_publication((*files, S.EvidenceFile(name=name, raw=b"x")))
        assert problems == ("evidence-set-unexpected",), name


# --- tamper: every byte of every file is bound -----------------------------------------------


@pytest.mark.parametrize("name", sorted(S.CORE_FILES))
def test_changing_any_core_file_without_rebuilding_the_manifest_refuses(name) -> None:
    files = sealed()
    files[name] = files[name] + b" " if name.endswith(".bin") else files[name][:-2] + b"\n\n"
    # The facts are read first to rebuild the manifest, so damaged facts stop there.
    expected = (
        ("evidence-facts-malformed",) if name == S.FACTS_NAME
        else ("evidence-manifest-mismatch",)
    )
    assert pre_publication(listing(files)) == expected
    assert retained(listing(files)) == expected


@pytest.mark.parametrize("name", sorted(S.CORE_FILES))
def test_changing_any_core_file_and_its_manifest_still_refuses(name) -> None:
    core = core_files()
    core[name] = core[name] + b"x"
    problems = pre_publication(listing(sealed(core)))
    # Never the clean case, and never the plain manifest mismatch: the manifest was
    # rebuilt, so the change is caught by what it is bound to.
    assert problems and problems != ("evidence-manifest-mismatch",)


@pytest.mark.parametrize("name", sorted(S.EVIDENCE_NAMES.values()))
def test_changed_assumption_evidence_is_named_in_the_activation_judgement(name) -> None:
    core = core_files()
    core[name] = core[name] + b"x"
    problems = pre_publication(listing(sealed(core)))
    assumption = next(a for a, n in S.EVIDENCE_NAMES.items() if n == name)
    assert "evidence-activation" in problems
    assert any(p.endswith(f":{assumption}") for p in problems), problems


def test_a_manifest_that_lists_itself_or_the_approval_or_anything_else_refuses() -> None:
    core = core_files()
    base = json.loads(manifest_bytes(core))
    for extra in (S.MANIFEST_NAME, S.APPROVAL_NAME, "other.json"):
        document = {**base, "files": [*base["files"], {"name": extra, "sha256": "0" * 64, "size": 1}]}
        assert pre_publication(listing(sealed(manifest=canonical_bytes(document)))) == (
            "evidence-manifest-mismatch",
        )
    for header in (
        {"activation_id": "rp11-act-20270101T110000Z-89abcdef"}, {"attempt_id": "b" * 32},
        {"attempt_started_utc": stamp(STARTED + TICK)}, {"schema": "rp11-x/1"},
    ):
        assert pre_publication(listing(sealed(manifest=manifest_bytes(core, **header)))) == (
            "evidence-manifest-mismatch",
        ), header
    reordered = {**base, "files": list(reversed(base["files"]))}
    assert pre_publication(listing(sealed(manifest=canonical_bytes(reordered)))) == (
        "evidence-manifest-mismatch",
    )
    # Non-canonical spelling of the right content.
    spaced = json.dumps(base, sort_keys=True).encode() + b"\n"
    assert pre_publication(listing(sealed(manifest=spaced))) == ("evidence-manifest-mismatch",)


@pytest.mark.parametrize(
    "damage",
    [
        lambda raw: raw + b"\n", lambda raw: raw + raw, lambda raw: raw.replace(b'":', b'": ', 1),
        lambda raw: b"[" * 4_000, lambda raw: b"null\n", lambda raw: b"\x00" * len(raw),
        lambda raw: b"\xff" + raw, lambda raw: b"1.5\n", lambda raw: b'{"a":1,"a":2}\n',
    ],
    ids=["trailing", "doubled", "spacing", "deep", "null", "zeroed", "not-ascii", "float",
         "duplicate-key"],
)
def test_hostile_facts_and_approval_bytes_refuse(damage) -> None:
    files = sealed()
    for name, code in (
        (S.FACTS_NAME, "evidence-facts-malformed"),
        (S.APPROVAL_NAME, "owner-approval-malformed"),
    ):
        hostile = dict(files)
        hostile[name] = damage(files[name])
        if name == S.FACTS_NAME:
            assert pre_publication(listing(hostile)) == (code,)
        else:
            assert code in pre_publication(listing(hostile))


@pytest.mark.parametrize(
    "damage",
    [lambda raw: raw + b"\n", lambda raw: b"[[[[", lambda raw: b"null\n", lambda raw: b"[]\n",
     lambda raw: re.sub(rb'"mount_id":[0-9]+', b'"mount_id":true', raw, count=1)],
)
def test_a_hostile_mount_table_refuses(damage) -> None:
    core = core_files()
    core[S.MOUNT_TABLE_NAME] = damage(core[S.MOUNT_TABLE_NAME])
    assert "evidence-mount-table-malformed" in pre_publication(listing(sealed(core)))


def test_a_mount_table_of_another_table_than_the_snapshot_refuses() -> None:
    other = tuple(dataclasses.replace(m, mount_id=m.mount_id + 1) for m in MOUNTS)
    core = core_files(**{S.MOUNT_TABLE_NAME: table_bytes(other)})
    assert "evidence-activation" in retained(listing(sealed(core)))


# --- facts: the retained statements ----------------------------------------------------------

FACT_PATHS = tuple(paths(facts_document()))


@pytest.mark.parametrize("path", FACT_PATHS, ids=[".".join(p) for p in FACT_PATHS])
def test_every_fact_is_required(path) -> None:
    changed = facts_document()
    remove(*path)(changed)
    files = sealed(core_files(**{S.FACTS_NAME: canonical_bytes(changed)}))
    assert pre_publication(listing(files)) == ("evidence-facts-malformed",)


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("schema",), "rp11-activation-facts/2"), (("activation_id",), "x"),
        (("attempt_id",), "z" * 32), (("attempt_started_utc",), "2027-01-01T00:00:00Z"),
        (("host", "nodename"), ""), (("host", "boot_id_sha256"), "x"),
        (("attestor", "identity"), ""), (("confirmer", "role"), 1),
        (("lock", "name"), ".other.lock"), (("lock", "acquisition_id"), "abc"),
        (("lock", "acquired_utc"), "2027"), (("candidate_read_back_utc",), True),
        (("extra",), "x"),
    ],
)
def test_no_fact_accepts_another_shape(path, value) -> None:
    assert pre_publication(listing(facts_edited(put(*path, value=value)))) == (
        "evidence-facts-malformed",
    )


def test_a_lock_other_than_the_keepers_is_not_a_form() -> None:
    changed = facts_edited(put("lock", "name", value="evidence.lock"))
    assert pre_publication(listing(changed)) == ("evidence-facts-malformed",)


def resealed(edit, **header) -> dict[str, bytes]:
    """Facts changed and the manifest rebuilt to match, so that only what the facts
    and the rest of the set say about each other can be at fault."""
    changed = facts_document()
    edit(changed)
    core = core_files(**{S.FACTS_NAME: canonical_bytes(changed)})
    return sealed(core, manifest=manifest_bytes(core, **header))


@pytest.mark.parametrize(
    ("edit", "header", "code"),
    [
        (put("host", "nodename", value="other-host"), {}, "evidence-host"),
        (put("attempt_id", value="b" * 32), {"attempt_id": "b" * 32}, "evidence-set-name"),
        (put("activation_id", value="rp11-act-20270101T110000Z-89abcdef"),
         {"activation_id": "rp11-act-20270101T110000Z-89abcdef"}, "evidence-set-name"),
    ],
    ids=["host", "attempt", "activation"],
)
def test_retained_facts_that_name_another_host_attempt_or_activation_refuse(
    edit, header, code
) -> None:
    problems = pre_publication(listing(resealed(edit, **header)))
    assert code in problems
    assert problems != ("evidence-manifest-mismatch",)
    # Left unrebuilt, the manifest stays bound to the original attempt and activation.
    stale = facts_edited(edit)
    if header:
        assert pre_publication(listing(stale)) == ("evidence-manifest-mismatch",)


def test_a_restart_since_the_set_was_made_refuses_when_the_current_boot_is_expected() -> None:
    rebooted = dataclasses.replace(HOST, boot_id_sha256="3" * 64)
    assert "evidence-host" in retained(host=rebooted)
    assert "evidence-host" in pre_publication(host=rebooted)


# --- the unchanged activation judgement runs from the retained bytes -------------------------


def test_a_marker_that_names_other_evidence_refuses_through_the_activation_judgement() -> None:
    changed = json.loads(MARKER)
    changed["confirmed"][0]["evidence_sha256"] = "0" * 64
    core = core_files(**{S.MARKER_FILE: canonical_bytes(changed)})
    problems = retained(listing(sealed(core)), marker=core[S.MARKER_FILE])
    assert problems[:2] == ("evidence-activation", "activation-marker-evidence-mismatch:TM-7")


def test_an_expired_candidate_refuses_at_both_judgements() -> None:
    for late in (EXPIRES, EXPIRES + timedelta(days=1)):
        assert "activation-candidate-expired" in retained(now=late)
        assert "activation-candidate-expired" in pre_publication(now=late)
    assert retained(now=APPROVAL_EXPIRES - TICK) == ()


def test_the_keeper_candidate_and_marker_must_be_the_retained_ones() -> None:
    assert retained(candidate=None) == ("evidence-candidate-missing",)
    assert retained(marker=None) == ("evidence-marker-missing",)
    assert retained(candidate=CANDIDATE + b" ") == ("evidence-candidate-mismatch",)
    assert retained(marker=MARKER + b" ") == ("evidence-marker-mismatch",)
    assert retained(marker=bytearray(MARKER)) == ("evidence-marker-mismatch",)
    assert retained(candidate=CANDIDATE.decode()) == ("evidence-candidate-mismatch",)


@pytest.mark.parametrize(
    "changes",
    [{"host": None}, {"actors": None}, {"now": None}, {"now": NOW.replace(tzinfo=None)},
     {"host": "synthetic-host"}],
)
def test_a_malformed_request_refuses(changes) -> None:
    assert retained(**changes) == ("evidence-request",)


# --- authority: exact allowlists --------------------------------------------------------------


def test_each_act_needs_its_exact_pair_with_the_one_selected_role() -> None:
    assert (S.ATTESTOR_ROLE, S.CONFIRMER_ROLE, S.OWNER_ROLE) == (
        "rp11-host-attestor", "rp11-confirmation-observer", P.ATTENDING_OWNER,
    )
    assert len({S.ATTESTOR_ROLE, S.CONFIRMER_ROLE, S.OWNER_ROLE}) == 3


@pytest.mark.parametrize(
    "field", ["attestors", "confirmers", "owners"],
)
@pytest.mark.parametrize(
    "bad",
    [
        frozenset(), None, set(), [("a", "r")], frozenset({"ab"}), frozenset({("a",)}),
        frozenset({("a", "b", "c")}), frozenset({("", "r")}), frozenset({(None, "r")}),
        frozenset({("*", "r")}), frozenset({("Name*", "r")}), frozenset({("Name?", "r")}),
        frozenset({(" Name", "r")}), frozenset({("Name\n", "r")}),
    ],
)
def test_an_allowlist_that_is_not_explicit_is_refused(field, bad) -> None:
    values = {"attestors": ACTORS.attestors, "confirmers": ACTORS.confirmers,
              "owners": ACTORS.owners, field: bad}
    with pytest.raises(S.PolicyRefused):
        S.ActorAllowlists(**values)


@pytest.mark.parametrize(
    "field", ["attestors", "confirmers", "owners"],
)
def test_a_pair_with_the_wrong_role_or_a_wildcard_role_is_refused(field) -> None:
    current = getattr(ACTORS, field)
    for role in ("*", "", "RP11-HOST-ATTESTOR", "rp11-host-attestor ", "other-role"):
        wrong = frozenset({("Synthetic Person", role)})
        if role == dict(current).get("Synthetic Person"):
            continue
        values = {"attestors": ACTORS.attestors, "confirmers": ACTORS.confirmers,
                  "owners": ACTORS.owners, field: wrong}
        wanted = {"attestors": S.ATTESTOR_ROLE, "confirmers": S.CONFIRMER_ROLE,
                  "owners": S.OWNER_ROLE}[field]
        if role == wanted:
            S.ActorAllowlists(**values)
        else:
            with pytest.raises(S.PolicyRefused):
                S.ActorAllowlists(**values)


def test_the_allowlists_have_no_default_and_no_chosen_identity() -> None:
    for field in dataclasses.fields(S.ActorAllowlists):
        assert field.default is dataclasses.MISSING
    with pytest.raises(TypeError):
        S.ActorAllowlists()
    source = MODULE.read_text(encoding="utf-8")
    assert "Synthetic" not in source and "Peter" not in source and "Duscha" not in source


class _Str(str):
    def __eq__(self, other):
        return True

    __hash__ = str.__hash__


def test_a_str_subclass_is_not_an_identity() -> None:
    with pytest.raises(S.PolicyRefused):
        S.ActorAllowlists(
            attestors=frozenset({(_Str("x"), S.ATTESTOR_ROLE)}), confirmers=ACTORS.confirmers,
            owners=ACTORS.owners,
        )


@pytest.mark.parametrize(
    "lists",
    [
        {"attestors": frozenset({("Synthetic attestor", S.ATTESTOR_ROLE)})},
        {"attestors": frozenset({("Synthetic", S.ATTESTOR_ROLE)})},
        {"attestors": frozenset({("Synthetic Attestor Two", S.ATTESTOR_ROLE)})},
        {"attestors": frozenset({("SYNTHETIC ATTESTOR", S.ATTESTOR_ROLE)})},
    ],
    ids=["case-fold", "prefix", "longer", "upper"],
)
def test_an_attestor_that_is_not_exactly_listed_is_unauthorized(lists) -> None:
    other = dataclasses.replace(ACTORS, **lists)
    assert pre_publication(actors=other) == ("attestor-unauthorized",)
    assert retained(actors=other) == ("attestor-unauthorized",)


def test_a_confirmer_or_owner_that_is_not_exactly_listed_is_unauthorized() -> None:
    other = dataclasses.replace(
        ACTORS, confirmers=frozenset({("Synthetic confirmer", S.CONFIRMER_ROLE)})
    )
    assert retained(actors=other) == ("confirmer-unauthorized",)
    other = dataclasses.replace(ACTORS, owners=frozenset({("Another Owner", S.OWNER_ROLE)}))
    assert retained(actors=other) == ("owner-approval-owner-unauthorized",)


def test_each_act_is_checked_against_its_own_list() -> None:
    swapped = S.ActorAllowlists(
        attestors=frozenset({(CONFIRMER.identity, S.ATTESTOR_ROLE)}),
        confirmers=frozenset({(ATTESTOR.identity, S.CONFIRMER_ROLE)}),
        owners=ACTORS.owners,
    )
    assert retained(actors=swapped) == ("attestor-unauthorized", "confirmer-unauthorized")


def test_one_identity_may_hold_every_role_and_no_two_person_rule_exists() -> None:
    both = H.Attestor(identity="Synthetic Person", role=S.ATTESTOR_ROLE)
    person = "Synthetic Person"
    actors = S.ActorAllowlists(
        attestors=frozenset({(person, S.ATTESTOR_ROLE)}),
        confirmers=frozenset({(person, S.CONFIRMER_ROLE)}),
        owners=frozenset({(person, S.OWNER_ROLE)}),
    )
    assert both.identity == person
    changed = facts_document()
    changed["attestor"]["identity"] = person
    changed["confirmer"]["identity"] = person
    changed["lock"] = facts_document()["lock"]
    attest = json.loads(PRE_ISSUE)
    attest["attestor"]["identity"] = person
    pre_issue = canonical_bytes(attest)
    marked = json.loads(MARKER)
    marked["attestor"]["identity"] = person
    marked["pre_issue_sha256"] = sha(pre_issue)
    marker = canonical_bytes(marked)
    core = core_files(**{
        S.FACTS_NAME: canonical_bytes(changed), S.PRE_ISSUE_NAME: pre_issue,
        S.MARKER_FILE: marker,
    })
    files = listing(sealed(core, edit=lambda d: d["owner"].update(identity=person)))
    assert retained(files, marker=marker, actors=actors) == ()


# --- authority: mutation is uid 0 only, and is not approval ----------------------------------


@pytest.mark.parametrize("operation", S.MUTATING_OPERATIONS)
def test_every_mutating_act_is_effective_uid_zero_only(operation) -> None:
    assert S.mutation_authority_problems(operation, effective_uid=0) == ()
    for uid in (1, 978, 992, 1000, 65534, -1, 2**32):
        assert S.mutation_authority_problems(operation, effective_uid=uid) == (
            "writer-unauthorized",
        ), uid
    for uid in (False, 0.0, "0", None, b"0", True):
        assert S.mutation_authority_problems(operation, effective_uid=uid) == (
            "writer-unauthorized",
        ), uid


@pytest.mark.parametrize("operation", ["read", "start", "", None, "Issue", "issue ", 0, "approve"])
def test_an_unknown_act_is_not_an_authorized_one(operation) -> None:
    assert S.mutation_authority_problems(operation, effective_uid=0) == ("authority-operation",)


def test_the_acts_that_change_storage_are_all_named_and_reading_is_not_one() -> None:
    assert set(S.MUTATING_OPERATIONS) == {
        "filesystem-mutation", "issue", "revocation", "reconciliation", "manual-recovery",
        "disposal",
    }
    assert S.WRITER_UID == 0


def test_uid_zero_alone_is_not_the_owners_approval() -> None:
    assert S.mutation_authority_problems("issue", effective_uid=0) == ()
    # The approval is a separate required file, bound and judged on its own.
    files = sealed()
    del files[S.APPROVAL_NAME]
    assert pre_publication(listing(files)) == (f"evidence-set-missing:{S.APPROVAL_NAME}",)
    assert "approval" not in inspect.signature(S.mutation_authority_problems).parameters
    assert pre_publication(listing(files), effective_uid=0) == (
        f"evidence-set-missing:{S.APPROVAL_NAME}",
    )


class _Uid(int):
    pass


JUDGEMENTS = [pre_publication, retained]


@pytest.mark.parametrize("judge", JUDGEMENTS)
@pytest.mark.parametrize(
    "uid",
    [1, 978, 992, 1000, 65534, -1, 2**32, False, True, 0.0, "0", b"0", None, _Uid(0), [0]],
)
def test_neither_judgement_passes_for_any_other_effective_uid(judge, uid) -> None:
    assert judge(effective_uid=0) == ()
    assert judge(effective_uid=uid) == ("writer-unauthorized",)
    # Nothing else is judged for it, whatever else is wrong.
    assert judge(None, effective_uid=uid, now=None, host=None) == ("writer-unauthorized",)


@pytest.mark.parametrize(
    "function", [S.pre_publication_problems, S.retained_activation_problems]
)
def test_the_effective_uid_is_required_by_both_judgements(function) -> None:
    parameter = inspect.signature(function).parameters["effective_uid"]
    assert parameter.default is inspect.Parameter.empty
    assert parameter.kind is inspect.Parameter.KEYWORD_ONLY
    values = {
        "directory_name": NAME, "candidate": CANDIDATE, "marker": MARKER, "host": HOST,
        "actors": ACTORS, "now": PUBLISH_AT,
    }
    if function is S.pre_publication_problems:
        values |= {"lock": LOCK, "mounts": MOUNTS}
    with pytest.raises(TypeError, match="effective_uid"):
        function(listing(sealed()), **values)


@pytest.mark.parametrize(
    ("judge", "operation"), [(pre_publication, "issue"), (retained, "reconciliation")]
)
def test_each_judgement_applies_the_authority_rule_for_its_own_act(
    judge, operation, monkeypatch
) -> None:
    asked: list[tuple[str, object]] = []

    def rule(name: str, *, effective_uid: int) -> tuple[str, ...]:
        asked.append((name, effective_uid))
        return ("synthetic-refusal",)

    monkeypatch.setattr(S, "mutation_authority_problems", rule)
    assert judge(effective_uid=7) == ("synthetic-refusal",)
    assert asked == [(operation, 7)]
    assert operation in S.MUTATING_OPERATIONS


# --- the existing 30-second window, before publication only -----------------------------------


def test_the_window_is_the_publishers_own_bound() -> None:
    assert S.MAX_OBSERVATION_TO_PUBLICATION == W.MAX_OBSERVATION_TO_PUBLICATION
    assert S.MAX_OBSERVATION_TO_PUBLICATION == timedelta(seconds=30)
    assert M._instant(json.loads(MARKER)["observed_to_utc"]) == OBSERVED_AT
    parameters = inspect.signature(S.pre_publication_problems).parameters
    assert not {"deadline", "window", "max_age", "observed_to"} & set(parameters)


def test_publication_is_judged_up_to_the_boundary_and_refused_after_it() -> None:
    for inside in (PUBLISH_AT, WINDOW_ENDS - TICK, WINDOW_ENDS):
        assert pre_publication(now=inside) == (), inside
    for late in (
        WINDOW_ENDS + TICK, WINDOW_ENDS + timedelta(seconds=1), JUDGED_AT,
        APPROVAL_EXPIRES - TICK,
    ):
        assert pre_publication(now=late) == ("evidence-publication-deadline",), late


def test_a_later_approval_does_not_restart_or_extend_the_window() -> None:
    at_end = listing(sealed(edit=put("approved_utc", value=stamp(WINDOW_ENDS))))
    assert pre_publication(at_end, now=WINDOW_ENDS) == ()
    after = WINDOW_ENDS + TICK
    late = listing(sealed(edit=put("approved_utc", value=stamp(after))))
    assert pre_publication(late, now=after) == ("evidence-publication-deadline",)
    # Dated inside the window but after the judgement is still the future.
    assert "owner-approval-future" in pre_publication(at_end, now=PUBLISH_AT)


def test_the_window_is_reported_beside_other_problems() -> None:
    other = S.LockAcquisition(acquisition_id="d" * 32, acquired_utc=ACQUIRED)
    assert pre_publication(lock=other, now=WINDOW_ENDS + TICK) == (
        "owner-approval-other-acquisition", "evidence-publication-deadline",
    )
    late = pre_publication(now=EXPIRES)
    assert "activation-candidate-expired" in late


def test_retained_recovery_is_not_held_to_the_publication_window() -> None:
    for later in (WINDOW_ENDS + TICK, JUDGED_AT, APPROVAL_EXPIRES - TICK):
        assert retained(now=later) == (), later


# --- the owner approval -----------------------------------------------------------------------

APPROVAL_PATHS = tuple(paths(approval_document(core_files(), b"x")))


@pytest.mark.parametrize("path", APPROVAL_PATHS, ids=[".".join(p) for p in APPROVAL_PATHS])
def test_every_approval_field_is_required(path) -> None:
    assert approval_edited(remove(*path)) == ("owner-approval-malformed",)


@pytest.mark.parametrize("path", APPROVAL_PATHS, ids=[".".join(p) for p in APPROVAL_PATHS])
@pytest.mark.parametrize("value", [True, None, [], {}, 1.5, "", "x", -1, 0])
def test_no_approval_field_accepts_a_boolean_or_another_shape(path, value) -> None:
    problems = approval_edited(put(*path, value=value))
    assert problems and all(p.startswith("owner-approval-") for p in problems), problems


@pytest.mark.parametrize(
    ("path", "value", "code"),
    [
        (("activation_id",), "rp11-act-20270101T110000Z-89abcdef", "owner-approval-activation"),
        (("attempt_id",), "b" * 32, "owner-approval-attempt"),
        (("attempt_started_utc",), stamp(STARTED + TICK), "owner-approval-attempt"),
        (("candidate_sha256",), "0" * 64, "owner-approval-candidate"),
        (("candidate_size",), len(CANDIDATE) + 1, "owner-approval-candidate"),
        (("marker_sha256",), "0" * 64, "owner-approval-marker"),
        (("marker_size",), len(MARKER) + 1, "owner-approval-marker"),
        (("core_manifest_sha256",), "0" * 64, "owner-approval-core-manifest"),
        (("core_manifest_size",), 1, "owner-approval-core-manifest"),
        (("owner", "identity"), "Another Owner", "owner-approval-owner-unauthorized"),
        (("owner", "role"), "attending-owner-2", "owner-approval-owner-unauthorized"),
        (("owner", "role"), S.ATTESTOR_ROLE, "owner-approval-owner-unauthorized"),
        (("lock", "acquisition_id"), "d" * 32, "owner-approval-lock"),
        (("lock", "acquired_utc"), stamp(ACQUIRED + TICK), "owner-approval-lock"),
    ],
)
def test_each_approval_binding_must_match_exactly(path, value, code) -> None:
    assert code in approval_edited(put(*path, value=value))


@pytest.mark.parametrize("value", ["publish-another-marker", "publish-this-marker ", "PUBLISH-THIS-MARKER", "*"])
def test_the_approval_grants_one_scope_only(value) -> None:
    assert approval_edited(put("scope", value=value)) == ("owner-approval-malformed",)


def test_the_approval_schema_is_exact() -> None:
    assert approval_edited(put("schema", value="rp11-activation-owner-approval/2")) == (
        "owner-approval-malformed",
    )


def test_a_missing_approval_refuses_and_the_marker_alone_is_not_one() -> None:
    files = sealed()
    del files[S.APPROVAL_NAME]
    assert pre_publication(listing(files)) == (f"evidence-set-missing:{S.APPROVAL_NAME}",)
    # Nor does any other file of the set stand in for it.
    files[S.APPROVAL_NAME] = files[S.MARKER_FILE]
    assert pre_publication(listing(files)) == ("owner-approval-malformed",)


def test_an_approval_of_another_set_changed_bytes_or_another_manifest_refuses() -> None:
    other_core = core_files(**{S.ACCEPTANCE_NAME: RESIDUAL.acceptance})
    base = sealed()
    # Approval of an earlier manifest, set re-sealed with new core bytes.
    core = core_files(**{S.PRE_ISSUE_NAME: PRE_ISSUE})
    assert core == other_core
    stale = sealed(core, manifest=manifest_bytes(core), approval=base[S.APPROVAL_NAME])
    assert pre_publication(listing(stale)) == ()
    changed = base[S.APPROVAL_NAME].replace(b"Synthetic Owner", b"Synthetic Owneq")
    assert "owner-approval-owner-unauthorized" in pre_publication(
        listing({**base, S.APPROVAL_NAME: changed})
    )


# --- the approval's time, and "under this lock" -----------------------------------------------


def test_an_approval_before_the_confirmation_is_refused_and_at_it_is_not() -> None:
    attested = M._instant(json.loads(MARKER)["attested_utc"])
    assert attested == OBSERVED_AT
    assert approval_edited(put("approved_utc", value=stamp(attested))) == ()
    for earlier in (attested - TICK, READ_AT, ACQUIRED + TICK):
        assert "owner-approval-before-confirmation" in approval_edited(
            put("approved_utc", value=stamp(earlier))
        ), earlier


def test_an_approval_before_this_lock_acquisition_is_refused() -> None:
    for earlier in (ACQUIRED - TICK, ACQUIRED - timedelta(days=1), STARTED):
        assert "owner-approval-before-lock" in approval_edited(
            put("approved_utc", value=stamp(earlier))
        ), earlier


def test_an_approval_of_another_acquisition_is_refused_whatever_it_says() -> None:
    other = S.LockAcquisition(acquisition_id="d" * 32, acquired_utc=ACQUIRED)
    assert pre_publication(lock=other) == ("owner-approval-other-acquisition",)
    later = S.LockAcquisition(acquisition_id=LOCK.acquisition_id, acquired_utc=ACQUIRED + TICK)
    assert pre_publication(lock=later) == ("owner-approval-other-acquisition",)
    # Retained, it is judged from its own bytes, which bind the lock they name.
    assert retained() == ()


@pytest.mark.parametrize(
    "lock",
    [None, True, ("c" * 32, ACQUIRED), S.LockAcquisition(acquisition_id="c" * 32, acquired_utc=None),
     S.LockAcquisition(acquisition_id="C" * 32, acquired_utc=ACQUIRED),
     S.LockAcquisition(acquisition_id="c" * 32, acquired_utc=ACQUIRED.replace(tzinfo=None)),
     S.LockAcquisition(acquisition_id=None, acquired_utc=ACQUIRED)],
)
def test_a_malformed_live_acquisition_refuses(lock) -> None:
    assert pre_publication(lock=lock) == ("evidence-request",)


def test_a_changed_live_mount_table_refuses() -> None:
    other = tuple(dataclasses.replace(m, mount_id=m.mount_id + 1) for m in MOUNTS)
    problems = pre_publication(mounts=other)
    assert "evidence-mount-table-changed" in problems
    assert pre_publication(mounts=None) == ("evidence-request",)
    assert pre_publication(mounts=()) == ("evidence-request",)
    assert pre_publication(mounts=list(MOUNTS)) == ("evidence-request",)


def test_the_approval_is_unexpired_and_within_the_candidate_lifetime() -> None:
    candidate_expires = M._second(json.loads(CANDIDATE)["expires_utc"])
    assert candidate_expires == EXPIRES
    for expiry in (EXPIRES, EXPIRES - TICK):
        edit = put("expires_utc", value=stamp(expiry))
        assert approval_edited(edit) == ()
    assert "owner-approval-lifetime" in approval_edited(
        put("expires_utc", value=stamp(EXPIRES + TICK))
    )
    # Unexpired at the judgement, and expired by it.
    short = listing(sealed(edit=put("expires_utc", value=stamp(PUBLISH_AT))))
    assert pre_publication(short, now=PUBLISH_AT - TICK) == ()
    for late in (PUBLISH_AT, PUBLISH_AT + TICK):
        assert pre_publication(short, now=late) == ("owner-approval-expired",), late
    assert retained(now=APPROVAL_EXPIRES - TICK) == ()
    for late in (APPROVAL_EXPIRES, APPROVAL_EXPIRES + TICK):
        assert "owner-approval-expired" in retained(now=late), late
    for window in (APPROVED_AT, APPROVED_AT - TICK):
        assert "owner-approval-window" in approval_edited(
            put("expires_utc", value=stamp(window))
        ), window


def test_an_approval_dated_after_the_judgement_is_refused() -> None:
    assert "owner-approval-future" in approval_edited(
        put("approved_utc", value=stamp(PUBLISH_AT + TICK))
    )
    assert approval_edited(put("approved_utc", value=stamp(PUBLISH_AT))) == ()


def test_an_approval_is_not_reused_by_another_attempt_or_a_retry() -> None:
    base = sealed()
    # Another lock acquisition, the set resealed and the first approval carried over:
    # the approval names the first manifest and the first acquisition.
    other = resealed(put("lock", "acquisition_id", value="d" * 32))
    problems = pre_publication(listing({**other, S.APPROVAL_NAME: base[S.APPROVAL_NAME]}))
    assert problems == (
        "owner-approval-core-manifest", "owner-approval-lock", "owner-approval-other-acquisition",
    )
    # A retry is a new attempt with a new set name and manifest. It is refused by the
    # unchanged activation judgement, which binds the marker to the first attempt,
    # and the first approval names neither the set nor its manifest.
    retry = "b" * 32
    again = resealed(put("attempt_id", value=retry), attempt_id=retry)
    problems = pre_publication(listing({**again, S.APPROVAL_NAME: base[S.APPROVAL_NAME]}))
    assert "evidence-set-name" in problems and "evidence-activation" in problems
    assert pre_publication(
        listing({**again, S.APPROVAL_NAME: base[S.APPROVAL_NAME]}), directory_name=NAME
    )


def test_the_approval_is_not_evidence_that_publication_happened() -> None:
    assert retained(marker=None) == ("evidence-marker-missing",)
    approval = json.loads(sealed()[S.APPROVAL_NAME])
    assert approval["scope"] == "publish-this-marker"
    assert not {"published", "published_utc", "host_claim", "activated"} & set(approval)


# --- retention and disposal --------------------------------------------------------------------

REVOKED = EXPIRES + timedelta(days=3)


def test_retention_runs_from_the_later_of_expiry_and_revocation() -> None:
    assert S.MIN_RETENTION == timedelta(days=90)
    assert S.retention_ends(EXPIRES, None) == EXPIRES + timedelta(days=90)
    assert S.retention_ends(EXPIRES, REVOKED) == REVOKED + timedelta(days=90)
    # A revocation before expiry does not shorten it.
    early = EXPIRES - timedelta(minutes=5)
    assert S.retention_ends(EXPIRES, early) == EXPIRES + timedelta(days=90)


@pytest.mark.parametrize(
    "bad",
    [(None, None), (EXPIRES.replace(tzinfo=None), None), (EXPIRES, "x"),
     (EXPIRES, REVOKED.replace(tzinfo=None)), (datetime.max.replace(tzinfo=timezone.utc), None),
     (EXPIRES, timezone)],
)
def test_a_malformed_retention_instant_is_refused(bad) -> None:
    with pytest.raises(S.PolicyRefused):
        S.retention_ends(*bad)


def disposal(**changes) -> tuple[str, ...]:
    values = {
        "candidate_expires_utc": EXPIRES, "revoked_utc": None, "hold": S.NO_HOLD,
        "effective_uid": 0, "now": EXPIRES + timedelta(days=400), **changes,
    }
    return S.disposal_problems(**values)


def test_disposal_is_never_permitted_because_no_procedure_exists() -> None:
    # Everything else in order, and still refused.
    assert disposal() == S.DISPOSAL_UNDEFINED
    assert S.DISPOSAL_UNDEFINED == ("evidence-disposal-procedure-undefined",)
    assert not hasattr(S, "dispose") and not hasattr(S, "delete")


def test_disposal_waits_ninety_days_after_the_later_instant() -> None:
    ends = EXPIRES + timedelta(days=90)
    assert disposal(now=ends) == S.DISPOSAL_UNDEFINED
    assert disposal(now=ends - TICK) == ("evidence-retention-active", *S.DISPOSAL_UNDEFINED)
    assert disposal(now=EXPIRES) == ("evidence-retention-active", *S.DISPOSAL_UNDEFINED)
    revoked_ends = REVOKED + timedelta(days=90)
    assert disposal(revoked_utc=REVOKED, now=revoked_ends - TICK) == (
        "evidence-retention-active", *S.DISPOSAL_UNDEFINED,
    )
    assert disposal(revoked_utc=REVOKED, now=revoked_ends) == S.DISPOSAL_UNDEFINED


@pytest.mark.parametrize("hold", [S.HOLD_MANUAL_RECOVERY, S.HOLD_INCIDENT])
def test_a_hold_forbids_disposal_however_old_the_set(hold) -> None:
    assert disposal(hold=hold) == (f"evidence-hold:{hold}", *S.DISPOSAL_UNDEFINED)
    assert disposal(hold=hold, now=EXPIRES + timedelta(days=36500)) == (
        f"evidence-hold:{hold}", *S.DISPOSAL_UNDEFINED,
    )


@pytest.mark.parametrize("hold", [None, "", "None", "NONE", "released", "incident ", 0, False])
def test_an_unknown_hold_is_a_hold(hold) -> None:
    assert "evidence-hold-unknown" in disposal(hold=hold)


def test_disposal_is_also_uid_zero_only_and_requires_stated_inputs() -> None:
    assert disposal(effective_uid=1000) == ("writer-unauthorized", *S.DISPOSAL_UNDEFINED)
    assert "evidence-disposal-request" in disposal(now=None)
    assert "evidence-disposal-request" in disposal(candidate_expires_utc=None)
    for field in ("candidate_expires_utc", "revoked_utc", "hold", "effective_uid", "now"):
        assert inspect.signature(S.disposal_problems).parameters[field].default is (
            inspect.Parameter.empty
        )


def test_the_set_is_one_logical_unit_for_retention() -> None:
    # Candidate, marker, core evidence and approval are all inside the one set
    # that retention and holds are stated for; there is no per-file retention.
    assert {S.CANDIDATE_FILE, S.MARKER_FILE, S.APPROVAL_NAME, S.MANIFEST_NAME} <= set(S.SET_FILES)
    assert "retention" not in " ".join(inspect.signature(S.disposal_problems).parameters) \
        or "file" not in " ".join(inspect.signature(S.disposal_problems).parameters)


# --- selected, observed and authored are different things -------------------------------------


def test_the_contract_states_what_is_selected_what_is_observed_and_what_is_authored() -> None:
    text = " ".join((S.__doc__ or "").split())
    for phrase in (
        "Selected future policy", "Observed state", "Authorship",
        "none. No constant here says that any host has anything",
        "not authenticated",
        "uid 0 is not approval",
        "grants only permission to publish that exact marker",
        "It does not show that publication occurred or that any host claim is true",
        "no two-person rule exists",
        "No deletion exists",
        "The unwired publisher has none of the owner or evidence steps",
    ):
        assert phrase.lower() in text.lower(), phrase


def test_the_module_chooses_no_person_and_names_no_real_identity() -> None:
    source = MODULE.read_text(encoding="utf-8")
    assert "pduscha" not in source.lower() and "duscha" not in source.lower()


# --- containment ------------------------------------------------------------------------------


def test_the_module_is_pure_builds_no_record_and_has_only_one_unwired_importer() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module or "." for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imports == {
        "__future__", "hashlib", "dataclasses", "datetime", "types", "typing",
        "application.rp11.canonical", ".", "rp11_host_attestation_contract",
        "rp11_issuance_policy",
    }
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    forbidden = {
        "open", "exec", "eval", "__import__", "environ", "getenv", "utcnow", "today", "now_utc",
        "run_pass_a", "HOST_UNATTESTED", "write", "rename", "unlink", "remove", "mkdir", "flock",
        "fsync", "chmod", "chown", "geteuid", "getuid", "subprocess", "os", "fcntl", "shutil",
        "accept_residuals", "collect_residual_evidence", "publish_activation_marker",
        "reconcile_activation_marker", "time", "sleep",
    }
    assert not (names | attributes) & forbidden
    assert "now" not in attributes
    public = [
        n.name for n in tree.body
        if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")
    ]
    assert public == [
        "mutation_authority_problems", "publication_policy_values", "set_name",
        "set_identity", "pre_publication_problems", "retained_activation_problems",
        "retention_ends", "disposal_problems",
    ]
    # Only these absolute paths, as data: the keeper's own and the new sibling.
    constants = [
        n.value for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.startswith("/")
        and "\n" not in n.value
    ]
    assert constants == [S.EVIDENCE_ROOT]
    for relative in ("infra", "tools", "application", "adapters", "domain", "ext", "models",
                     "helpers", "connectors", "main.py", "config.py"):
        target = ROOT / relative
        for path in [target] if target.is_file() else target.rglob("*.py"):
            # Its importers are the evidence root observer
            # (``test_rp11_evidence_root.py``), the evidence set observer, which
            # nothing imports (``test_rp11_evidence_set.py``), and the evidence set
            # writer, which nothing imports (``test_rp11_evidence_set_writer.py``), and
            # the held-lock orchestrator, which nothing imports
            # (``test_rp11_evidence_publication.py``).
            importers = (
                ROOT / "tools/rp11_evidence_root.py", ROOT / "tools/rp11_evidence_set.py",
                ROOT / "tools/rp11_evidence_set_writer.py",
                ROOT / "tools/rp11_evidence_publication.py",
            )
            if path in (MODULE, *importers) or "__pycache__" in path.parts:
                continue
            assert not [
                node for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                if isinstance(node, (ast.Import, ast.ImportFrom))
                and "rp11_marker_storage_policy" in ast.dump(node)
            ], path


def test_no_argument_states_a_result_and_none_has_a_default() -> None:
    for function in (
        S.pre_publication_problems, S.retained_activation_problems, S.disposal_problems,
        S.mutation_authority_problems,
    ):
        for parameter in inspect.signature(function).parameters.values():
            assert parameter.default is inspect.Parameter.empty, (function, parameter)
    for cls in (S.LockAcquisition, S.EvidenceFile):
        for field in dataclasses.fields(cls):
            assert field.default is dataclasses.MISSING


def test_current_startup_and_the_approval_adapter_are_unchanged_and_nothing_is_wired() -> None:
    assert F.CURRENT_APPROVAL_NAME == P.CURRENT_NAME == "current-approval.json"
    assert M.CANDIDATE_STATE == "candidate"
    assert P.HOST_UNATTESTED == ("mount-residual-host-unattested",)
    assert W.MAX_OBSERVATION_TO_PUBLICATION == timedelta(seconds=30)
    for reviewed in (W, M):
        tree = ast.parse(inspect.getsource(reviewed))
        assert not [
            n for n in ast.walk(tree)
            if isinstance(n, (ast.Import, ast.ImportFrom)) and "storage_policy" in ast.dump(n)
        ]
    assert hashlib.sha256((ROOT / R.TRUST_MODEL_PATH).read_bytes()).hexdigest() == (
        R.TRUST_MODEL_SHA256
    )
