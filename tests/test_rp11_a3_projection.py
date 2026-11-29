"""RP-11 A-3 source-to-view projection, on synthetic bytes only.

No process, host, capture session or ``run_pass_a``, and nothing is written. The
repository's real source documents are only read: to show that they are refused,
and to try a synthetic statement in their layout in memory. Every statement, name, digest and instant is invented. **None is an
approval, grant, attestation or current-state record.**
"""

from __future__ import annotations

import ast
import dataclasses
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from application.rp11.canonical import canonical_bytes, parse_canonical
from tests.test_rp11_pass_a_expectations import EXPECTED
from tests.test_rp11_pass_a_preflight import NOW, build
from tools import rp11_a3_projection as A
from tools import rp11_pass_a_inputs as M
from tools import rp11_pass_a_preflight as F
from tools import rp11_protected_files as L
from tools.phase_5_0_evidence.capture_contract import sha256_hex

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/rp11_a3_projection.py"

ROLES = tuple(A.SOURCES)
PREAMBLE_ROLES = ROLES[:3]
PLAN_ROLE = "view_plan_section_20"
SET_ID = "synthetic-current-7"
GENERATION = 7
PROMPT_ID = "synthetic-prompt-1"
RECORD_COMMIT = "cd" * 20
WRONG = "ab" * 32
TRUST = build()[1]


def expectation(**changes) -> A.Expectation:
    values = {
        "set_id": SET_ID, "generation": GENERATION, "prompt_id": PROMPT_ID,
        "prompt_sha256": EXPECTED.prompt_sha256, "pinned_commit": TRUST.pinned_commit,
        "authority_sha256": M.authority_digest(TRUST), "activation_id": TRUST.activation_id,
        "operator": TRUST.operator, "max_lifetime": timedelta(hours=2), **changes,
    }
    return A.Expectation(**values)


def statement(role: str, **changes) -> dict:
    expected = expectation()
    return {
        "schema": A.STATEMENT_SCHEMA, "set_id": SET_ID, "generation": GENERATION, "role": role,
        "source": A.SOURCES[role][0], "state": "active", "prompt_id": PROMPT_ID,
        "prompt_sha256": expected.prompt_sha256, "pinned_commit": expected.pinned_commit,
        "authority_sha256": expected.authority_sha256,
        "scope": {
            "activation_id": expected.activation_id, "pass_id": F.PASS_ID, "host": F.HOST,
            "capture_root": F.CAPTURE_ROOT, "operator": expected.operator, "bands": ["A0", "A1"],
        },
        "issued_utc": "2027-01-01T11:30:00Z", "expires_utc": "2027-01-01T13:00:00Z", **changes,
    }


def block(body: dict) -> str:
    return f"```rp11-a3-current\n{canonical_bytes(body).decode('ascii')}```"


#: Written out here, so that a changed title rule shows as a failure.
FIXTURE_TITLES = {
    "view_handover": "# Active handover — synthetic",
    "view_disposable_server": "# Disposable Linux Test Server",
    "view_status": "# Project status",
    PLAN_ROLE: "# Freedom Blades Platform — Master Implementation Plan",
}


def document(role: str, text: str) -> bytes:
    """A synthetic source with ``text`` at the role's statement position."""
    if role == PLAN_ROLE:
        return (
            f"{FIXTURE_TITLES[role]}\n\n## 19. Before\n\n```\nan example\n```\n\n"
            f"{A.PLAN_HEADING}\n\n{text}\n\nHistorical prose.\n"
        ).encode()
    return f"{FIXTURE_TITLES[role]}\n\n{text}\n\n## History\n\nHistorical prose.\n".encode()


def source(role: str, **changes) -> bytes:
    return document(role, block(statement(role, **changes)))


def pins_for(sources: dict, **changes) -> tuple[A.SourcePin, ...]:
    return tuple(
        A.SourcePin(**{
            "role": role, "source": A.SOURCES[role][0],
            "source_sha256": sha256_hex(sources[role]), "record_commit": RECORD_COMMIT,
            "generation": GENERATION, **changes,
        })
        for role in ROLES
    )


def sources_with(**replaced) -> dict:
    return {role: replaced.get(role, source(role)) for role in ROLES}


def project(sources: dict | None = None, *, pins=None, now=NOW, **changes) -> A.Projection:
    sources = sources_with() if sources is None else sources
    return A.project_views(
        pins_for(sources) if pins is None else pins, sources, expectation(**changes), now=now
    )


