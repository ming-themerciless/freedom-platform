# RP-11 issuance fact observer — handback

**2026-11-29 · Claude implementation, R1 remediation and Codex independent
review complete.** Inert, unwired, uncommitted, on top of `bc278dc` and the
earlier uncommitted slices, which are preserved.

Implements the observation half of
[candidate](rp11-single-host-layout-issuance-candidate.md) §8 item 4. The
rehearsal half was not performed.

**Later change (2026-12-05):** the [late mount-table ordering slice](rp11-observer-late-mount-recheck-handback.md)
moves the second mount table reading in `observe_issuance` and
`observe_checkout_parent` after the final file rechecks, relisting and directory
recheck, as the last observation. This record's statements that the table is read
"before and after" with the file and directory rechecks last, and its R1-3 note that
the final file recheck "follows the second mount table read", describe the earlier
order. Codex final re-review of that slice is complete and it is accepted for its
inert, unwired, ordering-only scope; see
[§6 of that handback](rp11-observer-late-mount-recheck-handback.md#6-codex-final-re-review-and-disposition-2026-12-05).
No gate is closed.

## Codex review R1 remediation (2026-11-29)

Three findings, all in the observer and its test file. Scope is unchanged: still
inert, read-only, unwired, uncommitted. The active handover, status, delivery
plan and every operational gate were not touched; no host was contacted.

| Finding | Change |
|---|---|
| **R1-1** the containment test failed on the policy module's docstring naming the observer | `observer_references()` in `tests/test_rp11_issuance_observer.py` reads each other module's syntax tree instead of its raw text. It reports an `import` / `from … import` of the module (including `from tools import rp11_issuance_observer` and relative forms), a name or attribute use, and any string containing the name that is not a docstring (so `importlib.import_module("tools.rp11_issuance_observer")` and `__import__(…)` are caught). Only the first-statement docstring of a module, class or function is ignored, as are comments. Controls: five mention-only sources that must pass and thirteen reference forms that must be caught. Limit: a name assembled at run time is not seen. |
| **R1-2** `_read_mount_table` never bound the opened descriptor to the examined entry | The entry's identity (`dev`, `ino`, `mode`, `uid`, `gid`) is recorded before the open. The descriptor's identity must equal it, must equal it again after the read, and the name is `lstat`ed again and must still equal it. Identity only, not size or times, so `/proc/self/mountinfo` (size 0) is still read to its end. Controls: a same-bytes regular file renamed over the path, and a link swapped in, each (a) between examination and open and (b) after the read, each for the first and the second read, plus removal after the read. A test still reads the real `/proc/self/mountinfo`. |
| **R1-3** the final file recheck compared `lstat` metadata only | `_recheck_file` now examines the name without following a link, opens it (`O_NOFOLLOW`, non-blocking), requires the descriptor to have the recorded metadata and the recorded access/default ACL presence, and requires the name to still lead to it. Applies to every bundle file and to the current and staged records; an absent record must still be absent. The descriptor is closed in a `finally`. Controls (all four of `a1.md`, `pin-envelope.json`, current, staged; access and default): an ACL added, an ACL removed, and an unchanged ACL accepted, each injected after the second file reading; a file replaced, linked or removed between the final examination and the final open. Every refusal case also asserts that the process's descriptor count is unchanged. |

The change-during-observation tests that already existed were not edited; their
expected reasons and subjects should be unchanged, because the final recheck
still refuses with `changed` and the file name.

Claude could not run pytest. Codex ran the remediated tree; the final evidence
and disposition are under *Verification* below.

**Later change (2026-11-30):** this records the slice as then reviewed. The
observer now also reports the checkout parent and every mountinfo field, not
mount points only; see the
[pre-rehearsal handback](rp11-prerehearsal-contract-handback.md), whose Codex R2
final re-review left no unresolved implementation or safety finding.

## Delivered

`observe_issuance(request)` in `tools/rp11_issuance_observer.py`. The
`ObservationRequest` (no defaults) names the `IssuanceLayout`, activation id,
reserved paths and mount table path. It returns `Observation`: `HostFacts`
(protected directories and every ancestor, the reserved paths, every mount
point), the activation's `BundleFacts`, and `current_record` / `staged_record`
(`None` when absent). It judges nothing; the policy does.

| File | Change |
|---|---|
| `tools/rp11_issuance_observer.py` (new) | the observer |
| `tests/test_rp11_issuance_observer.py` (new) | synthetic `tmp_path` success, refusal, change-during-observation and containment cases |
| `tools/rp11_issuance_policy.py` | docstring only: it now has one importer |
| `tests/test_rp11_issuance_policy.py` | the "nothing imports" test exempts exactly the observer, and is renamed |
| `tests/web/test_p3_4_static_assets.py` | one-file list `PERMITTED_RP11_ISSUANCE_OBSERVER_PRECURSOR` and its narrowness test |
| [candidate](rp11-single-host-layout-issuance-candidate.md) | §7 and §8 item 4 record the reviewed inert observer |

## Choices for review

* **Refused or reported.** Refused (`ObservationRefused`, fixed reason and
  subject, no partial result): missing or inaccessible directory, bundle or mount
  table; symlink; wrong type; hard-linked or oversize file; entry outside the
  fifteen names; over-long or unparsable mount table; unlistable attribute names;
  any difference seen during the call. Reported for the policy: owner, mode, ACL
  presence, `(dev, ino)` (so directory aliases), mount points, absent or empty
  bundle file.
* **Extra entries are refused, not listed.** No unknown file is opened and no
  name found on disk reaches a refusal. The policy's `extra-file:` code is
  therefore never produced from observed facts. An `Observation` listing is
  complete.
* **Change detection:** held no-follow descriptors, two readings of every file,
  mount table before and after (each through a descriptor bound to its examined
  entry, name rechecked after the read), then every file reopened no-follow and
  compared by descriptor, name and ACL presence, and directories again. The three
  protected directories are compared by all metadata, so an unrelated new
  activation in the bundle root during a call refuses it.
* **Mount table path** is supplied. Its parent links are followed, because
  `/proc/self` is one.
* **Reuse:** the loader's descriptor-relative pattern is repeated, not imported,
  so the loader and its importer guard are unchanged. The observer does import
  the policy's fact types and three private helpers (`_ACTIVATION`, `_chain`,
  `_normalized`).
