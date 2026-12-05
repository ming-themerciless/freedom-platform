# RP-11 sibling observers — late mount-table recheck ordering — handback

2026-12-05 · Implementer: Claude · **Codex R1 found two test defects, remediated;
Codex final re-review complete with no unresolved finding; accepted for this inert
slice only (§6). No gate acceptance is claimed.** Inert and unwired · uncommitted,
on baseline `c1ac8f6`. Ordering hardening only. **Every gate and `HOST_UNATTESTED`
remain.**

This closes the item the [evidence set observer handback §8](rp11-evidence-set-observer-handback.md#8-codex-r2-re-review-and-final-disposition-2026-12-04)
left as a future review of the sibling observers. It claims no host observation and
changes no fact, judgement, record, pin or wiring.

## 1. Behavior delivered

In each of `observe_evidence_root` (`tools/rp11_evidence_root.py`), `observe_issuance`
and `observe_checkout_parent` (`tools/rp11_issuance_observer.py`) the **second
mount-table reading and its byte-identity check are now the last observation**:

| Function | Now, in order |
|---|---|
| `observe_evidence_root` | read 1 → walk → directory recheck → **read 2** |
| `observe_issuance` | walks → read 1 → parent listing → files twice → relist → file rechecks → relist → directory recheck → **read 2** |
| `observe_checkout_parent` | parent walk → read 1 → listing → checkout walk (if listed) → relist → directory recheck → **read 2** |

* **First reading unchanged** in each function; nothing required moving it.
* **Fail closed unchanged:** a second reading that cannot be made (missing, link,
  non-regular, inaccessible, unbounded) is refused as `changed: mount-table`; a
  second reading with different bytes is refused the same way. Nothing in the `try`
  after the reading examines the filesystem; the `finally` only closes descriptors,
  and the result is built from values already held.
* **Compared across the two readings: bytes only** (unchanged). The file's identity
  is bound within each `_read_mount_table` call. Another file object with the same
  bytes, put under the name between the two completed readings, is not detected.
* A mount added at any moment between the two readings and still present at the
  second, including at or under a protected subject after the final file, listing
  and directory rechecks, is now in the second table and refused. Before, a mount
  made after the second reading
  (which preceded the final file rechecks, relistings and directory recheck in the
  issuance and checkout-parent observers, and the directory recheck in the evidence
  root observer) was in neither the compared table nor the returned mounts.
* Docstrings of both modules state the order, the unavoidable window after the last
  reading, and the new trade-off below.

**Trade-off, stated and tested (not a strict improvement).** Because the table is
now last, each file, listing and directory is last examined *before* it. A change
made to one of them after its own final recheck, **including while the table is
being read**, is not seen, unless it is a mount still present at the second
reading. Before, such a change during the second reading was seen by the rechecks
that followed it. When a change affects both the table and a directory, the refusal
reason is still `changed`, but the subject may now be the directory's rather than
`mount-table`, because the rechecks run first.

## 2. Files changed

* `tools/rp11_evidence_root.py`, `tools/rp11_issuance_observer.py`: the three
  reorderings and docstrings only. No fact, constant, cap, helper, refusal code,
  import or signature changed.
* `tests/test_rp11_evidence_root.py`, `tests/test_rp11_issuance_observer.py`.
* Documentation: this file; the evidence root, issuance observer and evidence set
  handbacks (one dated pointer each); the active handover, status, active delivery
  plan, implementation plan §20 and change log.

Not touched: the evidence set observer (its order was already correct), the trust
model `/5` and its pin, the storage and issuance policies, the blockers, any
`tools/phase_5_0_evidence/` file, the v40 manifest.

## 3. Tests (synthetic trees and tables under `tmp_path` only)

Evidence root:

* every late phase (after the walk, before, during — after the first directory's ACL
  examination — and after the directory recheck) × 13 table changes: a mount at the
  root, under it, on a set inside it, on its ancestor and elsewhere; `idmapped`; a
  propagation change; empty, unparsable and oversize tables; the table removed,
  replaced by a link and by a directory. Each is refused as `changed: mount-table`,
  with no descriptor left.
* a stated limit, at every late phase: a new file with the same bytes under the
  table's name (a different inode, asserted) is **not** detected; the facts equal
  those of an undisturbed observation.
* controls: the same hooks with nothing changed return equal facts; after the second
  reading no walk, recheck, `os.stat`/`lstat`/`fstat`/`open`/`read`/`listxattr`/
  `scandir`/`listdir`/… or `builtins.open` call occurs, and no descriptor is left.
* order (`read, walk, recheck, read`); a second reading that cannot be made is a
  table change; a mount made after the second reading, and a directory change made
  after its final recheck, are **not** seen (the stated limits); and the existing
  directory-change catalogue is still refused before and during the recheck.

Issuance and checkout parent (the checkout present and absent):

* 12 late phases for `observe_issuance` (from the second file reading to after the
  directory recheck, including one file recheck, the record recheck, both relistings
  and mid-directory-recheck) and 7 and 6 for the checkout parent, each × the 8
  generic table changes plus a mount at and under every subject the observation
  protects or reports (keeper, bundle root, bundle, a bundle file, the current record,
  parent, checkout, a reserved path, an ancestor, a direct entry) and one elsewhere.
* the same stated limit at each of those 25 phases: a same-bytes new table file
  between the readings is **not** detected.
* unchanged: the issuance module's intra-reading tests, in which a same-bytes new
  file or a link swapped in between examination and open, or after the bytes were
  read, within either reading, is refused.
* the same controls, the order of both observations (first reading after the walks
  and before any listing, second last), the nothing-after-the-second-reading spy
  over the observer helpers and `os`, fail-closed conversion, the after-last-reading
  limits, and directory changes before and during the final rechecks still refused.
* Existing tests that injected a change "just before the second table read" so that
  later rechecks would catch it were retargeted to the moment the rechecks now
  follow (before the first relisting, the file rechecks or the directory recheck);
  their expected reasons and subjects are unchanged. The evidence root test that
  asserted a directory change **after** the second reading is refused was inverted:
  that is the limit above, and it now asserts the change is not seen.

## 4. Verification

§4.1 to §4.3 are history, kept as written at the time. The final results and the
disposition are in [§6](#6-codex-final-re-review-and-disposition-2026-12-05).

### 4.1 Before R1 (implementation session)

**Not run.** The session's permission mode held every `pytest` and every other
Python invocation for approval. Only `git diff --check` ran: clean.

### 4.2 Codex R1: failed

Run by Codex on the pre-remediation tree, local, `TEST_DATABASE_URL` unset:

```text
env -u TEST_DATABASE_URL /opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -rs \
  -p no:cacheprovider --basetemp=/tmp/codex-rp11-observer-order-focused-20261205 \
  tests/test_rp11_evidence_root.py tests/test_rp11_issuance_observer.py
```

**1,156 passed, 41 failed** in 6.22s. A later diagnostic run hit the temporary
filesystem quota and is **invalid**; Codex then removed its exact base temporary
directories.

| Finding | Failures | Defect, in the tests only |
|---|---|---|
| R1-1 | 29: 4 evidence root + 25 issuance observer | The late-phase matrices expected a same-bytes new table file between the two completed readings to be refused. The contract compares bytes across readings and binds identity only within each reading |
| R1-2 | 12: `test_a_change_after_the_files_were_read_is_refused` | It asserted that `_relist` had been called once. With the new order these 12 changes pass the file rechecks and reach the final relisting before they are refused, so the count is 2 |

Claude matched this breakdown **by reading the code, not from test output** (the
failure list was not supplied and pytest was held): 4 late phases; 12 + 7 + 6 = 25
phases; and, of the 20 `CHANGES`, the 8 changes to a file already read are refused by
`_recheck_files` before the second relisting, leaving 12.

### 4.3 R1 remediation (tests and documents only)

* **R1-1:** `same-bytes-new-file` removed from both refusal matrices. Added, in each
  module, `test_a_same_bytes_new_table_file_between_the_readings_is_not_detected` over
  the same phases (4 and 25 cases): the inode differs, the bytes do not, and the facts
  equal an undisturbed observation's. The intra-reading swap and binding tests are
  unchanged. **No cross-reading identity policy was added.**
* **R1-2:** the final call-count assertion is replaced by the one-shot `late_hook` at
  the first relisting and `assert done == [True]`. Later calls are not constrained.
  Every expected refusal reason and subject is unchanged.
* No file under `tools/` changed in the remediation.

**Not run after remediation (state at remediation time; superseded by §6).**
`pytest`, `python3 .claude/hooks/test_guards.py` and
`git diff --check` were each held for approval. There is **no pass, failure or skip
figure for the remediated tree**, and nothing from §4.2 is carried over. The new tests
have not been shown to fail on the old ordering. **Codex must execute all of the
below.**

Runs requested of Codex at remediation time (local, unprivileged, database-free),
from the repository root, serially, with a fresh `--basetemp` that is removed
afterwards if `/tmp` space is short:

```text
env -u TEST_DATABASE_URL PYTHONDONTWRITEBYTECODE=1 \
  /opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -rs -p no:cacheprovider \
  tests/test_rp11_evidence_root.py tests/test_rp11_issuance_observer.py \
  tests/test_rp11_evidence_set.py tests/test_rp11_issuance_policy.py \
  tests/test_rp11_marker_storage_policy.py tests/test_rp11_marker_publication.py \
  tests/test_rp11_marker_recovery.py tests/test_rp11_activation_marker.py \
  tests/test_rp11_host_attestation_contract.py tests/test_rp11_residual_acceptance.py \
  tests/test_rp11_mount_residual.py tests/test_rp11_issuance_contract.py \
  tests/test_rp11_publication_review.py
```

then the scope selection (`tests/web/test_p3_4_static_assets.py`,
`tests/test_filesystem_layout.py`, `tests/test_rp11_a3_projection.py`,
`tests/test_rp11_cleanup.py`, `tests/test_rp11_current_approval.py`),
`python3 .claude/hooks/test_guards.py` and `git diff --check`. Earlier slices
disclosed local-only failures in broader guard selections (missing `jeepney`, the
approval procedure's line 90 wording, `libc6` drift); compare against that record
rather than assuming. The canonical bot, web and Foundry suites and `oracle-test`
were not used and are not needed for this slice.

## 5. Effects, risks and next action

* No deployment, migration or recovery effect; nothing imports either module's
  changed functions outside the already-unwired observers. Rollback: revert the two
  tool files; tests and documents follow.
* No commit or push. No host contact, source acquisition, provisioning, real
  record, A-2/AUTH, SA-2, service, `run_pass_a`, rehearsal, staging or production.
* Remaining: the trade-off in §1; a same-bytes replacement of the table file between
  the two readings is not detected; the after-last-reading window, which cannot be
  closed in a non-atomic observer; the first reading in `observe_issuance` and
  `observe_checkout_parent` follows the directory walks, so a mount made and removed
  before it is not seen; every blocker (`evidence-root-mount-residual-unevidenced`,
  `evidence-set-objects-unobserved`, the evidence set blockers,
  `mount-residual-host-unattested`) and `HOST_UNATTESTED`; no wiring.

**Next:** no review is outstanding for this slice (§6). The acceptance authorizes no
wiring, provisioning or host act and closes no gate.

**Reviewer focus suggested before the re-review (history):** (1) that nothing after
the second reading in the three functions examines the filesystem, including the code
after the `finally`; (2) the trade-off in §1, which the task accepted but which
removes a detection; (3) that the retargeted tests still prove what they proved (each
change is still reached by a recheck that runs); (4) whether the stated limits are
truthful; (5) the first run of the remediated tests.

## 6. Codex final re-review and disposition (2026-12-05)

**Final Codex disposition: no unresolved implementation, safety, security or
documentation finding remains within this inert, unwired, ordering-only slice;
accepted for this slice only.** R1-1 and R1-2 are resolved.

Codex inspected all three call sequences and the remediated tests, and confirmed:

* the second mount-table reading is the last filesystem observation in
  `observe_evidence_root`, `observe_issuance` and `observe_checkout_parent`;
* the comparison across the two readings remains bytes-only, and the path binding
  within each reading remains;
* the stated window after the final reading, and the trade-off for an object changed
  after its own recheck (§1), are truthful.

**Codex's independent results on the post-R1-remediation tree**, preceding this
documentation-only update (local, unprivileged, `TEST_DATABASE_URL` unset, synthetic
trees and tables only). The selections overlap; their figures are not additive.

| Check | Result |
|---|---|
| focused modules: `tests/test_rp11_evidence_root.py`, `tests/test_rp11_issuance_observer.py` | **1,197 passed** in 5.55s, 0 failed, 0 skipped |
| related semantic selection: the 13 modules listed in §4.3 | **5,424 passed** in 24.94s, 0 failed, 0 skipped |
| scope selection: static assets, filesystem layout, A-3 projection, cleanup, current approval | **691 passed** in 2.14s, 0 failed, 0 skipped |
| `.claude/hooks/test_guards.py` | all 40 cases passed (26 refused, 14 allowed) |
| `git diff --check` | clean on tracked files |

**Preserved history.** The R1 run of §4.2, **1,156 passed, 41 failed** in 6.22s,
stands as the failed result on the pre-remediation tree. The later diagnostic run
that hit the temporary filesystem quota, and one interrupted aggregate run, are
**invalid non-evidence**. After each quota incident Codex removed only its exact
disposable base temporary directories. The final runs retained temporary directories
for failed tests only, and their exact base temporary directories were removed. The
untested states recorded in §4.1 and §4.3 are superseded by the table above and stand
as history.

**Documentation finding, remediated.** Codex's final documentation review found that
the dated later-change pointers in the evidence root, issuance observer and evidence
set observer handbacks still said Codex review of this slice was pending. Each of the
three pointers now says the final re-review is complete, the slice is accepted for its
inert, unwired, ordering-only scope, and links to this section. The original dispositions
of those handbacks are unchanged, and no gate closure is implied. Only those three
pointers and this paragraph were edited for it; no tool, test or other document was.

**Not exercised:** no canonical suite and no `oracle-test` or other host run. Nothing
in the evidence above shows the new tests failing on the old ordering.

**Unchanged and remaining.** Trust model `/5`, pins, facts, judgements, record
schemas, blockers, paths, authorization and wiring are unchanged. The limits in §1 and
§5 remain, as do every gate and `HOST_UNATTESTED`. No source acquisition, host
contact, provisioning, real record or identity, A-2/AUTH, SA-2, service,
`run_pass_a`, rehearsal, staging or production activity occurred. This section is
documentation only: no tool or test was edited to write it. Uncommitted.