def refused(reason: str, record: str, call) -> None:
    with pytest.raises(A.ProjectionRefused) as caught:
        call()
    assert (caught.value.reason, caught.value.record) == (reason, record)


def source_refused(reason: str, role: str, data: bytes) -> None:
    """``data`` as ``role``'s source, with a pin that matches it."""
    refused(reason, role, lambda: project(sources_with(**{role: data})))


# --- success -----------------------------------------------------------------------------


def test_the_constants_are_those_of_the_existing_composition() -> None:
    assert (A.PASS_ID, A.HOST, A.CAPTURE_ROOT, A.BANDS) == (
        F.PASS_ID, F.HOST, F.CAPTURE_ROOT, F.BANDS,
    )
    assert A.VIEW_SCHEMA == M.VIEW_SCHEMA
    assert {role: v[0] for role, v in A.SOURCES.items()} == {
        role.value: name for role, name in M.VIEW_SOURCES.items()
    }
    assert all((ROOT / path).is_file() for _, path, _ in A.SOURCES.values())
    assert max((ROOT / path).stat().st_size for _, path, _ in A.SOURCES.values()) < A.MAX_SOURCE_BYTES


def test_the_four_views_are_projected_and_pass_the_existing_a3_check() -> None:
    sources = sources_with()
    result = project(sources)
    assert set(result.views) == set(ROLES)
    assert (result.set_id, result.generation, result.record_commit) == (
        SET_ID, GENERATION, RECORD_COMMIT,
    )
    assert result.issued == datetime(2027, 1, 1, 11, 30, tzinfo=timezone.utc)
    assert result.expires == datetime(2027, 1, 1, 13, 0, tzinfo=timezone.utc)
    with pytest.raises(TypeError):
        result.views[ROLES[0]] = b""  # type: ignore[index]
    for role in ROLES:
        view = parse_canonical(result.views[role])
        assert view["source_sha256"] == sha256_hex(sources[role])
        assert (view["role"], view["source"]) == (role, A.SOURCES[role][0])
        assert len(result.views[role]) <= L.SIZE_CAPS[L.Role(role)]
    assert project(sources) == result

    # A synthetic snapshot and envelope built *after* the views, as the digest order requires.
    digests = {role: sha256_hex(result.views[role]) for role in ROLES}
    common = {
        k: v for k, v in parse_canonical(result.views[ROLES[0]]).items()
        if k not in ("schema", "role", "source", "source_sha256")
    }
    snapshot = canonical_bytes({
        "schema": M.SNAPSHOT_SCHEMA, **common, "issued_utc": "2027-01-01T11:30:00Z",
        "expires_utc": "2027-01-01T13:00:00Z", "views": digests,
    })
    envelope = M.PinEnvelope(
        envelope_id="synthetic-envelope-7", envelope_sha256="1" * 64, generation=GENERATION,
        prompt_id=PROMPT_ID, prompt_sha256=EXPECTED.prompt_sha256, trust=TRUST,
        a3_snapshot_sha256=sha256_hex(snapshot),
        views={L.Role(role): digest for role, digest in digests.items()},
    )
    M.check_current_state(
        snapshot, {L.Role(role): body for role, body in result.views.items()}, envelope, now=NOW
    )


def test_the_window_edges_are_issued_inclusive_and_expiry_exclusive() -> None:
    issued = datetime(2027, 1, 1, 11, 30, tzinfo=timezone.utc)
    expires = datetime(2027, 1, 1, 13, 0, tzinfo=timezone.utc)
    project(now=issued)
    project(now=expires - timedelta(microseconds=1))
    project(max_lifetime=expires - issued)
    refused("future", ROLES[0], lambda: project(now=issued - timedelta(microseconds=1)))
    refused("expired", ROLES[0], lambda: project(now=expires))
    refused(
        "lifetime", ROLES[0],
        lambda: project(max_lifetime=expires - issued - timedelta(microseconds=1)),
    )


# --- no inference from prose -------------------------------------------------------------


@pytest.mark.parametrize("role", ROLES)
def test_the_repository_document_of_each_role_is_refused(role: str) -> None:
    source_refused("block", role, (ROOT / A.SOURCES[role][1]).read_bytes())


@pytest.mark.parametrize("role", ROLES)
def test_prose_naming_every_expected_value_is_not_a_statement(role: str) -> None:
    values = (str(v) for k, v in statement(role).items() if k != "schema")
    prose = " ".join(values) + " is the active assignment."
    assert A.MARKER not in prose
    source_refused("block", role, document(role, prose))


