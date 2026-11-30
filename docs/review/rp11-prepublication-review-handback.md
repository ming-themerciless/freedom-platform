# RP-11 pre-publication semantic review — handback

**2026-11-29 · Claude implementation, three remediations and Codex independent
review complete.** Inert, unwired, uncommitted, on top of `bc278dc`.

Implements [candidate](rp11-single-host-layout-issuance-candidate.md),
"Pre-publication review input". The slice was not already present: the only
composition required an `AuthenticatedAnchor`, which asserts currency.

## Third finding and remediation — record digest form

**Found while remediating the second, by reading:** `review.record_sha256` was
compared without a type check, so a hand-built `PublicationReview` holding an
object with permissive equality would have passed both the approved and the
staged comparison. The maintainer directed that it be closed in this slice.

**Remediation:** `require_reviewed_publication` requires `review.record_sha256`
to be an exact `str` of lowercase 64-hex, immediately after the review's exact
type and before any comparison. Otherwise it refuses as `reviewed` / `review`.
No import was added.

**Other fields:** the comparator reads only `record_sha256` and `bundle` from the
review, and `bundle` already has its shape check. It does not read
`envelope_sha256`, `a3_snapshot_sha256`, `envelope_id`, `generation`,
`activation_id`, `operator`, `pinned_commit`, `record_expires` or `reviewed_at`.
They were left unchanged and are **not validated** on a hand-built review, so a
later consumer of any of them must validate it.

New control `test_a_malformed_reviewed_record_digest_is_refused` (12 values:
permissive and custom equality, `str` subclasses, bytes, `None`, empty,
uppercase, wrong length, trailing newline, non-hex), each with the genuine bytes
and with other bytes under two approved digests. It was **not run**, against
either the fixed or the unfixed code.

## Second finding and remediation — identity shape

**Codex re-review, after 2,576 green focused tests on the first remediated tree**
(that run does not cover the tree as it is now): `require_reviewed_publication`
required an exact outer tuple only, so a nested object with its own equality
could compare equal to a reviewed name or digest.

**Remediation:** `is_bundle_identity` in `tools/rp11_pass_a_inputs.py`, with no
I/O, requires an exact tuple of the fifteen fixed names in order, each in an
exact pair of exact `str`, with a lowercase 64-hex digest. Types are required
before any value is compared. The comparator applies it to `review.bundle`
(refused as `reviewed` / `review`) and to `verified_bundle` (`reviewed` /
`bundle`) before equality. Nothing new calls either function.

New controls in `tests/test_rp11_publication_review.py` put each malformed shape
on the verified side, the review side and both. They cover custom equality, `str`
and `tuple` subclasses, list and wrong-length pairs, malformed digests, and
missing, extra, duplicate, wrong and reordered names. They were **not** run
against the unfixed code, so none has been observed to fail.

## First finding and remediation — bundle binding

**Blocking (Codex), after a green 2,533-test focused run on the earlier tree:**
the publication comparison bound only the approval record. A test explicitly
accepted a bundle changed after the review. That run does not cover the tree as
it is now.

**Remediation:**

* The review now returns `bundle`: all fifteen files as an immutable tuple of
  `(file name, SHA-256)` pairs, ordered by name. Each digest is the one its read
  was verified against.
* `require_reviewed_record` is renamed `require_reviewed_publication` and also
  requires `verified_bundle` (no default), which must equal `review.bundle`
  exactly. Any difference is refused as `reviewed` / `bundle`.
* The test accepting a post-review change is removed. Failing controls replace
  it: changed and missing file for every role; extra, renamed and swapped files;
  another self-consistent bundle; changed, missing and mislabeled digest at every
  position; extra, repeated, reordered and wrong-typed identities. The
  changed-record-bytes control is kept.

## Delivered

`review_proposed_publication(record, inputs_layout, run, plan, *, now,
max_lifetime)` in `tools/rp11_current_approval.py` judges exact proposed record
bytes and the bundle at its final path. It returns `PublicationReview`: record,
envelope and A-3 snapshot digests, envelope id, generation, activation, operator,
commit, record expiry, review instant and `bundle`. It carries no bound records.

`require_reviewed_publication(review, *, approved_sha256, staged,
verified_bundle)` refuses unless the approved digest and the staged bytes are
both the reviewed record and the supplied bundle identity is the reviewed one.

