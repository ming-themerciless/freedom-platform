# RP-11 host attestation contract precursor — handback

2026-11-30 · Implementer: Claude · Codex R1 found two blocking findings; both
remediated. **Codex final re-review: no unresolved implementation or safety
finding** (§5a) · inert and unwired.

**Superseded in part (2026-11-30).** The owner has since decided that a release
may not rest on undertakings alone. The post-release confirmation described here
is removed, the pre-issue schema is `/2` and the trust model is `/3`: see the
[activation marker handback](rp11-activation-marker-handback.md). This document
is the record of the earlier slice.

**No host was observed, no attestation or evidence exists and no gate closes.**
`mount-residual-host-unattested` still refuses every issue, release and impact
judgement.

## 0. Codex R1 and remediation

| Finding | Remediation |
|---|---|
| **R1-1 (blocking).** A pre-swap record accepted TM-7 and TM-8 as `met`, although TM-7 runs to the release read-back and the bytes TM-8 covers are not yet stored, or made, when it is created | Two record types. The **pre-issue record** (`rp11-host-pre-issue-attestation/1`) states outcomes for TM-1 to TM-6 and only `undertaken` / `not-undertaken` for TM-7 and TM-8; those entries have no outcome or evidence field, so a completion cannot be written. The **post-release confirmation** (`rp11-host-post-release-confirmation/1`) names the pre-issue record's digest and the release read-back instant, is observed no earlier than it, and passes only `held-through-release-read-back` (TM-7) and `held-as-of-observation` (TM-8). The single `rp11-host-attestation/1` record is refused |
| **R1-2 (blocking).** `evidence_sha256` was checked for form only, so any digest passed | Both judgements require the evidence bytes, one `Evidence(assumption, raw)` per observed assumption of the phase, in order. SHA-256 and length are computed from the bytes and the whole identity tuple is compared with the record's. Absent, extra, duplicated, reordered or different bytes refuse, as do equal bytes offered for two assumptions or reused from the pre-issue phase |

No observation, collector, evidence format or wiring was added.

## 1. Delivered

* `tools/rp11_host_attestation_contract.py`: pure, imported by nothing, builds no
  record. `pre_issue_problems` and `confirmation_problems` judge stated canonical
  bytes and return fixed codes. **An empty pre-issue result shows nothing about
  TM-7 or TM-8 beyond an undertaking.**

  | Bound | Compared with |
  |---|---|
  | trust-model version and file SHA-256 | the pins in `rp11_residual_acceptance`, not a caller's value |
  | host identity: node name, machine id digest, boot id digest | required argument |
  | attempt id and start | required argument |
  | residual snapshot and acceptance digests (pre-issue also the collection instants) | the evidence, which is first judged for this table and attempt; an `open` finding stops |
  | attestor identity and role | `attestor` (pre-issue), `confirmer` (confirmation); both required |
  | evidence digest and length of each observed assumption | computed from the supplied bytes |
  | pre-issue: TM-1 to TM-6 | `met`, `not-met` or `not-determined`; only `met` passes |
  | pre-issue: TM-7, TM-8 | `undertaken` or `not-undertaken`; only `undertaken` passes |
  | pre-issue: TM-5's required statement | user namespaces `enabled` or `disabled`, restriction, kernel release |
  | confirmation: the pre-issue record | judged again with the read-back instant as `now`; its digest must equal the named one |
  | confirmation: read-back instant | required argument; attempt start ≤ read-back ≤ observation start ≤ end ≤ attestation ≤ now |

  Missing, extra, duplicated, non-canonical, boolean or wrongly typed content is
  refused. There is no boolean field or argument.
* **Wording.** The rehearsal condition
  `mount-residuals-cleared-for-this-table-in-this-attempt` was false: nothing
  clears a residual. It is replaced by `no-open-mount-residual-finding` and
  `unsupported-mount-residuals-accepted-for-this-table-in-this-attempt`, in
  contract version `rp11-issuance-rehearsal/2`; `/1` evidence is refused.
  `layout-observed` stays as a step name, now stated to be no observation. It
  still cannot pass, because `no-policy-host-problem` cannot hold. Candidate
  §2.1, §4 and §8 and the rehearsal contract were aligned, and superseded
  statements in two earlier handbacks are marked.
* **Guards.** One-file scope declaration with its narrowness test. The importer
  tests of the policy and the acceptance module now name the new importer.
  Policy and acceptance changes are comments and docstrings only.

## 2. Choices to check

Reversible technical choices, made here:

* The boot id is part of the host identity, so a restart is another host (TM-7:
  the code otherwise detects no restart). A restart after the release and before
  the confirmation therefore refuses the confirmation too.
* Before issue, the residual collection and the host observation must have
  started at most 15 minutes before judgement. This reuses the bound TM-7 states
  for an issue's snapshot. It is a freshness limit, not retention.
* The confirmation applies the same bound **at the read-back instant**. TM-7
  states it for the swap, which precedes the read-back, so this is slightly
  stricter. The confirmation itself has no age limit.
* Observation must start within the current attempt, so a record is not reused
  across attempts. The pre-issue attestation follows the acceptance it names.
* Evidence is opaque `bytes`, 1 to 65,536 each, compared exactly. No canonical
  content form is defined, because defining one would define the observations.
* Equal evidence bytes for two assumptions refuse, even if one observation could
  honestly support both.
* TM-8 is never recorded as complete: it has no end, so its passing word is
  bounded to the observation instant.
* No ordering against the issue lock is defined: that belongs to the wiring.

## 3. Undecided — not chosen here