# --- the statement block -----------------------------------------------------------------


def _mangled(role: str, kind: str) -> bytes:
    good = block(statement(role))
    line = good.split("\n")[1]
    text = {
        "second": f"{good}\n\n{good}",
        "quoted-later": f"{good}\n\nThe rp11-a3-current block above is withdrawn.",
        "indented": "\n".join("    " + part for part in good.split("\n")),
        "blockquote": "\n".join("> " + part for part in good.split("\n")),
        "tilde": good.replace("```", "~~~"),
        "long-fence": good.replace("```", "````"),
        "other-tag": good.replace("```rp11-a3-current", "```json"),
        "unclosed": good.removesuffix("\n```"),
        "two-lines": good.replace(line, f"{line}\n{line}"),
        "after-prose": f"Superseded.\n\n{good}",
        "in-comment": f"<!--\n{good}\n-->",
        "in-outer-fence": f"````markdown\n{good}\n````",
    }[kind]
    return document(role, text)


@pytest.mark.parametrize("role", ROLES)
@pytest.mark.parametrize("kind", (
    "second", "quoted-later", "indented", "blockquote", "tilde", "long-fence", "other-tag",
    "unclosed", "two-lines", "after-prose", "in-comment", "in-outer-fence",
))
def test_an_ambiguous_or_misplaced_block_is_refused(role: str, kind: str) -> None:
    source_refused("block", role, _mangled(role, kind))


@pytest.mark.parametrize("role", ROLES)
def test_every_source_must_open_with_its_own_plain_title(role: str) -> None:
    good = source(role)
    title, rest = good.split(b"\n", 1)
    for prefix in (b"\n", b" ", b"\xef\xbb\xbf", b"---\n", b"+++\n", b"<!--\n", b"```\n"):
        source_refused("section", role, prefix + good)
    for other in (
        b"#" + title, title.removeprefix(b"# "), b"# <!-- " + title[2:], b"# Another document",
        FIXTURE_TITLES[ROLES[(ROLES.index(role) + 1) % len(ROLES)]].encode(),
    ):
        source_refused("section", role, other + b"\n" + rest)
    source_refused("section", role, rest)


def test_the_handover_title_needs_text_and_no_markup_after_its_prefix() -> None:
    rest = source("view_handover").split(b"\n", 1)[1]
    for tail in ("", " ", "state <!--", "<details>"):
        title = f"# Active handover — {tail}\n".encode()
        source_refused("section", "view_handover", title + rest)
    marked = f"# Active handover — {A.MARKER}\n".encode()
    source_refused("block", "view_handover", marked + rest)


@pytest.mark.parametrize(("opening", "closing"), [
    ("---", "---"), ("---", "..."), ("+++", "+++"), ("<!--", "-->"), ("```", "```"),
])
def test_an_enclosed_section_20_without_a_real_title_is_refused(opening, closing) -> None:
    data = (
        f"{opening}\n{A.PLAN_HEADING}\n\n{block(statement(PLAN_ROLE))}\n{closing}\n"
    ).encode()
    source_refused("section", PLAN_ROLE, data)


@pytest.mark.parametrize("role", ROLES)
def test_the_marker_anywhere_else_refuses_the_source(role: str) -> None:
    good = source(role)
    source_refused("block", role, good + f"\nSee {A.MARKER}.\n".encode())
    source_refused("block", role, good + f"\n<!-- {A.MARKER} -->\n".encode())


def test_the_marker_before_section_20_refuses_the_plan() -> None:
    data = source(PLAN_ROLE).replace(b"an example", A.MARKER.encode())
    source_refused("block", PLAN_ROLE, data)


# --- the real documents' layouts, in memory only -----------------------------------------


def _inserted(role: str) -> bytes:
    """The repository document with a synthetic statement at its position.
    **Held in memory only; never write it.**"""
    lines = (ROOT / A.SOURCES[role][1]).read_bytes().decode("utf-8").split("\n")
    heading = lines.index(A.PLAN_HEADING) if role == PLAN_ROLE else 0
    assert lines[heading + 1] == ""
    at = heading + 2
    lines[at:at] = [*block(statement(role)).split("\n"), ""]
    return "\n".join(lines).encode()


def test_the_four_real_layouts_can_each_hold_a_statement() -> None:
    sources = {role: _inserted(role) for role in ROLES}
    assert set(project(sources).views) == set(ROLES)


