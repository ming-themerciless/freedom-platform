# RP-11 mount residual evidence — handback

**2026-11-30 · Claude implementation. Codex R1 (one BLOCKING finding) remediated
(§5a); Codex final re-review complete with no unresolved implementation or safety
finding (§5b).** Inert, unwired, uncommitted, on top of `bc278dc` and the earlier
uncommitted slices, which are preserved. No host was read, contacted or changed.
The limits (§4) and the owner decision (§5) remain open; the gate stays open.

## 1. Delivered

`tools/rp11_mount_residual.py`, for the four `MOUNT_RESIDUALS`:

* `collect_residual_evidence(request, clock=…)` reads a bounded snapshot under a
  stated `proc_root`: each thread's start time, mount namespace, complete
  mountinfo, and for its descriptors only the namespaces they name and the mount
  ids of path descriptors. It writes and saves nothing and has no default path,
  clock, CLI or caller.
* The canonical bytes and their SHA-256 bind the exact complete `MountFacts`
  table (the reader's own table must equal it before and after), the attempt id
  and start, the collection instants, the reader's namespace, every task and
  distinct view, and the findings.
* `read_findings` and `residual_evidence` require the canonical bytes, digest,
  table, attempt and timing, and **recompute the findings** from the retained
  snapshot. A claimed `clear`, a dropped reason or dropped adverse data is
  refused even with a matching digest.
* Bounds refuse; nothing is truncated.

> **Later change (2026-11-30).** The `cleared` field described here and in §4 was
> removed by the
> [residual acceptance slice](rp11-residual-acceptance-handback.md#2-delivered):
> no caller can state a clearance. This section records the slice as delivered.

Findings are `open`, `unsupported` or `clear`. **No code path produces `clear`**,
so `cleared` is empty and `publication_problems` still returns all four
`mount-residual-open:*` codes (tested). No policy judgement changed.

Also changed: three docstrings or comments (policy, observer, contract), the two
importer guards (the new module is now an importer of both), a one-file scope
declaration with its narrowness test, candidate §2.1/§7/§8, rehearsal
precondition 8, and the handover, status and delivery plan. New tests:
`tests/test_rp11_mount_residual.py`.

## 2. Findings

| Residual | `open` when | Otherwise |
|---|---|---|
| `other-mount-namespaces` | another view shows a judged object at another path, id-mapped or with an unresolvable root, or at the same path while its `/` is another filesystem or directory; a namespace is held (descriptor or `nsfs` mount) with no inspected task; a judged path is unresolvable | `unsupported` |
| `unlisted-or-later-mounts` | a path descriptor is on a mount id its own task's retained view does not list, or its task has no retained view | `unsupported` |
| `id-mapping-report` | any inspected table has an `idmapped` mount | `unsupported` |
| `stacked-or-exported-views` | any inspected table has `overlay`, FUSE or `nfsd` | `unsupported` |

All four are also `open` when a task is unread, vanishes or changes, a task and
its view are inconsistent, the process listing changes, or a proc mount has
`hidepid`. Uninspected descriptors leave the
first two `open`.

## 3. Why nothing is cleared

| Residual | What a bounded snapshot cannot establish |
|---|---|
| `other-mount-namespaces` | a namespace needs no process (a descriptor in flight or a kernel reference can hold it); processes outside the reader's PID namespace are not listed; one can be made after the read |
| `unlisted-or-later-mounts` | nothing about the future; mappings, cwd, root and in-flight descriptors that keep a detached mount are not inspected, and not all can be |
| `id-mapping-report` | no marker reads the same whether nothing is id-mapped or the kernel does not mark it; mountinfo never states a mapping |
| `stacked-or-exported-views` | any process can serve the objects onward with no mount to show for it; loop backing and export tables are not read |

Some of these could be narrowed with more interfaces (`listmount`/`statmount`,
namespace ioctls, loop and export tables), which depend on the host kernel and
were not evaluated. None removes the first limit of each row.

## 4. Limits and choices to check

* **Consistency, not authenticity.** A fabricated snapshot with its own digest is
  accepted as `open`/`unsupported`. That `proc_root` is the real tree is the
  caller's statement. The attempt remains the issuer's statement.
* **The policy is unchanged** and still accepts any stated `cleared`, including
  one that did not come from this module.
* The snapshot is not atomic.
* A view is exposure only if it shows a judged object at **another path** or
  id-mapped, or at the same path under another `/`; the same object at the same
  path from the same `/` (an ordinary namespace copy) is not. A different mount
  stacked over a judged path elsewhere is not reported.
* Root directories are not read. Two views are comparable when their `/` mounts
  have the same device and filesystem root, so a task whose root is a bind of
  that same directory elsewhere (then entered as its root) is **not** told apart.
* Any overlay or FUSE mount counts, whatever it is backed by. A memfd or similar
  path-named kernel object counts as an unlisted mount, as does a descriptor on a
  mount outside its task's root or from another namespace (opened before a
  sandbox was set up, or passed in). On a real host some findings are therefore
  likely to be `open`; this is not observed.
* A vanished descriptor in the reader's own process is ignored (its own listing
  descriptor); a real one closed by another reader thread would be ignored too.