| File | Change |
|---|---|
| `tools/rp11_pass_a_inputs.py` | `ProposedAnchor`, `ReviewedInputs`, `BundleIdentity`, `review_proposed_inputs`; envelope rules and directory composition moved into private `_envelope` and `_bind_directory`, shared with startup |
| `tools/rp11_current_approval.py` | the two functions above; `_judge` now returns the named values, and startup builds its anchor itself; request and bound-run checks shared; new refusal codes `type`, `size`, `path`, `reviewed` |
| `tests/test_rp11_publication_review.py` (new) | synthetic cases |

**Startup code was restructured**, so it needs review as much as the new path.
Intended behavior is unchanged: it still reads the keeper, still is the only
place provenance is asserted, `load_bound_inputs` and `accept_envelope` still
require the exact `AuthenticatedAnchor` type, and `BoundInputs` has the same
fields. The remediation's one change on that path: `_bind_directory` also returns
the envelope, which `load_bound_inputs` discards.

No scope guard changed: both `tools/` files were already declared, and `tests`
and `docs` are listed as non-production. No new module is imported beyond the two
modules' existing import sets.

## Choices for review

* **Identity form.** File names rather than role values, because an issuer can
  rebuild it from a directory listing alone:
  `tuple(sorted(digests_by_file_name.items()))`. Order and container type are
  part of equality.
* **Final path.** The bundle directory's last component must equal the intended
  activation id, so a `.staging-<id>` directory is refused. Startup has no such
  check. It encodes candidate control C-2, which is not yet accepted.
* **No keeper argument.** The review cannot read the keeper. It therefore does
  not apply startup's keeper/input overlap refusal.

## Limits

* A point-in-time judgement. Startup reads the keeper and judges again at its own
  instant, and may refuse what the review accepted.
* The comparator checks form, not origin. A hand-built `PublicationReview` with
  well-formed values that agree with the caller's arguments still passes: nothing
  shows that `review_proposed_publication` made it.
* The comparator does no I/O and holds no lock. It cannot tell that
  `verified_bundle` was reverified independently, or when: passing
  `review.bundle` back matches and checks nothing.
* The review lists no directory, so it does not see a sixteenth file. The
  comparison refuses one only if the caller's identity comes from a complete
  listing.
* The identity covers names and bytes, not owner, mode, link count or ACL. Those
  stay with the protected loader and the issuance checker.
* `tools/rp11_issuance_policy.py` was not changed and nothing calls the review or
  the comparator. The checker has no semantic-review step and does not compare
  its staged or bundle digests with the reviewed ones.

## Verification

Codex ran the final database-free focused selection below: **2,673 passed in
16.01 seconds**, with zero failures or skips. It covers the publication review,
all fifteen bundle roles, current-approval startup regressions, issuance policy,
A-3 projection, preflight, expectations, continuation, cleanup, static scope,
no-execution, capture, retention and R5 pins. `git diff --check` passed.

An additional broad guard selection reported **1,177 passed, 25 skipped and 2
failed**. The skips were the expected unset-database and local identity/limit
cases. Both failures are outside this diff: the local environment lacks
`jeepney`, and the pre-existing current-approval procedure wording trips the
storage-claim vocabulary guard. Neither failing module or sentence was changed
by this slice; the relevant containment and no-execution guards passed in the
focused selection.

To run, from the repository root:

```text
env -u TEST_DATABASE_URL PYTHONDONTWRITEBYTECODE=1 \
  /opt/freedom-blades/runtime/venv-web/bin/python -m pytest -q -rs -p no:cacheprovider \
  tests/test_rp11_publication_review.py \
  tests/test_rp11_issuance_policy.py tests/test_rp11_current_approval.py \
  tests/test_rp11_a3_projection.py \
  tests/test_rp11_pass_a_inputs.py tests/test_rp11_pass_a_preflight.py \
  tests/test_rp11_pass_a_expectations.py tests/test_rp11_pass_a_continuation.py \
  tests/test_rp11_cleanup.py tests/web/test_p3_4_static_assets.py \
  tests/phase_5_0_evidence/test_no_execution.py tests/phase_5_0_evidence/test_rp11_capture.py \
  tests/phase_5_0_evidence/test_rp11_retention.py tests/test_r5_runner.py
```

The v40 pins were not recomputed. No file under `tools/phase_5_0_evidence/` was
edited.

## Boundaries and next action

No commit, push, source acquisition, host contact, provisioning, approval record,
A-2 or AUTH grant, SA-2 build or install, service action, `run_pass_a`,
operational pass, or production or staging access. No deployment, migration or
recovery effect.

**Disposition:** accepted for the inert pre-publication slice after remediation.
No blocking implementation or safety finding remains. This is not approval to
publish or start. The next gate remains reviewed host-fact observation and
rehearsal work in candidate §8; provisioning and every operational gate remain
separate.