@pytest.mark.parametrize("role", ROLES)
def test_a_real_layout_behind_leading_front_matter_is_refused(role: str) -> None:
    sources = {other: _inserted(other) for other in ROLES}
    sources[role] = b"---\n" + sources[role]
    refused("section", role, lambda: project(sources))


@pytest.mark.parametrize("before", [
    "```\nleft open", "~~~~\n~~~", "<!--", "text <!-- open", "<details>", "  <pre>",
])
def test_a_plan_section_that_could_be_enclosed_is_refused(before: str) -> None:
    # Without the fixture's own fence, which could close an unclosed one above it.
    data = source(PLAN_ROLE).replace(b"```\nan example\n```\n", b"")
    data = data.replace(b"## 19. Before\n", f"## 19. Before\n\n{before}\n".encode())
    source_refused("section", PLAN_ROLE, data)


def test_a_second_section_20_heading_even_in_a_fence_is_refused() -> None:
    data = source(PLAN_ROLE).replace(b"an example", A.PLAN_HEADING.encode())
    source_refused("section", PLAN_ROLE, data)


def test_the_statement_must_be_in_the_one_section_20() -> None:
    good = source(PLAN_ROLE)
    heading = f"\n{A.PLAN_HEADING}\n\n```rp11".encode()
    source_refused("section", PLAN_ROLE, good.replace(heading, b"\n## 21. Other\n\n```rp11"))
    source_refused("section", PLAN_ROLE, good + f"\n{A.PLAN_HEADING}\n".encode())
    # The block under section 19, with section 20 present but empty.
    moved = (
        f"{FIXTURE_TITLES[PLAN_ROLE]}\n\n## 19. Before\n\n{block(statement(PLAN_ROLE))}\n\n"
        f"{A.PLAN_HEADING}\n\nNothing.\n"
    ).encode()
    source_refused("block", PLAN_ROLE, moved)


@pytest.mark.parametrize("role", ROLES)
def test_encoding_and_line_endings_are_strict(role: str) -> None:
    good = source(role)
    source_refused("encoding", role, good.replace(b"\n", b"\r\n"))
    source_refused("encoding", role, good + b"\0")
    source_refused("encoding", role, good + b"\xff")


@pytest.mark.parametrize("role", ROLES)
def test_the_statement_line_is_canonical_closed_and_bounded(role: str) -> None:
    good = block(statement(role))
    line = good.split("\n")[1]

    def with_line(changed: str) -> bytes:
        return document(role, good.replace(line, changed))

    spaced = json.dumps(statement(role), sort_keys=True)
    duplicate = line.replace('"state":"active"', '"state":"revoked","state":"active"')
    source_refused("not-canonical", role, with_line(spaced))
    source_refused("not-canonical", role, with_line(duplicate))
    source_refused("not-canonical", role, with_line(line.replace("synthetic-prompt", "synthétic")))
    source_refused("size", role, source(role, operator_note="x" * A.MAX_STATEMENT_BYTES))
    source_refused("keys", role, source(role, note="extra"))
    missing = statement(role)
    del missing["expires_utc"]
    source_refused("keys", role, document(role, block(missing)))
    source_refused("schema", role, source(role, schema="rp11-a3-current/2"))


# --- forged and wrong values -------------------------------------------------------------


@pytest.mark.parametrize(("changes", "reason"), [
    ({"state": "revoked"}, "revoked"),
    ({"state": "superseded"}, "superseded"),
    ({"state": "narrowed"}, "narrowed"),
    ({"state": "pending"}, "state"),
    ({"set_id": "synthetic-current-6"}, "identity"),
    ({"generation": 6}, "generation"),
    ({"generation": 8}, "generation"),
    ({"generation": True}, "generation"),
    ({"prompt_id": "synthetic-prompt-2"}, "prompt"),
    ({"prompt_sha256": WRONG}, "prompt"),
    ({"pinned_commit": "ef" * 20}, "commit"),
    ({"authority_sha256": WRONG}, "authority"),
    ({"issued_utc": "2027-01-01T12:00:01Z"}, "future"),
    ({"expires_utc": "2027-01-01T12:00:00Z"}, "expired"),
    ({"expires_utc": "2027-01-02T13:00:00Z"}, "lifetime"),
    ({"expires_utc": "2027-01-01T11:30:00Z"}, "value"),
    ({"issued_utc": "2027-01-01T11:30:00+00:00"}, "value"),
    ({"expires_utc": "2027-02-30T00:00:00Z"}, "value"),
])
@pytest.mark.parametrize("role", ROLES)
def test_a_wrong_value_in_any_one_source_is_refused(role: str, changes, reason: str) -> None:
    source_refused(reason, role, source(role, **changes))


