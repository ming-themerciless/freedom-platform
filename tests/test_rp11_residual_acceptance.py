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
#: The digest of version 4 as it was pinned until 2026-12-04 (Codex R1, evidence set).
VERSION_4_SHA256 = "1cd5191fbbd0c129ac671f74e9ea7b6fa16fa20464f339a92ed7160cf0757ad3"
#: The digest of version 5 as it was pinned until 2026-12-05 (evidence set content load).
VERSION_5_SHA256 = "458cf93e3fe6b1ae08d7fa4196aefc4b1605dd36b25ec335f5d68ade600c7be1"
#: The digest of version 6 as it was pinned until 2026-12-05 (pre-publication set review).
VERSION_6_SHA256 = "ff39e8a25d0266302f7df86c414ace15063a9c6a13417f335a0176c4121df2b0"
#: The digest of version 7 as it was pinned until 2026-12-06 (retained set review).
VERSION_7_SHA256 = "98491f3bbdfb5d306a5753c4a83c0024f3e770e198642d1b5cc30712fc4ea2e2"
#: The digest of version 8 as it was pinned until 2026-12-06 (evidence set writer).
VERSION_8_SHA256 = "ac1cfe62522e61a38ececc2ba51158379a68d972c6c3f594e0e1f84b6a790d7c"
#: The digest of version 9 as it was pinned until 2026-12-07 (held-lock orchestrator).
VERSION_9_SHA256 = "14a92ca8c2623d9523f7e3ffe91c2f854dfd411d7d974109a0035a44b11cb63e"
#: The digest pinned now, version 10.
VERSION_10_SHA256 = "44fc5ea476e8999a51aa8367aa32a782542d394b718387648bc815592e724ac2"
#: Version 10 as first drafted in the working tree (its §2 said the orchestrator had run
#: only against fakes, though its tests also use temporary synthetic trees). Never
#: accepted, and no longer the pin.
VERSION_10_DRAFT_SHA256 = "b1f0bbae23215d197d198f930b2c62876e4d84a2c9f881134361994def5b96a3"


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


@pytest.mark.parametrize(
    ("version", "digest"),
    [
        ("1", "d3c5890dca59fb5f0147da6f98d793af1d813c2f935044c9499198c0f346aa95"),
        ("2", "fdbdf5c7d97ba0b435b6c2d2b22ff4ae246846ba2cc5a64410bd940f7445b59a"),
        ("3", "dc914c1b3033d9ebb04148be28a00d771647c4447a0af6c6eb315be0ce8f823d"),
        # Version 4 before Codex R1: no ACL rule for the root or a set directory.
        ("4", "50ece9d0b7fa04759f64cae53ddd0ad8854b7a2b24f831fd3519cd35f8b3140c"),
        # Version 4 as pinned until 2026-12-04: it said no observer or judge covers a
        # set directory or file, which the evidence set observer made untrue.
        ("4", VERSION_4_SHA256),
        # Neither the label nor the digest alone is enough.
        ("5", VERSION_4_SHA256),
        ("4", VERSION_5_SHA256),
        # Version 5 as pinned until 2026-12-05: it said no loader exists, which the
        # evidence set content load made untrue.
        ("5", VERSION_5_SHA256),
        ("6", VERSION_5_SHA256),
        ("5", VERSION_6_SHA256),
        # Version 6 as pinned until 2026-12-05: it said the content load has no
        # caller, which the pre-publication set review made untrue.
        ("6", VERSION_6_SHA256),
        ("7", VERSION_6_SHA256),
        ("6", VERSION_7_SHA256),
        # Version 7 as pinned until 2026-12-06: it said the pre-publication review
        # is the content load's only caller, which the retained review made untrue.
        ("7", VERSION_7_SHA256),
        ("8", VERSION_7_SHA256),
        ("7", VERSION_8_SHA256),
        # Version 8 as pinned until 2026-12-06: it said no writer exists, which the
        # unwired evidence set writer precursor made untrue.
        ("8", VERSION_8_SHA256),
        ("9", VERSION_8_SHA256),
        ("8", VERSION_9_SHA256),
        # Version 9 as first drafted (Codex R2 documentation-integrity finding): its
        # version paragraph called every TM-8 assumption byte-identical to version 8.
        # Never accepted, and no longer the pin.
        ("9", "a85a048e7f5b8aa6a030fd25bf8dfcfec94269609bc850778763b113f1746ef9"),
        # Version 9 as pinned until 2026-12-07: it said the pre-publication review and the
        # writer have no caller, which the held-lock orchestrator made untrue.
        ("9", VERSION_9_SHA256),
        ("10", VERSION_9_SHA256),
        ("9", VERSION_10_SHA256),
        # Version 10 as first drafted: never accepted, and no longer the pin.
        ("10", VERSION_10_DRAFT_SHA256),
    ],
)
def test_an_acceptance_under_a_superseded_record_is_refused(version, digest) -> None:
    evidence = accept()
    document = json.loads(evidence.acceptance)
    document.update(
        trust_model_version=f"rp11-mount-residual-trust-model/{version}",
        trust_model_sha256=digest,
    )
    assert problems(restated(evidence, canonical(document))) == ("mount-residual-trust-model",)