* Observing a reserved directory needs read permission on it, not only search.

## Limits

* Not an atomic snapshot. A change made and undone between examinations, or one
  leaving compared metadata and bytes identical, is not seen. Facts may be stale
  as soon as the call returns.
* Mount points are those of the observer's mount namespace. Capabilities,
  security modules, file attributes, non-POSIX ACLs and aliases outside the
  observed paths and mount table are not looked at.
* **Not collected**, so `IssuanceFacts` cannot be filled from this alone:
  `predecessor_*` activation id (no record is parsed), `prior_activation_ids`,
  lock state and acquisition time, owner approval, byte verification, restore,
  and every revocation read-back field. The `.lock` file and a `.revoke` staging
  leftover are not examined.
* In the tests, ACL presence and directory aliases are injected: no real ACL or
  bind mount is exercised. One test parses the real `/proc/self/mountinfo` of
  whatever machine runs it. No `tmp_path` case can pass the whole policy
  judgement, because the candidate requires paths directly below `/var/lib`.

## Verification

Codex's final database-free focused selection passed **3,317 tests with 1
skip in 17.83 seconds**. The skip is the documented local systemd-control case:
the host has no root-owned environment executable. It covered the observer's
success, mount parsing, ACL, alias, bounds, no-follow, replacement and descriptor
leak controls together with pre-publication review, issuance policy, current
approval, A-3, preflight, containment, no-execution, retention and R5 pins.

The preceding broader selection passed **3,338 tests with 8 expected local
database/identity skips** and failed only the already disclosed local
`jeepney` import in `tests/test_rejected_scope_absent.py`; no observer test
failed. `git diff --check` passed.

To run, from the repository root:

```text
env -u TEST_DATABASE_URL PYTHONDONTWRITEBYTECODE=1 \
  /opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -rs -p no:cacheprovider \
  tests/test_rp11_issuance_observer.py tests/test_rp11_publication_review.py \
  tests/test_rp11_issuance_policy.py tests/test_rp11_current_approval.py \
  tests/test_rp11_a3_projection.py \
  tests/test_rp11_pass_a_inputs.py tests/test_rp11_pass_a_preflight.py \
  tests/test_rp11_pass_a_expectations.py tests/test_rp11_pass_a_continuation.py \
  tests/test_rp11_cleanup.py tests/web/test_p3_4_static_assets.py \
  tests/test_rejected_scope_absent.py tests/test_systemd_unit_control.py \
  tests/phase_5_0_evidence/test_no_execution.py tests/phase_5_0_evidence/test_rp11_capture.py \
  tests/phase_5_0_evidence/test_rp11_retention.py tests/test_r5_runner.py
```

The prepublication handback records two failures from a broader selection
(missing local `jeepney`, current-approval procedure wording); compare any such
failure with that record rather than assuming it. The v40 pins were not
recomputed; no file under `tools/phase_5_0_evidence/` was edited.

## Boundaries and next action

No commit, push, host contact, provisioning, source acquisition, approval record,
A-2 or AUTH grant, SA-2 build or install, activation, `run_pass_a`, rehearsal,
staging or production access. No deployment, migration or recovery effect. The
maximum approval lifetime and the checkout parent's disposition are still open.
The active handover, status and delivery plan were not updated for this slice.

**Disposition:** accepted for the inert observation half of candidate §8.4 after
R1 remediation. No blocking implementation or safety finding remains. No host
fact has been collected: the rehearsal and any real observation remain separate
work, as do the maximum-lifetime decision and checkout-parent disposition.