@pytest.mark.parametrize(("key", "value"), [
    ("activation_id", "synthetic-other"), ("pass_id", "C-P5.0-R5-OP1-B"), ("host", "production"),
    ("capture_root", "/var/lib/fb-rp11/capture-b"), ("operator", "Someone Else"),
    ("bands", ["A0"]), ("bands", ["A0", "A1", "B0"]),
])
@pytest.mark.parametrize("role", ROLES)
def test_a_narrower_wider_or_other_scope_is_refused(role: str, key: str, value) -> None:
    scope = {**statement(role)["scope"], key: value}
    source_refused("scope", role, source(role, scope=scope))


@pytest.mark.parametrize("role", ROLES)
def test_another_roles_statement_or_source_name_is_refused(role: str) -> None:
    other = ROLES[(ROLES.index(role) + 1) % len(ROLES)]
    source_refused("role", role, document(role, block(statement(other))))
    source_refused("role", role, source(role, source=A.SOURCES[other][0]))
    source_refused("role", role, source(role, source=f"archive/{A.SOURCES[role][0]}"))


@pytest.mark.parametrize("role", ROLES)
def test_a_changed_source_does_not_match_its_pin(role: str) -> None:
    sources = sources_with()
    pins = pins_for(sources)
    sources[role] = sources[role] + b"Withdrawn.\n"
    refused("digest", role, lambda: project(sources, pins=pins))


def test_two_sources_swapped_under_correct_pins_are_refused() -> None:
    sources = sources_with()
    pins = pins_for(sources)
    sources["view_status"], sources["view_handover"] = (
        sources["view_handover"], sources["view_status"],
    )
    refused("digest", "view_handover", lambda: project(sources, pins=pins))


@pytest.mark.parametrize("changes", [
    {"role": "view_other"}, {"source": "docs/project-management/status.md"},
    {"source": "docs/implementation-plan.md"},
])
def test_a_pin_for_a_wrong_role_or_path_cannot_be_built(changes) -> None:
    values = {
        "role": PLAN_ROLE, "source": A.SOURCES[PLAN_ROLE][0], "source_sha256": WRONG,
        "record_commit": RECORD_COMMIT, "generation": GENERATION, **changes,
    }
    with pytest.raises(A.ProjectionRefused) as caught:
        A.SourcePin(**values)
    assert caught.value.reason == "role"


class _Text(str):
    """A ``str`` subclass equal to the right value."""


@pytest.mark.parametrize("key", ["role", "source"])
def test_a_pin_takes_only_an_exact_str_role_and_source(key: str) -> None:
    values = {
        "role": "view_status", "source": A.SOURCES["view_status"][0], "source_sha256": WRONG,
        "record_commit": RECORD_COMMIT, "generation": GENERATION,
    }
    with pytest.raises(A.ProjectionRefused) as caught:
        A.SourcePin(**{**values, key: _Text(values[key])})
    assert caught.value.reason == "role"


@pytest.mark.parametrize("changes", [
    {"source_sha256": "A" * 64}, {"record_commit": "cd" * 19}, {"generation": 0},
    {"generation": True},
])
def test_a_malformed_pin_cannot_be_built(changes) -> None:
    refused("pins", "view_status", lambda: A.SourcePin(**{
        "role": "view_status", "source": A.SOURCES["view_status"][0], "source_sha256": WRONG,
        "record_commit": RECORD_COMMIT, "generation": GENERATION, **changes,
    }))


@pytest.mark.parametrize("changes", [
    {"set_id": ""}, {"generation": 0}, {"prompt_sha256": "x"}, {"pinned_commit": WRONG},
    {"authority_sha256": ""}, {"operator": "1"}, {"max_lifetime": timedelta(0)},
    {"max_lifetime": 3600},
])
def test_a_malformed_expectation_cannot_be_built(changes) -> None:
    refused("expectation", "expectation", lambda: expectation(**changes))


# --- mixed and incomplete sets -----------------------------------------------------------