* Retained bytes contain other namespaces' mount tables, whose sources and
  options may name remote hosts, shares or users. No process name, command line,
  environment or descriptor target is retained. Where they are kept is undecided.
* Never run against a real `/proc`: kernel formats, privilege needs, size and
  duration against the bounds, and the 15-minute window are all untested.
* The observer's private `_mounts` parser is reused rather than copied.

## 5. Decision needed

**Decided 2026-11-30: option 1.** The text below is as put to the owner. Decision
and implementation:
[residual acceptance handback](rp11-residual-acceptance-handback.md#1-owner-decision).

With the residuals as defined, the issuance judgement and the rehearsal's
`layout-observed` case **cannot pass on a real host**, and more collection work
alone will not change that. What an issue requires is authorization policy, so it
is the owner's to decide; nothing here changes it. Options:

1. Accept a stated residual risk under a written trust model (who can mount,
   enter namespaces or serve these files), for findings that are `unsupported`,
   never `open`. `ubuntu` already has unrestricted sudo.
2. Redefine or drop individual residuals, with reasons.
3. Keep them, and accept that no issue can pass.

Claude's recommendation is option 1, after review of the trust model (including
unprivileged user namespaces, not analyzed here). It may still not suffice if a
first authorized observation finds `open` items.

## 5a. Codex R1 and remediation

**R1, BLOCKING.** `judge()` looked up a descriptor's `mnt_id` in the ids of every
mount in every table. An id is scoped to a mount namespace, so a mount absent from
the task's own view was taken as listed when another view used the same number.
`test_listed_and_anonymous_descriptors_are_not_reported` expected that.

**Remediation** (`tools/rp11_mount_residual.py`):

* Each task's `mount_ids` are compared only with the view it retains. A task with
  no usable view (unread, changed, index absent, negative or out of range,
  namespace mismatch) lends and borrows nothing: its ids are reported.
* A task that disagrees with its view makes all four findings `open`
  (`task-view-inconsistent`), and its namespace no longer counts as inspected.
  Collection and decoding do not produce such a task; this guards `judge()`.
* The unsafe expectation was corrected: the descriptor on mount 40 now belongs
  to the task whose view lists 40.

**Found on reinspecting the other per-view logic** (not part of R1; for review):
the exposure check took the same object at the same path as an ordinary copy
without establishing that both paths start at the same root. A rooted view whose
root is a mount point parses, so it could be excused wrongly. It is now `open`
(`same-path-under-another-root`) when the view's `/` differs by device or
filesystem root. The limit that remains is in §4. The other unions across views
(`nsfs` holds, `hidepid`, `idmapped`, overlay, FUSE, `nfsd`) only add adverse
findings. Subject resolution uses the bound table alone.

The evidence schema stays `rp11-mount-residual/1`: it is unreleased and nothing
has been collected. Findings are recomputed on read, so bytes whose findings
differ under the new rules are refused.