def test_the_pin_is_version_10() -> None:
    assert R.TRUST_MODEL_VERSION == "rp11-mount-residual-trust-model/10"
    assert R.TRUST_MODEL_SHA256 == VERSION_10_SHA256
    for superseded in (
        "dc914c1b3033d9ebb04148be28a00d771647c4447a0af6c6eb315be0ce8f823d",
        "50ece9d0b7fa04759f64cae53ddd0ad8854b7a2b24f831fd3519cd35f8b3140c",
        VERSION_4_SHA256,
        VERSION_5_SHA256,
        VERSION_6_SHA256,
        VERSION_7_SHA256,
        VERSION_8_SHA256,
        VERSION_9_SHA256,
        VERSION_10_DRAFT_SHA256,
    ):
        assert R.TRUST_MODEL_SHA256 != superseded


#: Every difference between version 10 and version 9: ``(version 10, version 9)``.
VERSION_10_EDITS = (
    (
        '**Record version:** `rp11-mount-residual-trust-model/10` · **Drafter:** Claude,\n'
        '2026-11-30; version 4, 2026-12-03; version 5, 2026-12-04; versions 6 and 7,\n'
        '2026-12-05; versions 8 to 10, 2026-12-06 · **Direction:** owner, 2026-11-30\n',
        '**Record version:** `rp11-mount-residual-trust-model/9` · **Drafter:** Claude,\n'
        '2026-11-30; version 4, 2026-12-03; version 5, 2026-12-04; versions 6 and 7,\n'
        '2026-12-05; versions 8 and 9, 2026-12-06 · **Direction:** owner, 2026-11-30\n',
    ),
    (
        '([evidence set writer handback](rp11-evidence-set-writer-handback.md));\n'
        'version 10 changes statements of implementation state only, for the inert held-lock\n'
        'evidence publication orchestrator\n'
        '([contract](rp11-held-lock-evidence-publication-contract.md))\n',
        '([evidence set writer handback](rp11-evidence-set-writer-handback.md))\n',
    ),
    (
        '\n'
        'Version 10 follows the inert held-lock evidence publication orchestrator\n'
        '(`tools/rp11_evidence_publication.py`), which exists after version 9 was pinned and\n'
        'which that version therefore said the writer and the pre-publication review had no\n'
        'caller for. It changes only the statements of §2 that the pre-publication review and\n'
        'the writer have no caller, and adds one sentence of §2 on the orchestrator, which is\n'
        'an assumption of implementation state and is not byte-identical to version 9. TM-1\n'
        'to TM-8, the table and blind spots of §4, §5 and §6 are byte-identical to version 9.\n'
        'Only wording of implementation state changes: every protection, storage rule,\n'
        'requirement, refusal, blocker and gate is unchanged in substance. The change claims\n'
        'no host observation, no authentication of any identity or approval, no real set\n'
        'written, no history, authorship, retention or confirmation of any set, no other set,\n'
        'no held lock, no publication, no residual evidence and no gate. The pin changes and\n'
        'the pinned version 9 is refused.\n',
        "",
    ),
    (
        'publishes nothing, removes no blocker, has one caller, the inert orchestrator of\n'
        'this section, and has read no real host.**\n'
        'A retained-activation',
        'publishes nothing, removes no blocker, has no caller and has read no real host.**\n'
        'A retained-activation',
    ),
    (
        'takes no lock, removes no blocker, has one caller, the inert orchestrator of this\n'
        'section, has written no real set and has read no real host, and a completed write\n'
        "shows only that invocation's storage mechanics: not authorship, write-once history,\n"
        'retention, confirmation, any other set or any host claim.**\n'
        'An inert, unwired held-lock orchestrator in its own module\n'
        '`tools/rp11_evidence_publication.py` calls the writer and the pre-publication review\n'
        "under the keeper's one lock before it publishes a marker; **it is called by nothing,\n"
        'has run only against fakes and temporary synthetic trees, removes no blocker,\n'
        'authenticates nobody, has written and published nothing real, and a completed result\n'
        "shows only that invocation's storage and publication mechanics.** Protecting an object in this record shows nothing about it.\n",
        'takes no lock, removes no blocker, has no caller, has written no real set and has\n'
        "read no real host, and a completed write shows only that invocation's storage\n"
        'mechanics: not authorship, write-once history, retention, confirmation, any other\n'
        'set or any host claim.** Protecting an object in this record shows nothing about it.\n',
    ),
)

