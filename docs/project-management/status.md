# Project status

## Current position — 2026-12-07

Baseline v1.9 is active: implementation and full disposable-server testing on
`oracle-test` are authorized. Phase 3 and Phase 4 gates are approved; Phase 5
implementation continues. **No RP-11 or Route 3 code slice is assigned, and no
operational or production act is authorized.** The
[active handover](../review/Handover%20information) is the assignment and safety
boundary.

## RP-11 set-bound recovery and marker revocation

* **Approved** by Peter on 2026-12-07, as policy and design only: the
  [retry and manual-recovery policy](../review/rp11-held-lock-evidence-publication-contract.md#57-owner-approved-retry-and-manual-recovery-policy--2026-12-07),
  [D1–D10](../review/rp11-marker-revocation-set-bound-recovery-proposal.md#2-decisions-d1-to-d10)
  and
  [OQ-1 to OQ-10](../review/rp11-set-bound-reconciliation-revocation-contract.md#111-peters-decisions-on-oq-1-to-oq-10--2026-12-07).
* **Draft, not accepted:** the
  [implementation contract](../review/rp11-set-bound-reconciliation-revocation-contract.md)
  (committed at `0ace57d`). **Current gate:** independent Codex read-only re-review.
* **Not implemented.** Before any real use,
  [prerequisites P-1 to P-7](../review/rp11-set-bound-reconciliation-revocation-contract.md#112-prerequisites-before-any-real-use)
  must exist, reviewed; none does. The operator is not named and authentication is
  undecided
  ([still open](../review/rp11-set-bound-reconciliation-revocation-contract.md#113-still-not-decided)).

## RP-11 delivered precursors and gates

* The evidence observers, loader, reviews, writer, held-lock publication and marker
  precursors are implemented, **inert and unwired**, each accepted for its own slice
  only. Trust model `/10` is pinned. Index:
  [handover, implemented precursors](../review/Handover%20information#rp-11-implemented-precursors).
* Latest behavioral evidence (nonce remediation, `3357150`): 2,820 passed, 0
  skipped, local focused selection supplied by the maintainer. The canonical suites,
  `oracle-test` and the real `root:root` path were not run.
* **Standing:** every evidence blocker and `HOST_UNATTESTED`; no wiring; no reviewed
  rehearsal executor or residual-evidence procedure; RP-10 open; no A-2, A-5 or
  AUTH grant in force; `run_pass_a` never called.
* `/opt/freedom-blades` as `root:root` `0755` on `oracle-test` is a selected
  disposition, **not current host state**.

## Route 3: S4.1 executed; acceptance incomplete

As last recorded on production, 2026-11-20; not re-observed since.

* S1 (STOP-A), the attended reboot with G1 to G6, S3 (STOP-B) and S4.1 are done;
  the supervisor was active and ready.
* Probes 1 and 4 passed. Probes 2 and 6 are blocked by the absent production
  capture unit and consume evidence; probes 3 and 5 are unrun.
* **Open security item:** the temporary broad sudo grant of the S4 window is not
  confirmed removed.
* Bounded, attended migration/cutover evidence use only. No reboot without the
  prepared probe 3 sequence. Production capture-unit deployment is separate,
  unimplemented work. Record:
  [handback §16](../review/route-3-production-readiness-handback.md).

## Baseline and last full runs

**Production baseline** (as recorded 2026-11-18): Ubuntu 26.04.1, Python 3.14.4,
PostgreSQL 18.6, Caddy 2.11.9, Node 24.22.2; worker, bot, PostgreSQL and Caddy
active, `freedom-web` inactive.

**Suite figures** belong only to the tree that was run
([`.agents/AGENTS.md`](../../.agents/AGENTS.md), *Running the suites*). This
documentation synchronization of 2026-12-07 ran no behavioral suite.

## History

Every earlier status entry, including each dated RP-11 slice and the Route 3 and
Pass A narrative, is preserved verbatim in
[`status-through-2026-12-07-rp11-revocation-contract-draft.md`](status-through-2026-12-07-rp11-revocation-contract-draft.md),
indexed in the [status archive](status-archive/README.md). It is evidence, not
current authority.

[Active handover](../review/Handover%20information) ·
[Active delivery plan](active-delivery-plan.md) ·
[Decision register](decision-register.md) ·
[Implementation plan](../implementation-plan.md) ·
[Provisioning runbook](../operations/executor-supervisor-provisioning-runbook.md) ·
[Reboot and continuation runbook](../operations/production-reboot-and-route-3-continuation-runbook.md)
