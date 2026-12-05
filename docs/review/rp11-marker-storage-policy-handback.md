# RP-11 marker storage-and-authority policy precursor — handback

2026-12-02 · Implementer: Claude · **Codex R1 (four findings) remediated, §7;
Codex R1 re-review complete: no unresolved implementation, safety or documentation
finding, §8.** Inert and unwired · uncommitted.

**Nothing is provisioned, written, published, disposed of or contacted.** No
directory, lock, candidate, marker, evidence set, approval, identity or host exists
or was read. `oracle-test` was not used. `mount-residual-host-unattested` still
refuses every issue, release and impact judgement; startup and the current approval
adapter are unchanged. No gate closes.

## 1. Selected policy, observed state, authorship

`tools/rp11_marker_storage_policy.py` keeps these apart. Its constants are **selected
future policy** (owner assignment, 2026-12-02): no constant says a host has
anything. A digest gives identity and consistency, **not authorship**; an identity
and role in a record are compared with an allowlist and not authenticated.
Fabricated bytes that match each other pass.

## 2. What the owner's selections became

| # | Selection | Where |
|---|---|---|
| 1 | Keeper `/var/lib/fb-rp11-approval` (`root:root 0755`), its **one** `.lock` (`0600`), leaves `approval-candidate.json` and `activation-marker.json` (`0444`); `current-approval.json` untouched; ancestors uid 0, not group/world-writable, no sticky exception | `KEEPER`, `LOCK_NAME`, `CANDIDATE_NAME`, `MARKER_NAME`, `*_MODE`, `ANCESTOR_UIDS`; `LOCK_NAME` is held equal to the issuance contract's. No second lock exists |
| 2 | Evidence root `/var/lib/fb-rp11-activation-evidence`, a sibling apart from keeper, bundle root, checkout, capture and evidence roots, `/etc`, `/tmp`, `/var/tmp`; one immutable set per `<activation>.<attempt>` | `EVIDENCE_ROOT`, `SET_FILES`, `set_name`, `set_identity` |
| 3 | Mutation, issue, revocation, reconciliation, manual recovery (and later disposal): effective uid 0 only; uid 0 is not approval | `mutation_authority_problems`; both judgements require `effective_uid` and apply it |
| 4 | Exact `(identity, role)` allowlists for attestor and confirmer, no default, wildcard, prefix or case folding; roles `rp11-host-attestor`, `rp11-confirmation-observer`; no identity chosen; no two-person rule | `ActorAllowlists` |
| 5 | Fresh, non-resumable owner approval bound to attempt, lock acquisition, candidate, marker, core identity; unexpired and within the candidate lifetime | `rp11-activation-owner-approval/1`, `pre_publication_problems` |
| 6 | One logical set, 90 days after the later of candidate expiry and explicit revocation; a manual-recovery or incident hold forbids disposal; nothing is deleted | `MIN_RETENTION`, `retention_ends`, `disposal_problems` |

**The evidence set** has 17 files: 15 core (candidate, marker, `activation-facts.json`,
pre-issue record, TM-1 to TM-8 evidence, mount table, snapshot, acceptance), the core
manifest and the owner approval. Evidence root and set directories are `0700` and
files `0400`, because the snapshot can name remote hosts, shares or users (TM-8). No
digest cycle: the manifest lists the 15 core files only, is **rebuilt and compared
whole**, and its SHA-256 is the core identity; the approval names that identity; the
set identity is computed from both and stored in neither. Missing, extra, repeated,
empty, oversize, non-canonical or altered files refuse.

**Two judgements, one core.** `pre_publication_problems` (live lock acquisition and
mount table; act `issue`) and `retained_activation_problems` (a later recovery:
everything from retained bytes; act `reconciliation`). `effective_uid` is required by
both, with no default; any value but the `int` 0, `bool` included, returns only
`writer-unauthorized` and nothing else is judged. Pre-publication also refuses
(`evidence-publication-deadline`) when more than 30 s lie between the retained
marker's `observed_to_utc` and `now`; exactly 30 s passes. The constant is held equal
to the publisher's `MAX_OBSERVATION_TO_PUBLICATION`. Retained recovery does not apply
it. Both re-run the **unchanged** `activation_problems` over the retained
bytes, then judge the approval. Approval order: attempt start ≤ lock acquired ≤
candidate read-back ≤ observation ≤ marker attestation ≤ approval ≤ now < approval
expiry ≤ candidate expiry. It grants only permission to publish that exact marker.