#: Every difference between version 9 and version 8: ``(version 9, version 8)``.
VERSION_9_EDITS = (
    (
        "**Record version:** `rp11-mount-residual-trust-model/9` · **Drafter:** Claude,\n"
        "2026-11-30; version 4, 2026-12-03; version 5, 2026-12-04; versions 6 and 7,\n"
        "2026-12-05; versions 8 and 9, 2026-12-06 · **Direction:** owner, 2026-11-30\n",
        "**Record version:** `rp11-mount-residual-trust-model/8` · **Drafter:** Claude,\n"
        "2026-11-30; version 4, 2026-12-03; version 5, 2026-12-04; versions 6 and 7,\n"
        "2026-12-05; version 8, 2026-12-06 · **Direction:** owner, 2026-11-30\n",
    ),
    (
        "([retained set review handback](rp11-evidence-set-retained-review-handback.md));\n"
        "version 9 changes statements of implementation state only, for the write-once\n"
        "evidence set writer precursor\n"
        "([evidence set writer handback](rp11-evidence-set-writer-handback.md))\n",
        "([retained set review handback](rp11-evidence-set-retained-review-handback.md))\n",
    ),
    (
        "\nVersion 9 follows the inert write-once evidence set writer precursor\n"
        "(`tools/rp11_evidence_set_writer.py`), which exists after version 8 was pinned and\n"
        "which that version therefore said did not exist. It changes only one added sentence\n"
        "of §2 and the first clause of the closing statement of TM-8 on what exists, which is\n"
        "an assumption of implementation state and is not byte-identical to version 8. TM-1\n"
        "to TM-7, the table and blind spots of §4, §5 and §6 and the rest of TM-8 are\n"
        "byte-identical to version 8. Only wording of implementation state changes: every\n"
        "protection, storage rule, requirement, refusal, blocker and gate is unchanged in\n"
        "substance. The change claims no host observation, no authentication of any\n"
        "identity or approval, no real set written, no history, authorship, retention or\n"
        "confirmation of any set, no other set, no held lock, no publication, no residual\n"
        "evidence and no gate. The pin changes and the pinned version 8 is refused.\n",
        "",
    ),
    (
        "removes no blocker, has no caller and has read no real host.**\n"
        "A write-once storage writer precursor, inert and unwired in its own module\n"
        "`tools/rp11_evidence_set_writer.py`, writes the 17 files of one selected set to a\n"
        "private staging directory and names it without replacing; **it checks no meaning of\n"
        "what it writes and may write syntactically valid but semantically invalid bytes, it\n"
        "takes no lock, removes no blocker, has no caller, has written no real set and has\n"
        "read no real host, and a completed write shows only that invocation's storage\n"
        "mechanics: not authorship, write-once history, retention, confirmation, any other\n"
        "set or any host claim.** Protecting an object in this record shows nothing about it.\n",
        "removes no blocker, has no caller and has read no real host.** Protecting an\n"
        "object in this record shows nothing about it.\n",
    ),
    (
        "**The only writer is the unwired write-once writer precursor of §2 and the only\n"
        "loader is the unwired content load of §2; none of these objects is provisioned,\n"
        "none has been observed on a real host, no real set has been written, and nothing\n"
        "saves these bytes today.** This assumption is confirmed only as of the\n",
        "**No writer exists, the only loader is the unwired content load of §2, none of\n"
        "these objects is provisioned, none has been observed on a real host, and nothing\n"
        "saves these bytes today.** This assumption is confirmed only as of the\n",
    ),
)

