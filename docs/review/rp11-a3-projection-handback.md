# RP-11 A-3 source-to-view projection — handback

**2026-11-28 · Claude implementation, Codex review.** Inert and unwired.
Uncommitted, on top of the reviewed protected-loading slice.

## Delivered

| File | Content |
|---|---|
| `tools/rp11_a3_projection.py` (new) | `project_views(pins, sources, expectation, now=)` returns the four canonical `rp11-a3-view/1` records, or `ProjectionRefused` |
| `tests/test_rp11_a3_projection.py` (new) | synthetic bytes; reads the four real documents only to show refusal |
| `tests/test_rp11_cleanup.py` | one exact canonical-serialization import exception |
| `tests/web/test_p3_4_static_assets.py` | one-file list `PERMITTED_RP11_A3_PROJECTION_PRECURSOR`, its branch and narrowness test |
| [topology candidate](rp11-current-anchor-topology-candidate.md) (new) | current anchor, floor and layout; recommends a live authority plus protected floor; nothing accepted |

## Candidate formats, for review

* **Pins** (`SourcePin`, four): role, source, source SHA-256, record commit,
  generation.
* **Expected values** (`Expectation`): set id, generation, prompt id and digest,
  implementation commit, authority digest, activation, operator, `max_lifetime`.
  No defaults. The pin envelope is deliberately not an input (it pins the views).
* **Statement** (`rp11-a3-current/1`): one canonical JSON line, at most 2048
  bytes, in a fenced block tagged `rp11-a3-current`, carrying state, set id,
  generation, role, source, prompt, commit, authority, exact scope, issue and
  expiry.
* **Title (after Codex review):** every source, the plan included, must start
  with its own title. Exact for disposable-server, status and plan; the handover
  needs the prefix `# Active handover — ` plus text. This closes the reported
  front-matter case (a fake §20 in a plan with no title). A renamed title refuses.
* **Position:** lines 3 to 5 under the title for the handover, disposable-server
  and status documents; directly under the single §20 heading for the plan. The
  marker on any other line refuses the document, so these four documents can
  never mention it in prose.
* **Set rules:** four distinct digests, one record commit (different from the
  implementation commit), one generation, one identical window, state `active`.
* Source cap 1 MiB each. All bounded, then all digests, then parsing.
* No import of the preflight, composition or loader. The shared constants are
  copied and held equal by a test, so no existing containment guard is widened.
  The module cannot construct an anchor and returns no provenance.

## Limits

* Pins and expected values are the caller's assertion. A self-consistent forged
  source with a matching pin and expectation projects.
* The record commit and path are not checked against Git or a filesystem.
* A stale unexpired set, two sets of one generation, and prose withdrawing a
  statement are not detected. Tests named `test_limit_*` state this.
* Views have no time fields. Nothing yet forces the snapshot window inside
  `Projection.issued` … `expires`.
* The envelope's `prompt_id`, generation and trust are not tied to `Expectation`
  by this module; `check_current_state` compares the views with them later.
* No repository document carries a statement, so all four are refused today.
* No covered source, v40 manifest, concrete plan, SA-2 input or pin was edited.
  Not verified by regeneration or diff.

## Review remediation

Codex finding fixed: title rule above; `SourcePin.source` must be an exact `str`.
Tests added for front matter and enclosures, title variants, stray markers, the
`str` subclass, and a synthetic statement inserted in memory into each of the
four real layouts (nothing written, no active statement introduced). The topology
candidate now treats the A1 requery as an opt-in owner policy, not a gate.
**The remediation was not executed**; Codex reruns the tests.

## Verification

**None was executed.** The session refused the pytest command (approval required,
none available), so no test, `git diff --check`, `git status` rerun, formatter,
linter or type checker ran. The tests were only checked by reading them against
the code; two fixture faults were found and fixed that way. Treat every behavior
claim above as unverified.

## Test scope for Codex

From the repository root:

```text
env -u TEST_DATABASE_URL PYTHONDONTWRITEBYTECODE=1 \
  /opt/freedom-blades/platform/venv-web/bin/python -m pytest -q -rs -p no:cacheprovider \
  tests/test_rp11_a3_projection.py \
  tests/test_rp11_pass_a_inputs.py tests/test_rp11_pass_a_preflight.py \
  tests/test_rp11_pass_a_expectations.py tests/test_rp11_pass_a_continuation.py \
  tests/test_rp11_cleanup.py tests/test_rejected_scope_absent.py \
  tests/test_storage_claim_vocabulary.py tests/web/test_p3_4_static_assets.py \
  tests/web/test_request_authority_and_lifecycle.py tests/test_systemd_unit_control.py \
  tests/test_rp11_entry.py tests/test_rp11_h1_artifact.py \
  tests/phase_5_0_evidence/test_no_execution.py tests/phase_5_0_evidence/test_rp11_capture.py
```

Then `git diff --check` and `git status`. Report skips; database cases may skip.
No host, database, service or `run_pass_a` test is needed.

Review focus: the markdown position and fence rules (bypass attempts), the
digest direction, the copied constants, the guard declarations, and the
candidate's treatment of stale-but-signed statements and equivocation.

## Effects and next action

No deployment, migration or recovery effect. No host access, secret, key,
service, grant, acquisition, commit or push. Peter's decisions in §5 of the
candidate precede implementation of a real anchor authority or floor.

## Independent Codex disposition

The first focused selection passed 215 checks. I also projected four sources
using synthetic statements inserted in memory into the actual repository
layouts. Review reproduced acceptance of a fake §20 behind leading delimiters
without a plan title. Claude remediated that finding by requiring each role's
plain title at the start. The regression tests also check enclosure and source
pin type. The real documents remain free of active statements.

The final database-free selection passed **2,207 tests in 14.43 s**, with
zero failures or skips. It covered projection, protected inputs, preflight,
continuation, evaluator, cleanup, static scope, no-execution, capture,
retention and R5 pins. The v40 covered source and pin files remain unchanged.
The development slice has no blocking finding.

The [topology candidate](rp11-current-anchor-topology-candidate.md) is ready
for an owner decision. The projector supplies view bytes only. Live anchor
delivery, persistent anti-rollback state and snapshot issuance remain open.

*Later on 2026-11-28 the owner chose a
[local protected current record](rp11-current-approval-handback.md) and put
persistent anti-rollback state out of scope. Snapshot issuance remains open.*