## 3. Status of the points first raised here

The first submission listed these as owner findings. **That was wrong** (R1-4): none
reopens an owner selection.

**Resolved in this slice**

* **`.lock` compatibility.** `PublicationPolicy` now admits `lock_name` exactly
  `.lock`. Candidate and marker names keep the non-hidden grammar and every other
  hidden or arbitrary lock name refuses. The selected values instantiate it.

**Enforced, and retained as an operational and rehearsal constraint**

* **The 30 s observation-to-publication bound.** The owner's answer, the set write and
  the named-set read must all fit inside it; there is no extension. A rehearsal has to
  show that an attended procedure meets it. `now` is the caller's statement, so a later
  writer must read the clock after reading the named set again.

**Implementation blocker for future wiring**

* **No observer covers the evidence root.** The layout observer, mount residual
  subjects and trust-model §2 name the checkout parent, keeper and bundle root only.
  Observation of its mounts, aliases, ownership and modes (and ACLs) must exist before
  any writer, loader or recovery is wired to it. The root itself is selected. The
  pinned trust-model text (TM-8 "location … not decided") is unchanged, because editing
  it changes its pin.

**Selected consequences, and future architecture or mechanics**

* **Root-only reading** follows from the `0600 root` lock, the `0700 root` evidence and
  uid 0 reconciliation. A future startup that revalidates evidence has to be designed
  within that. Neither judgement here serves a non-root read.
* **Fixed keeper names hold one marker at a time.** `RENAME_NOREPLACE` refuses a second
  publication while the old marker is there. Freeing the names is revocation mechanics,
  not designed.

**Explicit deployment and authority inputs**

* The actual stable human identity values for the three allowlists. None is chosen.

**Separate, not done**

* Identity authentication; the storage writer and loader; disposal and manual recovery;
  revocation; startup wiring.
* **Nothing wires these judgements.** The unwired publisher checks the effective uid
  against its policy's `writer_uids` and takes the selected lock name, but has no owner
  or evidence step. The unwired reconciliation reader would adopt a valid marker with no
  approval and does not check the uid; its "who may reconcile is undecided" text
  predates the selection. It is unchanged.

**Implementation choices open to review**

* Recovery requires the approval itself unexpired, so a marker whose approval is shorter
  than its candidate goes to manual recovery after the approval expires although the
  candidate is valid. Conservative, fail closed.
* An unauthorized `effective_uid` returns alone, before any other judgement.

**Limit.** The recorded lock acquisition and an unstated earlier attempt's identifiers
cannot be proven by bytes alone.

## 4. Changes to reviewed files (inert)

* Importer guards and docstring importer lists only: `tests/test_rp11_activation_marker.py`,
  `test_rp11_host_attestation_contract.py`, `test_rp11_issuance_policy.py`,
  `tests/test_rp11_cleanup.py` (one declared canonical import) and the matching
  docstring sentences in `tools/rp11_activation_marker.py`,
  `rp11_host_attestation_contract.py` and `rp11_issuance_policy.py`. No judgement
  logic of those modules and no pinned file changed.
* **R1-1:** `tools/rp11_marker_publication.py` policy validation and its docstring:
  `lock_name` may be exactly `.lock`. Its procedure and judgement are unchanged. Tests
  added to the publisher and recovery modules publish and reconcile under `.lock`. No
  recovery code changed.
* `tests/web/test_p3_4_static_assets.py`: one exact-file allowlist and its narrowness test.
* Those modules' older "not decided here" lists are superseded only as this handback says.

## 5. Verification

Local, unprivileged, `TEST_DATABASE_URL` unset, invented bytes only. Interpreter
`/opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -p no:cacheprovider`.

These are the runs after the R1 remediation. The first submission's were 481 (new
module), 3,066 (expanded) and 991 (guards).