#: Every difference between version 8 and version 7: ``(version 8, version 7)``.
VERSION_8_EDITS = (
    (
        "**Record version:** `rp11-mount-residual-trust-model/8` · **Drafter:** Claude,\n"
        "2026-11-30; version 4, 2026-12-03; version 5, 2026-12-04; versions 6 and 7,\n"
        "2026-12-05; version 8, 2026-12-06 · **Direction:** owner, 2026-11-30\n",
        "**Record version:** `rp11-mount-residual-trust-model/7` · **Drafter:** Claude,\n"
        "2026-11-30; version 4, 2026-12-03; version 5, 2026-12-04; versions 6 and 7,\n"
        "2026-12-05 · **Direction:** owner, 2026-11-30\n",
    ),
    (
        "([set review handback](rp11-evidence-set-prepublication-review-handback.md));\n"
        "version 8 changes statements of implementation state only, for the\n"
        "retained-activation semantic review of one loaded set\n"
        "([retained set review handback](rp11-evidence-set-retained-review-handback.md))\n",
        "([set review handback](rp11-evidence-set-prepublication-review-handback.md))\n",
    ),
    (
        "\nVersion 8 follows the inert retained-activation semantic review added to the same\n"
        "module after version 7 was pinned, which also calls the content load whose only\n"
        "caller that version said was the pre-publication review. It changes only one\n"
        "clause of §2 on that load and adds one sentence of §2 on the new review. TM-1 to\n"
        "TM-8, the table and blind spots of §4, §5 and §6 are byte-identical to version 7,\n"
        "and so are every protection and storage rule, every refusal and every blocker. The\n"
        "change claims no host observation, no authentication of any identity or approval,\n"
        "no history, authorship, retention or confirmation of any set, no other set, no\n"
        "held lock, no publication, no recovery eligibility, no residual evidence and no\n"
        "gate. The pin changes and the pinned version 7 is refused.\n",
        "",
    ),
    (
        "nothing they say, removes no blocker and has read no real host, and its only callers\n"
        "are the two reviews stated next.** A pre-publication",
        "nothing they say, removes no blocker and has read no real host, and its only caller\n"
        "is the review stated next.** A pre-publication",
    ),
    (
        "publishes nothing, removes no blocker, has no caller and has read no real host.**\n"
        "A retained-activation semantic review, inert and unwired in the same module, loads\n"
        "one selected set once and gives exactly the loaded files to the pure\n"
        "retained-activation judgement of the same policy with values its caller states;\n"
        "**a result without a problem means only that those bytes are consistent with each\n"
        "other and with those values, and unexpired at the instant judged: it authenticates\n"
        "nobody, shows no history, retention, confirmation, host claim, held lock, earlier\n"
        "publication or recovery eligibility, adopts, recovers and publishes nothing,\n"
        "removes no blocker, has no caller and has read no real host.** Protecting an\n"
        "object in this record shows nothing about it.\n",
        "publishes nothing, removes no blocker, has no caller and has read no real host.**\n"
        "Protecting an object in this record shows nothing about it.\n",
    ),
)

#: Every difference between version 7 and version 6: ``(version 7, version 6)``.
VERSION_7_EDITS = (
    (
        "**Record version:** `rp11-mount-residual-trust-model/7` · **Drafter:** Claude,\n"
        "2026-11-30; version 4, 2026-12-03; version 5, 2026-12-04; versions 6 and 7,\n"
        "2026-12-05 · **Direction:** owner, 2026-11-30\n",
        "**Record version:** `rp11-mount-residual-trust-model/6` · **Drafter:** Claude,\n"
        "2026-11-30; version 4, 2026-12-03; version 5, 2026-12-04; version 6, 2026-12-05 ·\n"
        "**Direction:** owner, 2026-11-30\n",
    ),
    (
        "content load ([content loader handback](rp11-evidence-set-loader-handback.md));\n"
        "version 7 changes statements of implementation state only, for the pre-publication\n"
        "semantic review of one loaded set\n"
        "([set review handback](rp11-evidence-set-prepublication-review-handback.md))\n",
        "content load ([content loader handback](rp11-evidence-set-loader-handback.md))\n",
    ),
    (
        "\nVersion 7 follows the inert pre-publication semantic review added to the same\n"
        "module after version 6 was pinned, which calls the content load that version said\n"
        "had no caller. It changes only one clause of §2 on that load and adds one sentence\n"
        "of §2 on the review. TM-1 to TM-8, the table and blind spots of §4, §5 and §6 are\n"
        "byte-identical to version 6, and so are every protection and storage rule, every\n"
        "refusal and every blocker. The change claims no host observation, no\n"
        "authentication of any identity or approval, no history, authorship, retention or\n"
        "confirmation of any set, no other set, no residual evidence and no gate. The pin\n"
        "changes and the pinned version 6 is refused.\n",
        "",
    ),
    (
        "nothing they say, removes no blocker and has read no real host, and its only caller\n"
        "is the review stated next.** A pre-publication semantic review, inert and unwired\n"
        "in the same module, loads one selected set once and gives exactly the loaded files\n"
        "to the pure pre-publication judgement of `tools/rp11_marker_storage_policy.py`\n"
        "with values its caller states; **a result without a problem means only that those\n"
        "bytes are consistent with each other and with those values at the instant judged: it\n"
        "authenticates nobody, shows no history, retention, confirmation or host claim,\n"
        "publishes nothing, removes no blocker, has no caller and has read no real host.**\n"
        "Protecting an object in this record shows nothing about it.\n",
        "nothing they say, removes no blocker, has no caller and has read no real host.**\n"
        "Protecting an object in this record shows nothing about it.\n",
    ),
)