**Controls added (13 cases).** Same mount id in another namespace and in another
root-relative view; a descriptor of a task with no retained view; six task/view
inconsistencies; another-device and other-directory `/`, each in another
namespace and in the reader's. Run before the fix, all 13 failed (147 passed);
after it the file gave **160 passed**.

## 5b. Codex final re-review

**Complete. No unresolved implementation or safety finding remains; R1 is
remediated.** As relayed to Claude:

* Independent focused run: **4,017 passed, 1 expected skip**
  (`tests/test_systemd_unit_control.py:1137`, no root-owned `env` executable),
  0 failed, in 23.78s. `git diff --check` was clean before the run.
* Source review accepts the per-task/per-view `mnt_id` correction, the
  additional `same-path-under-another-root` hardening, canonical binding and
  recomputation, bounded fail-closed collection, and the invariant that no
  finding can be `clear`.

That run precedes this documentation-only evidence update. The documented
limitations (§4) and the owner decision (§5) remain open, and no gate closes.

**Claude, after the documentation-only update** (local, unprivileged):

* `tests/test_filesystem_layout.py`, `tests/web/test_p3_4_static_assets.py` and
  `tests/test_rp11_current_approval.py`: **215 passed**.
* Those three with `tests/test_route3_release_record.py` and
  `tests/test_rp11_a3_projection.py`: **795 passed, 1 failed, 3 skipped**
  (disposable-host-only cases). The failure,
  `test_the_read_only_verifications_also_run_the_whole_gate[S2.1]`, reproduces
  alone: the expected refusal and `payload drift` occur, but the command log it
  expects to be empty holds three `systemctl` queries. That test, its runbook and
  its tool are unchanged from `HEAD`; it was not run on a baseline tree, so it is
  not claimed as pre-existing, and its cause was not investigated.
* `git diff --check` clean.

**Codex R2 documentation review** (as relayed to Claude): Codex independently
reproduced that wider S2.1 failure, **1 failed in 1.89s**. The test, tool and
runbook are unchanged from `HEAD`, so the failure is outside this slice. No
baseline-tree run was made, so it must not be called pre-existing. It is not
remediated here. R2 also found two stale review statements, in candidate §2.1
and rehearsal precondition 8; both are corrected, as is the same statement in
candidate §8.

Claude, after those R2 corrections (documentation only, local, no host action):
`tests/test_filesystem_layout.py`, `tests/web/test_p3_4_static_assets.py`,
`tests/test_rp11_issuance_contract.py`, `tests/test_rp11_mount_residual.py` and
`tests/test_rp11_current_approval.py` gave **464 passed**, 0 failed, 0 skipped;
`git diff --check` clean. This focused selection does not include the failing
Route 3 test. Codex final re-review of this evidence pass is pending.

## 6. Verification

Claude, locally as an unprivileged user, `TEST_DATABASE_URL` unset, synthetic
fixtures only:

After the R1 remediation:

| Check | Result |
|---|---|
| first selection | **4,017 passed, 1 skipped** (`test_systemd_unit_control.py:1137`, host has no root-owned `env`), 0 failed |
| second selection | **384 passed, 2 failed, 7 skipped** (database not configured). Failures: `test_the_public_import_graph_reaches_no_rejected_module` (local `jeepney` missing) and the vocabulary test on the approval procedure's "nothing is saved" line, which is also in committed `HEAD`. Both were disclosed by earlier slices |
| `git diff --check`; trailing whitespace in the new files | clean |

The first selection is
[the previous handback's](rp11-prerehearsal-contract-handback.md#6-commands)
first command with `tests/test_rp11_mount_residual.py` added; the second is its
second command unchanged. These are focused runs, not the canonical full suites.
Nothing ran on `oracle-test`.

## 7. Boundaries and next action

No commit, push, host contact, fact collection, provisioning, source
acquisition, approval record, A-2 or AUTH grant, SA-2 build or install, service
action, `run_pass_a`, rehearsal, staging or production access. No deployment,
migration or recovery effect. The v40 pins were not recomputed; no file under
`tools/phase_5_0_evidence/` was edited.

**Next:** the owner's §5 decision.
