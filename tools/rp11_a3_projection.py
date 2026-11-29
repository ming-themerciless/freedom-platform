"""RP-11 A-3: project four pinned source snapshots onto the four view records.

**Review precursor. Not wired, not covered, not authority.** Nothing imports this
module. It reads no file, clock, environment or process, writes nothing and runs
nothing. Every source byte, pin, expected value and the instant are arguments.

What it does
    Four source documents each carry one explicit structured current statement.
    Given a pin per source and the expected values, both obtained by the caller
    from outside the sources, it returns the four canonical ``rp11-a3-view/1``
    records. **Nothing else in a source is read**: no prose, heading text, date,
    hash or link is taken to mean anything. A document without the statement, as
    every current and historical repository document is, is refused.

What it does not do
    It builds no anchor, envelope or snapshot and states no provenance. A result
    shows that four byte strings match the pins supplied and say what was
    expected. It does not show who wrote them, that they came from the named
    commit or path, or that nothing newer revokes them. **It authorizes nothing.**
    Prose that withdraws a statement without changing it is not detected.

The statement
    One fenced block, tag ``rp11-a3-current``, holding one canonical JSON line::

        ```rp11-a3-current
        {...}
        ```

    Every source, the plan included, must begin on its first byte with its own
    title (``TITLES``), so leading front matter, a BOM, a blank line or any other
    opening refuses it. Titles are exact, except the handover's, whose text after
    ``# Active handover — `` changes with each handover. Renaming a title refuses
    the source. The statement's position is fixed per role:

    * handover, disposable-server and status: lines 3 to 5, after the title and
      one empty line. Nothing but the title precedes it, so no comment or outer
      fence can enclose it.
    * implementation plan: directly after the single ``## 20. Immediate next
      actions`` heading and one empty line. Text between the title and that
      heading must leave no fence open and hold no comment or line starting with
      ``<``.

    The marker may appear on no other line of the document, so a second block, a
    quoted example or a mention in prose refuses the whole source.

Digest direction (acyclic)::

    records ◀─ source statements ◀─ views ◀─ snapshot ◀─ envelope ◀─ anchor
                     ▲
                source pins (external)

A statement holds no digest of its own document and not the commit that records
it; both come from the pin. No record may pin a source document.

Time
    ``issued <= now < expires``, and ``expires - issued`` at most the supplied
    ``max_lifetime``. The view schema has no time fields: **whoever builds the
    snapshot must keep its window inside ``Projection.issued`` and ``expires``**.
    Nothing downstream enforces that yet.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from types import MappingProxyType
from typing import Mapping

from application.rp11.canonical import CanonicalError, canonical_bytes, parse_canonical

STATEMENT_SCHEMA = "rp11-a3-current/1"
VIEW_SCHEMA = "rp11-a3-view/1"
MARKER = "rp11-a3-current"
PLAN_HEADING = "## 20. Immediate next actions"

# Held equal to the preflight and the input composition by a test; this module
# imports neither, so it cannot construct anything of theirs.
PASS_ID = "C-P5.0-R5-OP1-A"
HOST = "oracle-test"
CAPTURE_ROOT = "/var/lib/fb-rp11/capture-a"
BANDS = ("A0", "A1")

#: Role to (the view's ``source`` value, the document path, where the statement is).
SOURCES = MappingProxyType({
    "view_handover": (
        "docs/review/Handover information", "docs/review/Handover information", "preamble",
    ),
    "view_disposable_server": (
        "docs/operations/disposable-test-server.md",
        "docs/operations/disposable-test-server.md", "preamble",
    ),
    "view_status": (
        "docs/project-management/status.md", "docs/project-management/status.md", "preamble",
    ),
    "view_plan_section_20": (
        "docs/implementation-plan.md#20", "docs/implementation-plan.md", "section-20",
    ),
})

#: Role to the document's first line. The handover's entry is a required prefix.
TITLES = MappingProxyType({
    "view_handover": "# Active handover — ",
    "view_disposable_server": "# Disposable Linux Test Server",
    "view_status": "# Project status",
    "view_plan_section_20": "# Freedom Blades Platform — Master Implementation Plan",
})

#: Bytes per source document; the largest of the four is about 160 KB today.
MAX_SOURCE_BYTES = 1_048_576
MAX_STATEMENT_BYTES = 2_048

_STATEMENT_KEYS = (
    "schema", "set_id", "generation", "role", "source", "state", "prompt_id",
    "prompt_sha256", "pinned_commit", "authority_sha256", "scope", "issued_utc",
    "expires_utc",
)
_SCOPE_KEYS = ("activation_id", "pass_id", "host", "capture_root", "operator", "bands")
_INACTIVE = ("revoked", "superseded", "narrowed")

_HEX64 = re.compile(r"[0-9a-f]{64}")
_COMMIT = re.compile(r"[0-9a-f]{40}")
_IDENTITY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_NAME = re.compile(r"[A-Za-z][A-Za-z0-9 ._-]{0,63}")
_UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")


class ProjectionRefused(ValueError):
    """No view was produced. ``reason`` is a fixed, content-free code and
    ``record`` the role or input it was found in."""

    REASONS = frozenset({
        "expectation", "instant", "pins", "role", "mixed", "not-distinct", "type", "size",
        "digest", "encoding", "section", "block", "not-canonical", "keys", "schema", "value",
        "identity", "generation", "state", "revoked", "superseded", "narrowed", "prompt",
        "commit", "authority", "scope", "future", "expired", "lifetime",
    })

    def __init__(self, reason: str, record: str) -> None:
        if reason not in self.REASONS:
            raise ValueError("unknown projection refusal")
        self.reason = reason
        self.record = record
        super().__init__(f"{reason}: {record}")


def _require(condition: bool, reason: str, record: str) -> None:
    if not condition:
        raise ProjectionRefused(reason, record)


def _matches(pattern: re.Pattern, value: object) -> bool:
    return type(value) is str and pattern.fullmatch(value) is not None


def _generation(value: object) -> bool:
    return type(value) is int and value >= 1


@dataclass(frozen=True, slots=True, kw_only=True)
class SourcePin:
    """One source snapshot as fixed outside it. No defaults, and no provenance:
    the caller must have authenticated it."""

    role: str
    source: str
    source_sha256: str
    #: The commit the snapshot was taken from. Recorded, not verified against Git.
    record_commit: str
    generation: int

    def __post_init__(self) -> None:
        _require(type(self.role) is str and self.role in SOURCES, "role", "pin")
        _require(
            type(self.source) is str and self.source == SOURCES[self.role][0], "role", self.role
        )
        _require(
            _matches(_HEX64, self.source_sha256) and _matches(_COMMIT, self.record_commit)
            and _generation(self.generation),
            "pins", self.role,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Expectation:
    """What every statement must say, from outside the sources. No defaults.

    It deliberately does not take the pin envelope: the envelope pins the views
    this module produces."""

    set_id: str
    generation: int
    prompt_id: str
    prompt_sha256: str
    #: The implementation commit a pass would run, not the commit recording the sources.
    pinned_commit: str
    authority_sha256: str
    activation_id: str
    operator: str
    max_lifetime: timedelta

    def __post_init__(self) -> None:
        _require(
            _matches(_IDENTITY, self.set_id) and _generation(self.generation)
            and _matches(_IDENTITY, self.prompt_id) and _matches(_HEX64, self.prompt_sha256)
            and _matches(_COMMIT, self.pinned_commit)
            and _matches(_HEX64, self.authority_sha256)
            and _matches(_IDENTITY, self.activation_id) and _matches(_NAME, self.operator)
            and type(self.max_lifetime) is timedelta and self.max_lifetime > timedelta(0),
            "expectation", "expectation",
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Projection:
    """The four view records. **Not current state, an anchor or a grant.**"""

    #: Role to canonical view bytes.
    views: Mapping[str, bytes]
    set_id: str
    generation: int
    record_commit: str
    #: The statements' own window.
    issued: datetime
    expires: datetime


# --- the source document ---------------------------------------------------------------


def _unenclosed(lines: list[str], role: str) -> None:
    """Refuse if ``lines`` could enclose what follows them."""
    fence = None
    for line in lines:
        _require("<!--" not in line and not line.lstrip().startswith("<"), "section", role)
        match = _FENCE.fullmatch(line)
        if match is None:
            continue
        run, rest = match.groups()
        if fence is None:
            if not (run[0] == "`" and "`" in rest):
                fence = run
        elif run[0] == fence[0] and len(run) >= len(fence) and not rest.strip():
            fence = None
    _require(fence is None, "section", role)


def _titled(line: str, role: str) -> bool:
    """Whether ``line`` is the role's own plain title."""
    title = TITLES[role]
    if role != "view_handover":
        return line == title
    return line.startswith(title) and bool(line[len(title):].strip()) and "<" not in line