#: Every difference between version 6 and version 5: ``(version 6, version 5)``.
VERSION_6_EDITS = (
    (
        "**Record version:** `rp11-mount-residual-trust-model/6` · **Drafter:** Claude,\n"
        "2026-11-30; version 4, 2026-12-03; version 5, 2026-12-04; version 6, 2026-12-05 ·\n"
        "**Direction:** owner, 2026-11-30\n",
        "**Record version:** `rp11-mount-residual-trust-model/5` · **Drafter:** Claude,\n"
        "2026-11-30; version 4, 2026-12-03; version 5, 2026-12-04 · **Direction:** owner,\n"
        "2026-11-30\n",
    ),
    (
        "([evidence set observer handback](rp11-evidence-set-observer-handback.md));\n"
        "version 6 changes statements of implementation state only, for the evidence set\n"
        "content load ([content loader handback](rp11-evidence-set-loader-handback.md))\n",
        "([evidence set observer handback](rp11-evidence-set-observer-handback.md))\n",
    ),
    (
        "\nVersion 6 follows the inert content load added to the same module after version 5\n"
        "was pinned, which that version therefore said did not exist. It changes only one\n"
        "added sentence of §2 and the first clause of the closing statement of TM-8 on what\n"
        "exists. TM-1 to TM-7, the table and blind spots of §4, §5 and §6 are\n"
        "byte-identical to version 5, and so are every assumption and requirement of TM-8,\n"
        "every protection and storage rule, every refusal and every blocker. The change\n"
        "claims no host observation, no verification of any evidence content, no history,\n"
        "authorship, retention or confirmation of any set, no other set, no residual\n"
        "evidence and no gate. The pin changes and the pinned version 5 is refused.\n",
        "",
    ),
    (
        "retained, or that any confirmation covers it. A separate content load, inert and\n"
        "unwired in the same module as the evidence set observer, returns the bytes of the\n"
        "files of one selected set whose metadata passes that judgement; **it verifies\n"
        "nothing they say, removes no blocker, has no caller and has read no real host.**\n"
        "Protecting an object in this record shows nothing about it.\n",
        "retained, or that any confirmation covers it. Protecting an object in this record\n"
        "shows nothing about it.\n",
    ),
    (
        "**No writer exists, the only loader is the unwired content load of §2, none of\n"
        "these objects is provisioned, none has been observed on a real host, and nothing\n"
        "saves these bytes today.** This assumption is confirmed only as of the\n",
        "**No writer or loader exists, none of these objects is provisioned, none has been\n"
        "observed on a real host, and nothing saves these bytes today.** This assumption "
        "is confirmed only as of the\n",
    ),
)


def undone(text: str, edits) -> str:
    for new, old in edits:
        assert text.count(new) == 1, new
        text = text.replace(new, old)
    return text


def as_version_9() -> str:
    return undone(RECORD.read_text(encoding="utf-8"), VERSION_10_EDITS)


def as_version_8() -> str:
    return undone(as_version_9(), VERSION_9_EDITS)


def as_version_7() -> str:
    return undone(as_version_8(), VERSION_8_EDITS)


def test_version_10_differs_from_version_9_in_the_stated_places_alone() -> None:
    """Undoing exactly these edits gives the bytes version 9 was pinned as."""
    assert sha(as_version_9().encode()) == VERSION_9_SHA256


def test_every_older_digest_still_reconstructs_byte_for_byte() -> None:
    """From the pinned record, each earlier version is rebuilt exactly, in turn."""
    text = as_version_9()
    assert sha(text.encode()) == VERSION_9_SHA256
    text = undone(text, VERSION_9_EDITS)
    assert sha(text.encode()) == VERSION_8_SHA256
    text = undone(text, VERSION_8_EDITS)
    assert sha(text.encode()) == VERSION_7_SHA256
    text = undone(text, VERSION_7_EDITS)
    assert sha(text.encode()) == VERSION_6_SHA256
    text = undone(text, VERSION_6_EDITS)
    assert sha(text.encode()) == VERSION_5_SHA256


