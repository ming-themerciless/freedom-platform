# CANDIDATE — REVIEW ONLY — RP-11 current anchor, generation floor and protected layout

**Drafter:** Claude · **Date:** 2026-11-28 · **For:** Codex review, then Peter's decision

> **Superseded, 2026-11-28 (later).** The owner adopted a simpler single-server
> policy: one administrator-controlled protected current approval record, read
> fresh before startup, with an attended fresh approval after any restore.
> **The recommendation of design B below is not adopted.** A remote authority,
> certificates and automatic whole-machine rollback detection are out of scope.
> §5 is no longer an open decision list. The text below is kept as history; it
> rejects "design A", and the adopted policy accepts the limits it names for the
> restore case. Current:
> [handback](rp11-current-approval-handback.md) ·
> [operating procedure](../operations/rp11-current-approval-procedure.md).

This proposes a topology. It accepts, installs and chooses **nothing**: no key,
algorithm, service, host, directory, permission or control channel. It grants no
acquisition, start or execution authority.

Context: the [protected inputs contract](rp11-protected-preflight-inputs-review-contract.md)
takes the anchor and `generation_floor` as caller assertions.
[Candidate §14](rp11-single-host-pass-a-amendment-candidate.md#14-owner-policy-decisions--2026-11-28)
holds the accepted policy (D-1 … D-10).

## 1. The question the anchor has to answer

"For this scope, which envelope is current **now**, and is it still active?"
A digest shows identical bytes. A signature shows who wrote them once. Neither
shows that nothing newer exists.

## 2. Three designs compared

| Property | A. Mutable local digest or pointer | B. Authenticated live authority, plus a protected floor | C. Offline signed statement with expiry |
|---|---|---|---|
| Authorship | whoever can write the file; none independent of the host | key held off the pass host | key held off the pass host |
| Freshness | none: age of the pointer says nothing | answer bound to this request | only "signed before expiry" |
| Revocation | only if someone rewrites the file | seen at the next query | **not seen until expiry** |
| Replay of an older valid value | undetectable | refused by request binding and floor | accepted if unexpired and not below the floor |
| Same generation, two contents | silently overwritten | refused if the authority never issues two and the floor holds the digest | each verifier may be shown a different one |
| Restore or reboot | pointer rolls back with the disk | authority still states the newer generation | an older statement and floor can return together |
| Availability | depends only on local storage | **no answer, no start** | works while disconnected while the statement remains valid |
| Verdict | **reject** | **recommend** | reject as the default |

**The stale-but-signed case.** A statement for generation 7 is signed at 10:00
with expiry 13:00. At 11:00 the owner revokes and issues generation 8. A verifier
that never receives 8 finds 7 authentic, unexpired and not below its floor. Under
C it starts. A shorter expiry narrows the window and does not close it. Under B
the verifier must obtain an answer to its own request, so it learns of 8 or
refuses. C would need an explicit, recorded risk acceptance of that window.

## 3. Recommended topology (B), fail closed

### 3.1 Four parts, separately held

| Part | Holds | Must not be writable by |
|---|---|---|
| **Current authority** | issuance record (append-only), signing capability | the pass host, `capture`, any agent |
| **Verification trust** | what is needed to verify the authority | `capture`; whoever supplies the records |
| **Generation floor** | per scope: highest generation accepted, with its envelope digest | `capture`; the record supplier |
| **Protected inputs** | the fifteen fixed-role files | `capture` |

Trust material, floor and inputs are three separate places. The pass identity
reads what it needs and writes none of them. Concrete paths, owners and modes
are a later review. A root compromise of the pass host defeats all local parts
and is outside what this topology claims.

### 3.2 One exchange

1. The verifier creates a single-use request value and names the scope
   (activation, pass, host, capture root, operator, bands).
2. The authority answers with a signed statement binding: that request value,
   the scope, generation, envelope identity and digest, state, issue and expiry.
3. The verifier checks signature, request value, scope, window and the floor
   before trusting the reported state.
4. It durably records the authenticated generation and applicable state
   binding before acting on the answer. A newer authenticated revocation
   advances the known generation too. An unverified answer cannot change it.
5. Only a current active answer permits a caller to build the anchor for the
   existing loader. An inactive answer refuses start.

No cached answer, grace period, "last known good" or manual override exists.
Missing, late, malformed or unverifiable means refuse.

### 3.3 Freshness and revocation

* Freshness comes from the request value. Expiry is only a second bound and must
  cover a short exchange, not a whole day.
* Revocation is a new answer (state not active, or a higher generation). It acts
  at the next query. It is not retroactive and does not stop a running pass.
* A-3 is judged at pre-start. The default whole-pass bound is 2548 s, and a
  revocation inside it is not seen.
* A requery before band A1 that stops the pass on failure is **a distinct,
  opt-in owner policy**. It is not part of design B, not an existing requirement
  and not a new mandatory gate. Unless Peter adopts it, there is no requery.

### 3.4 Replay and same-generation equivocation

| Case | Rule |
|---|---|
| older generation | refuse (rollback) |
| same generation, same digest | allowed only inside a fresh, request-bound answer |
| same generation, **different** digest | refuse and latch the scope |
| higher generation | accept after all checks; raise the floor |
| captured earlier answer | refused: request value differs |

The authority must never issue two digests for one scope and generation. The
floor only detects a conflict with what **this** verifier saw; a new or lost
floor cannot. The existing code compares `anchor.generation >= generation_floor`
and keeps no digest, so **it does not detect equivocation**.

### 3.5 Floor rules

* Persistent and monotonic. **Never reset at boot**, reinstall, cleanup or
  capture-root change. Not held on volatile storage.
* Missing, unreadable or malformed refuses. It is never read as zero.
* First initialization is its own authorized act, from the authority's stated
  generation.
* A disk or VM restore may roll the floor back. The live authority is the
  primary protection then; the floor is the second line.

### 3.6 Availability

The authority becomes a start dependency. An outage delays a pass and costs no
data. For an attended, rare, owner-authorized pass that is the better failure.
Nothing about an outage permits switching to design A or C.

### 3.7 Custody

Peter alone grants, so Peter or a Peter-controlled holder decides what is
current. The named operator queries and starts; they do not sign. Agents hold no
signing capability and do not write the floor. Whoever supplies records or views
does not thereby supply the anchor.

### 3.8 Recovery

| Event | Recovery |
|---|---|
| authority unavailable | wait; no passes |
| authority or signing capability lost or suspect | no passes; establishing new verification trust is a separately authorized act with a generation above any ever issued |
| floor lost or corrupt | refuse; reinitialize by authorized act, never below the authority's issuance record |
| equivocation latch | preserve both statements; investigate; clear only with a higher generation and a recorded disposition |
| protected inputs damaged | replace from the issuance record; the digests must match, otherwise issue a new generation |

Recovery never deletes evidence and never lowers a floor.

### 3.9 No circular pins

```text
records ◀─ source statements ◀─ views ◀─ snapshot ◀─ envelope ◀─ authority answer
                 ▲                                                      ▲
          source pins (external)                      verification trust (out of band)
```

* An arrow points to what is pinned. Nothing earlier names anything later.
* A source statement holds no digest of its own document and not the commit that
  records it.
* The envelope holds nothing about the answer that names it, the verification
  trust or the floor.
* The verification trust is not delivered by anything it verifies.
* The floor is verifier state. It is an input to no pinned document.

## 4. Source-to-view production

The [inert projector](rp11-a3-projection-handback.md) turns four pinned source
snapshots into the four views. It does not choose who pins them. Under B the
pins and expected values come from the issuer when a generation is prepared, and
the snapshot window must lie inside the statements' window. Nothing enforces
that last rule yet.

A-3 also names any newer **decision** record. The four views cannot cover one
filed elsewhere; only the authority's answer can reflect it.

## 5. Decisions needed before any implementation of B

1. Accept B, or accept C with its stale window explicitly (owner).
2. Who operates the authority and where, away from the pass host (owner).
3. Optionally, whether to adopt a requery before A1 as a separate policy (owner;
   not needed to accept B or C, and not a gate).
4. Maximum statement lifetime and answer lifetime (owner).
5. Whether the four documents get statements at the projector's fixed positions
   (owner; it changes how current-state records are written).
6. Mechanism, algorithm, layout and permissions (technical, later review).

## 6. Not established

Codex reviewed the candidate alongside the inert projector. The project
still needs an owner decision on the authority, protected floor and layout.
Before implementation, the verifier contract must specify the digest and
state retained for an authenticated inactive answer, and test that a reboot
or restore cannot turn a known revocation into acceptable old state. No
deployment component was exercised or provisioned.
[Projector disposition](rp11-a3-projection-handback.md#independent-codex-disposition)