def _statement_line(data: bytes, role: str) -> str:
    """The one JSON line of the one statement block, at the role's fixed position."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise ProjectionRefused("encoding", role) from None
    _require("\r" not in text and "\0" not in text, "encoding", role)
    lines = text.split("\n")
    _require(_titled(lines[0], role), "section", role)
    if SOURCES[role][2] == "preamble":
        heading = 0
    else:
        headings = [i for i, line in enumerate(lines) if line == PLAN_HEADING]
        _require(len(headings) == 1, "section", role)
        heading = headings[0]
        _unenclosed(lines[:heading], role)
    marked = [i for i, line in enumerate(lines) if MARKER in line]
    start = heading + 2
    # Exactly the opening fence and the JSON line's schema value.
    _require(marked == [start, start + 1], "block", role)
    _require(
        lines[heading + 1] == "" and start + 2 < len(lines)
        and lines[start] == f"```{MARKER}" and lines[start + 2] == "```",
        "block", role,
    )
    return lines[start + 1]


def _statement(data: bytes, role: str) -> dict:
    line = _statement_line(data, role)
    _require(line.isascii(), "not-canonical", role)
    _require(len(line) <= MAX_STATEMENT_BYTES, "size", role)
    try:
        document = parse_canonical(line.encode("ascii") + b"\n")
    except CanonicalError:
        raise ProjectionRefused("not-canonical", role) from None
    _require(type(document) is dict and set(document) == set(_STATEMENT_KEYS), "keys", role)
    _require(document["schema"] == STATEMENT_SCHEMA, "schema", role)
    return document


def _instant(value: object, role: str) -> datetime:
    _require(_matches(_UTC, value), "value", role)
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise ProjectionRefused("value", role) from None


def _judge(
    document: dict, role: str, expectation: Expectation, now: datetime
) -> tuple[datetime, datetime]:
    _require(
        document["role"] == role and document["source"] == SOURCES[role][0], "role", role
    )
    state = document["state"]
    if state != "active":
        raise ProjectionRefused(state if state in _INACTIVE else "state", role)
    _require(document["set_id"] == expectation.set_id, "identity", role)
    _require(
        _generation(document["generation"]) and document["generation"] == expectation.generation,
        "generation", role,
    )
    _require(
        (document["prompt_id"], document["prompt_sha256"])
        == (expectation.prompt_id, expectation.prompt_sha256),
        "prompt", role,
    )
    _require(document["pinned_commit"] == expectation.pinned_commit, "commit", role)
    _require(document["authority_sha256"] == expectation.authority_sha256, "authority", role)
    scope = document["scope"]
    _require(type(scope) is dict and set(scope) == set(_SCOPE_KEYS), "keys", role)
    _require(
        scope == {
            "activation_id": expectation.activation_id,
            "pass_id": PASS_ID,
            "host": HOST,
            "capture_root": CAPTURE_ROOT,
            "operator": expectation.operator,
            "bands": list(BANDS),
        },
        "scope", role,
    )
    issued = _instant(document["issued_utc"], role)
    expires = _instant(document["expires_utc"], role)
    _require(issued < expires, "value", role)
    _require(expires - issued <= expectation.max_lifetime, "lifetime", role)
    _require(issued <= now, "future", role)
    _require(now < expires, "expired", role)
    return issued, expires


# --- the projection --------------------------------------------------------------------


def project_views(
    pins: tuple[SourcePin, ...],
    sources: Mapping[str, bytes],
    expectation: Expectation,
    *,
    now: datetime,
) -> Projection:
    """All four views, or ``ProjectionRefused``. There is no partial result.

    ``pins`` and ``sources`` must name exactly the four roles. ``now`` must be an
    aware UTC instant."""
    _require(type(expectation) is Expectation, "expectation", "expectation")
    _require(
        isinstance(now, datetime) and now.utcoffset() == timedelta(0), "instant", "now"
    )
    _require(
        type(pins) is tuple and all(type(p) is SourcePin for p in pins), "pins", "pins"
    )
    by_role = {pin.role: pin for pin in pins}
    _require(len(pins) == len(by_role) == len(SOURCES), "role", "pins")
    _require(len({p.record_commit for p in pins}) == 1, "mixed", "pins")
    _require(all(p.generation == expectation.generation for p in pins), "generation", "pins")
    record_commit = pins[0].record_commit
    # A statement cannot name the commit that contains it.
    _require(record_commit != expectation.pinned_commit, "commit", "pins")
    _require(len({p.source_sha256 for p in pins}) == len(pins), "not-distinct", "pins")
    _require(set(sources) == set(SOURCES), "role", "sources")

    # Each source is taken once. All are bounded before any is hashed, and all
    # match their pins before any is parsed.
    bodies = {role: sources[role] for role in SOURCES}
    for role, data in bodies.items():
        _require(type(data) is bytes, "type", role)
        _require(0 < len(data) <= MAX_SOURCE_BYTES, "size", role)
    for role, data in bodies.items():
        _require(hashlib.sha256(data).hexdigest() == by_role[role].source_sha256, "digest", role)

    views: dict[str, bytes] = {}
    window = None
    for role, data in bodies.items():
        document = _statement(data, role)
        stated = _judge(document, role, expectation, now)
        # One publication: the four windows are one window.
        _require(window is None or stated == window, "mixed", role)
        window = stated
        views[role] = canonical_bytes({
            "schema": VIEW_SCHEMA,
            "role": role,
            "source": by_role[role].source,
            "source_sha256": by_role[role].source_sha256,
            **{
                key: document[key]
                for key in (
                    "generation", "state", "prompt_id", "prompt_sha256", "pinned_commit",
                    "authority_sha256", "scope",
                )
            },
        })
    return Projection(
        views=MappingProxyType(views),
        set_id=expectation.set_id,
        generation=expectation.generation,
        record_commit=record_commit,
        issued=window[0],
        expires=window[1],
    )


__all__ = [
    "Expectation",
    "MARKER",
    "MAX_SOURCE_BYTES",
    "PLAN_HEADING",
    "Projection",
    "ProjectionRefused",
    "SOURCES",
    "STATEMENT_SCHEMA",
    "SourcePin",
    "TITLES",
    "project_views",
]