def test_version_9_differs_from_version_8_in_the_stated_places_alone() -> None:
    """Undoing exactly these edits gives the bytes version 8 was pinned as."""
    assert sha(as_version_8().encode()) == VERSION_8_SHA256


def test_version_8_differs_from_version_7_in_the_stated_places_alone() -> None:
    """From version 8 as rebuilt: undoing its edits gives version 7's bytes."""
    assert sha(as_version_7().encode()) == VERSION_7_SHA256


def test_version_7_differs_from_version_6_in_the_stated_places_alone() -> None:
    """From version 7 as rebuilt: undoing its edits gives version 6's bytes."""
    assert sha(undone(as_version_7(), VERSION_7_EDITS).encode()) == VERSION_6_SHA256


def test_version_6_differs_from_version_5_in_the_stated_places_alone() -> None:
    """From version 6 as rebuilt: undoing its edits gives version 5's bytes."""
    text = undone(as_version_7(), VERSION_7_EDITS)
    assert sha(undone(text, VERSION_6_EDITS).encode()) == VERSION_5_SHA256


#: SHA-256 of each text as it stood in version 3, whose file was
#: ``dc914c1b…8f823d``, and as it still stands in versions 4 to 10. A change to any
#: is a decision, not a side effect.
AS_IN_VERSION_3 = {
    "TM-1": "4688d0d2b8a57f941053f4d1e09f69c965a3b8b7b10b8ab0cda6191817d8c277",
    "TM-2": "58d5a941b967d0b26e3a211b24d179507752a2336ab1278fd1804de1b1f1206c",
    "TM-3": "73a35f7af520f0f0bcf5b005a6e7ba9d9afda218416cda14c965d87fa7034e03",
    "TM-4": "acf8435adc1d957469f835622fc5222dd1c3e97c8978b399e3ce01d074083b9b",
    "TM-5": "199cfdfb52ab1b5fd7611e33097599e89a3e3c330b902303fc631c80097b481d",
    "TM-6": "b808a5b70c61e5f0a28057dd9b3b61170e9ff8643fad0ff29edd5d476235a310",
    "TM-7": "e2bd7dd6e47c87e1be6038d85220385c00b5dfa497e95530905922e446d44214",
    "§4": "d69ef108a284ef2d8c6a8c8ef04c602dac1b40fde37cf8c82dfcfea611aab068",
    "§5": "6e21f6e5324e87a707aa2fb9b2951c397f97c43efeb970cb973e7b5fa5facff3",
}


def section(number: int) -> str:
    text = RECORD.read_text(encoding="utf-8")
    return text.split(f"\n## {number}. ", 1)[1].split(f"\n## {number + 1}. ", 1)[0]


def test_tm_1_to_tm_7_the_accepted_limitations_and_the_exclusions_are_unchanged() -> None:
    text = RECORD.read_text(encoding="utf-8")
    found = {
        f"TM-{n}": re.search(
            rf"^\*\*TM-{n},.*?(?=^\*\*TM-\d+,|^## )", text, re.MULTILINE | re.DOTALL
        ).group(0)
        for n in range(1, 8)
    }
    found.update({"§4": section(4), "§5": section(5)})
    assert {name: sha(part.encode()) for name, part in found.items()} == AS_IN_VERSION_3