| Question | State | Who |
|---|---|---|
| **Whether a release may rest on TM-1 to TM-6 plus undertakings.** The trust model says each assumption needs a real-host attestation; for TM-7 and TM-8 none can exist before the release | undecided; must be answered before any wiring or removal of the hard stop | owner |
| What follows from a confirmation that fails or is never made | undecided; it cannot undo a release | owner |
| Where records, evidence, snapshot and acceptance bytes are kept | undecided; TM-8 states the protection the last two need | owner |
| Which process or person writes them; nothing saves any today | undecided | owner |
| Retention period and disposal | undecided | owner |
| Which identity and role may attest or confirm, and whether they may be the same | undecided; the contract only requires equality with stated ones | owner |
| Whether the owner approves for each issue | undecided | owner |
| Whether a record digest enters the approval or current record | undecided | owner, then review |
| Whether TM-8 should name the attestation records and evidence; its pinned text names snapshot and acceptance bytes only | not changed; a new record version would be needed | owner, then review |
| How host identity, outcomes, evidence and the read-back instant are obtained | no procedure or collector | later reviewed procedure, own host authority |
| Wiring into the policy and removal of the hard stop | not done | later reviewed change |

TM-8 states that the location, writer and retention are not decided. Until they
are, a confirmer has no sound basis to record `held-as-of-observation`. The code
cannot check this.

## 4. Limits

* All content is stated. A digest does not show who wrote the bytes; fabricated
  records with fabricated evidence bytes that match return no problem. Binding
  shows that the bytes named are the bytes supplied, **not that they are evidence
  of anything**. Both come from the caller. That is why it lifts nothing.
* Evidence content is not read, so it is not bound to a host, attempt or instant
  except through the record that names it. Reuse of bytes from another attempt is
  not detected. TM-5's statement is not checked against TM-5's evidence.
* The read-back instant is stated. A false one, before any release, is not
  detected, and nothing binds the confirmation to a released record's bytes.
* The confirmation says nothing about the storage of its own bytes, or about
  anything after its observation. TM-7's longer reach for the checkout-parent
  impact judgement (until the change is made) has no confirmation phase.
* The trust-model file is unchanged, so its pin is too. Its §6 still says the
  attestation's content and binding are not defined. This precursor is a draft of
  both, not an accepted definition; changing §6 is a new record version and was
  not done.

## 5. Verification

Claude, after the R1 remediation, locally as an unprivileged user,
`TEST_DATABASE_URL` unset, invented bytes and synthetic trees only. Interpreter
`/opt/freedom-blades/runtime/venv-web/bin/python`, `-m pytest -q -rs -p no:cacheprovider`.

| Check | Result |
|---|---|
| `test_rp11_host_attestation_contract.py`, `test_rp11_residual_acceptance.py`, `test_rp11_issuance_policy.py`, `test_rp11_mount_residual.py`, `test_rp11_issuance_contract.py`, `test_rp11_publication_review.py` | **2,080 passed**, 0 failed, 0 skipped (1,125 of them in the contract's module) |
| the observer's one containment test (`test_the_observer_is_read_only_and_has_only_one_unwired_importer`) | **1 passed** |
| scope guards `tests/web/test_p3_4_static_assets.py`, `tests/test_filesystem_layout.py` | **131 passed**, 0 skipped |
| `tests/test_rejected_scope_absent.py`, `tests/test_storage_claim_vocabulary.py` | **386 passed, 2 failed, 7 skipped** (`TEST_DATABASE_URL` not configured) |
| `git diff --check` | clean (tracked files; it does not cover untracked ones) |

The two failures are the ones earlier slices disclosed: the local `jeepney`
module is missing, and the "nothing is saved" wording at line 90 of the
[approval procedure](../operations/rp11-current-approval-procedure.md). Neither
file involved was edited here.

Not run: the rest of `test_rp11_issuance_observer.py` and
`test_rp11_current_approval.py`, which read the test process's own real `/proc`;
the canonical suites; anything on `oracle-test`.

## 5a. Codex final re-review

Codex re-reviewed the R1 remediation, as relayed to Claude with this
documentation task. **Final disposition: no unresolved implementation or safety
finding.**

Source review accepts that:

* the pre-issue record cannot state TM-7 or TM-8 complete;
* the post-release confirmation is bounded;
* the exact evidence bytes are required, and their identities are recomputed and
  compared whole;
* the policy remains unwired and `HOST_UNATTESTED` is unchanged.

| Codex independent run | Result |
|---|---|
| the six focused modules of §5 | **2,080 passed** in 5.94s |
| the observer containment test with the static-assets and filesystem scope guards | **132 passed** in 1.56s |
| the rejected-scope and storage-vocabulary guards | **386 passed, 7 expected database skips, 2 failed** in 6.02s; both unrelated and already disclosed (missing local `jeepney`; [approval procedure](../operations/rp11-current-approval-procedure.md) line 90 wording) |

`git diff --check` was clean before these runs, which precede this
documentation-only update. This accepts the source of an inert draft within the
limits of §4. It accepts no host, evidence or attestation, decides nothing in §3,
grants nothing and closes no gate.

**An explicit owner decision stays required: there is no release wiring until the
owner has decided whether undertakings for TM-7 and TM-8 may support publication,
and what follows from a failed or missing confirmation.**

## 6. Boundaries and next action

No commit, push, CLI, caller, host or `oracle-test` contact, real `/proc` read,
observation, provisioning, source acquisition, approval record, A-2 or AUTH
grant, SA-2 build or install, activation, `run_pass_a`, rehearsal, staging or
production action. Earlier uncommitted work is preserved.

**Next:** no review finding is open for this slice (§5a). The owner's answers in
§3 come before any procedure or wiring is designed. No release wiring may be made
until the owner has decided whether undertakings may support publication and how
a failed or missing confirmation is handled.