def test_mixed_or_incomplete_pins_are_refused() -> None:
    sources = sources_with()
    pins = pins_for(sources)

    def with_first(**changes):
        return (dataclasses.replace(pins[0], **changes), *pins[1:])

    refused("mixed", "pins", lambda: project(sources, pins=with_first(record_commit="ef" * 20)))
    refused("generation", "pins", lambda: project(sources, pins=with_first(generation=6)))
    refused(
        "not-distinct", "pins",
        lambda: project(sources, pins=with_first(source_sha256=pins[1].source_sha256)),
    )
    refused("role", "pins", lambda: project(sources, pins=pins[:3]))
    refused("role", "pins", lambda: project(sources, pins=(*pins, pins[0])))
    refused("role", "pins", lambda: project(sources, pins=(*pins[:3], pins[0])))
    refused("pins", "pins", lambda: project(sources, pins=list(pins)))
    refused(
        "commit", "pins",
        lambda: project(sources, pins=pins_for(sources, record_commit=TRUST.pinned_commit)),
    )


def test_a_missing_or_extra_source_is_refused() -> None:
    sources = sources_with()
    pins = pins_for(sources)
    missing = {role: sources[role] for role in ROLES[1:]}
    refused("role", "sources", lambda: project(missing, pins=pins))
    refused("role", "sources", lambda: project({**sources, "extra": b"x"}, pins=pins))


def test_sources_from_different_windows_are_refused() -> None:
    later = source("view_status", expires_utc="2027-01-01T12:59:00Z")
    refused("mixed", "view_status", lambda: project(sources_with(view_status=later)))


def test_a_source_from_an_older_publication_is_refused() -> None:
    old = source("view_status", set_id="synthetic-current-6", generation=6)
    refused("identity", "view_status", lambda: project(sources_with(view_status=old)))


@pytest.mark.parametrize("role", ROLES)
def test_type_and_size_are_checked_before_any_hash(monkeypatch, role: str) -> None:
    good = sources_with()
    pins, expected = pins_for(good), expectation()
    # Replace the module's reference only; everything else keeps the real hash.
    monkeypatch.setattr(A, "hashlib", SimpleNamespace(sha256=lambda *_a: pytest.fail("hashed")))
    for value, reason in (
        (None, "type"), (bytearray(good[role]), "type"), (good[role].decode(), "type"),
        (b"", "size"), (b"x" * (A.MAX_SOURCE_BYTES + 1), "size"),
    ):
        changed = {**good, role: value}
        refused(reason, role, lambda: A.project_views(pins, changed, expected, now=NOW))


def test_the_instant_and_expectation_types_are_exact() -> None:
    refused("instant", "now", lambda: project(now=NOW.replace(tzinfo=None)))
    sources = sources_with()
    refused(
        "expectation", "expectation",
        lambda: A.project_views(pins_for(sources), sources, object(), now=NOW),
    )


# --- what a pure projection cannot detect ------------------------------------------------


def test_limit_a_stale_but_unexpired_set_still_projects() -> None:
    """A revocation published elsewhere is invisible: only these bytes are judged."""
    assert project().generation == GENERATION


def test_limit_two_sets_of_one_generation_each_project_alone() -> None:
    """Same-generation equivocation needs an authority that remembers what it issued."""
    other = {role: source(role) + b"Another publication.\n" for role in ROLES}
    assert project(other).views != project().views


def test_limit_prose_withdrawal_below_the_statement_is_not_read() -> None:
    withdrawn = source("view_status") + b"\nThe statement above is withdrawn.\n"
    project(sources_with(view_status=withdrawn))


# --- containment -------------------------------------------------------------------------


def test_the_module_is_pure_mints_nothing_and_nothing_imports_it() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imported |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imported == {
        "__future__", "hashlib", "re", "dataclasses", "datetime", "types", "typing",
        "application.rp11.canonical",
    }
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not (names | attributes) & {
        "open", "exec", "eval", "__import__", "environ", "run_pass_a", "AuthenticatedAnchor",
        "AnchorProvenance", "PinEnvelope", "TrustRoot", "now_utc", "utcnow", "today",
        "read_bytes", "read_text", "write_bytes", "write_text",
    }
    # ``now`` is only ever the argument.
    assert "now" not in attributes
    for relative in ("infra", "tools", "application", "adapters", "domain"):
        for path in (ROOT / relative).rglob("*.py"):
            if path != MODULE and "__pycache__" not in path.parts:
                assert "rp11_a3_projection" not in path.read_text(encoding="utf-8"), path