def test_the_protected_objects_are_the_earlier_ones_and_the_evidence_objects() -> None:
    stated = " ".join(section(2).split())
    for earlier in ("the checkout parent and its chain", "the approval keeper and the bundle root"):
        assert earlier in stated
    assert (
        "at the activation evidence root `/var/lib/fb-rp11-activation-evidence` and its chain, "
        "and of every evidence set below that root, that is each set directory and each of its "
        "files (TM-8)"
    ) in stated
    assert "no identity outside the trusted set can change those bytes, ownership or names" in stated
    assert "Each of these is a **protected object**." in stated
    # Selected, never stated as seen.
    assert "**The evidence objects are selected, not observed.** None is provisioned." in stated
    assert "**no finding, acceptance or limitation of §4 covers them**" in stated
    # Version 5: what is observed is stated as it is, and no more.
    assert "**it observes no set directory and no set file**" not in stated
    for phrase in (
        "Two read-only observers of them exist, inert and unwired.",
        "The evidence set observer reads, for **one** set that a caller selects by "
        "activation and attempt, the metadata of that set directory and of each file in it",
        "whether a POSIX access or default ACL is present, and for files the link count "
        "and size), the names listed in the set directory and the mount table.",
        "**It reads no file content, looks up no other set and has observed no real host.**",
        "nothing shows when or how a set was written, who wrote it, that it is unchanged "
        "or retained, or that any confirmation covers it",
        # Versions 6 to 10: loading, the reviews, the writer and the orchestrator are
        # stated as they are, no more.
        "A separate content load, inert and unwired in the same module",
        "**it verifies nothing they say, removes no blocker and has read no real host, "
        "and its only callers are the two reviews stated next.**",
        "A retained-activation semantic review, inert and unwired in the same module, "
        "loads one selected set once and gives exactly the loaded files to the pure "
        "retained-activation judgement",
        "**a result without a problem means only that those bytes are consistent with "
        "each other and with those values, and unexpired at the instant judged: it "
        "authenticates nobody, shows no history, retention, confirmation, host claim, "
        "held lock, earlier publication or recovery eligibility, adopts, recovers and "
        "publishes nothing, removes no blocker, has no caller and has read no real "
        "host.**",
        "A write-once storage writer precursor, inert and unwired in its own module "
        "`tools/rp11_evidence_set_writer.py`, writes the 17 files of one selected set to a "
        "private staging directory and names it without replacing",
        "**it checks no meaning of what it writes and may write syntactically valid but "
        "semantically invalid bytes, it takes no lock, removes no blocker, has one "
        "caller, the inert orchestrator of this section, has written no real set and has "
        "read no real host, and a completed write shows only that invocation's storage "
        "mechanics: not authorship, write-once history, retention, confirmation, any "
        "other set or any host claim.**",
        "An inert, unwired held-lock orchestrator in its own module "
        "`tools/rp11_evidence_publication.py` calls the writer and the pre-publication "
        "review under the keeper's one lock before it publishes a marker",
        "**it is called by nothing, has run only against fakes and temporary synthetic "
        "trees, removes no blocker, authenticates nobody, has written and published "
        "nothing real, and a completed result shows only that invocation's storage and "
        "publication mechanics.**",
        "A pre-publication semantic review, inert and unwired in the same module, loads "
        "one selected set once and gives exactly the loaded files to the pure "
        "pre-publication judgement",
        "**a result without a problem means only that those bytes are consistent with "
        "each other and with those values at the instant judged: it authenticates nobody, "
        "shows no history, retention, confirmation or host claim, publishes nothing, "
        "removes no blocker, has one caller, the inert orchestrator of this section, and "
        "has read no real host.**",
    ):
        assert phrase in stated, phrase
    assert set(M.SUBJECTS) == {
        P.SELECTED_CHECKOUT_PARENT.parent, P.CANDIDATE_LAYOUT.keeper,
        P.CANDIDATE_LAYOUT.bundle_root,
    }


@pytest.mark.parametrize(
    ("version", "digest"),
    [
        ("3", "dc914c1b3033d9ebb04148be28a00d771647c4447a0af6c6eb315be0ce8f823d"),
        ("4", VERSION_4_SHA256),
    ],
)
def test_a_superseded_acceptance_stops_the_issuance_judgement_too(version, digest) -> None:
    evidence = accept()
    document = json.loads(evidence.acceptance)
    document.update(
        trust_model_version=f"rp11-mount-residual-trust-model/{version}",
        trust_model_sha256=digest,
    )
    old = restated(evidence, canonical(document))
    assert P.publication_problems(issue(mount_residual=old), now=NOW) == (
        "mount-residual-trust-model", "mount-residual-host-unattested",
    )


