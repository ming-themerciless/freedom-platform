# Review records

The active assignment and safety boundary are always in
[`Handover information`](Handover%20information). The current delivery state is
in the [active delivery plan](../project-management/active-delivery-plan.md) and
[status](../project-management/status.md).

## Current RP-11 records

Current gate: independent read-only re-review of the **draft, unaccepted**
implementation contract. No code slice is assigned and nothing operational is
authorized.

- [Set-bound reconciliation and marker revocation contract](rp11-set-bound-reconciliation-revocation-contract.md)
  (draft; OQ decisions and real-use prerequisites in §11)
- [Revocation and set-bound recovery proposal](rp11-marker-revocation-set-bound-recovery-proposal.md)
  (D1–D10 approved as design only)
- [Held-lock evidence publication contract](rp11-held-lock-evidence-publication-contract.md)
  (§5.7 retry and manual-recovery policy; §10 open decisions)
- [Mount residual trust model](rp11-mount-residual-trust-model.md) (digest-pinned,
  version `/10`)
- [Issuance rehearsal contract](rp11-issuance-rehearsal-contract.md) (preconditions
  unmet; no rehearsal authorized)
- [Single-host Pass A amendment candidate](rp11-single-host-pass-a-amendment-candidate.md)
  (§14 policy decisions D-1 to D-10, distinct from D1–D10)
- Precursor handbacks: indexed in the
  [active handover](Handover%20information#rp-11-implemented-precursors)

## Current Route 3 and production records

- [Cumulative production-readiness handback](route-3-production-readiness-handback.md):
  evidence record; §6 holds the read-only v2 production checklist (S2.3), §16 the
  S1, reboot, S3 and S4.1 results
- [Production checklist v2 in handback §6](route-3-production-readiness-handback.md#6-production-specific-read-only-fact-checklist)
- [Accepted provisioning runbook](../operations/executor-supervisor-provisioning-runbook.md):
  the sole executable authority for every Route 3 block
- [Reboot and continuation runbook](../operations/production-reboot-and-route-3-continuation-runbook.md):
  the gate order used for the 2026-11-18 reboot
- [Capture-unit installer mechanics handback](rp11-capture-unit-installer-handback.md)
- [Executor implementation handback](route-3-executor-oc-implementation-handback.md)
- [Ubuntu 26.04 / PostgreSQL 18 production-upgrade handback](production-ubuntu-26-04-upgrade-handback.md)
  and [prerequisites](production-ubuntu-26-04-upgrade-prerequisites.md)
- [Disposable-server runbook](../operations/disposable-test-server.md)

S1, S3 and S4.1 have been executed. S4 acceptance is incomplete (probes 2, 3, 5
and 6), and the S4 window's temporary broad sudo grant is not confirmed removed.
These links authorize no production act.

## Completed prompt archives

- [Production-baseline and Route 3 release-record prompts, November 2026](archive/production-baseline-and-route-3-release-2026-11/README.md)
  (the former paths of the moved prompts hold short compatibility records)
- [Production inspection and provisioning-plan remediation, November 2026](archive/route-3-production-provisioning-2026-11/README.md)
- [Production-readiness prompt package, October 2026](archive/route-3-production-readiness-2026-10/README.md)
- [Review archive index](archive/README.md)

All other dated prompts, reviews, handbacks, evidence records and snapshots in
this directory are historical evidence unless the active handover explicitly
links them as current. Historical material creates no authority and no new
development gate.

[Archived predecessor index, 2026-12-07](review-index-through-2026-12-07-rp11-revocation-contract-draft.md) ·
[Archived predecessor index, 2026-11-15](review-index-through-2026-11-15-route-3-s0a-attestation.md) ·
[Archived predecessor index, 2026-10-24](review-index-through-2026-10-24-route-3-production-readiness.md) ·
[Handover archive](handover-archive/README.md)
