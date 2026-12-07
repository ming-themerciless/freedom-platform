# Active delivery plan — implementation-first baseline v1.9

Status: approved and active; RP-11 recovery/revocation implementation contract is a draft awaiting independent re-review, with no code slice assigned; Route 3 S4.1 executed and S4 acceptance incomplete (2026-12-07)

Owner and acceptance authority: Peter Duscha

## Working rules

- Deliver small implementation slices and prove them with executable tests.
- Use `oracle-test` for every required test level, including root/systemd,
  PostgreSQL, failure injection, reboot and recovery work.
- Production and staging access or mutation require separate explicit
  authority. Never use real secrets or player data on the disposable host.
- Reversible technical details may be selected and tested by the implementer.
  Ask Peter before changing product scope, data authority,
  authorization/privacy policy, destructive production behavior, irreversible
  architecture or production activation.
- Use one concise handback per slice. Historical prompts and remediation
  records are evidence, not current authority.
- For all work, Claude Code implements and owns every agent working-tree change;
  Codex only reviews, read-only. Every Codex finding returns to Claude and is
  re-reviewed until clear. The rule is in `.agents/AGENTS.md` (*Implementer and
  reviewer roles*); the loop is
  [implementation-plan §16.4](../implementation-plan.md#164-claude-implementation-and-codex-review-loop).
  Do not ask Peter to proceed between steps already within the authorized
  slice. Respect all separate operational and production gates.

## Current delivery position

**No code slice is assigned.** Nothing operational or production is authorized.

### RP-11 set-bound recovery and marker revocation

| Step | State |
|---|---|
| Retry and manual-recovery policy | Approved 2026-12-07 ([§5.7](../review/rp11-held-lock-evidence-publication-contract.md#57-owner-approved-retry-and-manual-recovery-policy--2026-12-07)) |
| Design decisions D1–D10 | Approved 2026-12-07, design only ([proposal §2](../review/rp11-marker-revocation-set-bound-recovery-proposal.md#2-decisions-d1-to-d10)) |
| Open questions OQ-1 to OQ-10 | Decided 2026-12-07, design only ([§11.1](../review/rp11-set-bound-reconciliation-revocation-contract.md#111-peters-decisions-on-oq-1-to-oq-10--2026-12-07)) |
| [Implementation contract](../review/rp11-set-bound-reconciliation-revocation-contract.md) | **Draft, not accepted; current gate: independent Codex re-review** |
| [Slices 1 to 3](../review/rp11-set-bound-reconciliation-revocation-contract.md#10-slices-in-dependency-order) | Not assigned, not implemented |
| [Real-use prerequisites P-1 to P-7](../review/rp11-set-bound-reconciliation-revocation-contract.md#112-prerequisites-before-any-real-use) | None exists |

The slices would be inert and synthetically tested. They would deliver no caller,
operator naming, authentication or host observation.

### RP-11 delivered work and standing gates

The evidence and marker precursors up to held-lock publication (`757ec2a`,
`3357150`) are inert and unwired; trust model `/10` is pinned. Every blocker and
`HOST_UNATTESTED` remain. Rehearsal, provisioning, source acquisition, A-2/AUTH,
SA-2 build or install, service activation and `run_pass_a` are each separately
gated; RP-10 is open. `/opt/freedom-blades` as `root:root` `0755` is selected for
`oracle-test` and is not current host state. Detail:
[active handover](../review/Handover%20information).

### Route 3

S1, the attended reboot with G1 to G6, S3 and S4.1 are executed. **Remaining:**

1. Confirm removal of the temporary broad sudo grant of the S4 window (open
   security item, attended).
2. Define, review and separately authorize the production capture-unit deployment
   (command, sandbox, timeout, identity, activation procedure).
3. Run probes 2 and 6 with a genuine pass and evidence; prepare probe 3
   (controlled reboot) and probe 5.

Use stays bounded to authorized, attended migration/cutover evidence activations.
The executor coordinator, start orchestration, automatic attestation, production
capture-unit policy and deployment, migration/cutover and RB-1 are unassigned
unless separately approved and staffed.

### Production baseline

Ubuntu 26.04.1, Ubuntu Python 3.14.4 and Ubuntu PostgreSQL 18.6. Peter's
pre-production currency policy (implementation plan §14.1) stands: supported OS,
database, runtimes and dependencies are brought current before the platform begins
production use, without waiving backup, recovery, observation or review evidence.

## Evidence and boundaries

- Evidence is in each slice's handback and the cumulative
  [Route 3 handback](../review/route-3-production-readiness-handback.md). Quote a
  suite figure only for the tree that was run.
- Discord remains the community platform and identity/integration source. Only
  the legacy Freedom bot is eventually retired under implementation-plan §15.2
  after the full completion criteria are met.

## History

The previous plan, with every dated RP-11 slice, Route 3 and G1 record, is
preserved verbatim in
[`active-delivery-plan-through-2026-12-07-rp11-revocation-contract-draft.md`](active-delivery-plan-through-2026-12-07-rp11-revocation-contract-draft.md).
It and its predecessors are indexed in the
[plan archive](active-delivery-plan-archive/README.md) and are evidence, not
authority.

[Active handover](../review/Handover%20information) ·
[Current status](status.md) ·
[Decision register](decision-register.md) ·
[Implementation plan](../implementation-plan.md) ·
[Reboot and continuation runbook](../operations/production-reboot-and-route-3-continuation-runbook.md)