def test_version_9_states_the_writer_as_it_is_and_no_more() -> None:
    """The record says an unwired storage precursor exists and claims nothing it does
    not show: no meaning, lock, real set, host, history or gate."""
    text = " ".join(RECORD.read_text(encoding="utf-8").split())
    for phrase in (
        "Version 9 follows the inert write-once evidence set writer precursor",
        "changes only one added sentence of §2 and the first clause of the closing "
        "statement of TM-8 on what exists, which is an assumption of implementation "
        "state and is not byte-identical to version 8",
        "TM-1 to TM-7, the table and blind spots of §4, §5 and §6 and the rest of TM-8 "
        "are byte-identical to version 8",
        "Only wording of implementation state changes: every protection, storage rule, "
        "requirement, refusal, blocker and gate is unchanged in substance",
        "no host observation, no authentication of any identity or approval, no real set "
        "written, no history, authorship, retention or confirmation of any set, no other "
        "set, no held lock, no publication, no residual evidence and no gate",
        "The pin changes and the pinned version 8 is refused.",
        "**The only writer is the unwired write-once writer precursor of §2 and the only "
        "loader is the unwired content load of §2; none of these objects is provisioned, "
        "none has been observed on a real host, no real set has been written, and nothing "
        "saves these bytes today.**",
        "**no confirmation covers a named set directory or its files**",
        "**This states assumptions, not observations.** No host was read to write it.",
    ):
        assert phrase in text, phrase
    # Codex R2: the changed TM-8 assumption is not claimed byte-identical.
    paragraph = text.split("Version 9 follows", 1)[1].split("`tools/rp11_residual", 1)[0]
    assert "and so are every assumption and requirement of TM-8" not in paragraph
    assert "every assumption and requirement of TM-8" not in paragraph
    # The sentences version 8 could not keep true.
    for stale in (
        "**No writer exists, the only loader",
        "No writer exists",
    ):
        assert stale not in text, stale
    # Nothing the writer does is stated as an acceptance, a pin or a removed blocker.
    for claim in ("writer removes", "writer authenticates", "writer verifies"):
        assert claim not in text, claim


def test_version_10_states_the_orchestrator_as_it_is_and_no_more() -> None:
    """The record says an unwired orchestrator exists and calls the writer and the
    pre-publication review, and claims nothing it does not show: no authentication,
    real set, real publication, host, history or gate."""
    text = " ".join(RECORD.read_text(encoding="utf-8").split())
    for phrase in (
        "Version 10 follows the inert held-lock evidence publication orchestrator",
        "It changes only the statements of §2 that the pre-publication review and the "
        "writer have no caller, and adds one sentence of §2 on the orchestrator, which is "
        "an assumption of implementation state and is not byte-identical to version 9",
        "TM-1 to TM-8, the table and blind spots of §4, §5 and §6 are byte-identical to "
        "version 9",
        "Only wording of implementation state changes: every protection, storage rule, "
        "requirement, refusal, blocker and gate is unchanged in substance",
        "no host observation, no authentication of any identity or approval, no real set "
        "written, no history, authorship, retention or confirmation of any set, no other "
        "set, no held lock, no publication, no residual evidence and no gate",
        "The pin changes and the pinned version 9 is refused.",
        "**it is called by nothing, has run only against fakes and temporary synthetic "
        "trees, removes no blocker, authenticates nobody, has written and published "
        "nothing real, and a completed result shows only that invocation's storage and "
        "publication mechanics.**",
    ):
        assert phrase in text, phrase
    # TM-8 is untouched: the only writer is still the writer precursor, not the caller.
    assert (
        "**The only writer is the unwired write-once writer precursor of §2 and the only "
        "loader is the unwired content load of §2;"
    ) in text
    # The sentences version 9 could not keep true are gone, and the others stay true.
    assert "has one caller, the inert orchestrator of this section" in text
    for stale in ("any other set or any host claim.** Protecting", "writer removes"):
        assert stale not in text, stale
    # No claim of any wiring, caller outside the module, or authority.
    for claim in ("orchestrator removes", "orchestrator authenticates", "orchestrator verifies",
                  "is called by the service", "has published"):
        assert claim not in text, claim
    # The retained-activation review still has no caller, and says so.
    assert (
        "removes no blocker, has no caller and has read no real host.**"
    ) in text


def test_version_5_states_only_the_observers_that_exist() -> None:
    """The record says nothing of host observation, content, history, authorship,
    retention, confirmation or other sets, and still lists none as covered."""
    text = " ".join(RECORD.read_text(encoding="utf-8").split())
    for phrase in (
        "Version 5 follows the inert evidence set observer",
        "changes only the sentences of §2 and TM-8 that state what is observed or judged",
        "TM-1 to TM-7, the table and blind spots of §4, §5 and §6 are byte-identical to "
        "version 4",
        "no host observation, no evidence content, no history, authorship, retention or "
        "confirmation of any set, no other set, no residual evidence and no gate",
        "The pin changes and the pinned version 4 is refused.",
        "**This states assumptions, not observations.** No host was read to write it.",
    ):
        assert phrase in text, phrase
    # The sentences version 4 could not keep true.
    for stale in (
        "it observes no set directory and no set file",
        "nothing observes or judges any of these on a set object",
        "none of these objects is provisioned or observed",
    ):
        assert stale not in text, stale
    assert "**neither has observed a real host**" in text
    assert "none has been observed on a real host" in text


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
        (_edit(trust_model_version="rp11-mount-residual-trust-model/4"),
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
    # only by the activation marker, which nothing imports (their tests hold that).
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
