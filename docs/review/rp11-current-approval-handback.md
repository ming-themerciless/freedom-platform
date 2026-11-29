# RP-11 local current approval adapter — handback

**2026-11-28 · Claude implementation, Codex independent review.** Inert and
unwired. Uncommitted, on top of the reviewed protected-input and projector slices.

## Owner direction

Adopted by the user for a single server, as relayed in the assignment:

* an administrator-controlled, protected current approval record, read fresh
  immediately before startup;
* revocation edits or replaces that record, so old copies cannot start;
* exact run and version binding;
* a fresh approval after a restore, as an attended operational rule;
* no extra infrastructure;
* automatic whole-machine rollback detection, remote authority and certificates
  are out of scope.

This supersedes the remote-authority recommendation in the
[topology candidate](rp11-current-anchor-topology-candidate.md). It is policy
only: not A-2, an AUTH grant, acquisition or execution authority.

## Delivered

| File | Change |
|---|---|
| `tools/rp11_current_approval.py` (new) | `load_current_inputs(current_layout, inputs_layout, run, plan, now=, max_lifetime=)` returns `CurrentBoundInputs` (bound inputs, record digest, expiry) or raises |
| `tools/rp11_protected_files.py` | `CurrentApprovalDirectory.read_current()`: the one unpinned read, of one fixed file, with no argument; descriptor held, bytes re-read at `recheck`. Leaf verification is shared with the pinned `read` |
| `tests/test_rp11_current_approval.py` (new) | synthetic fixtures under `tmp_path` |
| `tests/test_rp11_pass_a_inputs.py` | its "nothing imports" scan skips the new adapter by exact path (**widens** that guard) |
| `tests/test_rp11_cleanup.py` | one exact canonical-parser import exception |
| `tests/web/test_p3_4_static_assets.py` | one-file list `PERMITTED_RP11_CURRENT_APPROVAL_PRECURSOR` and its narrowness test |
| [operating procedure](../operations/rp11-current-approval-procedure.md) (new) | production contract, record, revocation, restore |

`tools/rp11_pass_a_inputs.py`, the preflight, the projector, covered v40 sources
and pins were not edited. This was not verified by diff or regeneration.

## Behavior

* Record `rp11-current-approval/1`: canonical, 4096-byte cap, closed keys, state
  `active` only, `issued <= now < expires`, lifetime at most `max_lifetime`.
* It must name the caller's `IntendedRun` (activation, operator, commit). The
  bound inputs must name the same. The envelope digest, identity and generation
  come from it and feed the unchanged `load_bound_inputs`.
* Last step: the held record is read again and its name and directories are
  rechecked.
* No environment, default path, cache, write, privilege change or caller.

## Choices to confirm

* The record does not repeat the prompt or authority digests; the envelope digest
  fixes them.
* The keeper is an independently protected location with an administrator-only
  write policy. It and the input directory may both be root-owned; distinct
  owners are not required.
* The code's non-overlap check compares path text only and does not detect
  bind-mount aliases. Deployment must verify there is no alias.
* `uid 0` ownership and no sticky exception are the reviewed production
  candidate, a deployment layout check. The loader accepts the layout it is given.
* No generation floor: the loader's floor argument gets the record's own
  generation. No off-machine ledger or issuance history is required; audit notes
  are optional.
* `max_lifetime` has no chosen value.

## Limits

* A restored, unexpired record with its inputs is accepted
  (`test_limit_a_restored_unexpired_approval_is_accepted`). Only the attended
  procedure covers restore.
* Whoever can write the keeper directory can approve. ACLs, mounts and file
  attributes are not inspected.
* The caller's `IntendedRun`, instant and layouts are not verified.
* Point-in-time: a later revocation, or one during a pass, is not seen.
* The A-3 views and source statements are still required and unchanged. No real
  repository document carries a statement.
* The result is data. A later wiring must read again at each start.

## Verification

**Nothing was executed.** The session refused the pytest command (approval
required, none available), and two scripted edit commands, which were then made
with the file editor. No test, `git diff --check`, `git status`, formatter,
linter or type checker ran after the edits. The code and tests were checked only
by reading them. Treat every behavior claim above as unverified.

From the repository root:

```text
env -u TEST_DATABASE_URL PYTHONDONTWRITEBYTECODE=1 \
  /opt/freedom-blades/platform/venv-web/bin/python -m pytest -q -rs -p no:cacheprovider \
  tests/test_rp11_current_approval.py \
  tests/test_rp11_a3_projection.py \
  tests/test_rp11_pass_a_inputs.py tests/test_rp11_pass_a_preflight.py \
  tests/test_rp11_pass_a_expectations.py tests/test_rp11_pass_a_continuation.py \
  tests/test_rp11_cleanup.py tests/test_rejected_scope_absent.py \
  tests/test_storage_claim_vocabulary.py tests/web/test_p3_4_static_assets.py \
  tests/web/test_request_authority_and_lifecycle.py tests/test_systemd_unit_control.py \
  tests/test_rp11_entry.py tests/test_rp11_h1_artifact.py \
  tests/phase_5_0_evidence/test_no_execution.py tests/phase_5_0_evidence/test_rp11_capture.py
```

Then `git diff --check` and `git status`. Report skips. No host, database, service
or `run_pass_a` test is needed.

Review focus: that `read_current` cannot be turned into a generic unpinned read;
descriptor lifetime after the `_open_leaf` refactor; the final recheck order; the
overlap rule; the widened guard.

## Effects and next action

No deployment, migration or recovery effect. No real record or grant, service or
entry change, key, certificate, SA-2, host access, acquisition, staging,
production, secret, commit or push.

## Codex disposition

The post-review local selection passed **2,293 tests in 15.05 s**, with no
failures or skips. It covered current approval, source projection, protected
inputs, preflight, evaluator, continuation, cleanup, static scope,
no-execution, capture, retention and R5 pins. The v40 manifest and plan
hashes match the baseline.

The adapter holds the local current record through validation and rechecks
its bytes and identity before returning. Synthetic tests cover revocation,
replacement, an old bundle under newer current state, and the restore limit.
Claude simplified the restore procedure after review. It requires fresh
approval and a new activation, with no off-machine ledger or global floor.
The protected layout remains a checked deployment prerequisite, including
administrator-only writes and absence of mount aliases.

**Next:** review the deployed local layout, lifetime and issuance, then
compose the prepared parts under the existing operational gates.
