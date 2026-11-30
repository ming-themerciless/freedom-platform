"""The active deployment layout names the platform, not its original adapter."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

ACTIVE_PATH_FILES = (
    ROOT / ".env.example",
    ROOT / "README.md",
    ROOT / "design-prototype" / "README.md",
    ROOT / "infra" / "caddy" / "freedom-blades-test.caddy",
    ROOT / "infra" / "staging" / "enable-test-site.sh",
    ROOT / "infra" / "staging" / "portal-run.sh",
    ROOT / "infra" / "staging" / "setup-portal-host.sh",
    ROOT / "infra" / "systemd" / "freedom-bot.service.tmpl",
    ROOT / "infra" / "systemd" / "freedom-web.service.tmpl",
    ROOT / "infra" / "systemd" / "freedom-worker.service.tmpl",
    ROOT / "docs" / "operations" / "break-glass-credential-custody.md",
    ROOT / "docs" / "operations" / "foundry-snapshot-import.md",
    ROOT / "docs" / "operations" / "foundry-snapshot-submission.md",
    ROOT / "docs" / "operations" / "portal-discord-setup.md",
    ROOT / "docs" / "operations" / "topology.md",
    ROOT / "docs" / "operations" / "web-portal.md",
)


def test_active_deployment_files_do_not_name_legacy_roots():
    legacy = ("/opt/discord-bots", "/srv/freedom/", "/etc/freedom-web")
    findings = []
    for path in ACTIVE_PATH_FILES:
        text = path.read_text()
        for value in legacy:
            if value in text:
                findings.append(f"{path.relative_to(ROOT)}: {value}")
    assert not findings, "active deployment paths still use the legacy layout:\n" + "\n".join(findings)


def test_canonical_layout_is_wired_into_active_deployment_files():
    combined = "\n".join(path.read_text() for path in ACTIVE_PATH_FILES)
    for required in (
        "/opt/freedom-blades/platform",
        "/opt/freedom-blades/runtime/venv-bot",
        "/opt/freedom-blades/runtime/venv-web",
        "/srv/freedom-blades/snapshots",
        "/srv/freedom-blades/web",
        "/etc/freedom-blades",
    ):
        assert required in combined, f"active deployment files do not carry {required}"


MANDATORY_ENTRY_POINTS = (
    ROOT / ".agents" / "AGENTS.md",
    ROOT / "AGENTS.md",
    ROOT / "CLAUDE.md",
)


def test_mandatory_entry_points_do_not_contain_independent_rsync_recipes():
    """DS-R2-2: Operational sync instructions must live solely in disposable-test-server.md."""
    findings = []
    for path in MANDATORY_ENTRY_POINTS:
        text = path.read_text(encoding="utf-8")
        if "rsync " in text:
            findings.append(str(path.relative_to(ROOT)))
    assert not findings, f"Entry points contain independent rsync recipes: {findings}"


def test_mandatory_entry_points_do_not_claim_postgres_18_is_authoritative():
    """DS-R2-2: PostgreSQL 16 is the authoritative lane; 18 must not be claimed authoritative."""
    findings = []
    for path in MANDATORY_ENTRY_POINTS:
        text = path.read_text(encoding="utf-8")
        if "PostgreSQL 18 with local test database" in text or "PostgreSQL 18 as authoritative" in text:
            findings.append(str(path.relative_to(ROOT)))
    assert not findings, f"Entry points claim PostgreSQL 18: {findings}"


def test_mandatory_entry_points_reference_canonical_disposable_server_doc():
    """DS-R2-2: Entry points must point to docs/operations/disposable-test-server.md."""
    for path in MANDATORY_ENTRY_POINTS:
        text = path.read_text(encoding="utf-8")
        assert "docs/operations/disposable-test-server.md" in text, (
            f"{path.relative_to(ROOT)} does not link to canonical docs/operations/disposable-test-server.md"
        )


def _flat(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def test_agent_roles_are_canonical_and_reachable_from_the_codex_entry_point():
    """C-AGENT-2: one canonical role rule, general rather than package-specific."""
    canonical = _flat(ROOT / ".agents" / "AGENTS.md")
    assert "### Implementer and reviewer roles" in canonical
    assert "**Claude Code is the implementer.**" in canonical
    assert "**Codex is strictly the independent reviewer.**" in canonical
    assert "It never edits the working tree" in canonical

    assert "Implementer and reviewer roles" in _flat(ROOT / "AGENTS.md")

    plan = (ROOT / "docs" / "implementation-plan.md").read_text(encoding="utf-8")
    section = " ".join(plan.split("\n### 16.4 ", 1)[1].split("\n## ", 1)[0].split())
    assert "Implementer and reviewer roles" in section
    assert "all work under this plan" in section
    assert "For the active RP-11 capture-service implementation, use Claude Code" not in section


def test_the_checkout_parent_disposition_is_recorded_as_selected_not_as_host_state():
    """C-RP11-OWNER-LIFETIME-PARENT: ``/opt/freedom-blades`` as ``root:root`` ``0755``
    is a selected future ``oracle-test`` disposition. It is not observed or
    provisioned state and authorizes no host act. This reads documents only. Once
    the host is observed or provisioned under its own authority, revise this with
    the records."""
    candidate = (
        ROOT / "docs" / "review" / "rp11-single-host-layout-issuance-candidate.md"
    ).read_text(encoding="utf-8")
    section = " ".join(candidate.split("\n### 2.1 ", 1)[1].split("\n## ", 1)[0].split())
    for phrase in (
        "`/opt/freedom-blades` is to be `root:root`, mode `0755`",
        "**This is a selected disposition, not a statement about the host.**",
        "The last record is `ubuntu:ubuntu 755`; nothing has been observed since or changed.",
        "It applies to `oracle-test` only",
        "**Fresh host observation**",
        "**Impact verification**",
        "**Rehearsal**",
        "**Separately authorized provisioning.**",
        "**Stop rule.**",
        "No alternate is approved.",
    ):
        assert phrase in section, phrase

    handover = (ROOT / "docs" / "review" / "Handover information").read_text(encoding="utf-8")
    decisions = " ".join(
        handover.split("**Two owner decisions", 1)[1].split("**Local layout and issuance", 1)[0].split()
    )
    for phrase in (
        "**Not current host state.**",
        "separately authorized provisioning",
        "No gate closes and no host act is authorized.",
    ):
        assert phrase in decisions, phrase

    for rel in (
        "docs/implementation-plan.md",
        "docs/project-management/active-delivery-plan.md",
        "docs/project-management/status.md",
    ):
        assert "not current host state" in _flat(ROOT / rel).lower(), rel


def test_current_documents_give_the_reviewer_no_implementation_fallback():
    """C-AGENT-2: with Claude unavailable, Codex reviews read-only and changes nothing."""
    for rel in (
        ".agents/AGENTS.md",
        "docs/implementation-plan.md",
        "docs/project-management/active-delivery-plan.md",
        "docs/review/Handover information",
    ):
        text = _flat(ROOT / rel)
        assert "documentation or review work" not in text, rel
        assert "documentation/review work" not in text, rel