| Check | Result |
|---|---|
| `test_rp11_marker_storage_policy.py` | **554 passed** |
| `test_rp11_marker_publication.py` and `test_rp11_marker_recovery.py` | **410 passed** |
| those three with activation marker, host attestation, residual acceptance, issuance policy, mount residual, issuance contract, publication review | **3,146 passed**, 0 failed, 0 skipped |
| static assets, filesystem layout, A-3 projection, cleanup, issuance observer, current approval | **991 passed** |
| `python3 .claude/hooks/test_guards.py` | all 40 cases passed |
| `git diff --check` | clean (tracked files); no trailing whitespace found in the new files touched |

Broader guards (rejected scope, storage vocabulary, Route 3 release record, static
assets, filesystem layout), run after the document edits: **871 passed, 10 skipped,
3 failed** (they overlap the row above). The three are the earlier slices' disclosed
ones, with the same causes seen here and not compared with a baseline tree: `jeepney`
missing locally; "nothing is saved" wording at
`docs/operations/rp11-current-approval-procedure.md` line 90; and
`test_the_read_only_verifications_also_run_the_whole_gate[S2.1]` (host package drift,
`libc6`). Skips are the unconfigured database and disposable-host-only cases. Not run:
the canonical suites, anything on `oracle-test`.

## 6. Boundaries and next action

No commit or push; no host contact; no source acquisition, provisioning, A-2/AUTH,
SA-2, service, `run_pass_a`, rehearsal, staging or production. No migration.
Rollback: remove the module, its test and this handback, and revert the guard and
docstring edits, the publisher's lock-name rule with its added tests, and the
current-state documents.

**Next:** no review is outstanding for this inert slice (§8). Evidence-root
observation, a storage writer and loader, identity authentication, disposal and
manual recovery, revocation and startup wiring remain separate work. The review
authorizes no wiring and closes no gate.

## 7. Codex R1 and remediation (2026-12-02)

Codex reviewed read-only. Its focused independent run (storage policy, publisher,
recovery): **884 passed** in 9.14s. The passing tests exposed four findings.

| Finding | Defect | Remediation |
|---|---|---|
| R1-1 blocking | The selected `.lock` could not construct `PublicationPolicy`, and a test accepted that | Publisher admits exactly `.lock` for `lock_name` only. The policy test now instantiates the selected values, with adversarial cases (near spellings, other hidden names, paths, `str` subclasses, hidden candidate or marker) |
| R1-2 blocking | Root authority was a separate helper; both judgements could return empty for a non-root caller | `effective_uid` required, no default, in both; coupled to `mutation_authority_problems` with `issue` and `reconciliation`. uid 0 stays distinct from the owner approval |
| R1-3 blocking | Pre-publication could return empty long after the observation | The existing 30 s bound is applied to pre-publication only; boundary passes, later refuses. A later-dated approval does not extend it |
| R1-4 important | Implementation matters were presented as owner questions | §3 and the current-state documents reclassified |

The re-review of this remediation is recorded in §8.

## 8. Codex R1 re-review and final disposition

**Final Codex disposition: no unresolved implementation, safety or documentation
finding** from the independent re-review of the R1 remediation. It applies to this
inert, unwired slice only.

Codex's independent results, as supplied to the implementer with the finalization
instruction and not re-observed by the implementer. They precede this
documentation-only update.

| Codex check | Result |
|---|---|
| focused: storage policy, publication, recovery | **964 passed** in 10.28s |
| expanded 10-module semantic set | **3,146 passed** in 16.03s |
| scope guards | **991 passed** in 3.95s |
| `.claude/hooks/test_guards.py` | all 40 passed |
| `git diff --check` | clean |
| broader guards | **871 passed, 10 skipped, 3 failed** in 84.85s |

The three failures are exactly the disclosed unrelated ones: missing local
`jeepney`; the wording at `docs/operations/rp11-current-approval-procedure.md`
line 90; and Route 3 S2.1 local `libc6`/package drift. The broader guard run is
therefore not green.

The disposition changes nothing else in this handback. The constants remain
**selected future policy, not observed host state**, and not authenticated
authorship. `mount-residual-host-unattested` (`HOST_UNATTESTED`) remains, the
evidence-root observation blocker and the other open work in §3 remain, all gates
remain, and the slice is uncommitted.
