# Freedom Blades Platform — Master Implementation Plan

Status: Controlled baseline v1.9 — implementation-first delivery reset accepted
2026-10-12; Phase 3 and Phase 4 gates remain approved; Phase 5 development and
full disposable-server testing are authorized under the active delivery plan

Baseline date: 2026-10-12

Document owner: Peter Duscha, Product Owner

Acceptance authority: Peter Duscha, Maintainer and Product Sponsor

Audience: Maintainers, implementation agents, reviewers, and operators

Repository: `freedom-platform` (renamed from `freedom-bot` on 2026-10-06)

Primary rules source: `Freedom Blades - Homebrew Rules.pdf`

## Reading map — which sections a task actually needs

This document is long and is cited by section number from roughly 126 other
documents, so **it is deliberately not split into per-phase files**: the section
numbers are load-bearing references in review artifacts that must not be
rewritten. Read it by section instead.

**Always read first**, whatever the task:

| Section | Why |
|---|---|
| [§0](#0-document-control-and-project-governance) | baseline, change control, accountable roles |
| [§20](#20-immediate-next-actions) | the current action pointer and what is authorized right now |
| [§16](#16-claude-code-working-protocol) | the agent working protocol, handoff and reviewer checkpoints |

**Then read the sections your task touches**, and no more:

| Task | Sections |
|---|---|
| Any milestone or phase work | [§12](#12-implementation-phases), plus the phase's own subsection and acceptance criteria |
| Architecture or layering | [§3](#3-governing-principles), [§5](#5-system-architecture) |
| Schema, migration or import | [§6](#6-data-ownership-and-synchronization), [§7](#7-database-model); skill `migration-staging` |
| Authorization, roles or approval | [§4](#4-product-roles-and-authorization), [§8](#8-approval-workflow), [§9](#9-security-baseline) |
| Missions, attendance or rewards | [§10](#10-mission-and-attendance-model) |
| Bastions or facilities | [§11](#11-bastion-strategy); skill `rules-sourcing` |
| Testing or evidence | [§13](#13-testing-strategy); skill `run-suites` |
| Deployment or operations | [§14](#14-deployment-and-operations) |
| Retiring the Freedom bot or Sheets | [§15](#15-legacy-runtime-retirement) |
| A decision, gate or release question | [§17](#17-decision-governance), [§18](#18-initial-release-definition), [§19](#19-definition-of-platform-completion) |

Reading a section you do not need is waste; **skipping one you do need is a
defect**. When in doubt, read it. Nothing here narrows §16.1's requirement to
read `.agents/AGENTS.md` completely, which is short and has no scoped reading.

## 0. Document control and project governance

### 0.1 Purpose of this document

This document is the product roadmap and technical milestone contract. It says
what outcomes and controls each phase must deliver. It is not, by itself, a
calendar commitment or a substitute for a phase delivery plan.

Detailed project controls live under `docs/project-management/`:

- [`README.md`](project-management/README.md) — governance, roles, gate process,
  estimation rules and management definition of ready/done;
- [`status.md`](project-management/status.md) — concise current phase, gate,
  forecast, evidence and blockers; verbatim history is indexed under
  [`status-archive/`](project-management/status-archive/);
- [`raid-register.md`](project-management/raid-register.md) — risks,
  assumptions, issues and dependencies;
- [`decision-register.md`](project-management/decision-register.md) — decision
  index and deadlines, linked to the full OD record; and
- [`change-log.md`](project-management/change-log.md) — baseline amendments and
  their scope, schedule and risk effects.

The approved technical requirements remain in this document and the linked
ADRs, rules, operations and review records. Supporting registers may summarize
them but never silently override them.

### 0.2 Baseline and change control

Version 1.0 is the controlled baseline accepted by Peter Duscha on 2026-08-02,
as recorded in `docs/project-management/change-log.md`. Earlier phase
acceptances remain valid evidence; they do not by themselves approve later
scope, estimates or gates.

After acceptance, a material change to scope, authority, privacy, architecture,
data ownership, release criteria, phase order or target range requires:

1. a change-log entry identifying requester, reason and affected requirements;
2. impact assessment for scope, dependencies, estimate, risk, testing,
   migration and operations;
3. Product Owner recommendation and Technical Lead review;
4. Acceptance Authority approval before the change becomes effective; and
5. a new baseline version when the roadmap or release boundary changes.

Clarifications that do not change those matters may be recorded without a new
baseline, but still need a dated change-log entry. Git history is evidence of
edits, not evidence of project approval.

**Baseline v1.9 delivery amendment (2026-10-12).** Research, proof and contract
artifacts are supporting evidence, not preconditions that must be made complete
before reversible implementation begins. Work is implemented in small slices,
tested comprehensively on `oracle-test` and reviewed on running behavior; from
2026-11-29, Claude Code is the implementer and Codex the independent, read-only
reviewer (§16.4).
Reversible implementation details do not require separate change control.
Formal approval remains required for product scope, production data authority,
authorization/privacy policy, destructive production behavior, irreversible
architecture and production activation. This amendment supersedes older
research-only hard stops and WP-4 through WP-7 documentation gates for
development; it does not authorize production or staging mutation.

Archiving verbatim superseded status or handover blocks is a documentation
clarification, not a baseline change, when the canonical paths remain as
current-state entry points, archive hashes and navigation are recorded, and no
decision, finding, gate, authority or disposition changes. Archived text is
evidence and must not be silently rewritten. A historical authorization does
not become current authority when moved, linked or read.

### 0.3 Accountable roles

Project and release accountability remains with the maintainer when AI
assistants do the work. From 2026-11-29, among the agent tools, Claude Code is
the implementer and Codex the independent, read-only reviewer (§16.4); that
allocation grants no authority. This is a solo-maintainer project:
Peter Duscha may hold multiple accountable roles. Independent technical review
may be performed by an agent that did not implement the work, but that reviewer
cannot approve its own recommendation; Peter records the gate decision.

| Role | Accountable for |
|---|---|
| Product Sponsor / Acceptance Authority | baseline, priority, funding/capacity, risk acceptance and release approval |
| Product Owner | scope, outcomes, backlog order, decisions and acceptance recommendation |
| Technical Lead | architecture, decomposition, estimates, technical integration and readiness recommendation |
| Data Owner | field ownership, migration reconciliation and real-data rehearsal approval |
| Security Reviewer | authentication, authorization, privacy and security gate evidence |
| Operations Owner | environments, backup/restore, deployment, monitoring, rollback and service readiness |
| Delivery Lead | status, dependencies, RAID, change control, gate scheduling and forecast |
| Independent Reviewer | evidence-based review without approving their own implementation |

Current assignment: Peter Duscha is Product Sponsor, Acceptance Authority,
Product Owner, Data Owner, Operations Owner and Delivery Lead. For each package,
Peter designates the implementing agent as the working Technical Lead.

At a mandatory production, security, authorization/privacy,
migration/data-integrity, financial/rules, Foundry-write or destructive-cutover
checkpoint, a different Independent Reviewer than the implementer is required.
Ordinary reversible implementation and disposable-host testing do not wait for
an independent review gate.

Security-sensitive work receives a separate security-focused review before Peter
decides its gate. Tool names such as Claude, Gemini and Codex describe delivery
resources, not approval authority. §16.4 allocates the implementer and reviewer
roles among the agent tools.

### 0.4 Planning and reporting rules

- Target ranges are rough-order planning ranges for one focused implementer;
  they are not commitments and exclude blocked time unless a phase plan states
  otherwise.
- Before a phase starts, its Technical Lead produces a work breakdown,
  dependency check, capacity assumption, estimate range with confidence,
  review/remediation allowance and named owners.
- Calendar forecasts include maintainer decisions, independent review,
  remediation, operational rehearsal, deployment and contingency.
- Progress is measured by accepted deliverables and closed gate criteria, not
  lines of code, elapsed time or raw test counts.
- A phase plan must replace subjective terms such as `promptly`, `small`,
  `reliably`, `agreed period` or `production-like` with a numeric threshold,
  named environment or an explicitly approved operational check before the
  affected criterion can close.
- The Delivery Lead updates `docs/project-management/status.md` at each material
  change and at least once per active delivery week.
- Forecast variance outside the approved range, a newly critical risk, or a
  blocked critical-path dependency triggers re-planning rather than silent
  compression of testing or review.

### 0.5 Project success measures

The first release succeeds only when all §18 scope is accepted and:

- every imported active Actor is mapped or explicitly unresolved in the signed
  reconciliation report; no identity discrepancy is silently accepted;
- automated migration/import tests show zero partial commits across injected
  failure paths and the supervised rehearsal produces no unexplained mutation;
- authorization tests show zero successful ordinary-member calls to Council or
  Platform-Administrator operations;
- duplicate and concurrent apply tests produce one durable effect and no
  duplicate audit effect;
- backup restoration and the documented application rollback are exercised in
  a disposable or staging environment within the release gate;
- all blocking review findings are closed and re-reviewed, with no waived
  security, identity, financial-integrity, migration or authorization defect;
- monitoring exposes health without secrets or player data; and
- the Acceptance Authority signs the release record after the Data, Security
  and Operations Owners recommend readiness.

## 1. Purpose

This document is the implementation contract for evolving the current
Freedom Bot into a secure, database-backed Freedom Blades platform.

The target product consists of:

- a branded web application;
- the existing Freedom bot, reduced over time to a Discord adapter and then retired under §15.2; Discord itself is retained permanently;
- a PostgreSQL database and immutable transaction/audit history;
- Discord authentication, role verification, events, attendance, and
  notifications;
- controlled synchronization with the Foundry VTT world `The Guild`;
- Guild Council approval workflows;
- automated homebrew workflows for downtime, crafting, learning, mining,
  lifestyle, missions, rewards, and Bastions; and
- a future, optional AI-assisted report-writing workflow.

Music is not part of the platform. Its former command implementation,
dependencies, configuration and deployment templates have been removed. No
platform phase or release criterion includes music.

This is an incremental replacement of a live system. It is not a rewrite and
does not authorize deleting the current bot, its current Google Sheets runtime
integration, live data, or deployment configuration. The legacy Freedom bot
continues to use Google Sheets until its Sheet-backed behavior has been replaced
by the database-backed Freedom Blades Manager and the cutover has been verified.
The Foundry active-character snapshot supplies Actor data outside the Sheet-era
model. Google Sheets remains the accepted legacy store for each Sheet-era field
until that field's typed domain package passes migration and cutover. It is not
the permanent platform authority, and its state is not copied into a generic
interim database model.

## 2. Repository strategy

### 2.1 Decision

Develop the platform inside this repository.

Do not create a temporary sibling application that will later replace the
repository. Do not delete the Freedom bot after the website is introduced; its retirement is governed solely by §15.2, and Discord itself is never retired.
The bot remains the Discord-facing adapter for notifications, event
integration, voice attendance, and optional lightweight commands.

The repository was renamed administratively on 2026-10-06 from `freedom-bot`
to `freedom-platform`. The rename does not rename the Freedom bot application
or change its retirement gate.

### 2.2 Intended repository layout

The layout should evolve incrementally toward:

```text
freedom-platform/
├── application/             # use cases shared by web, bot, and Foundry
├── domain/                  # framework-free game and platform policy
├── adapters/
│   ├── database/
│   ├── discord/
│   ├── foundry/
│   └── sheets/
├── web/                     # HTTP routes, forms, templates, static assets
├── ext/commands/            # existing Discord commands during migration
├── migrations/              # database migrations
├── tests/
│   ├── unit/
│   ├── application/
│   ├── integration/
│   ├── contract/
│   └── e2e/
├── docs/
│   ├── adr/
│   ├── operations/
│   ├── rules/
│   └── implementation-plan.md
├── foundry-module/          # versioned Freedom Blades Foundry module
└── infra/                   # systemd, reverse proxy, database, deployment
```

Do not perform a mass move merely to obtain this layout. Move a module only
when its current feature is being migrated and protected by tests.

## 3. Governing principles

1. PostgreSQL becomes the authoritative operational store.
2. The website, bot, and Foundry connector call the same application services.
3. Domain rules do not import Discord, web, Google, Foundry, or ORM libraries.
4. No advancement, reward, or imported Foundry change is official without the
   required Guild Council approval.
5. All state changes are transactional, idempotent where applicable, and
   auditable.
6. Stable IDs identify users, characters, and external records. Names are
   mutable display values.
7. Foundry is accessed through supported APIs and a narrow module. Never write
   directly to Foundry LevelDB.
8. Google Sheets remains a legacy Discord-bot dependency and per-field legacy
   authority during the transition. Each typed package migrates its fields once;
   the Sheet is retired only after every database-backed replacement and cutover
   has been verified.
9. Authorization is enforced on the server for every request and command.
10. AI may draft or extract proposals but never decides or applies game state.
11. Production data is never used in automated tests or committed fixtures.
12. Existing behavior is preserved until a documented requirement changes it.

## 4. Product roles and authorization

### 4.1 Roles

The application recognizes capabilities, not only role names:

- **Visitor**: not authenticated; sees only a login page and explicitly public
  material.
- **Guild Member**: authenticated and currently a member of the configured
  Freedom Blades Discord guild.
- **Character Owner**: a Guild Member with an active access link to one or more
  characters.
- **DM**: a Guild Member permitted to create and operate mission drafts.
- **Guild Council**: a Guild Member with the configured Discord role ID and
  approval/edit capabilities.
- **Platform Administrator**: a narrowly assigned operational role for
  deployment and exceptional recovery. It must not silently imply game-policy
  authority.
- **Service Principal**: the bot, Foundry module, import worker, or scheduled
  worker using scoped credentials.

Discord role names are presentation only. Configuration and authorization use
stable Discord guild and role snowflakes.

### 4.2 Character access

Use a many-to-many relationship:

```text
DiscordUser 1 ── * CharacterAccess * ── 1 Character
```

`CharacterAccess` includes:

- user ID;
- character ID;
- access kind: `owner`, `co_owner`, `delegate`, or `viewer`;
- active/revoked state;
- default-character flag;
- grantor;
- grant/revoke timestamps;
- optional expiry;
- reason; and
- audit correlation ID.

A user may have multiple characters. A character may have multiple authorized
users. Guild Council manages links. Ordinary bot character choices are limited
to active, linked characters permitted for that command.

### 4.3 Authorization rules

- Website direct mutations require Guild Council unless a later requirement
  explicitly delegates a narrow action.
- Ordinary users initially have a read-only website.
- Ordinary users may perform existing approved mutations through bot commands,
  limited to linked characters and authorized channels.
- DMs may edit their own mission drafts but cannot apply settlements.
- Guild Council may edit proposals and approve them.
- Role verification occurs server-side. Cached roles are not permanent proof.
- Every privileged mutation records the acting Discord user and current
  authorization context.
- Removing a Discord role or guild membership must revoke effective
  authorization promptly.

## 5. System architecture

### 5.1 Components

```text
Browser
   │ HTTPS
   ▼
Web application ───────────────┐
                               │
Freedom bot ───────────────────┼─> Application services ─> Domain
                               │             │
Foundry module ────────────────┘             ▼
                                         Repositories
                                             │
                  ┌──────────────────────────┼──────────────────┐
                  ▼                          ▼                  ▼
              PostgreSQL              Google Sheets       External APIs
             authoritative          legacy bot only      Discord/Foundry
```

### 5.2 Technology baseline

Record final choices as ADRs before framework scaffolding. Recommended
baseline:

- Python version matching deployment;
- FastAPI for the versioned API and HTTP application;
- server-rendered Jinja templates with modest HTMX-style enhancements;
- SQLAlchemy 2.x for database mapping;
- Alembic for migrations;
- PostgreSQL in production;
- pytest for all test levels;
- existing Pycord bot as the Discord Gateway process;
- Caddy or nginx for TLS termination and reverse proxying.

Avoid a large SPA initially. The product is dominated by forms, tables,
approval queues, diffs, and reports. A separate frontend build ecosystem is
not justified until a measured interaction requirement demands it.

### 5.3 Processes

Run at least:

- `freedom-web`: HTTP application;
- `freedom-bot`: Discord Gateway and commands;
- PostgreSQL;
- reverse proxy;
- Foundry VTT; and
- optionally `freedom-worker` when durable background work becomes necessary.

Do not implement an in-memory job queue for work that must survive restarts.
Initial small jobs may execute synchronously outside the event loop. Introduce
a durable worker only for concrete needs such as imports, sync, or large
settlements.

## 6. Data ownership and synchronization

### 6.1 Required field ownership matrix

Before enabling writes, create `docs/rules/field-ownership.md`. Every synced
field must be one of:

- **Foundry snapshot-only**: read from the immutable snapshot for display or
  calculations, with no independently editable database representation.
- **Foundry-owned**: database imports changes where a concrete platform use case
  requires a persisted projection; database does not overwrite it.
- **Database-owned**: Foundry differences create warnings or may be copied into
  the database only through an explicit, selected Council correction.
- **Council-approved shared**: Foundry differences create approval proposals.
- **Derived**: calculated from authoritative inputs; Council corrections change
  the inputs or create an explicit compensating override rather than silently
  replacing history.
- **Display-only**: cached for presentation and safe to refresh.

Initial recommendation:

| Field group | Initial owner |
|---|---|
| Foundry Actor ID and world ID | external mapping |
| Character name and image | Foundry snapshot for comparison/display; name may be corrected in PostgreSQL through the protected workflow |
| Species/race, class, subclass, background, ability scores, feats and level | PostgreSQL, protected Council correction |
| Discord ownership links | PostgreSQL |
| Missions, badges, last played | PostgreSQL |
| Downtime and learning progress | PostgreSQL |
| Lifestyle/living cost, weekly expenses and Moradinium | PostgreSQL |
| CRP and homebrew crafting state | PostgreSQL |
| Bastion state | PostgreSQL |
| Currency, debt and other homebrew balances | PostgreSQL |
| Magic and homebrew-managed items | PostgreSQL; maintained manually in Foundry and compared on snapshot import |
| Languages, tool proficiencies and special-weapon proficiencies | PostgreSQL; maintained manually in Foundry and compared on snapshot import |
| Specials, no-shows and other Sheet-era homebrew state | PostgreSQL |
| Skill proficiencies, mundane items, resistances, speed, conditions and other non-homebrew Actor mechanics | Foundry snapshot, read-only; persist no separately managed copy unless a later use case requires one |

The matrix states the **target owner**, not that the field has already migrated.
Each row also has a migration state: `legacy`, `shadow`, `database`, or
`retired`. Until a package-specific gate moves a field to `database`, its
accepted legacy path remains authoritative for production behavior and the new
platform must not write it. Target ownership never authorizes a premature
generic representation or an unreviewed cutover.

### 6.2 Conflict policy

Never silently apply a bidirectional last-write-wins rule.

A sync comparison records:

- external and internal values;
- field owner;
- external record/version;
- internal version;
- detection time;
- proposed action;
- conflict state; and
- resolution/approver.

Council-approved shared fields generate proposals. Database-owned fields do
not get overwritten by Foundry imports. Foundry-owned fields may be refreshed
automatically only after the mapping and validation rules are approved.

A Foundry snapshot is read-only evidence and a source of roll inputs. Skill
proficiencies and other non-homebrew Actor mechanics are read from the immutable
snapshot when application services need them; they do not become a second
managed character model in PostgreSQL. Database-authoritative values are used
for calculations whenever the database owns that field.

For magic items, languages, tool proficiencies, special-weapon proficiencies and
every other database-owned field represented in Foundry, reconciliation emits a
warning that the Foundry Actor is out of date and should be updated manually.
The platform does not write changes back to Foundry in this release.

A Guild Council member may deliberately use snapshot values to correct selected
database-authoritative fields, but never through a whole-Actor overwrite. The
preview presents a versioned allowlist of eligible fields as individually
selectable checkboxes, defaults them to unselected, shows before/after values and
all affected calculations, and requires one Council member to confirm. The
correction is atomic and append-only audited with the snapshot checksum and a
reason. Reference-only Foundry fields and unknown JSON paths are never eligible
for database overwrite.

Every database-managed current-state field is manually correctable by any one
currently authorized Guild Council member **after the package owning that field
has introduced its typed domain model and passed its migration/cutover gate**.
No second approver is required. Before that gate, corrections continue through
the accepted legacy workflow and the platform may compare or report the field
but must not persist a second editable representation.
Corrections must use domain-aware operations: ledger, mission, crafting,
inventory and other historical state is corrected through an explicit
compensating action rather than editing or deleting the original record.

Field ownership and correction sensitivity are separate. The versioned field
profile assigns each database-managed field one correction mode:

- **standard correction**: editable by one Council member with validation and a
  required reason;
- **protected correction**: for identity and progression facts such as name,
  race/species, class, subclass, background, ability scores, feats and level;
  it requires a dedicated before/after confirmation and warns about dependent
  calculations, but still requires only one Council member; or
- **compensating correction**: for balances, items, downtime, missions, debt,
  expenses and other transaction/history-backed state; it appends a correction
  transaction and leaves the original history intact.

Every successful or refused correction records the Council Discord user,
authorization context, time, source, reason, before/after values, correlation ID
and, when applicable, snapshot checksum. Council members and Platform
Administrators can read and search these audit records, but neither role can
change or delete them through the application.

### 6.3 Foundry constraints

The deployed baseline currently identified is:

- world: `The Guild`;
- world ID: `the-guild`;
- Foundry core: `14.367`;
- system: `dnd5e`;
- system version: `5.3.3`;
- source folder: `Characters (active)`.

Phase 2 does not connect to live Foundry. A Guild Council member deliberately
exports an offline snapshot. The importer operates only on the supplied
artifact and never writes to Foundry.

The Phase 7 live connector must check compatible versions and fail safely on
unsupported versions. It must use a Foundry module and authenticated HTTPS API.
Reading or writing the live LevelDB database is not an application integration.

### 6.4 Immutable Foundry snapshot

The Phase 2 snapshot is an immutable, content-addressed record rather than a
mutable interchange file:

- the export includes the world ID, Foundry core version, game-system ID and
  version, source-folder ID and name, export time, schema/exporter version, and
  every selected Actor's stable external ID;
- a Guild Council member takes the snapshot deliberately; one Council member is
  sufficient to trigger an import;
- the original artifact is preserved byte-for-byte and identified by a SHA-256
  checksum recorded before parsing;
- the snapshot record stores its checksum, provenance, triggering Discord user
  or supervised-bootstrap actor, import time, selected folder, outcome, and an
  audit correlation ID;
- changing any byte creates a different snapshot. An imported artifact and its
  audit record are never edited or overwritten;
- preview, apply, reconciliation, audit, and every created external mapping
  reference the same snapshot record and checksum;
- parsing or previewing does not change character data;
- reapplying the same checksum is a successful no-op or a typed
  duplicate result, never a second mutation; and
- a later snapshot is a new immutable record and explicit reconciliation event,
  not a replacement for the initial snapshot.

The supervised first import is a bootstrap operation and requires no separate
approval record. It still records the supervising actor, exact checksum,
selected folder, time, result and correlation ID in the append-only audit log.
Later imports require one currently authorized Guild Council member to trigger
them; triggering the import is the authorization event and no second approval
workflow is required.

The Manager UI accepts an offline snapshot and presents an import button only to
Guild Council members. A Platform Administrator can select which Actor folder
inside the snapshot is used; the default is `/actors/Characters (active)`.
Selecting a folder and triggering an import are separate permissions: Platform
Administrator alone does not grant game-policy authority to apply an import.
Every attempted or completed import, including refusals, is audited. Snapshot
import and reconciliation audit history is visible to Guild Council members and
Platform Administrators; neither can change or delete it through the application.

Snapshots are sensitive operational records. Accept only the documented data
format; enforce byte-size, Actor-count, nesting and parsing limits; reject
archives, executable content, unknown top-level structures and path-bearing
uploads; and parse outside the database transaction. Store original artifacts
with restricted access and encryption/backup treatment. Audit visibility does
not by itself grant permission to download the raw artifact, and snapshot
retention must be documented separately from the permanent checksum and audit
record.

Automated tests use small synthetic artifacts with synthetic actors. Real
Council snapshots are operational inputs and must never be committed as test
fixtures.

### 6.5 Import, correction and audit invariants

The following are implementation contracts, not UI conventions:

- **Exhaustive field profile.** Every supported snapshot path is assigned a
  snapshot mode (`snapshot-only`, `compare`, `Council-correctable`, or
  `ignored`) and every database-managed field is assigned a correction mode
  (`standard`, `protected`, or `compensating`). Unknown paths are reported and
  cannot become writable. A schema change that introduces a field without a
  classification fails closed. The profile has a version stored on every
  preview, import and snapshot-based correction.
- **Immutable preview input.** A preview records the snapshot checksum, selected
  world/folder ID, field-profile version, database aggregate versions, selected
  corrections and idempotency key. Apply rechecks all of them. Any changed
  snapshot, folder, profile or database version makes the preview stale and
  applies nothing.
- **Atomic apply.** One import or correction for fields already migrated to a
  typed database model commits its state changes,
  external mappings, reconciliation results, compensating transactions and
  audit event in one PostgreSQL transaction. An audit failure rolls back the
  state change; a state failure writes no success audit event. After rollback,
  an attempted/refused event may be written in a separate transaction with the
  same correlation ID and safe failure category, but it must not claim or expose
  partial state.
- **Idempotency and concurrency.** Snapshot checksum plus selected folder and
  field-profile version identify an import input. An explicit request key
  identifies an apply attempt. Repeated requests return the original result.
  Concurrent or stale applies cannot duplicate, lose or overwrite state.
- **No implicit deletion.** An Actor missing from a later snapshot produces a
  warning. It never deletes, deactivates or unmaps a character without a
  separate Council correction.
- **Snapshot-backed calculations.** Each calculation records the snapshot
  checksum and exporter/profile version used. Missing, unsupported or stale
  snapshot inputs produce a typed refusal or visible warning according to the
  use case; calculations never silently substitute zero, no proficiency or an
  older unreported value.
- **Bootstrap is one-time.** The supervised bootstrap path is available only
  against an empty/uninitialized Manager dataset, requires an explicit
  bootstrap flag and named supervisor, and disables itself after the first
  successful import. Later imports always require current Guild Council
  authorization.
- **Append-only audit.** The application exposes no audit update/delete use
  case. The restricted runtime database role has `SELECT` and `INSERT`, but no
  `UPDATE`, `DELETE` or `TRUNCATE`, on audit and transaction-history tables;
  database constraints or triggers reject mutation through normal runtime
  connections. Exceptional database-owner recovery is outside the application,
  follows a documented procedure and cannot be presented as ordinary history.
- **Safe audit content.** Audit records identify the snapshot by checksum and
  store necessary structured before/after facts, not credentials, raw uploaded
  files, arbitrary exception text or unrelated private Actor data.
- **Role changes take effect at apply.** Preview permission is not sufficient.
  Current guild membership and Council role are rechecked when applying a
  correction or import. Revocation between preview and apply refuses the action.

## 7. Database model

The exact physical schema is finalized through migrations and ADRs. The
following logical model is required.

### 7.1 Identity and authorization

- `discord_users`
- `discord_guild_memberships`
- `discord_role_snapshots`
- `characters`
- `character_access`
- `service_principals`
- `sessions`

### 7.2 External mappings

- `external_worlds`
- `external_actor_mappings`
- `sheet_row_mappings`
- `sync_runs`
- `sync_snapshots`
- `sync_differences`
- `sync_resolutions`

### 7.3 Character and game state

- `character_profiles`
- `character_resources`
- `wallet_balances`
- `resource_transactions`
- `item_definitions`
- `character_items`
- `proficiencies`
- `character_proficiencies`
- `languages`
- `character_languages`
- `learning_projects`
- `crafting_projects`
- `lifestyle_states`
- `bastions`
- `bastion_facilities`
- `bastion_turns`

Do not create every future table in the first migration. Add tables when a
milestone has a real use case, domain model, and tests.

Do not use a generic key/value or JSON character-state table merely to move
Sheet-era values ahead of those models. The package that introduces each typed
aggregate owns its migration from the legacy Sheet, reconciliation, correction
workflow, cutover, recovery and acceptance evidence. Data is migrated once into
its intended domain representation unless a separately approved ADR demonstrates
why an interim store is necessary.

#### 7.3.1 Relational representation of authoritative multi-valued domain facts

Every Google Sheet cell or range that encodes multiple **authoritative
operational domain facts** must be normalized when migrated. Do not persist
such a collection as comma/newline-delimited text, a JSON/JSONB array or object,
a PostgreSQL array, or a generic key/value row. Use the appropriate relational
shape:

- controlled vocabulary: a definition/reference table plus a junction table
  whose parent and definition identifiers are foreign keys;
- owned structured entries such as projects or notes: one typed child row per
  entry with a foreign key to its parent character/player and further foreign
  keys to referenced definitions;
- quantities, ranks, dates, order and status: typed columns on the junction or
  child row, with check constraints and uniqueness rules;
- changing or historical membership: effective-dated rows or append-only
  transactions rather than replacement of a serialized collection.

Do not invent a global definition entity when no shared domain identity exists.
Free-form values owned by one aggregate—such as reviewed character notes—use
typed child rows with their own stable ID and a foreign key to the owning
character, plus position, timestamps or other real facts where applicable. A
definition/reference table is required only for a genuinely shared or
controlled vocabulary.

Reference identities use stable internal IDs; display labels are mutable and
never serve as foreign keys. Junction tables have a declared primary key or
unique constraint preventing duplicate membership. Deletes use `RESTRICT` when
history references a row and are never used to erase audit or transaction
history. An unrecognized source value becomes an explicit unresolved migration
item; it is not silently inserted into a controlled vocabulary or discarded.

Ability scores use the same relational discipline: `ability_definitions`
contains the stable reviewed ability codes and labels, and
`character_ability_scores` references both character and ability. It has a
unique `(character_id, ability_id)` key, a constrained integer score and source
provenance. An authoritative ability map is not stored as JSON.

This rule covers, at minimum, classes/subclasses where multiple entries are
possible, feats, languages, tool and special-weapon proficiencies, artisan
ranks, specials/notes, learning and crafting projects, magic items, campaigns
and character access. An exception permitting serialized collection storage
requires a separate accepted ADR and controlled-baseline change.

This normalization rule does **not** require relational decomposition of:

- immutable original Foundry or other external artifacts retained as evidence;
- immutable audit-event contextual payloads whose authoritative effects are
  already represented in typed operational tables;
- bounded diagnostic or parser metadata used only to explain an import;
- external API payloads preserved for provenance or replay; or
- presentation-only caches that are disposable and never authoritative.

Those exceptions cannot become an alternate editable character model, satisfy
a migrated-field requirement, drive authoritative calculations without typed
validation, or hide a relationship that requires referential integrity. Store
only necessary data, apply size/retention/access controls, and keep searchable
identity, status, checksum, time, actor and correlation fields in typed columns.
If an alleged evidence/metadata/cache exception becomes operational authority,
it must first migrate into the normalized domain model and pass its package
gate.

Before coding a package that introduces normalized legacy data, its definition
of ready includes an independently reviewed logical schema artifact (ER diagram
plus schema decision table) naming table ownership, cardinalities, primary and
foreign keys, unique/check constraints, nullability, delete behavior,
effective-dating/history behavior, vocabulary sources, unresolved-record
handling, expected access patterns and source-to-target control totals. A
material schema change after readiness returns the package through impact
assessment and schema review rather than being absorbed silently.

### 7.4 Magic-item catalogue and character inventory

Magic-item definitions and character ownership are separate concepts. A
catalogue entry may be owned by many characters; ownership must therefore not
be represented by putting a character foreign key on the catalogue row.

Use at least these logical records when crafting and inventory are migrated:

- `source_publications`: stable source code, title, publisher, edition,
  upstream origin (`core`, `prerelease`, or `homebrew`), enabled state, import
  time, and upstream version;
- `item_definitions`: stable internal ID, upstream identifier, source-publication
  ID, name, category, rarity, consumable status, attunement requirement,
  craftable state, and explicitly permitted metadata;
- `item_definition_revisions`: immutable, versioned catalogue facts and any
  permitted descriptive content for a definition, with upstream snapshot,
  effective time and content checksum;
- `character_items`: character ID, item-definition ID, quantity or distinct
  instance identity, the acquired definition revision, attunement state, notes,
  acquisition time, and optimistic version;
- `catalogue_imports`: immutable preview/apply record with upstream repository,
  commit or release identifier, archive checksum, parser/schema version,
  source-selection policy, status, counts and audit correlation ID; and
- append-only inventory transactions recording crafting, acquisition,
  consumption, transfer, correction, and other quantity/ownership changes.

`character_items.character_id` references `characters.id` and
`character_items.item_definition_id` references `item_definitions.id`. Unique
magic items use distinct ownership rows. Stackable consumables may use a
quantity, but every quantity change still receives a transaction and audit
record.

Enforce database constraints, not only application conventions:

- upstream definition identity is unique on source publication plus upstream
  identifier;
- source codes are unique within an upstream catalogue;
- quantities are positive for live ownership rows and transaction deltas may
  not produce a negative balance;
- a distinct item instance has quantity one;
- an attuned ownership row must reference a definition that permits attunement;
- import snapshot/checksum identity is unique, so the same snapshot cannot be
  applied twice; and
- foreign keys prevent deletion of definitions, revisions, characters or
  imports referenced by inventory, crafting, transactions or audit history.

The initial catalogue source is the structured item data used by
`https://5e.tools/items.html`, imported as a reviewed, versioned snapshot rather
than queried during a command. Do not scrape the interactive page or make live
5e.tools availability a dependency of crafting. In this plan, **core** means
records shipped in the upstream repository's main `data` collection; it excludes
the separately distributed `homebrew` and `prerelease` collections regardless
of publisher. The importer must:

1. discover every publication referenced by the core 5e.tools item data;
2. prepopulate and enable the allowlist with those core publications;
3. exclude the separately classified `homebrew` and `prerelease` collections
   by default;
4. show publisher, source code, edition and item count, because presence in the
   core dataset must not be presented as proof that Wizards of the Coast
   published the source;
5. import all magic-item definitions from enabled sources, including potions,
   scrolls, ammunition and every other consumable category;
6. key upstream identity by stable source plus upstream identifier, never by
   mutable or non-unique item name;
7. resolve or explicitly model generic magic variants instead of silently
   flattening or dropping them;
8. preview additions, updates, removals, duplicates and conflicts before an
   administrator applies a refresh;
9. apply each approved catalogue refresh transactionally and audit it with the
   upstream version; and
10. retain definitions referenced by inventory or history when a source is
    disabled or disappears upstream. Such definitions become unavailable for
    new crafting rather than being deleted.

Acquire the upstream data as a pinned commit or versioned release archive and
record a cryptographic checksum before parsing it. A mutable branch, live page,
or unrecorded download is not an import source. Parser behavior is versioned so
the same input and parser version produce the same preview. Automated tests use
small synthetic records shaped like the upstream schema and never copy book
content.

Every import first creates an immutable preview against a specific current
catalogue version. Applying it requires the same snapshot checksum, parser
version, source-selection policy and current catalogue version. Any intervening
catalogue change makes the preview stale and it must be regenerated. A database
lock or equivalent serialization prevents two catalogue applies from
interleaving. Reapplying an already applied snapshot is a successful no-op or a
typed duplicate result, never a second mutation.

Unknown item shapes, missing stable identity, duplicate upstream identity,
unresolved generic variants and contradictory source metadata are blocking
import issues. They are reported with source and record location but no
copyrighted description. Warnings may not silently drop an item. An apply with
any blocking issue commits nothing.

Catalogue refreshes preserve history. Changes to meaningful catalogue facts
create an immutable `item_definition_revision` and move the definition's
current pointer; they do not rewrite an old revision. Existing character items
retain the revision under which they were acquired, while new crafting uses the
current enabled revision. Renames therefore preserve identity, and a removed or
disabled definition remains readable in inventory and history. Upstream
identifier replacement, merges and splits are ambiguous migrations requiring
an explicit reviewed mapping; name similarity alone never rekeys an item.

An administrator may later add or enable another 5e.tools publication through
the same preview/import workflow. Homebrew and prerelease sources require an
explicit Council decision before enablement.

Catalogue membership means that an item is recognized; it does not by itself
mean the item is craftable. Craftability is explicit policy. Character
eligibility remains a separate deterministic calculation over the selected
definition, applicable rules, rarity, prerequisites, recipe, time and cost.
Crafting accepts an `item_definition_id`, not a caller-supplied item name, and
completion atomically creates or increments `character_items` together with its
inventory transaction, resource deductions, crafting result and audit event.
Starting a project records the selected definition revision and policy version.
Completion revalidates source enablement, craftability, prerequisites and
optimistic versions. If any changed, it returns a typed stale-project result and
applies nothing; Council may then review and deliberately rebase or cancel it.

Transfers lock or version-check both character inventories and move the item in
one transaction. Consumption locks or version-checks its stack, refuses an
insufficient quantity, records the negative inventory transaction and never
stores a zero or negative live ownership quantity. Corrections use compensating
transactions rather than editing history.

Catalogue import recovery is roll-back-first: parsing and previewing change no
active catalogue definitions or inventory (an immutable preview record may be
stored); a failed apply rolls back completely; the previously applied catalogue
remains usable. Operations documentation must include how to identify
the last applied snapshot, retry the same immutable input, and restore the
database backup if the database itself fails during deployment. Never repair a
partial catalogue with ad hoc row edits.

Mandatory catalogue and inventory tests include:

- core publications are prepopulated and enabled while homebrew and prerelease
  collections are excluded;
- every supported magic-item category, including representative potions,
  scrolls, ammunition and other consumables, is imported from synthetic data;
- duplicate names in different sources remain distinct, while duplicate stable
  upstream identities block the import;
- importing the same pinned snapshot twice is idempotent and produces no second
  set of revisions or audit effects;
- malformed records, unknown shapes, missing identifiers, contradictory source
  metadata and unresolved variants report deterministic blocking issues and
  commit nothing;
- a stale preview and either of two concurrent applies are refused without
  partial catalogue changes;
- a parser failure, constraint failure or interrupted apply leaves the previous
  catalogue fully usable;
- rename creates a revision under the same identity; removal, source disabling
  and refresh do not alter or orphan existing inventory or history;
- ambiguous merge, split or upstream-ID replacement requires an explicit
  reviewed mapping and is never inferred from a name;
- disabled or unknown definitions cannot start crafting;
- a project made stale by a definition, policy, eligibility or source change
  cannot complete or spend resources;
- unique items create distinct quantity-one instances, consumables stack, and
  insufficient consumption cannot create a negative quantity;
- concurrent consumption, transfer and craft completion detect stale versions
  and cannot duplicate or lose an item;
- transfer updates both characters, inventory transactions and audit in one
  transaction, and a failure rolls all of them back; and
- successful crafting atomically records the acquired revision, inventory,
  resource/ledger effects and audit, while every injected failure leaves all of
  them unchanged.

Treat catalogue text and mechanics as third-party content with provenance. The
licence of an upstream site's software must not be assumed to grant permission
to redistribute every publication's descriptive text. Store only content the
maintainers are authorized to retain; otherwise store identifying catalogue
facts and an external/source reference.

### 7.5 Missions and reports

- `missions`
- `mission_sessions`
- `mission_registrations`
- `attendance_intervals`
- `mission_participants`
- `mission_reports`
- `mission_report_revisions`
- `loot_lots`
- `loot_entries`
- `loot_claims`
- `reward_policies`
- `mission_settlements`
- `settlement_entries`
- `discord_event_mappings`

### 7.6 Approval and audit

- `approval_requests`
- `approval_decisions`
- `audit_events`
- `idempotency_keys`
- `outbox_events`

Audit records are append-only. Corrections create new compensating actions.
They do not mutate or delete historical transactions.

### 7.7 Data representation rules

- Store currency in integer copper.
- Store Discord snowflakes safely as 64-bit integers or canonical strings.
- Use UUIDs or another documented stable application ID format.
- Store UTC-aware timestamps.
- Use foreign keys, uniqueness constraints, and check constraints.
- Add optimistic concurrency/version columns to mutable aggregates.
- Store policy/rule versions with calculated settlements.
- Do not use binary floats for persisted money or divisible resources.
- Prefer normalized records over comma-separated Sheet-era strings.

## 8. Approval workflow

### 8.1 General states

```text
Draft → Submitted → Pending Council Review
      → Approved and Applied
      → Rejected
      → Cancelled
```

An approved record may later enter a correction workflow, but the original
approval remains immutable.

### 8.2 Requirements

- No approval applies changes before the transaction commits.
- The preview shows every affected aggregate and before/after value.
- Council may edit proposals before approval.
- Overrides require a reason.
- Approval records the actor, role context, timestamp, policy version, source,
  and correlation ID.
- Application is atomic across all affected characters.
- Double-clicks and retries cannot apply a proposal twice.
- Stale proposals fail with a clear conflict and must be recalculated.
- One currently authorized Guild Council member is sufficient for Council
  actions unless a separate future maintainer ruling explicitly changes a
  particular workflow.

## 9. Security baseline

Security work is part of each milestone, not a final hardening phase.

### 9.1 Authentication

- Discord OAuth2 with minimum required scopes.
- Verify current guild membership.
- Resolve authorization through configured stable role IDs.
- Use server-side sessions or a comparably safe design.
- Rotate sessions after login and privilege changes.
- Support logout and server-side revocation.

### 9.2 Web security

- HTTPS only in production.
- Secure, HTTP-only, SameSite cookies.
- CSRF protection for cookie-authenticated mutations.
- Restrictive CORS.
- Input validation at every boundary.
- Context-aware output escaping.
- Content Security Policy.
- Rate limits on authentication and sensitive endpoints.
- Request size limits.
- Safe error pages without secrets or internal details.
- No database, OAuth, Discord, or Foundry credentials in browser code.

### 9.3 Database and infrastructure

- PostgreSQL is not exposed to the public internet.
- Use a restricted application database role.
- Store secrets in protected environment/service configuration.
- Encrypt backups and test restoration.
- Separate production, staging, and development configuration.
- Use structured logging without access tokens or unnecessary player data.
- Apply dependency and container/package security updates deliberately.

### 9.4 Privacy

- Collect only necessary Discord identity and role data.
- Define retention for OAuth tokens, attendance, audit data, and reports.
- Do not record voice audio in the initial product.
- Attendance uses Discord voice-state join/leave events only.
- Provide administrative export/deletion handling consistent with legal and
  operational obligations.

## 10. Mission and attendance model

### 10.1 Lifecycle

```text
Mission draft
  → Discord event published
  → player registration and character selection
  → session attendance observed
  → DM roster and report review
  → calculated settlement
  → Guild Council edit and approval
  → atomic application and Discord announcement
```

### 10.2 Attendance

Track:

- Discord user;
- channel;
- join and leave timestamps;
- reconnect intervals;
- total observed duration;
- registered character;
- DM/player/spectator classification; and
- manual confirmation state.

Voice attendance is evidence, not proof. It never grants rewards by itself.
The DM confirms the roster, and Guild Council approves the settlement.

### 10.3 Reports

Reports are structured and versioned:

- title and summary;
- mission/session references;
- DM and participants;
- locations and NPCs;
- objectives and outcomes;
- discoveries and lore;
- encounters;
- loot;
- council-only notes;
- publication status; and
- revision history.

### 10.4 Reward settlement

The deterministic rules engine proposes:

- guild rewards;
- report compensation;
- advancement credit;
- advancement-for-gold alternative;
- historical Moradinium conversion;
- extra-reward caps;
- equal loot distribution;
- item-claim compensation;
- DM rewards;
- mission counts;
- last-played dates;
- campaign counters; and
- badge/level eligibility proposals.

No automatic advancement is allowed. Council approval is mandatory.

## 11. Bastion strategy

### 11.1 Basic Bastions

First migrate existing behavior:

- ownership flag;
- lifestyle relationship;
- maintenance weeks;
- turn availability;
- special-facility limit;
- maintenance cost;
- turn history; and
- approval/correction flow.

### 11.2 Special facilities

Do not implement all facilities as ad hoc conditionals or an unrestricted
expression language.

Create a facility catalogue that can represent:

- rule source and version;
- prerequisites;
- size/space;
- construction cost and duration;
- staffing;
- available orders;
- cooldowns;
- inputs and outputs;
- rolls;
- character and mission interactions;
- upgrade/replacement paths; and
- exceptional bespoke behavior.

Implement in increasing complexity:

1. informational facilities;
2. fixed-cost/fixed-output facilities;
3. inventory-producing facilities;
4. facilities involving rolls;
5. cross-character or mission interactions; and
6. exceptional facilities requiring dedicated policy objects.

Every facility requires rule citations, boundary tests, preview behavior, and
Council-approved application.

## 12. Implementation phases

Each numbered phase ends at a review gate. An implementation agent must not
silently continue across a blocking gate. The frontend visual design track in
§12.1 is deliberately separate from the numbered implementation phases and may
run in parallel under its stated restrictions.

The target ranges below are rough-order effort ranges under §0.4, not calendar
commitments. No phase receives a committed start or finish date until its
management definition of ready is met and a capacity-based phase plan is
accepted.

### 12.0 Dependency and release map

| Work | Required predecessors | May run in parallel with | Gate that releases successor work |
|---|---|---|---|
| Phase 0 | Approved project start | None | Architecture/data-handling gate releases Phase 1 |
| Phase 1 | Phase 0 gate and blocking architecture decisions | Visual prototype | Schema/transaction gate releases Phase 2 |
| Phase 2 | Phase 1 gate, field ownership and Foundry snapshot contract | Visual prototype | Data-integrity/migration gate releases Phase 3 |
| Phase 3 | Phase 2 gate, accepted visual direction, named security reviewer | Phase 4 planning only | Authentication/security gate releases production portal integration |
| Phase 4 | Phase 1 foundations; interfaces coordinated with Phases 2–3 | Late Phase 3 work where contracts do not conflict | Domain/dependency gate releases Phase 5 mutations |
| Phase 5 packages | Phase 4 gate plus package-specific decisions and dependencies | Independent packages only when they touch no shared aggregate/cutover | Package gate releases only its own cutover; final gate releases Sheet retirement verification |
| Phase 6 | Phase 3 security and Phase 4 command foundations | Later independent Phase 5 packages | Approval-centre gate releases workflows that require generic approval |
| Phase 7 | Phase 2 snapshot contract, Phase 3 security and Phase 6 approval where shared fields require it | Independent Phase 5 packages | Foundry gate releases live connector use |
| Phase 8 | Phase 3 identity/security and Phase 4 services | Phases 7 and late Phase 5 where resources permit | Attendance/privacy gate releases Phase 9 |
| Phase 9 | Phase 6 approval centre and Phase 8 mission evidence | Phase 10 planning | Rules/financial-integrity gate releases settlement production use |
| Phase 10 | Phase 4 and relevant Phase 5 economy migration | Phase 9 where aggregates do not overlap | Bastion gate releases Phase 11 |
| Phase 11 | Phase 10 and catalogue/inventory foundations | None for the same Bastion aggregate | Facility gates release catalogue batches |
| Phase 12 | Accepted manual Phase 9 reporting and separate privacy/provider approval | Non-critical-path work only | Separate optional-feature gate |
| Freedom bot retirement (§15.2) | Every migrated command's package gate, Phase 6 approvals, the Phase 8–11 behaviors the bot touches, and §15.1's final Sheet retirement gate | Nothing — it is terminal | Bot-retirement gate; no successor work |

The current critical path and actual gate states are maintained in
`docs/project-management/status.md`. A row stating that work *may* run in
parallel is not authorization to bypass its own readiness criteria.

### 12.1 Parallel track — Frontend visual design prototype

This track may be assigned independently to a frontend-focused implementation
agent, including Gemini. It is design work, not the beginning of Phase 3, and
does not satisfy or bypass any numbered-phase review gate.

The prototype lives under `design-prototype/` until its design is accepted. It
must remain a static, inert preview that can be opened locally without starting
the bot, web application, database, or an external service.

Deliver:

- a Freedom Blades visual language covering colour, typography, spacing,
  borders, elevation, icon treatment, and interaction states;
- responsive application shell and navigation concepts;
- static prototypes for login, My Characters, character detail,
  reconciliation, and Council approval-queue/diff views;
- reusable HTML and CSS component examples for cards, tables, forms, badges,
  alerts, empty/loading/error states, pagination, and confirmation dialogs;
- accessibility notes, responsive breakpoints, and a component inventory; and
- a short integration handoff mapping prototype screens and components to the
  Phase 3 Jinja templates and later HTMX partials.

Constraints:

- use only synthetic names, values, portraits, and records; never copy player,
  production Discord, Sheet, Foundry, or database data;
- do not add FastAPI routes, authentication, sessions, authorization,
  application services, repositories, migrations, API calls, or production
  configuration;
- do not place prototype code in `web/` or import it from production code;
- do not implement a functional login, approval, mutation, upload, sync, or
  persistence flow; controls that suggest these actions are visual examples;
- target the accepted Jinja2 and HTMX architecture, but do not introduce React,
  Vue, another SPA framework, npm, a bundler, or a JavaScript build step;
- use semantic, Jinja-compatible HTML and plain CSS. Optional prototype-only
  JavaScript must be small, local, dependency-free, and removable;
- do not use CDNs, remote fonts, trackers, analytics, or runtime network
  dependencies;
- use repository-owned or appropriately licensed assets, record their source
  and licence, and do not generate or copy protected D&D publication art; and
- preserve visible keyboard focus, usable contrast, reduced-motion behaviour,
  sensible reading order, and narrow-screen operation.

Acceptance:

- every prototype page works as a static local preview with no network access;
- layouts are usable at narrow mobile and desktop widths;
- primary navigation and representative controls are keyboard reachable;
- text and essential controls meet WCAG 2.2 AA contrast targets;
- the component inventory covers normal, empty, loading, validation, denied,
  stale, and system-error states;
- no control can affect real or repository-backed state;
- no production module imports or depends on `design-prototype/`; and
- a maintainer accepts the visual direction before Phase 3 integration.

Review gate: visual direction, accessibility, asset provenance, and fit with
ADR 0002. This review does not approve authentication, authorization, web
security, or production integration.

### Phase 0 — Discovery and architecture

Target: 3–5 working days

Deliver:

- Sheet schema/formula inventory;
- command/use-case inventory;
- Foundry field samples and mapping;
- rule catalogue with PDF references;
- field-ownership draft;
- initial ADRs;
- anonymized fixtures;
- documented local/staging topology.

Acceptance:

- every current bot command has known reads, writes, and rule sources;
- no secrets or real player records are committed;
- unresolved ownership questions are listed explicitly;
- maintainer approves architecture ADRs.

Review gate: architecture and data handling.

### Phase 1 — Database foundation

Target: 4–7 working days

Deliver:

- PostgreSQL development setup;
- migration framework;
- identity, character, access, external mapping, audit, and idempotency tables;
- repository interfaces and database adapters;
- transaction boundary conventions;
- database integration-test setup;
- backup/restore development procedure.

Acceptance:

- migrations apply to an empty database;
- downgrade/recovery strategy is documented;
- constraints reject invalid data;
- repository contract tests pass;
- current bot remains unchanged in production behavior.

Review gate: schema, migrations, constraints, and transaction safety.

### Phase 2 — Import and reconciliation

Target: 8–15 working days

Planning note: this historical range is retained only as a rough-order record
and must be re-estimated before the remaining Phase 2 work is forecast. Phase 2
is managed as four evidence-bearing packages: (2.1) immutable artifact/parser
and field profile, (2.2) preview/identity/mapping/reconciliation, (2.3) import
authorization, provenance and audit controls, and (2.4) PostgreSQL
concurrency/recovery/runtime-role evidence plus the supervised real-snapshot
rehearsal. Phase 2 does not migrate Sheet-era character state and does not
create a generic interim state store. The gate closes only when all four
packages and their operational evidence are accepted.

Deliver:

- an offline exporter contract and dry-runnable importer for the immutable
  Foundry active-character snapshot defined in §6.4;
- immutable snapshot provenance, checksum, triggering-actor and audit records;
- stable external mappings;
- validation and reconciliation reports;
- a versioned Foundry field profile classifying snapshot paths, target field
  ownership and current migration state without creating a second editable
  representation;
- repeatable/idempotent imports;
- no writes to Foundry or Google Sheets.

Some target database-authoritative homebrew values exist only in Google Sheets
today. They remain on the accepted legacy path until the package introducing
their typed domain model migrates them. Phase 2 may report their presence or a
Foundry disagreement, but must not copy them into PostgreSQL, make them
selectable for correction, or create a generic migration framework. The
existing Sheets connector remains untouched because the live Freedom bot still
requires it. Existing production writes continue until their package-specific
cutover; "legacy" does not mean globally read-only while the replacement is
absent.

Acceptance:

- every invariant in §6.5 is implemented and enforced below the web/Discord UI;
- the initial `docs/rules/field-ownership.md` profile is exhaustive, versioned,
  reviewed by a maintainer and contains no unclassified supported field;
- no Phase 2 process requires network or live Foundry access;
- the importer verifies the snapshot checksum, triggering authority, world,
  Foundry and system versions, exporter schema, and selected folder identity
  before proposing database changes;
- altered snapshot bytes are treated as a different snapshot and cannot inherit
  another snapshot's identity, preview or audit record;
- all Foundry Actors in `Characters (active)` map or are explicitly unresolved;
- duplicate external IDs, malformed fields, unsupported versions, missing
  Actors and ambiguous mappings are reported;
- repeated imports do not create duplicates;
- import failure cannot partially commit;
- stale or concurrent import previews apply nothing;
- preview and dry-run modes persist no character or mapping changes;
- target database-owned field disagreements are reported without creating or
  changing an editable PostgreSQL value **only when an accepted typed database
  value exists**; otherwise the report records `legacy_authority_deferred` with
  the owning migration package and performs no equality comparison;
- snapshot-only fields remain readable for calculations without becoming a
  second managed representation in PostgreSQL;
- calculations identify the snapshot and field-profile versions they used and
  refuse missing required inputs rather than silently defaulting them;
- an Actor missing from a later snapshot remains intact and mapped until a
  separate Council correction changes that state;
- every applied character and mapping is traceable to the immutable snapshot
  checksum and triggering actor;
- the restricted runtime database role cannot update, delete or truncate audit
  and import-history records;
- rollback/recovery and snapshot-retention procedures are documented;
- a maintainer-supervised rehearsal with the real immutable snapshot produces a
  reviewed reconciliation report without committing the artifact as a fixture;
- real data is not copied into tests.

Mandatory Phase 2 tests:

- valid synthetic snapshot preview and apply creating only snapshot provenance,
  character identity and external mappings;
- checksum mismatch after any byte is changed;
- oversized, excessively nested, unknown-shape and path-bearing input is refused
  before a database transaction begins;
- denial for an ordinary member, acceptance for one Council member, and refusal
  when Council authorization has been revoked;
- wrong world, unsupported Foundry/system version, wrong folder, and unsupported
  exporter schema;
- malformed Actor data, duplicate external Actor ID, duplicate display name,
  missing mapping and ambiguous mapping;
- Actor rename under the same external ID and an Actor absent from a later
  snapshot;
- repeated preview and repeated apply of the same checksum;
- stale preview after a database edit, field-profile change, folder change or
  snapshot change, each committing nothing;
- two concurrent applies of the same or overlapping snapshot cannot duplicate
  characters, mappings, import records or audit effects;
- an Actor missing from a later snapshot warns without deletion, deactivation
  or unmapping;
- already-migrated database-owned fields produce a Foundry-out-of-date warning
  on mismatch and no warning on a match; legacy fields produce
  `legacy_authority_deferred`, name their owning package, and are never reported
  as matching or different without an authoritative comparison value;
- no Phase 2 API, service or repository can persist a Sheet-era field or copy a
  Foundry comparison value into database-managed current state;
- Council and Platform Administrators can read and search import audit records
  while update and delete attempts are denied;
- snapshot-only skill proficiency and Actor-stat inputs are available to roll
  calculations without creating independently editable database fields, and
  the result records its snapshot/profile provenance;
- a required snapshot value that is missing, malformed or unsupported produces
  the defined typed refusal rather than a default value;
- every supported snapshot path and database field has exactly one applicable
  profile/correction classification, and an unknown new path fails closed;
- import tests prove the resulting PostgreSQL dataset contains no generic
  character-state, balance or transaction rows and no second editable copy of a
  legacy Sheet field;
- parser failure, database constraint failure and injected mid-import failure,
  each leaving characters and mappings unchanged, writing no success audit, and
  recording at most one safe attempted/refused audit event;
- injected audit-write failure rolls back the corresponding import;
- direct runtime-role `UPDATE`, `DELETE` and `TRUNCATE` attempts against audit
  and transaction-history tables are rejected by PostgreSQL; and
- database constraints preventing two records from claiming the same
  world/Actor external identity, exercised against PostgreSQL.

Required operational evidence before the gate:

- a signed reconciliation report from a maintainer-supervised preview of the
  real export, accounting for every Actor as mapped, create-candidate or
  explicitly unresolved, with zero unexplained identity discrepancy;
- an upgrade/downgrade/upgrade migration rehearsal against a disposable
  PostgreSQL database;
- a backup and restore rehearsal proving the pre-import state can be restored
  and the importer can be rerun without duplicate identity or audit effects;
- direct restricted-runtime-role denial of `UPDATE`, `DELETE` and `TRUNCATE`
  against every append-only Phase 2 table; and
- independent review closure of every blocking security, identity, atomicity,
  migration and recovery finding.

Review gate: data integrity, identity and migration safety. The Acceptance
Authority records the decision; passing automated tests alone does not close
the gate.

For this gate, “signed reconciliation report” means a dated Data Owner
attestation stored under `docs/review/` that records the export SHA-256, exporter
and profile versions, selected world/folder, total Actors and the count and
identifier of every mapped, create-candidate and explicitly unresolved Actor.
It records the disposition and reason for every unresolved identity and states
that no artifact or real Actor payload was committed. The attestation may use
stable external IDs and counts but no unnecessary player data. The Data Owner's
name and approval date are the signature; the Acceptance Authority references
that attestation in the gate record.

### Phase 3 — Authentication, read-only member portal, and Council administration

Target: 10–18 working days

Planning note: baseline the backend security foundation, Council/import UI,
member read views and production frontend integration as separately estimated
packages. Authentication and server-side authorization contracts precede every
protected production route; frontend integration starts only against accepted
route/view-model contracts. The phase target is revalidated after named backend,
frontend, security, accessibility and review capacity is known.

**Measured constraint on the Council preview route (change-log C-11).** Phase 2's
Rehearsal B previewed a real 32-Actor active folder in **9.57 seconds** — a
16.3 MB artifact, because a real Actor is roughly 0.5 MB of JSON and the folder
will grow. The reconciliation preview therefore **cannot be a synchronous HTTP
handler**: it needs a background job with a polled or streamed result, or a
progressive response. This is a measurement from real data, not an estimate, and
it precedes the route contract rather than being discovered during
implementation. The throughput itself is healthy at 587 ms/MB; the constraint is
about request duration, not about the parser.

#### Phase 3 implementation and review responsibilities

Keep implementation and review responsibilities distinct. The Product Owner and
Technical Lead assign named humans to the accountable roles in §0.3; the tools
below are proposed implementation resources only:

1. **Claude** implements the backend foundation: FastAPI structure, Discord
   OAuth, sessions, server-side authorization, application queries, routes,
   view models, and minimal integration templates sufficient to exercise the
   contracts.
2. **Gemini** implements the production frontend against those accepted route
   and view-model contracts, adapting the approved §12.1 visual prototype into
   Jinja templates, static assets, and appropriately modest HTMX enhancements.
   Gemini does not redesign authentication, authorization, application-service,
   persistence, or API boundaries as part of frontend work.
3. An **Independent Reviewer** may use Codex to review both implementations and
   their integration.
   Review scope includes authentication and authorization boundaries, sessions,
   CSRF, escaping, security headers, route/view-model contracts, Jinja and HTMX
   behaviour, accessibility, responsive behaviour, error and stale states, and
   automated test coverage.
4. The named implementer, using Claude or Gemini according to the ownership
   above, addresses review findings. Cross-boundary findings must be assigned
   explicitly rather than being fixed through an unreviewed contract change.
5. The Independent Reviewer re-reviews all blocking and important findings
   before recommending that the Phase 3 review gate close. The Acceptance
   Authority records the gate decision.

Before Phase 3 begins, prepare coordinated Claude and Gemini prompts from this
section and the accepted §12.1 handoff. Claude's backend contracts should be
stable before Gemini begins production frontend integration. Visual prototype
work may occur earlier under §12.1, but it does not authorize production web
integration.

Deliver:

- Discord OAuth login/logout;
- membership and role verification;
- secure session handling;
- Council character-link management;
- Guild-Council-only offline snapshot import control;
- Platform-Administrator folder selection for snapshot imports, defaulting to
  `/actors/Characters (active)`;
- reviewable field-profile controls showing which snapshot fields are used as
  read-only roll inputs, compared with an already-migrated database authority,
  deferred to a named legacy migration package, or ignored;
- Council-and-administrator-visible immutable snapshot-import and
  reconciliation audit log;
- integrate the accepted Freedom Blades visual baseline from §12.1 into
  production Jinja templates and static assets;
- My Characters page;
- character detail page;
- read-only reconciliation view;
- security headers and CSRF foundation.

Acceptance:

- unauthenticated users cannot access protected data;
- ordinary members cannot access Council functions;
- Council authorization uses role ID;
- revoked membership/role is handled;
- multiple characters per user work;
- ordinary members cannot see or call the snapshot import control;
- one authorized Council member can trigger an import without a second approval;
- Platform Administrator alone cannot apply an import unless that user also has
  Guild Council authority;
- the Council confirmation shows the checksum, world, selected folder, Actor
  count, mappings and warnings; Phase 3 import cannot select or write an
  unmigrated Sheet-era field;
- no Phase 3 route or form mutates character game state; correction controls are
  delivered by the typed package that owns the field and its cutover;
- legacy fields display `migration deferred` and their owning package rather
  than a fabricated comparison or correction control;
- Council members can search import and reconciliation audit records but cannot
  modify or delete them;
- snapshot import attempts and results are visible in the administrator audit
  view without exposing snapshot contents to unauthorized users;
- production templates preserve the accepted responsive and accessibility
  baseline without importing or serving `design-prototype/`; and
- security tests cover common authorization failures.

Mandatory Phase 3 tests:

- unauthenticated, non-member, ordinary-member, Council and
  Platform-Administrator-only access for every import, profile and
  audit endpoint, checking direct HTTP calls as well as hidden controls;
- Council role or guild membership revoked between preview and apply;
- CSRF refusal, request/file-size limits, unsupported content type, malicious
  filename, escaped Actor/warning text and unauthorized raw-snapshot download;
- an administrator folder/profile change invalidates an existing Council
  preview, and Council confirmation displays the exact changed scope before a
  new apply;
- double-click, retry and two-browser concurrent apply return one result and one
  audit effect;
- cross-character identifier substitution cannot read another record outside
  the requested Council operation;
- direct HTTP and application-service tests prove no character-game-state
  correction endpoint exists and forged submissions cannot mutate legacy or
  database state;
- every legacy field renders `migration deferred` plus the package named in the
  controlled migration register, with no editable control;
- Council and administrator can search audit records with bounded pagination;
  ordinary users and unrelated service principals cannot read them;
- no application route or repository operation can update/delete an audit
  record, and attempted direct runtime-role mutation is rejected; and
- audit rendering excludes raw snapshot bytes, secrets and unsafe exception
  detail while retaining actor, action, source, time, reason, correlation ID and
  before/after facts.

Review gate: authentication, authorization, and web security.

### Phase 4 — Shared application services

Target: 5–10 working days

Deliver:

- framework-free money and resource domain objects;
- application command interfaces and query-boundary conventions, introducing
  concrete protocols only where this phase has a real consumer;
- transaction ledger;
- typed errors;
- idempotent command execution;
- characterization tests for Sheet-era behavior;
- application boundaries exercised by the Phase 4 ledger and idempotent command
  execution work; no speculative money/resource query or temporary Sheet
  adapter is created without its Phase 5.2 character-page consumer.

Acceptance:

- domain imports no infrastructure frameworks;
- money uses integer copper;
- duplicate mutations are safe;
- concurrent stale updates are detected;
- tests characterize intended current behavior;
- command/query and repository protocols introduced in Phase 4 have a concrete
  Phase 4 consumer; the wallet read query and its first production adapter are
  deferred to package 5.2, where the character page consumes them.

Review gate: dependency direction and domain correctness.

### Phase 5 — Existing automation migration

Target: umbrella programme increment; the former 10–15 working-day range is
withdrawn because it did not represent the scheduled jobs, catalogue,
inventory, nine feature migrations, reviews or cutovers. Each package below is
estimated and baselined separately when it meets the management definition of
ready.

#### Phase 5 work packages and gates

| Package | Outcome | Package-specific predecessor | Gate |
|---|---|---|---|
| 5.0 Migration and cutover harness | feature flags, comparison telemetry, idempotency/audit conventions and common rollback procedure | Phase 4 gate | first-mutation and cutover-control review |
| 5.1 Character profile and `/info` | typed character/profile/proficiency schema; package-owned Sheet migration and reconciliation; database-backed read path with linked-character authorization | Phase 3 authentication/security gate, 5.0, OD-16/17 resolved | profile-migration and read-path authorization review |
| 5.2 Wallet, character-page wallet view and `/xchange` | typed wallet/ledger schema; package-owned balance migration and reconciliation; wallet query plus production repository adapter introduced with the character page as their first real consumer; atomic, idempotent currency exchange | 5.0 | first economy-migration/mutation and wallet-read-path review |
| 5.3 Lifestyle and scheduled accrual | typed lifestyle schema; package-owned migration and reconciliation; interactive behavior, Living Cost schedule/history/job, catch-up, monitoring and authority cutover | 5.0; OD-03/04 closed; effective-dated activation history | scheduled-economy and cutover review |
| 5.4 Mining and work | characterized deterministic rules and atomic ledger effects | 5.0 and rule decisions | rules/economy review |
| 5.5 Learning | typed learning/downtime/proficiency projects; package-owned Sheet migration including accountable decomposition of column V; prerequisites, progress and corrections | 5.0; OD-09 and OD-28 closed | learning migration/rules review |
| 5.6a Catalogue and inventory foundation | pinned catalogue import, definitions/revisions, inventory and transactions; package-owned magic-item migration and reconciliation | Phase 4; source/licensing approval | catalogue, migration and inventory-integrity review |
| 5.6b Crafting | typed crafting/CRP projects; package-owned migration, including the crafting portion handed off from column V; atomic completion against recognized definitions | 5.6a; OD-05 closed | crafting migration/rules and atomicity review |
| 5.7 Sales | authorized atomic sale and ledger flow | 5.0, 5.6a where items are sold, OD-39 closed | authorization and financial-integrity review |
| 5.8 Trades | authorized multi-character atomic trade and inventory transfer | 5.0, 5.6a, OD-39 closed | multi-actor atomicity review |
| 5.9 Existing Bastion maintenance | typed existing Bastion state; package-owned Sheet migration/reconciliation; maintenance behavior and history | relevant lifestyle/resource packages | Bastion migration review; does not replace Phase 10 gate |
| 5.10 Phase 5 bot-behavior cutover | reconciled cutover of Phase 5-approved bot behaviors and verification window; Sheet rollback retained for those behaviors | every Phase 5 package in the approved cutover scope | Phase 5 bot-behavior cutover review; does not authorize final Sheet retirement |

Each package receives its own phase-plan record containing scope exclusions,
work breakdown, three-point estimate, capacity, dependency owners, test mapping,
rehearsal/cutover steps and contingency. A package may cut over only its own
accepted behavior. Completion of one package does not imply completion of the
Phase 5 umbrella or authorize a dependent package.

The controlled allocation of every legacy character and player field is in
[`docs/project-management/data-migration-register.md`](project-management/data-migration-register.md).
No package is ready if one of its allocated rows lacks an exact source, typed
target, transformation owner, reconciliation rule or gate. A register row may
move between packages only through §0.2 change control; it may never have two
write-authoritative targets.

Controlled vocabulary sources and stewardship are recorded in
[`docs/project-management/data-vocabulary-register.md`](project-management/data-vocabulary-register.md).
A package using a vocabulary is not ready while its source identity, version,
alias/merge policy, licensing/provenance, retirement behavior, steward or
unresolved-value workflow is open.

A migration package may not invent the events behind a legacy aggregate or
date. Where the Sheet supplies only a counter, balance or latest date, migrate
it as a typed, immutable opening/baseline fact with source, effective cutover
instant and provenance. Normalized event history begins at cutover. A later
aggregate may combine the accepted baseline and post-cutover history only by a
documented deterministic rule. Historical event rows are created only from
independently identifiable source records; no synthetic mission, attendance,
campaign or project is manufactured to make a counter appear relational.

No field may move from `Legacy` or `Shadow` to `Database` until its assigned
correction workflow is accepted: current authorization is enforced; standard,
protected or compensating semantics match the field profile; protected changes
show dependent effects; history-backed changes append rather than rewrite;
successful and refused attempts are safely audited; and stale/concurrent and
runtime-role bypass tests pass. The owning package delivers this workflow even
if a later phase adds a consolidated correction UI.

Migrate in order:

1. `/info`;
2. `/xchange`;
3. lifestyle;
4. mining and work;
5. learning;
6. crafting;
7. sales;
8. trades; and
9. existing Bastion maintenance.

#### Phase 5 scheduled economy jobs

The lifestyle migration includes the existing weekly Living Cost accrual, not
only the interactive lifestyle command. The platform must replace the active
Sheet macro with a timer-triggered application job that increments each
eligible character's Living Cost weeks owed by **1 on a configured weekday and
time**. The initial migrated setting is **Sunday at 04:00**, matching the legacy
automation. The authoritative timezone is the IANA zone **`Europe/Berlin`**
(CET/CEST); it is not configurable and must not be replaced with a fixed `CET`
offset or inferred from the deployment host. A currently authorized Platform
Administrator can change the weekday and local time without editing code,
direct SQL or the host timer. Guild Council membership alone does not grant
this configuration permission.

Store an immutable history of schedule revisions in PostgreSQL: weekday, local
time, fixed `Europe/Berlin` timezone, effective instant, authorizing Platform
Administrator, reason and creation time. Exactly one revision is effective for
any instant. A schedule change is a validated, audited application command,
not an update that erases the previous schedule. It cannot be backdated and
needs no minimum lead time.
It is refused while any accrual period under the current or an earlier revision
is overdue or failed; the Administrator must first run or recover catch-up until
the backlog is empty. This keeps a schedule change from obscuring which
revision owns an unapplied period.

The last successful accrual remains the anchor when a revision changes: the
first occurrence of the new weekday/time after confirmation is recorded as a
non-accruing transition occurrence, and the following weekly occurrence is the
first one that increments Living Cost. This deliberate skipped transition
prevents a schedule edit from charging another week merely because the new day
is close to the old one. It is not a missed period and catch-up must never apply
it later.

Before confirmation, preview the last successful accrual, the proposed
effective instant, the non-accruing transition occurrence, the first accruing
occurrence, at least the next four accruing occurrences, the elapsed time
between the last and first new accrual, `Europe/Berlin` and UTC representations,
applicable DST effects, the projected eligible-character count and confirmation
that the backlog is empty. The confirmation must state plainly that the first
occurrence under the changed schedule will not increment Living Cost.

An accrual period is identified by the immutable schedule-revision ID and the
nominal local occurrence date/time, not by the process start time. Persist a
database uniqueness constraint on that identity. This gives exactly-once
**effects**, not an unrealistic promise that a distributed timer executes only
once. Store the actual start/completion instants and status separately from the
period identity.

Daylight-saving behavior is deterministic: if a configured wall time does not
exist during a forward clock change, that period becomes due at the first valid
instant after the gap; if it occurs twice during a backward clock change, it is
due once at the earlier occurrence. The preview must disclose an affected next
occurrence. Time calculations use timezone-aware values and an injected clock;
neither application code nor tests may depend on the host timezone.

Changing the business schedule must not require regenerating the outer timer.
The timer wakes at a fixed safe interval, invokes the application entry point,
and the application decides from PostgreSQL state which periods are due. A late
invocation catches up every unapplied occurrence in chronological order. Catch-
up is bounded per invocation for operational safety and repeats until current;
it never collapses several missed weeks into one period or silently drops them.

The timer is an outer operational trigger, not the owner of the rule. It invokes
the same deterministic application use case used for supervised replay, while
PostgreSQL owns the resulting state, transaction, idempotency record and audit
history. Prefer a repository-managed systemd timer in the existing deployment
topology unless a separately reviewed decision approves a database scheduler.

The job must:

- use a stable accrual-period key so retries, restarts and concurrent timer
  invocations cannot add the same week's Living Cost twice;
- bind each accrual period to the effective schedule revision so a schedule
  change cannot rename an already applied period or make it due twice;
- resolve and persist the eligible-character set as it existed at the nominal
  accrual instant from append-only or effective-dated character activation
  history; only characters active at that instant accrue Living Cost, even when
  the period is applied later during catch-up, and characters inactive then
  receive neither an increment nor a per-character accrual record;
- catch up every missed occurrence chronologically, in bounded batches, without
  silently skipping, merging or duplicating a week;
- apply the complete run transactionally, with concurrency protection and a
  database-enforced unique period claim; two workers may attempt a period, but
  only one may change balances or produce its success audit effects;
- make one period atomic across its eligible population and audit writes: a
  failure cannot leave only some characters incremented or claim success;
- append a run-level audit record and per-character before/after facts
  identifying the schedule revision, nominal period, system actor and
  correlation ID;
- support a supervised, idempotent manual replay through the application use
  case and the same period identity rather than direct SQL;
- require current Platform Administrator authorization, CSRF protection and an
  optimistic schedule revision on preview/apply of a schedule change; and
- expose failure, backlog depth, last successful period and next due period
  through the normal operational health/monitoring path without player data.

Per OD-36, keep the Sheet macro authoritative only while the legacy Sheet-backed
behavior remains live and this replacement is built and reconciled. At the
approved cutover, PostgreSQL becomes the sole authority and every database-
backed Living Cost path must stop reading or reconciling column J. After that
boundary, a Sheet macro may still alter the retired Sheet but cannot affect,
overwrite or be imported into PostgreSQL. Disabling the obsolete macro remains
recommended operational cleanup, not a correctness dependency of the database
job. The cutover instant is also the beginning of platform accrual history:
bootstrap the then-current active state at that instant and never synthesize or
catch up platform periods before it. Later activation/deactivation changes must
be effective-dated and audited so delayed jobs can reconstruct eligibility at
their nominal occurrence. Frank's scheduled interest accrual follows the same
timer/application-service, idempotency, audit and authority-cutover requirements
when that economy field is migrated.

Before migrating crafting, implement the versioned magic-item catalogue,
source-publication allowlist, catalogue preview/import workflow, character
inventory and inventory transaction model from §7.4. The initial reviewed
catalogue enables all publications referenced by core 5e.tools item data while
excluding its homebrew and prerelease collections. It includes all magic-item
categories and consumables.

For each command:

- authorize linked character;
- call one application service;
- execute atomically;
- use Discord interaction ID for idempotency;
- emit ledger and audit records;
- render safe responses;
- compare with Sheet-era behavior.

Acceptance:

- no command can mutate an unlinked character;
- trade/crafting cannot partially apply;
- database and domain tests pass;
- feature flags permit controlled cutover;
- Sheet rollback path exists during verification;
- the Living Cost job accrues exactly one week for each eligible character for
  each configured weekly period, initially Sunday 04:00 in `Europe/Berlin`;
- eligibility is evaluated at each nominal occurrence from effective-dated
  activation history: characters inactive then never accrue, while characters
  active then still accrue if that period is applied later during catch-up;
- a currently authorized Platform Administrator can preview and change the
  weekday and local time; Guild Council-only, ordinary and unauthenticated
  callers, direct SQL and host-timer changes cannot change the business
  schedule, and the timezone remains `Europe/Berlin`;
- after a schedule change, the first new scheduled occurrence is durably
  recorded as non-accruing and the following weekly occurrence is the first to
  increment; retry, restart, replay and catch-up cannot turn the transition
  occurrence into an accrual;
- schedule history is immutable and auditable; a change cannot be backdated,
  overwrite history, duplicate a boundary period or discard a period already
  due under the preceding revision;
- a schedule change is refused whenever any prior period is overdue or failed
  and succeeds only after catch-up leaves an empty backlog;
- a database uniqueness constraint guarantees one successful effect per
  schedule revision and nominal local occurrence, including retries, restarts,
  concurrent workers and supervised replay;
- every missed weekly occurrence is caught up once in chronological order after
  downtime, using bounded batches until the backlog is empty;
- each period is atomic across all eligible characters and its audit facts, and
  monitoring exposes last success, next due period, backlog and safe failure;
- nonexistent and ambiguous daylight-saving wall times follow the specified
  first-valid and earlier-occurrence rules and still produce exactly one period;
- after authority cutover, no Sheet value or macro execution can change or be
  imported into database Living Cost state;
- crafting cannot accept a free-text or unknown item; it references an enabled,
  recognized catalogue definition and separately enforces craftability;
- a completed craft atomically records the owned item or quantity, inventory
  transaction, resource changes and audit event;
- catalogue refreshes are previewed, versioned, transactional and cannot delete
  definitions referenced by character inventory or history; and
- disabling a publication prevents new crafting from it without altering items
  characters already own.

Mandatory scheduled-job tests:

- the initial Sunday 04:00 boundary and representative changed weekday/time
  schedules in `Europe/Berlin`, including applicable daylight-saving
  transitions;
- Platform Administrator authorization, validation, audit history, complete
  transition preview, empty-backlog precondition and effective-time behavior
  for schedule changes;
- unauthenticated, ordinary, Guild Council-only and revoked-Administrator
  callers, stale schedule revision, CSRF failure, invalid weekday/time and
  attempted backdating, each applying nothing;
- changing a schedule before, exactly at and after a due boundary, proving the
  old/new revision ownership of every period and the non-accruing first new
  occurrence without duplication or later catch-up;
- preview content showing the last accrual, transition occurrence, first and
  next four accruals, elapsed interval, Berlin and UTC times, DST effect,
  eligible count, backlog and an explicit no-accrual warning;
- characters activated or deactivated between a missed period and its delayed
  catch-up, proving eligibility comes from effective-dated state at the nominal
  occurrence rather than current state;
- initial cutover proving no platform period before the cutover instant is
  synthesized or caught up;
- retry, duplicate delivery, process restart and two concurrent invocations for
  the same accrual period, with the database uniqueness constraint exercised
  against PostgreSQL rather than only mocked;
- one, multiple and more-than-one-batch missed periods, proving chronological
  catch-up and eventual empty backlog;
- a forward DST gap and backward DST fold, each producing exactly one effect at
  the specified instant independently of the host timezone;
- injected mid-run database and audit failures, each leaving the population
  unchanged and recording no false success;
- a character becoming active or inactive immediately before and after a
  nominal occurrence, including when the job transaction runs later;
- supervised replay using the same period key and application use case;
- monitoring state for never-run, healthy, overdue, backlogged and failed jobs,
  without names, balances or exception detail;
- schedule changes with overdue, failed and multi-period backlogs, refused until
  recovery/catch-up completes and then accepted against an empty backlog; and
- post-cutover attempts to import or reconcile Sheet column J, proving the
  retired Sheet and any surviving macro cannot affect database Living Cost.

Review gates: the package gates above, including first mutation, scheduled
economy, catalogue/inventory, trade atomicity, crafting/learning rules, and final
bot cutover. Each decision follows §0 and
`docs/project-management/README.md`; the umbrella closes only after all packages
in the approved Phase 5 scope are accepted.

### Phase 6 — Council approval centre

Target: 5–8 working days

Deliver:

- approval queues;
- editable proposals;
- before/after diffs;
- approve/reject flows;
- override reasons;
- corrections through compensating transactions;
- audit search;
- stale-proposal detection.

Acceptance:

- no proposal applies before approval;
- approval is atomic and idempotent;
- ordinary users cannot call approval endpoints;
- stale data cannot be approved silently;
- history cannot be erased through normal UI.

Review gate: authorization, auditability, and correction safety.

### Phase 7 — Foundry connector

Target: 7–10 working days

Deliver:

- minimal versioned Foundry module;
- scoped service authentication;
- compatible-version check;
- active-folder character snapshots;
- field-level comparison;
- Council review for shared fields;
- sync diagnostics and retry behavior.

Acceptance:

- no direct LevelDB access in production integration;
- unsupported versions fail safely;
- credentials are scoped and revocable;
- database-owned values are not overwritten;
- duplicate snapshots are idempotent;
- sync failures are visible and recoverable.

Review gate: Foundry security and conflict semantics.

### Phase 8 — Missions, Discord events, and attendance

Target: 7–12 working days

Deliver:

- mission/session records;
- Discord Scheduled Event mapping;
- registration with linked-character selection;
- voice-state attendance intervals;
- DM roster confirmation;
- mission states and permissions;
- Discord notifications.

Acceptance:

- reconnects do not inflate attendance;
- spectators and DMs can be classified;
- attendance never grants rewards automatically;
- event deletion does not destroy mission records;
- Discord API retries are safe.

Review gate: attendance correctness and privacy.

### Phase 9 — Reports and reward settlements

Target: 8–12 working days

Deliver:

- structured report editor;
- report revisions;
- loot entry, sale, assignment, and claims;
- deterministic reward calculation;
- settlement preview;
- Council editing and approval;
- atomic multi-character application;
- Discord result announcement.

Acceptance:

- rules cite approved sources/policy versions;
- every affected character shows before/after values;
- reward caps and alternatives have boundary tests;
- no advancement occurs without Council approval;
- partial settlement is impossible;
- correction flow preserves history.

Review gate: rules correctness and financial integrity.

### Phase 10 — Basic Bastions

Target: 4–7 working days

Deliver:

- database-backed existing Bastion state;
- maintenance and turn history;
- existing special-facility limit calculation;
- Council previews and corrections;
- bot and web views using shared services.

Acceptance:

- existing behavior is characterized;
- turns cannot be spent twice;
- resource deductions are atomic;
- Council approval policy is enforced.

Review gate: Bastion state machine.

### Phase 11 — Facility framework and initial catalogue

Target: 10–20 working days for framework and first useful batch

Deliver:

- facility definition contract;
- prerequisite evaluation;
- order lifecycle;
- preview/apply separation;
- rule-version handling;
- first representative facilities from each low-complexity category;
- facility-specific tests.

Acceptance:

- facility definitions cannot execute arbitrary code;
- unsupported effects fail explicitly;
- previews match applied transactions;
- each implemented facility has rule citations and tests;
- framework accommodates at least one bespoke facility without becoming a
  general-purpose scripting engine.

Review gates: facility abstraction, first complex facility, and catalogue batch.

### Phase 12 — Optional AI report helper

Begin only after manual reports and settlements are reliable.

Target: not in the committed release baseline. Estimate only after a separate
privacy, retention, provider and cost decision and after Phase 9 is accepted.

Deliver:

- report-draft interface;
- explicit human review;
- proposed entity/loot extraction;
- provenance and AI-use disclosure;
- retention and privacy policy;
- provider abstraction.

AI output cannot mutate game state. Voice recording remains a separate future
decision requiring explicit consent, privacy review, and deletion guarantees.

Acceptance:

- the feature is disabled by default and can be removed without affecting
  manual reporting or settlement;
- provider, data location, retention, cost limit and failure behavior are
  approved and documented before any non-synthetic data is sent;
- authorization and data minimization are enforced server-side;
- every output is visibly a draft with provenance and requires explicit human
  review;
- deterministic validation and Council approval remain the only paths to game
  state;
- provider outage, timeout, malformed output and duplicate request cannot lose
  a manual draft or apply a mutation;
- tests use synthetic content and no production report or credential; and
- privacy, security, accessibility and operations reviewers recommend approval.

Review gate: optional-feature value, privacy, security, cost and operational
readiness. The Acceptance Authority must add Phase 12 to a release baseline
before production use.

## 13. Testing strategy

### 13.1 Test pyramid

- Unit tests: calculations, value objects, state transitions, permissions.
- Application tests: use cases with fake repositories and clocks.
- Contract tests: repositories and external adapter contracts.
- Integration tests: PostgreSQL migrations, constraints, locking, transactions.
- Web tests: sessions, CSRF, authorization, validation, stale forms.
- Discord tests: interactions, ownership, retries, channel/role denial.
- Foundry tests: schema/version contracts, retries, conflicts, duplicates.
- End-to-end tests: a small set of staging flows with synthetic data.

### 13.2 Mandatory scenarios

- insufficient resources;
- invalid and negative values;
- duplicate Discord interaction;
- double approval;
- stale optimistic version;
- concurrent trade/edit;
- partial external failure;
- authorization denied;
- guild role removed;
- Actor renamed;
- Foundry duplicate/missing mapping;
- malformed or tampered Foundry snapshot;
- migration failure and recovery;
- mission settlement affecting multiple characters;
- correction after approval;
- attendance reconnect and late join;
- unsupported Foundry version;
- pinned catalogue snapshot and checksum verification;
- idempotent catalogue re-import and stale/concurrent preview refusal;
- malformed, duplicate, removed, renamed and ambiguous upstream item records;
- source disablement with retained historical inventory;
- unique-item transfer and concurrent consumable use;
- stale crafting project after definition, source or policy change; and
- atomic craft completion across inventory, resources, ledger and audit.

Tests must never contact production Discord, Sheets, Foundry, or PostgreSQL.

Every package that creates, migrates or mutates persistent state must add a
package-specific matrix covering, where the condition is meaningful:

- valid preview/apply and deterministic before/after facts;
- unauthenticated, unauthorized, cross-object and revoked-role denial;
- invalid, boundary, negative, oversized and unknown input;
- duplicate request, retry, stale optimistic version and two concurrent actors;
- database uniqueness, foreign-key, check and append-only enforcement against
  PostgreSQL, not only fakes;
- parser/external, mid-transaction, audit-write and commit failure, proving no
  partial state and no false success;
- migration dry-run, idempotent rerun, every source row/value accounted for,
  explicit unresolved records, rollback and restored-backup rerun;
- application and database runtime-role attempts to bypass history or
  authorization;
- safe monitoring states and logs without secrets or unrelated player data; and
- a synthetic staging end-to-end path plus the named supervised operational
  checks required by the package gate.

A package plan may mark an item `not applicable` only with a written rationale
accepted by its Independent Reviewer. It may not omit the row. Phases 6–11 and
every Phase 5 migration package must trace this matrix to named tests before
their definition of ready is accepted.

### 13.3 Review-gate evidence

A phase with data import or Council mutation cannot close on unit tests alone.
Its handoff must include the common evidence below plus boundary-specific
evidence for every surface it actually exposes:

- a traceability table mapping every acceptance criterion and mandatory scenario
  to one or more named automated tests or to a clearly identified supervised
  operational check;
- unit and application tests for parsing, field policy, authorization,
  reconciliation and typed failures;
- repository/contract tests proving the same transaction and audit behavior for
  fakes and the PostgreSQL adapter;
- PostgreSQL integration tests for migrations, uniqueness, foreign keys,
  optimistic concurrency, idempotency, rollback and runtime-role audit
  immutability;
- web surfaces: authentication, current-role authorization, CSRF, object-level
  authorization, input limits, escaping and stale-submission tests;
- Discord surfaces: interaction authorization, object ownership, defer/followup
  behavior, duplicate interaction and safe-rendering tests;
- CLI/operator surfaces: filesystem and artifact limits, authority, refusal,
  exit-code, safe-output and non-interactive recovery tests;
- database mutations: real PostgreSQL transaction, constraint, concurrent
  outcome, restricted-role and recovery evidence;
- deterministic synthetic snapshot fixtures covering the supported schema
  without real character data;
- the narrow relevant suite followed by the full configured suite, with exact
  commands and results reported;
- configured formatter, linter, type checker, migration consistency and
  `compileall` checks, or an explicit statement that a check is not configured;
- diff review for secrets, raw snapshots, unsafe logs and accidental production
  data; and
- recovery documentation exercised against a disposable environment whenever
  the phase introduces a new persistent mutation.

Skipped tests, mocks and synthetic fixtures must be reported accurately. A test
that only asserts a mocked method call does not prove a PostgreSQL constraint,
transaction boundary, role permission or concurrent outcome.

## 14. Deployment and operations

### 14.1 Environments

- Development: synthetic/anonymized data.
- Staging: production-like topology with separate credentials and database.
- Production: live services with restricted access.

**Pre-production currency policy (Peter Duscha, 2026-11-07).** Before the
platform begins production use, bring its supported operating system, database,
runtimes, dependencies and related infrastructure up to date rather than
starting service on a knowingly superseded baseline. A major migration or
retirement of the superseded version still requires verified backups,
recovery/restore evidence, compatibility tests, bounded observation and an
honest handback; "not live yet" removes the reason to defer the upgrade, not
those controls. This policy approved the completed PostgreSQL 16-to-18
migration and removal of the old cluster. It does not authorize Route 3 or a
future production activation.

### 14.2 Deployment gate

Before each production deployment:

1. review diff and migrations;
2. run unit, application, and integration tests;
3. run formatter, linter, and type checker;
4. scan for secrets and unsafe logging;
5. back up the production database;
6. verify rollback/recovery steps;
7. deploy database-compatible application versions;
8. run health and smoke checks;
9. monitor logs and error rates; and
10. record the deployment.

### 14.3 Backup and recovery

- Automated encrypted PostgreSQL backups.
- Defined retention and off-host copy.
- Restore tests, not merely backup success messages.
- Pre-migration backup.
- Foundry backup before any approved outbound sync batch.
- the legacy Sheet-backed bot remains available through the defined cutover and
  rollback window.

Applied migrations are never edited. Roll forward or create a documented
recovery migration.

## 15. Legacy runtime retirement

This section governs the retirement of both legacy runtimes: the Google Sheet
that holds legacy state, and the Freedom bot that reads and writes it. They are
retired separately, in that order, under separate gates.

### 15.1 Google Sheets retirement

Google Sheets is a temporary runtime dependency and the accepted legacy store
for fields whose typed PostgreSQL package has not passed its migration/cutover
gate. Character identity and snapshot-only Actor data come from Foundry. Do not
copy Sheet-era state into a generic interim database representation or build a
general synchronization framework around Google Sheets.

Use these retirement stages:

1. characterize the existing Sheet-backed bot behavior that must be preserved;
2. import active characters from Foundry into PostgreSQL;
3. for each field group, implement its typed domain model, constraints,
   application service and package-specific migration;
4. preview the migration, reconcile every source row/value, and obtain Data
   Owner approval for all mappings and explicit unresolved exceptions;
5. exercise migration rollback and database backup restoration, then apply the
   migration atomically with immutable provenance and audit;
6. compare database-backed behavior against characterized legacy behavior;
7. cut that field group's reads and writes over behind controlled feature flags;
8. verify the Manager and bot operate correctly without that Sheet-backed path
   for **four weeks** after each approved field-group cutover;
9. retain the Sheet connector, credential, source export and rollback path
   throughout that verification window;
10. after every field-group gate and explicit maintainer approval, archive the Sheet and remove the
   service-account credential, connector, and obsolete Sheet-backed code.

Do not introduce dual writes between PostgreSQL and Google Sheets. Each package
must publish: exact source columns, target tables and constraints; deterministic
transformation rules; row/value reconciliation totals; idempotency keys;
transaction boundaries and injected-failure tests; authorization and audit
tests; backup, restore and application rollback steps; cutover flags; monitoring
and rollback thresholds; and the time-bounded verification period. PostgreSQL
is authoritative only after that package's approved cutover; the Sheet-backed
path is then a frozen, read-only rollback implementation during the four-week
verification period, not a secondary authority. There is no live
PostgreSQL-to-Sheet diagnostic projection.

For every authoritative multi-valued source, the package plan and migration report must also
publish the reference, parent and junction/child tables; all foreign keys,
primary/unique keys and delete behavior; vocabulary resolution and explicit
unresolved-value handling; duplicate and ordering semantics; and source-entry
to target-row control totals. Acceptance requires PostgreSQL tests proving
foreign-key rejection, duplicate prevention, parent/history delete behavior and
lossless idempotent migration. Serialized storage of authoritative
multi-valued domain facts is a blocking schema finding. Reviewers must not apply
that finding merely because an immutable evidence, audit, diagnostic, external
payload or disposable-cache record contains bounded structured context; they
must instead verify that the record fits the exceptions and cannot act as
operational authority.

The allocation, status and accountable migration package for every legacy field
are controlled in
[`docs/project-management/data-migration-register.md`](project-management/data-migration-register.md).
Its machine-readable source is
[`docs/project-management/data-migration-manifest.json`](project-management/data-migration-manifest.json).
Automated checks require every inventoried character/player source and every
profile field to have exactly one accountable disposition and a known package.
The Data Owner verifies the manifest against the real headers before every
migration-package baseline and before Sheet retirement.

Phase 5.10 cuts over only the bot behaviors accepted within Phase 5. Final Sheet
retirement is a separate gate and cannot occur while any manifest/register row
is `Legacy`, `Shadow`, unexplained or allocated to an unaccepted later package,
including Phase 8. No milestone name or partial bot cutover implies otherwise.

### 15.2 Freedom bot retirement

**Baseline v1.7, 2026-08-28.** The Freedom bot is retired once the platform is
fully functional, and not before. It exists to give players access to state held
in a Google Sheet; a platform that holds that state and offers those actions
directly makes it unnecessary, and keeping it would preserve exactly the manual
steps the platform is built to remove.

**The governing condition is the platform's functionality, not the calendar and
not the progress of this roadmap.** The bot must not be deleted, disabled or
degraded for as long as the platform is not fully functional — stages 1 to 4
below are what "fully functional" means, and every one of them must hold.
Retirement is a **terminal gate**, not a milestone side effect.

**Discord and the Freedom bot are two different things, and only one of them is
in scope here.** Discord is the Freedom Blades community's server and the basis
of the whole project; it is never retired. The Freedom bot is this repository's
Python/Pycord application, a *client* of Discord. Retiring it removes a client
and removes nothing from Discord.

What is retired is the **Freedom bot**: its slash commands, its cogs, its
Sheet-backed models and helpers, and the Discord application scopes and
credentials that only those commands need. **Discord is not retired with it.**
Discord OAuth remains the platform's authentication; Discord remains the source
of guild membership, role verification, events, notifications and voice-state
attendance evidence. Any Discord-side presence those still require is a narrow,
platform-owned adapter owned and gated by the package that needs it. The
attendance package is the one to size deliberately: voice-state join/leave
requires a live gateway connection, so "no bot" cannot be assumed to mean "no
gateway process" until that package has decided how attendance evidence is
collected.

Use these retirement stages:

1. every player-facing behavior the bot provides exists on the platform and has
   passed its owning package gate — Phase 5.1–5.9 for the migrated commands,
   Phase 6 for the approvals that replace manual confirmation steps, and Phases
   8–11 for behaviors those phases own;
2. §15.1's final Sheet retirement gate has closed, so no bot path is anyone's
   rollback route;
3. a dual-availability period in which both interfaces work and the platform is
   authoritative, with a numeric duration set by the retirement package plan;
4. **measured adoption evidence** against a threshold accepted in advance by the
   Product Owner — a stated proportion of active players having used the
   platform for the behaviors that replaced their commands. "Everyone has moved
   over" is a gate criterion and therefore needs a number, not an impression;
5. announcement to the community with a numeric notice period;
6. **deregistration before deletion**: the slash commands are removed from the
   Discord application while the code still exists, so the rollback is
   re-registration rather than a redeploy;
7. a verification window with the bot's code retained but inert;
8. deletion of the command cogs, the Sheets connector, the Sheet-backed models
   and helpers made dead by the migration, and revocation of the credentials and
   scopes no longer required; and
9. a documented statement of what Discord-side presence remains, which package
   owns it, and which process runs it.

Retirement **cannot** occur while any row in the migration register or manifest
is `Legacy`, `Shadow`, unexplained or allocated to an unaccepted package; while
any command behavior lacks an accepted platform equivalent; or before §15.1's
final Sheet retirement gate. Until every stage above holds, the bot must not be
deleted, **disabled or degraded** — `.agents/AGENTS.md` states this as the
governing condition — and no milestone name, partial cutover or passing test
suite advances this gate on its own. An agent that believes the platform is
finished is not evidence that it is.

Gate: bot-retirement review. Required recommendations from the Product Owner,
Technical Lead, Operations Owner and an Independent Reviewer; approval by the
Acceptance Authority.

## 16. Agent working protocol

### 16.1 Start

Before changing code, read the canonical agent agreement, this plan's reading
map and current handover. Inspect the working tree and the relevant code/tests.
Use historical review material only when it answers a concrete implementation
question.

For an authorized slice, proceed without another planning gate. Ask Peter only
when a choice changes product scope, production data authority,
authorization/privacy policy, destructive production behavior, irreversible
architecture or production activation.

### 16.2 Implement and test

- Work in small vertical slices and add or update tests with behavior.
- Reversible details may be chosen by the implementer and documented briefly.
- Use the full capabilities of `oracle-test`, including root/systemd, packages,
  network, PostgreSQL, destructive recovery drills and end-to-end tests.
- Never use production secrets or real player data on the disposable host.
- Never mutate production or staging without separate explicit authority.
- Stop only for an actual safety boundary or an external blocker, not because a
  historical research question lacks formal closure.

### 16.3 Handoff and review

Write one concise handback per implementation slice containing:

- behavior delivered and files changed;
- tests/checks that establish the material implementation claims and their
  actual results, including failures, errors and skips;
- deployment, migration or recovery effects;
- remaining production risks; and
- the next implementation action.

Apply the implementation-evidence standard in `.agents/AGENTS.md`: evidence
must let the reviewer judge correctness, safety, regression risk and readiness,
not recreate a terminal session. Standard suites may cite their canonical
command; exact commands are needed only when a bespoke invocation or its
privilege, environment, ordering, reboot phases or status propagation is
material to the claim. Reliable exit status and honest failure disposition
remain mandatory. An omission is blocking only when it prevents assessment of
a material claim; routine command transcription and formatting are not review
gates by themselves.

Do not add byte/hash ledgers, transcript-style reading logs, prompt activation
records or recursive remediation packages unless Peter explicitly requests
them. Review running behavior and material risk at a useful package boundary;
do not create a gate for each reversible parameter or documentation edit.

Independent review remains required before production activation and for
security, authorization, privacy, migration/data-integrity, financial/rules,
Foundry-write and destructive cutover boundaries. Ordinary implementation may
continue across non-production slices while non-blocking review comments are
addressed under the §16.4 loop.

### 16.4 Claude implementation and Codex review loop

This is the general way of working for all work under this plan. The canonical
rule is *Implementer and reviewer roles* in `.agents/AGENTS.md`; it governs, and
it supersedes any earlier tool allocation for work from 2026-11-29, including
the Phase 3 allocation in §12. Earlier records of who did what stand unchanged.

For each meaningful implementation slice:

1. Claude Code makes every working-tree change: code, tests, documentation and
   evidence. Check its availability at the start of the slice.
2. Codex independently reviews the resulting diff, tests and safety boundaries,
   read-only. It never edits the working tree.
3. Every Codex finding goes back to Claude for remediation. Claude returns the
   change and Codex re-reviews.
4. Repeat until Codex reports no unresolved finding and the required tests pass.
5. Claude records the outcome in the single slice handback.

Continue across the authorized slices of the active task until it and its
required tests are complete; then identify separately gated work in the
handback. Do not ask Peter to authorize continuation between ordinary
implementation, review, remediation or test steps already within the accepted
scope.

If Claude is unavailable, Codex reports that concrete blocker and may continue
read-only review. It does not substitute as implementer.

Neither the roles nor the continuation instruction extends authorization. Do not
perform production or staging access, source acquisition, installation,
activation, real evidence capture or other separately gated work without its
required authority. For the RP-11 capture service, keep tests and reversible
implementation on `oracle-test`; production runtime is intended for the
production Ubuntu host, while `oracle-test` is for proof of concept, feasibility
and testing only. If a required external dependency or authority boundary blocks
a step, report the exact blocker, finish independent authorized work within the
agent's role, and leave a concrete next action; do not invent a transfer route
or bypass a gate.

## 17. Decision governance

The authoritative OD-01–OD-40 record is
`docs/discovery/open-decisions.md`; the actionable management index is
`docs/project-management/decision-register.md`. The decisions originally
required before Phase 1 completion are recorded there, and the closed Phase 0
decisions remain valid unless superseded through §0.2 change control.

Before baselining any phase or package, the Delivery Lead verifies that every
decision marked as blocking it is closed. Each open decision must have an
accountable role, required-by milestone and management action. A deadline is
added when a calendar forecast is established. If a material product or
production policy is not resolved by the package's ready date, that package
remains `not ready`. Reversible implementation details are not policy decisions
and may be selected and tested by the implementer.

At minimum, decisions that govern authorization, field/data ownership,
privacy/retention, game rules, production topology, migration authority,
cutover or rollback require Product Owner recommendation and Acceptance
Authority approval. Specialist recommendations from the Security Reviewer,
Data Owner or Operations Owner are required where their area is affected.

## 18. Initial release definition

The first releasable version contains:

- PostgreSQL and migrations;
- Discord OAuth;
- guild and Council-role verification;
- Council-managed multi-character links;
- imported active Foundry characters;
- read-only Foundry/database reconciliation;
- My Characters and character detail pages;
- audit foundation;
- Freedom Blades branding;
- automated tests;
- staging deployment; and
- backup/restore documentation.

It intentionally does not yet:

- mutate character state from the website;
- write to Foundry;
- retire Google Sheets;
- calculate mission rewards;
- automate special facilities;
- record or transcribe voice.

It does not include music.

## 19. Definition of platform completion

The platform is not “complete” merely because pages exist.

A production feature is complete when:

- its requirement and rule source are documented;
- domain behavior is reusable across interfaces;
- authorization is enforced server-side;
- state changes are transactional and auditable;
- retries and concurrency are safe;
- tests cover success and failure paths;
- migration and recovery are documented;
- production monitoring exists;
- sensitive data and secrets are protected; and
- maintainers have accepted the user workflow.

## 20. Immediate next actions

*Current-only record. The earlier assignment, review and acceptance narrative
that used to fill this section is preserved byte-for-byte in the
[predecessor plan snapshot](implementation-plan-through-2026-11-15-route-3-s0a-attestation.md)
(see the [archive index](implementation-plan-archive/README.md)). It is history,
not authority.*

**Authority.** Baseline v1.9: implementation and full disposable-server testing
(`oracle-test`) are authorized. Production and staging mutation, real secrets and
real player data remain outside that authority.

**Latest RP-11 slice (2026-12-06): inert retained-activation semantic review of
one loaded evidence set.** Implemented and unwired; **Codex independent read-only
review complete, no unresolved finding, accepted for this slice only.** Codex's
local runs passed 1,661 focused, 6,135 related and 691 scope checks (overlapping; 0
failed, 0 skipped); the earlier "review pending" and "no `pytest` result" states are
superseded history. It composes the content load with the unchanged
`retained_activation_problems`, adopts, recovers and publishes nothing, removes no
blocker or `HOST_UNATTESTED` and closes no gate. No canonical suite, `oracle-test`,
host contact or other operational act. Trust model `/8` supersedes the `/7` and
"only caller" statements below.
[Handback §8](review/rp11-evidence-set-retained-review-handback.md#8-codex-independent-review-and-disposition-2026-12-06).

**Earlier RP-11 slice (2026-12-05): inert pre-publication semantic review of one
loaded evidence set.** Implemented and unwired; **Codex independent read-only
review complete, no unresolved finding, accepted for this slice only.** Codex's
local runs passed 1,510 focused, 5,959 related and 691 scope checks (overlapping; 0
failed, 0 skipped), superseding the earlier "review pending, no test run" state,
which is history. No canonical suite, `oracle-test`, real `/proc` observer run,
root-owned real set, host contact, source acquisition, provisioning, real approval
or evidence record or identity, A-2/AUTH, SA-2 build or install, service activation,
`run_pass_a`, rehearsal, staging or production. It composes the content load with
the unchanged pure policy, publishes nothing, removes no blocker or
`HOST_UNATTESTED` and closes no gate. Trust model `/7` supersedes the `/6` and
"load has no caller" statements below.
[Handback §8](review/rp11-evidence-set-prepublication-review-handback.md#8-codex-independent-review-and-disposition-2026-12-05).

**Earlier RP-11 slice (2026-12-05): inert evidence set content loader.** Implemented
and unwired; **Codex independent read-only review complete, no unresolved finding,
accepted for this slice only.** Codex's local runs passed 1,377 focused, 5,801
related and 691 scope checks (overlapping; 0 failed, 0 skipped), superseding the
earlier "pending review, not yet tested" state. No canonical suite, `oracle-test`,
host or other operational act. It verifies no content, removes no blocker or
`HOST_UNATTESTED` and closes no gate. Trust model `/6` supersedes the `/5` and "no
loader" statements below.
[Handback §7](review/rp11-evidence-set-loader-handback.md#7-codex-independent-review-and-disposition-2026-12-05).

**Current RP-11 position (2026-11-28).** Peter approved the single-host
[policy decisions D-1 through D-10](review/rp11-single-host-pass-a-amendment-candidate.md#14-owner-policy-decisions--2026-11-28).
A future pass stops on a material mismatch and preserves evidence. Development
findings proceed through Claude remediation and Codex re-review. The inert D-1
precursor passed 979 focused checks after remediation. The next slice added
verified current-invocation read-back and D-2 plan labels. Codex observed
5,009 passing checks and reproducible v40 artifacts with consistent pins.
[D-1/D-2 handback](review/rp11-d1-seam-d2-handback.md).

**Current approval (2026-11-28).** The owner adopted an administrator-controlled
protected current record on the single server, read fresh before startup, with an
attended fresh approval after any restore. A remote authority, certificates and
automatic rollback detection are out of scope. The inert adapter passed
independent review and 2,293 local checks. The
[local layout and issuance candidate](review/rp11-single-host-layout-issuance-candidate.md)
records the proposed disposable-host paths, publish-last procedure, and
deployment evidence still required before operational composition.
[Current handback](review/rp11-current-approval-handback.md).

**Owner decisions recorded 2026-11-29.** The current approval lives at most
15 minutes, as a start-by deadline checked at startup; it stops no running pass
and need not outlast one. On `oracle-test`, `/opt/freedom-blades` is selected to
become `root:root` `0755`. That is not current host state: it awaits fresh
observation, impact verification, rehearsal and separately authorized
provisioning, and returns to the owner if it would disrupt
([candidate §2.1](review/rp11-single-host-layout-issuance-candidate.md#21-checkout-parent-selected-disposition-owner-recorded-2026-11-29)).
No gate closes and nothing operational is authorized.
Codex R1 found the claimed guard tests missing; Claude added them on 2026-11-30.
Codex's final re-review ran the focused selection, 213 passed, and left no
unresolved finding
([change log](project-management/change-log.md),
C-RP11-OWNER-LIFETIME-PARENT-20261129).

**Pre-rehearsal contract (2026-11-30).** Claude implemented an inert answer to
Codex's pre-rehearsal findings on the candidate's §2.1 and §4–§6 and remediated
them through R2, including enforcement of the 15-minute maximum in the inert
issuance judgement (no startup code enforces it). Each attempt needs a fresh
semantic review bound to its exact id. Mounts are judged from the complete
mountinfo table, with explicit fail-closed evidence for what it cannot show; no
procedure produces that evidence. Codex's final re-review is complete with no
unresolved implementation or safety finding; its independent focused run was
3,856 passed, 1 expected systemd skip, 0 failed. No host was contacted
([handback](review/rp11-prerehearsal-contract-handback.md),
[rehearsal contract](review/rp11-issuance-rehearsal-contract.md)). **Still open
before any rehearsal:** a reviewed executor and residual-evidence procedure, the
first-setup procedure and acquisition argv, and the contract preconditions,
including separate authority. Every gate stays as it was.

**Mount residual evidence (2026-11-30).** An inert, unwired precursor reports the
four mount residuals `open` or `unsupported` and never `clear`, so the issuance
judgement still refuses them. Codex's final re-review is complete with no
unresolved implementation or safety finding; its independent focused run was
4,017 passed, 1 expected systemd skip, 0 failed. No host was contacted. The
documented limitations remain, and no gate closes
([handback](review/rp11-mount-residual-handback.md)).

**Mount residual acceptance (2026-11-30).** The owner decided that an
`unsupported` finding may be accepted only under an explicit, reviewed, written
trust-model record, and that every `open` finding is an unconditional stop.
Codex R1 found two blocking trust-model defects, which Claude remediated. Codex's
final re-review of the inert implementation left no unresolved implementation or
safety finding; its independent focused run was 954 passed. A real-host
attestation of the record is still required and is not designed, so the issuance
and impact judgements refuse and the operational gate stays closed
([handback](review/rp11-residual-acceptance-handback.md#3b-codex-final-re-review)).

**Observer late mount-table ordering hardening (2026-12-05; Codex R1 remediated; final
re-review complete, accepted for this inert slice).** The second mount-table reading and byte-identity
check are now the last observation in the inert, unwired `observe_evidence_root`,
`observe_issuance` and `observe_checkout_parent`, after every final file, listing and
directory recheck and immediately before the descriptors are closed; the first reading,
facts, judgement, records, pins, blockers and wiring are unchanged, and an unreadable
second reading is still `changed: mount-table`. Stated trade-off: nothing after the last
reading is seen, and a change made after its own final recheck, including while the
table is read, is seen only if it is a mount still present then. Codex R1 ran the two
focused modules: **1,156 passed, 41 failed**, both findings test defects, remediated in
tests and documents; at remediation time no result existed for the remediated tree
(superseded below).
**Final Codex disposition: no unresolved implementation, safety, security or
documentation finding within this inert, unwired, ordering-only slice; accepted for
this slice only.** Codex's post-R1-remediation results (local, unprivileged,
`TEST_DATABASE_URL` unset, synthetic only; selections overlap): focused modules
**1,197 passed**, related 13-module selection **5,424 passed**, scope selection **691
passed**, each with 0 failed and 0 skipped; hook guards all 40 passed; `git diff
--check` clean on tracked files. The quota-hit diagnostic and one interrupted
aggregate are invalid non-evidence. No canonical suite and no host run. All gates and
`HOST_UNATTESTED` remain; no host act; uncommitted. No review is outstanding for this
slice, and its acceptance authorizes no wiring, provisioning or host act.
[Handback §6](review/rp11-observer-late-mount-recheck-handback.md#6-codex-final-re-review-and-disposition-2026-12-05).

**Evidence set observer precursor (2026-12-04; Codex R1 remediated; R2 re-review complete, accepted for this inert slice).** Claude
added the inert, unwired, read-only `tools/rp11_evidence_set.py`: for one set named
by exact activation and attempt ids under the fixed
`/var/lib/fb-rp11-activation-evidence`, a no-follow, descriptor-bound observation of
the root chain, the set directory, its complete listing and each of the 17 entries'
metadata (type, owner, mode, POSIX ACL presence, identity, link count, size), the
mount table read twice (the second time as the **last** observation, after every file,
listing and directory recheck), and rechecks that refuse swaps, additions and removals. **No
set file is read.** A pure judgement requires `root:root` `0700` directories and
exactly `SET_FILES` as regular `root:root` `0400` single-link files within their
nonzero caps, with no POSIX ACL. It never returns empty. The root-only judgement is
unchanged and still returns `evidence-set-objects-unobserved`; only a problem-free
set judgement replaces it, with `evidence-set-write-once-history-unproven`,
`-authorship-unauthenticated`, `-content-unverified`, `-retention-unproven`,
`-confirmation-uncovered` and `evidence-other-sets-unobserved`, beside
`evidence-root-mount-residual-unevidenced` and `mount-residual-host-unattested`.
**Selected or synthetic facts are not host observation or attestation.**
**Codex R1 found two important issues; both are remediated.** R1-1: the active
digest-pinned trust model `/4` still said that nothing observes a set directory or
file or judges TM-8's set requirements, which this module made untrue. The successor
`rp11-mount-residual-trust-model/5` (SHA-256 `458cf93e…7be1`) changes only the §2
and TM-8 sentences on what is observed or judged, plus one TM-8 clause. It preserves
TM-1 to TM-8, all protection policy, refusals and blockers, and claims no host
observation, evidence content, history, authorship, retention, confirmation, other
set or residual evidence. Every pin consumer takes `/5` and refuses `/4`. R1-2: the
second mount-table reading came before the file, listing and directory rechecks, so
a mount added after it was missed; it is now the last observation, and tests refuse a
table change at each late phase. No loader, validator, writer, disposal, recovery or revocation procedure or
wiring; no host contact; no gate closes; uncommitted. At remediation time the session's permission
mode held pytest and the hook-guard script, so no test result then existed; the
earlier tree's figures (919 and 4,597 passed, 691, 1,395 and 875) are not carried
over. **Final Codex disposition (R2 re-review): no unresolved implementation,
safety, security or documentation finding within this inert, unwired slice.** R1-1,
R1-2 and the re-review test defect (a no-op `/5` mutation in
`test_an_altered_acceptance_record_is_refused_with_its_own_digest`, corrected by
Claude to `/4`) are resolved; Codex reviewed the exact observer ordering and the
successor record's scope. Codex's independent results on the post-remediation tree,
preceding this documentation-only update (local, unprivileged, `TEST_DATABASE_URL`
unset): focused evidence-set module **1,025 passed** in 2.73s (overlaps the
aggregate); 13-module semantic selection **4,729 passed** in 21.86s, 0 failed, 0
skipped (Codex's first semantic run after R1 had 4,728 passed, 1 failed, the no-op
mutation; the 4,729 run is the disposition evidence); scope selection (static assets,
filesystem layout, A-3 projection, cleanup, current approval) **691 passed** in
1.98s, 0 failed, 0 skipped; `.claude/hooks/test_guards.py` all 40 passed (26
refused, 14 allowed); `git diff --check` clean on tracked files; the trust model's
SHA-256 `458cf93e…7be1` independently matched `tools/rp11_residual_acceptance.py`.
The evidence-root and issuance observers' late mount-table recheck ordering is an
explicitly out-of-scope future review item, not an unresolved defect in this slice.
**Remaining product blockers unchanged:** the eight judgement blockers above, absent
loader, validator, writer, disposal, manual recovery, revocation, identity
authentication and wiring, and `HOST_UNATTESTED`. No gate closes; no host, real
record, content, source, provisioning, A-2/AUTH, SA-2, service, `run_pass_a`,
rehearsal, staging or production activity; no canonical suite and no `oracle-test`
run. [Handback §8](review/rp11-evidence-set-observer-handback.md#8-codex-r2-re-review-and-final-disposition-2026-12-04).

**Trust-model version 4 (2026-12-03; Codex R1 remediated, re-review complete).** On the
owner decision of 2026-12-03, Claude revised the record to
`rp11-mount-residual-trust-model/4` and re-pinned it. The selected
`/var/lib/fb-rp11-activation-evidence`, its set directories and set files are now
protected objects; TM-8 states the storage policy's location, 17 set files, `0700`
directories, `0400` files, write-once rule, uid 0 writing and retention. Each set
file is a regular file with no POSIX ACL and one hard link. **Codex R1** (R1-1,
important) found that no ACL rule covered the evidence root or the set directories;
remediated: both must have no POSIX access or default ACL, with no hard-link count
stated for a directory. The `/4` bytes were re-pinned (SHA-256 `1cd5191f…7ad3`). **Superseded
2026-12-04 by `/5` (see above); `/4` is refused.**
TM-1 to TM-7
and §4 to §5 are byte-identical to version 3. Records naming version 3 are refused;
no real record exists, so nothing is migrated. **This states policy, not
observation or attestation.** In the unwired evidence root judge,
`evidence-root-mount-protection-missing` is replaced by two blockers that remain:
`evidence-root-mount-residual-unevidenced` (the residual collector's subjects do not
include the evidence objects) and `evidence-set-objects-unobserved`;
`mount-residual-host-unattested` stays. No observer extension, writer, loader or
wiring; no host contact; no gate closes; uncommitted. Local, `TEST_DATABASE_URL`
unset, after the R1 remediation: 12 semantic modules **3,678 passed**; scope guards **690 passed**; entry and
Pass A modules **1,395 passed, 2 skipped**; broader guards **873 passed, 10 skipped,
3 failed** (the previously disclosed three); hook guards all 40 passed.
[Handback](review/rp11-trust-model-v4-handback.md).
**Final Codex disposition (R1 re-review, trust model `/4`): no unresolved
implementation, safety or documentation finding within the inert, unwired
trust-model `/4` slice.**
Codex independent, post-R1 tree, preceding this documentation-only update (local,
unprivileged, `TEST_DATABASE_URL` unset): 12-module semantic selection **3,678
passed**; scope selection **690 passed**; hook guards all 40; `git diff --check`
clean; broader guards **873 passed, 10 skipped, 3 failed** (disclosed, unrelated;
not green). No canonical suite or host was used.
Blockers retained: `evidence-root-mount-residual-unevidenced`,
`evidence-set-objects-unobserved`, `mount-residual-host-unattested`, and absent
writer, loader, recovery and startup wiring. All operational gates remain closed;
no forbidden action was performed.
[Handback §7](review/rp11-trust-model-v4-handback.md#7-codex-r1-re-review-and-final-disposition).

**Evidence root observer precursor (2026-12-03; Codex R1 remediated, re-review
complete).** Claude
added the inert, unwired, read-only `tools/rp11_evidence_root.py`: no-follow,
descriptor-bound owner, mode, identity and POSIX ACL facts of the selected
`/var/lib/fb-rp11-activation-evidence` and its ancestors, the complete mount table
read twice, change checks, and a containment judgement (`root:root` `0700`; safe
root-owned ACL-free ancestors; aliases, stacked, `idmapped`, filesystem type,
device mismatch and any mount at or inside the root refused). No evidence content
is listed or read. **The judgement never returns empty:**
`evidence-root-mount-protection-missing` (the digest-pinned trust model, unchanged,
does not protect the evidence root) and `mount-residual-host-unattested` stay. *(Recorded before trust-model version 4; superseded by the 2026-12-03 version 4 entry above.)* Set
directories and files are not observed. No writer, loader, recovery or startup
wiring. **Codex R1** found two defects, remediated: (R1-1, important, fail-closed)
the judge accepted identical duplicate facts and any order, so the directory tuple
was unbounded; it now requires exactly one fact per chain step, in order, checks
the count before examining any element, and otherwise returns only
`evidence-root-facts-not-chain` and the blockers. (R1-2, important, documentation)
the older storage policy blocker sentence is now locally marked superseded for the
root and ancestors only. Local synthetic tests after R1, `TEST_DATABASE_URL` unset:
new module **200 passed**; with the eleven related modules **3,648 passed**;
broader guards **873
passed, 10 skipped, 3 failed** (the previously disclosed three). No host contact,
no acceptance claimed, no gate closes, uncommitted.
[Handback §7](review/rp11-evidence-root-observer-handback.md#7-codex-r1-and-remediation-2026-12-03).
**Final Codex disposition (R1 re-review, evidence root observer): no unresolved
implementation, safety or documentation finding within this inert, unwired slice.**
Codex's independent results on the post-R1 tree, preceding this documentation-only
update (local, unprivileged, `TEST_DATABASE_URL` unset): expanded 12-module semantic
selection **3,648 passed** in 19.68s; scope selection **690 passed** in 2.09s;
`.claude/hooks/test_guards.py` all 40 passed; `git diff --check` clean;
documentation-sensitive rejected-scope and storage-vocabulary selection **391 passed,
7 skipped, 2 failed** in 6.00s, exactly the disclosed unrelated failures (missing
local `jeepney`; the approval procedure's line 90 wording). Codex did not rerun the
Route 3 broad guard: the broader **873 passed, 10 skipped, 3 failed** above is
Claude's run, not independent evidence. **Still blockers:**
`evidence-root-mount-protection-missing`, unobserved set directories and set files,
`HOST_UNATTESTED`, and no writer, loader, recovery or startup wiring. *(Recorded before trust-model version 4; superseded by the 2026-12-03 version 4 entry above.)* No host contact,
no gate closes, uncommitted.
[Handback §8](review/rp11-evidence-root-observer-handback.md#8-codex-r1-re-review-and-final-disposition).

**Marker storage-and-authority policy precursor (2026-12-02; Codex R1 remediated,
re-review complete).** Owner decisions applied conservatively: the existing keeper
`/var/lib/fb-rp11-approval` and its one issue/revocation lock are the only lock;
fixed leaves for the inactive candidate and the marker beside
`current-approval.json`; a separate protected sibling
`/var/lib/fb-rp11-activation-evidence` holds one immutable evidence set per
activation and attempt (core manifest, no digest cycle); mutation, issue,
revocation, reconciliation and manual recovery are effective uid 0 only, which is
not approval; attestor, confirmer and owner are exact `(identity, role)` allowlist
pairs; the owner approval is fresh per attempt and lock acquisition, non-reusable,
and grants only permission to publish that exact marker; the set is kept 90 days
after the later of candidate expiry and revocation, a hold forbids disposal and
nothing is deleted. Claude added the inert, unwired, pure
`tools/rp11_marker_storage_policy.py`; these are **selected future policy**, not
observed state and not authenticated authorship. **Codex R1** (independent run 884
passed) found four defects, remediated: the publisher's policy now admits exactly
`.lock` as the lock name and no other hidden name; both judgements require
`effective_uid` and refuse any but 0; pre-publication enforces the existing 30 s
observation-to-publication bound (an operational and rehearsal constraint; retained
recovery is not held to it); and the documents no longer put implementation matters
to the owner. Nothing is provisioned, written, published or contacted; the recovery
reader, startup and `HOST_UNATTESTED` are unchanged. Local: new module **554
passed**, expanded focused selection **3,146 passed**, guards **991 passed**.
**Future implementation blocker (as recorded 2026-12-02):** no observer covers the
evidence root. **Superseded 2026-12-03 for the root and its ancestors only:** that
much is answered by the unwired evidence root observer precursor (Codex re-review
complete). **Still blockers:** trust-model protection of the evidence root
(`evidence-root-mount-protection-missing`) and observation of set directories and
set files. *(Recorded before trust-model version 4; superseded by the 2026-12-03 version 4 entry above.)*
**Selected consequences, mechanics still to design:** reading evidence needs root;
the fixed keeper names hold one marker until revocation frees them. **Explicit
inputs:** the actual stable human identity values. **Separate:** identity
authentication, writer and loader, disposal and manual recovery, revocation,
startup wiring, rehearsal.
**Final Codex disposition (R1 re-review): no unresolved implementation, safety or
documentation finding within this inert slice.** Codex's independent results, as
supplied to the implementer: storage, publication and recovery modules **964
passed**; expanded 10-module semantic set **3,146 passed**; scope guards **991
passed**; hook guards all 40 passed; broader guards **871 passed, 10 skipped, 3
failed**, the disclosed unrelated three. The review authorizes no wiring and no
gate closes.
[Handback §8](review/rp11-marker-storage-policy-handback.md#8-codex-r1-re-review-and-final-disposition).

**Marker reconciliation precursor (2026-12-01; Codex final review complete).** Owner
decisions: the marker publisher's lock is the keeper's issue and revocation lock,
with no second lock or order; a future startup or recovery path takes it and fully
revalidates candidate and marker; a valid marker is adopted only after a directory
`fsync` and a second read, including after an interrupted or `RecoveryRequired`
publication; invalid, expired or mismatched state fails closed for manual recovery
and is never deleted, quarantined or replaced; and the small final-check-to-rename
gap is accepted under the trusted-writer model. Claude added the inert, unwired,
read-only `tools/rp11_marker_recovery.py` (typed adopted, inactive and
manual-recovery results; a missing marker is inactive, never adopted) and moved
the directory, lock and read mechanics into a shared session the publisher also
uses. Exercised only with fakes and temporary directories; startup, the current
approval adapter and `mount-residual-host-unattested` are unchanged.
**This supersedes only three items of the publication blockers below:** the
completed-versus-interrupted marker provenance distinction (superseded by
revalidation-based handling: under the keeper lock the exact candidate and marker
are fully revalidated, synced and reread; a valid state is adopted even after an
interruption or `RecoveryRequired`, and an invalid, expired or mismatched state is
manual recovery, so provenance need not be distinguished); lock ordering with the
keeper lock (now one lock); and the final-check gap (now an accepted residual, not
closed). Crash and power-loss behavior is not tested and nothing is wired. **Retained:** startup wiring and a wired reader; storage,
location, writer, retention and authorized identities; semantic candidate review
and owner-approval binding; evidence storage; the manual-recovery procedure and
revocation. No gate closes.
**Final Codex disposition (re-review of the R1 and R2 documentation remediations): no unresolved implementation, safety or documentation finding within this inert slice.** Source review accepts: the one pre-existing keeper issue/revocation lock with no second lock or order; no-follow, bound reads of directory, lock, marker and candidate; full activation-contract revalidation of the exact candidate and marker against the supplied evidence; directory `fsync` followed by identical-byte-and-metadata rereads and a second time and expiry judgement; typed adopted, inactive and manual-recovery outcomes with a missing marker inactive; fail-closed handling of invalid, expired, mismatched, racing, syscall, clock, close and interruption state; no mutation, deletion, quarantine, replacement, startup hook, current-adapter change or `HOST_UNATTESTED` relaxation; valid state after an interrupted or `RecoveryRequired` publication handled by revalidation, not provenance inference; and the final-check-to-rename scheduling window remaining an explicit, accepted limitation under the trusted-writer model. Codex's independent runs (local, `TEST_DATABASE_URL` unset, invented bytes and temporary directories only): recovery and publisher modules **403 passed** in 8.64s; those two plus the activation marker, host attestation, residual acceptance, issuance policy, mount residual, issuance contract and publication review modules **2,585 passed** in 16.04s; static assets, filesystem layout, A-3 projection, observer containment and two cleanup scope scans **371 passed** in 2.19s; broader guards (rejected scope, storage vocabulary, Route 3 release record, static assets) **861 passed, 10 expected skips, 3 failed** in 89.06s, the three being pre-existing, unrelated and already disclosed (local `jeepney` missing; `docs/operations/rp11-current-approval-procedure.md` line 90 wording; `test_the_read_only_verifications_also_run_the_whole_gate[S2.1]`); `git diff --check` clean. An earlier attempt at the broader guard run was invalidated by `/tmp` disk-quota exhaustion (121 setup errors and follow-on failures); Codex removed only the exact disposable pytest directories its review created, restored quota and reran; the invalid run is not product evidence. Not exercised: the canonical suites, a disposable host, the real `/proc` observer suite, startup wiring or any operational gate. **All gates remain: no source acquisition, provisioning, real approval, A-2/AUTH, SA-2 build or install, service activation, `run_pass_a`, rehearsal, staging or production; `HOST_UNATTESTED` remains.** [Handback](review/rp11-marker-recovery-handback.md).

**Marker publication precursor (2026-11-30; Codex final review complete).** Claude
added the inert, unwired `tools/rp11_marker_publication.py`: under one
non-blocking `flock` it reads the candidate, takes the read-back instant, obtains
the confirmation, judges it and publishes the marker with
`renameat2(RENAME_NOREPLACE)`, with a 30-second observation-to-publication
deadline and a terminal recovery-required state after publication. Path, names,
uid and gid, modes, writer, attestor and confirmer identities and retention are
required inputs. Exercised only with fakes and temporary directories.
**Final Codex disposition: no unresolved implementation or safety finding.**
Source review accepts the protected no-follow directory walk and lock binding;
the candidate read under the exclusive lock; confirmation, judgement and
deadline before the no-replace rename; exact write, metadata and `fsync` of a
private temporary file; directory `fsync` and public read-back; conservative
pre- and post-publication outcomes; removal of the writer's own temporary file
only, with the public marker preserved; and the shared lock contract for future
readers.
Codex's independent runs: writer module **261 passed** in 2.99s; eight focused
modules **2,443 passed** in 10.96s; static, filesystem, A-3, observer containment
and two cleanup scope scans **370 passed** in 2.05s; broader guards **388
passed, 7 expected database skips, 2 already disclosed unrelated failures** in
5.73s. The runs precede this documentation-only update.
**Blockers retained; nothing is wired, published or enforced** (as amended by the 2026-12-01 marker-recovery slice, which supersedes three items of the 2026-11-30 list: the marker-provenance bullet is superseded by revalidation-based handling (the recovery contract fully revalidates the exact candidate and marker under the keeper lock, syncs and rereads, adopts valid state even after interruption or `RecoveryRequired`, and sends invalid, expired or mismatched state to manual recovery, so it does not need to tell a completed marker from a crashed one); keeper-lock ordering is removed because there is now one keeper issue/revocation lock and so no order; and the final-check-to-rename gap is recorded below as an accepted residual, not as a blocker):

* **startup wiring and the ordinary reader are absent, and no reader is wired to
  take the same lock;**
* **the operational manual-recovery procedure, the retry policy and marker
  revocation remain undesigned and open;**
* **policy, storage, writer, retention and identity decisions are open;** and
* **evidence storage and candidate and owner-approval semantics are open.**

**Accepted residual (owner decision 2026-12-01, not a blocker and not an open decision):** a small scheduling window remains between the publisher's final check and the `renameat2(RENAME_NOREPLACE)`. It is not closed technically; it is accepted under the trusted-writer model and stays a documented limitation.

`mount-residual-host-unattested` stays; acceptance is of an inert precursor only
and no gate closes. [Handback §5a](review/rp11-marker-publication-handback.md#5a-codex-final-review).

**Activation marker contract (2026-11-30; Codex final review complete).** Owner
decision: a release may not rest solely on the TM-7 and TM-8 undertakings;
confirmation is a prerequisite to activation. Claude added an inert, unwired
contract: an inactive approval candidate and an activation marker bound to its
exact bytes, the activation and attempt, the pre-issue record, the residual
evidence, the confirmation evidence and the candidate read-back. The trust model
is now `/3`: TM-7 ends at the confirmation observation and publishing the marker
is the activation act. The post-release confirmation is removed and old records
refuse. This supersedes statements below that await that owner decision.
**Nothing is wired or enforced:** startup is unchanged and still accepts a current
record with no marker; `mount-residual-host-unattested` stays; no gate closes.
**Final Codex disposition: no unresolved implementation or safety finding.**
Source review accepts that a separate candidate stays invalid to the unchanged
startup; a missing, malformed or mismatched marker refuses; the marker binds the
exact candidate and read-back, activation and attempt, host and model, pre-issue
and residual evidence and confirmation evidence; model `/3` and old records fail
closed; and `HOST_UNATTESTED` and wiring are unchanged.
Codex's independent runs: seven focused modules **2,182 passed** in 7.34s;
static, filesystem, observer containment, A-3 and issuance contract selection
**457 passed** in 2.72s; two cleanup scope scans **2 passed** in 0.17s;
`git diff --check` clean. Codex reported no broader guard rerun. The runs precede
this documentation-only update.
**Explicit blockers retained:** atomic marker writer and procedure; the
uncontrolled observation-to-publication interval; storage, writer, retention and
authorized identities; semantic candidate review; startup wiring; owner approval
binding; candidate cleanup and retry.
[Handback §6a](review/rp11-activation-marker-handback.md#6a-codex-final-review).

**Host attestation contract (2026-11-30; Codex final re-review complete).** An inert, unwired precursor states the bytes and bindings of two
real-host records about the trust-model record: a pre-issue one, which can only
undertake TM-7 and TM-8, and a post-release confirmation of them. Both compare the
supplied evidence bytes. Codex's final re-review
left no unresolved implementation or safety finding
([handback §5a](review/rp11-host-attestation-contract-handback.md#5a-codex-final-re-review)).
There is no release wiring until the owner decides whether an undertaking may
support publication and how a failed or missing confirmation is handled. It is a
draft: no procedure or attestation exists, no host was
observed, the judgements still refuse and every gate stays as it was. Retention,
location, writer, attestor authority and any per-issue owner approval are
undecided ([handback](review/rp11-host-attestation-contract-handback.md)).

**G9 disposition (2026-11-27).** Codex independently accepted the
C-1 through C-4 classifier corrections for A-6 at implementation commit
`7373fd405c719f63927eac7c2fc9b87a82d6dbb4` (manifest v39), after Claude
remediated G9-R1. The exact commit was published and re-acquired detached
on `oracle-test`. See the [independent acceptance and validation record](review/rp11-g9-md5-independent-acceptance.md).

G6 remains technically complete at `2afca20`. For G9, A-6 is met for the
accepted classifier digest. RP-10 remains open and A1-C is
`not_run (RP-10 unmet)`. G1 remains accepted for review only. G10 requires
the reviewed single-host contract and Peter's written A-2 grant naming the
operator, with A-5 data attestation and the applicable AUTH grants. Pass A
execution remains separately gated.

**Earlier RP-11 position (2026-11-26, G6 technical completion). This superseded every
dated RP-11 statement here that differs, including those saying G6, the final
capture-tool digest or the integrity-pinned SA-2 build review is open.** Facts
supplied with the documentation instruction; not re-observed by the recorder.

* **G6 is technically complete** at implementation commit
  `2afca2098625a3e09b05d3f51918c82ccebeb543`: `tree_sha256`
  `824c973907f9b954651973796bdc37633cb7fa931a1a56cd9aca1e66e62bdaca`,
  `capture_tool_sha256`
  `f831d38c884822cd261b2da2c99da3d4958474d21eee2691b3e5e08028ea5134`.
  Two non-installing reference builds on `oracle-test` were byte-identical; Codex review
  has no blocking finding (G6-R1 remediated).
* **Remaining gates:** G9 (A-6), G10 (A-2/AUTH) and the actual `run_pass_a`. G1 remains
  accepted for review only.
* No install, A-2/AUTH, `run_pass_a`, service action or activation, staging or production
  action occurred or is authorized.

Record: [change log C-RP11-G6-20261126](project-management/change-log.md); figures:
[G6 handback follow-up](review/rp11-g6-preparation-handback.md).

**Earlier RP-11 position (2026-11-25, final v38 validation and publication; superseded
where the current position above differs, including G6). It superseded earlier statements
that the manifest is v37, G7 is unmeasured, source acquisition is absent, Codex review is
pending, or v38 publication, re-acquisition or remote lock validation is pending.**
Facts observed by Codex; not re-observed by the recorder.

* **G7 v38 successor publication, re-acquisition and remote lock validation are
  complete.** The maintainer-authorized push published
  `575218e0410a5c97200fb11c94c8111f5b86e0ce` to `docs/platform-plan` on the canonical
  origin (`ls-remote` matched). `/opt/freedom-blades/rp11-source` on `oracle-test` went
  from clean `b279de1`, via a canonical HTTPS fetch, to clean detached `575218e`
  (`git fsck` clean); the v38 hashes matched.
* The real capture advisory-lock/measurement module, as uid 992 / gid 978 with one
  plan-timeout round: **12 passed** (10.19 s). `run_pass_a` was not called.
* Canonical bot **8448 passed, 280 skipped**; final web **2894 passed, 80 skipped**;
  Foundry Node **171 passed**. The **initial web run failed** (1 failed, 2893 passed);
  an isolated rerun and then a full rerun passed. Disposition and exact figures are in
  the handback.
* **Remaining gates:** G6 (final capture-tool digest and integrity-pinned SA-2 build
  review), G9 (A-6), G10 (A-2/AUTH), and the actual `run_pass_a`. G1 remains accepted
  for review only.
* Services, staging and production remain unauthorized.

Record: [change log C-RP11-V38-VALIDATION-20261125](project-management/change-log.md); figures and disposition:
[plan handback follow-up 10](review/rp11-pass-a-plan-handback.md).

**Historical, superseded by the current position above: G7 real-identity measurement (2026-11-25; as recorded before Codex review and v38 publication).** The unchanged plan ran as `capture` (uid 992) against the acquired clean detached checkout `b279de1` and the selected roots: 12 quiet and 12 loaded 51-step runs, every exit as planned, X-3 succeeded and X-4 valid in all 24. Slowest T-local 0.88 s, T-dry 12.99 s, T-read 2.58 s, so the per-command timeouts stay **44 / 161 / 30 s** (the slower synthetic samples still govern). One loaded finalization took **22.38 s** against a 30 s allowance, so the finalization allowance is now **112 s** and the whole-pass bound **2548 s** (49 steps; 2638 s with corroboration). Manifest **v38**. The change moves covered bytes, so `b279de1` is no longer the tree a pass would be pinned to. `run_pass_a` was not called and nothing operational is authorized. Details: [plan handback follow-up 7](review/rp11-pass-a-plan-handback.md). Next: Codex review. This supersedes the "unmeasured under `capture`" statement below. **Review remediation (same date):** the harness now serializes real-path runs with a `flock` on the capture parent (local focused suites 6727 passed, 20 skipped; v38 unchanged). Codex's `b279de1` run of the four `laboratory.lock` sentinel tests on `oracle-test` (4 failed, each solely on the pre-existing lock file) shows those failures are host-baseline, not regressions. The new lock code has not been transferred to or tested on `oracle-test`; canonical remote validation needs a successor commit, publication and re-acquisition first: see handback follow-up 8.

**Earlier RP-11 position (2026-11-25, G4; superseded where the current position above differs).** On `oracle-test`, under the `root:capture` mode 0770 parent `/var/lib/fb-rp11`, the
unmodified `CaptureRootStore` / `PosixCaptureFilesystem` ran as the capture account
(UID 992, GID 978) for both `/var/lib/fb-rp11/capture-a` and
`/var/lib/fb-rp11/capture-b`. Each leaf started absent; X-1 created it mode 0700, owned
992:978, with the durability path; a duplicate create was refused
(`X-1:create-root` / `object-exists`); cleanup restored it to absent. The parent ended
empty. Exact outputs:

```text
ok root=/var/lib/fb-rp11/capture-a uid=992 gid=978 mode=0700 duplicate=refused cleanup=absent
ok root=/var/lib/fb-rp11/capture-b uid=992 gid=978 mode=0700 duplicate=refused cleanup=absent
```

**Final suite evidence (2026-11-25; supplied with the documentation instruction, not
re-observed by the recorder).** On `oracle-test`: focused reviewer suite 780 passed
(68.20 s, no skips or failures); canonical bot suite 8437 passed, 280 skipped, 6
warnings (2494.81 s, exit 0); canonical web suite 2894 passed, 80 skipped, 1137
warnings (1212.82 s, exit 0); Foundry Node suite 171 passed, 0 failed, 0 skipped
(7689.042305 ms, exit 0). Bot skips are the documented root/toolchain/opt-in
environment gates; web skips are permitted matrix cells asserted by per-route
success cases.

**G4 disposable filesystem acceptance is complete.** It grants no operational
authorization. The successor commit `b279de11978308b60ee9d491b43952cf9f113871` was
published by maintainer-authorized push to `docs/platform-plan` on the canonical origin
(verified by Codex with `ls-remote`, 2026-11-25; not re-observed by the recorder).
Publication does not authorize source acquisition, which still needs its own authorization,
or `run_pass_a`, A-2/AUTH, SA-2, services, staging or production. G7 timings remain unmeasured under
`capture` and at the selected paths. No push, source acquisition, `run_pass_a`,
A-2/AUTH, SA-2, service or production action is authorized by the G4 result. The
dated RP-11 records below are history where they differ from this paragraph.

**Historical: next clean-session trigger (the slice was implemented and reviewed 2026-11-24).** Peter may say **“Start implementation Loop with
Claude, proceed without asking until it's finished.”** That starts the bounded
non-production repository slice in the active handover: re-derive the withdrawn
two-host command model as a finite local-only plan, fix every argv and complete
child environment (G2/G3), encode the `capture` identity policy, measure and
select conservative per-command timeouts plus the whole-pass bound (G7), and
update affected tests, pins and current documentation through the Claude
implementation/Codex review-remediation loop until clear. The entry remains
fail-closed and `run_pass_a` remains uncalled. No source acquisition,
account/path creation, A-2/AUTH grant, SA-2 build/install, service
activation/probe, operational pass or production/staging access is included.

**Historical: RP-11 owner decisions and then-open gates (2026-11-24).** The feasibility topology is single-host
`oracle-test` only, using clean checkout `/opt/freedom-blades/rp11-source` and
capture roots `/var/lib/fb-rp11/capture-a` and
`/var/lib/fb-rp11/capture-b` (scoped-parent redesign of 2026-11-24: the parent
`/var/lib/fb-rp11` is pre-provisioned `root:capture` 0770 (corrected from 0730 so the unmodified capture store can open and fsync it; no open durability finding) and the leaves are created
0700 by non-root `capture` at X-1; the direct `/var/lib` leaves failed filesystem
acceptance); the maintainer publishes the exact commit to the
canonical public remote before separately authorized acquisition. The dedicated
service account is `capture`, a locked non-login system account, non-root, with
no sudo or supplementary groups, and not `ubuntu` or `freedom-executor`; use the
same name on `oracle-test` for fidelity. Peter accepted measured conservative
fixed per-command timeouts with timeout stopping through the reviewed single
finalization path, and provisionally accepted the reviewed capture mechanism,
subject to revision before production. The choices are accepted, but their
technical gates are not complete: G2/G3 redesign, filesystem acceptance,
measured values and whole-pass bound, final tool digest, and integrity-pinned
SA-2 build review remain. No account/path creation, A-2/AUTH grant, source
acquisition, `run_pass_a` call, operational pass, production/staging access,
SA-2 build/install, activation or probe is authorized.

**Historical: G1 re-derivation (2026-11-23; accepted for review, NOT authorized to run).**
Peter approved fully re-deriving and accepting G1 for the current Python 3.14 /
PostgreSQL 18 disposable target. The approved-target constants were rebased from
the repository's canonical disposable-server record (Python 3.14, PostgreSQL
`18/main` with `/etc/postgresql/18/main`, kernel `7.0.0-1015-oracle`; no host was
observed), review-manifest version 33 (aggregate `f8dc8d4a…e596`, 65 covered
sources) was generated by the canonical dry-run generator twice with identical
output, and every pin was re-derived from the actual bytes. **Version 33 is
superseded by version 34 (aggregate `2abad119…24cf`, 2026-11-23, G8
documentation/source-consistency refresh):** only the module docstring of the
covered `pass_a.py` moved, so the manifest, plan and every dependent pin were
regenerated and re-derived again (manifest and plan generated twice to scratch
with byte-identical manifest, plan and stdout; same 65 covered sources, no step,
vector or target fact changed). The pin set was: operational prompt
§4.3, the R5 assignment's pin tables, runner `PINS`, five resources and
`tests/test_r5_runner.py`. The current commands and value layer are accepted for
review only; Codex's independent review passed against manifest v33, with v34
subsequently validated and independently reserialized. **No A-2, no
AUTH-SYNC/AUTH-READ/AUTH-DBREAD grant, no source
acquisition, no operational Pass A, no production or staging access, no SA-2
build or install and no service activation or probe is authorized.** The old
two-host commands are withdrawn and must be re-derived for local execution on
the accepted single-host topology. G2/G3 remain open; G4 filesystem acceptance,
G6/G7 technical evidence, RP-11, A-6 and the clean pinned-tree/owner inputs
remain incomplete.

**Historical: implementation continuation (2026-11-23).** The policy-neutral
Pass A orchestrator (in the entry's build closure, never called) (`tools/phase_5_0_evidence/execution/pass_a.py`,
tests in `tests/test_rp11_pass_a.py`) is implemented and reviewed. Final focused
`oracle-test` evidence: 1323 passed, 2 `RLIMIT` skips; web 2894 passed, 80 skips;
Node 171 passed. The earlier stale-v31 test blocker in the R5 runner tests is cleared by the G1 re-derivation above (focused run: 4957 passed, 16 skipped); the full bot suite was re-run on the final tree (see below). A real Pass A plan and any call of the orchestrator still wait for G2/G3 implementation, G4/G6/G7 technical evidence and A-2; the narrow G8 composition (one uncalled factory in the entry, sentinel amended to allow exactly it) is implemented, and **Codex's independent review of it passed after remediation** (Codex focused run 757 passed; earlier Claude evidence 1091 passed, 2 skipped and 4122 passed). Final exact-tree `oracle-test` validation (2026-11-24) is complete and green: bot 8327 passed, 278 skipped, 0 failures; web 2894 passed, 80 skipped, 0 failures; Foundry Node 171 passed (the initial bot first pass had 5 environment/load failures with isolated green reruns, superseded by that final rerun). Full canonical validation is complete for this slice; it closes no operational or production gate and authorizes no `run_pass_a` call. No production, SA-2 or unit work is authorized; no A-2/AUTH grants, no production/staging, no SA-2 rebuild/install, no operational pass.

**Previous continuation (2026-11-22; helper slice, kept as history).** The active RP-11 slice
uses Claude implementation/remediation and Codex independent review in the
repeat-until-clear loop in §16.4. The latest G11 helper,
`tools/phase_5_0_evidence/execution/start_binding.py`, is implemented and
source-reviewed after one remediation round; it was then pure and unwired, and the
entry then remained inert (superseded 2026-11-23 by the G8 composition above). Its focused helper/entry/artifact tests passed on
`oracle-test` (Python 3.14.4 `venv-web`, root, root-owned basetemp under `/root`):
421 passed, 3 identity-specific skips. The initial `/tmp` basetemp attempt had
272 passed, 2 failures and 150 setup errors because the builder rejected the
unsafe root build parent; the corrected rerun passed and its 3.4 MiB temp tree
was removed. The documented secret-excluding rsync was used at Peter's explicit
request for these tests; no canonical-remote source acquisition occurred. G1
source acquisition remains unauthorized by OP1/A-2. No SA-2 build, systemd or
production operation, or operational Pass A occurred. See the [current status](project-management/status.md),
[active handover](review/Handover%20information), and [G11/G12 handback](review/rp11-g11-g12-implementation-handback.md).

**Production/runtime boundary (gate statuses as of 2026-11-23; historical).** Production runtime belongs on production
Ubuntu. `oracle-test` is solely for proof of concept, feasibility and tests; it
has no ongoing or production role. This direction does not authorize production
installation, activation or real evidence capture. As of 2026-11-23 G1 is
re-derived for the Python 3.14 / PostgreSQL 18 target and accepted for review
only (Codex's independent review passed at the time against manifest v33, since superseded by v34: current-source equality,
focused 4956 passed, 17 skips); it is **not run-authorized**. No A-2 or
AUTH-SYNC/AUTH-READ/AUTH-DBREAD grant is in force. The narrow G8 entry
composition is implemented and its independent Codex review passed after
remediation: `rp11_entry.py` holds one factory, `build_pass_a_session`, which
nothing calls, and the run path still exits 69; `execution/pass_a.py` is
packaged and imported into the protected artifact closure
(`build.ENTRY_SOURCES`) but `run_pass_a` is not called. G2/G3 remain open, and
technical closure of G4/G6/G7 remains incomplete. No source
acquisition, operational pass, production/staging access, SA-2 build/install,
activation or probe is authorized; do not improvise a route.

**Route 3 position at STOP-A (2026-11-18, before the reboot; historical S1 record).** Block F was completed on 2026-11-15
(deployable revision `26757f2ab67eb5be4f576dbc2166db5df8870857`). S1 inert
provisioning ran on production under Peter's written authorization (S1.0 through
S1.4 each rc 0). S2.1 returned rc 0 with `STOP-A verified`; S2.2 returned rc 12,
the status expected before the first post-S1 boot. Nothing of Route 3 is armed:
no supervisor unit or enablement, process, linger, sudoers grant, SA-2 artifact,
state directory, activation or cutover.

**Position after the reboot and S3 (2026-11-18).** The production reboot has
happened (boot `7414d026-f72c-4461-ba00-0cee1c14f275`). **G1 to G6 have passed**
(G1 to G5 read-only in an attended root session; G6 Codex independent review): G2 service health, the 31-sample observation and
the root evaluation of the warning-priority journal (11 benign system entries,
none from the four services or Route 3); G3 block D, block F and S2.1 at rc 0 with
`STOP-A verified`; G4 S2.2 at rc 0; G5 the S2.3 checklist and the account-dependent
checks, every item matching STOP-A. At that point the host was at STOP-A and nothing was
mutated. The temporary `/etc/sudoers.d/x` grant existed during the attended
verification and reached the attending account `foundry` only; it was not an
executor grant and did not reach `freedom-executor`. It was removed after G6 and the
final diff review (Codex root shell; `visudo -c` parsed OK, rc 0; an unprivileged
check confirmed the file absent and `sudo -n true` returned "interactive
authentication required", rc 1), so general passwordless sudo is no longer
available. **G6 passed:** Codex
independently reverified the extracted blocks, reran S2.1 (rc 0, `STOP-A verified`)
and S2.2 (rc 0, `verify: ok`), reproduced the 11 warning-or-higher journal entries,
and matched the targeted live STOP-A facts; no blocking operational finding and no
rollback need. Record: handback §16.1.

**S3 and S4.1 were executed on production.** S3.1-S3.5 each returned rc 0 and reached STOP-B (handback §16.3). On 2026-11-20 Peter explicitly authorized S4 for a bounded window, naming himself as attending operator and escalation contact. S4.1's trusted gate passed; the supervisor started; `verify-ready` returned `ready`, rc 0. Acceptance probes 1 and 4 passed. Probes 2 and 6 are blocked because production has no `rp11-capture-pass-a.service` or valid consume-evidence activation; probe 3 (reboot test) and probe 5 are incomplete. The supervisor is active and ready. The accepted executor OC implementation did not include a production capture-unit installer. Record: handback §16.4. Any production capture-unit deployment is a separate implementation and operational gate; do not represent S4 acceptance as complete.

**RP-11 installer mechanics update (2026-11-21).** A reusable capture-unit installer/verifier/remover has been implemented and tested (165 focused local tests; 9 real-systemd tests on `oracle-test`). No production unit fragment, `ExecStart`, sandbox policy, timeout budget or activation decision is included. The implementation handback is [here](review/rp11-capture-unit-installer-handback.md). Production capture deployment and S4 acceptance remain incomplete.

**RP-11 capture service: implementation direction accepted (2026-11-21).** Peter accepted the [design proposal](review/rp11-capture-service-design-proposal.md)'s direction: retain the static C launcher re-based to Python 3.14, implement the entrypoint, add both to the SA-2 build and add a reviewed fragment, delivered by Claude implementation with a Codex review/remediation loop on non-production hosts. Implementation starts. **Still open and separately gated:** production service identity; a proven timeout/finalization contract (no whole-service runtime bound is claimed); the production fragment; the SA-2 artifact rebuild (changes `ROUTE3_SA2_TREE_SHA256`); production install; activation; and acceptance probes 2, 3, 5 and 6. No production or staging step is authorized.

**RP-11 launcher Python 3.14 rebase (2026-11-21).** Step 1 of the proposal's §4 is implemented: the static C launcher and its contract now exec `/usr/bin/python3.14`, built from a real gated `oracle-test` build, and the review manifest is regenerated (version 32). The launcher slice is complete and **passed Codex independent review with no blocking findings**; handback: [here](review/rp11-launcher-py314-rebase-handback.md). The entrypoint contract source audit is done and the G11/G12 slice (inert `rp11_entry.py` bootstrap, digest-bound closure, `INVOCATION_ID` index/binding schemas) is implemented locally; the full capture service is **not** implemented, and no SA-2 fragment or production step exists or is authorized. Codex's broad suite had 4 environment sentinel failures from the pre-existing `/run/freedom-blades/laboratory.lock` (not removed or changed). Production is untouched and the S4 probe status is unchanged.

 **Entry-contract decisions accepted (2026-11-21).** Peter decided two points of the [Pass A entry contract](review/rp11-pass-a-entry-contract-proposal.md) (G11, G12): (1) systemd `INVOCATION_ID` is **retained as capture provenance**, recorded once per pass in the capture index state chain and the handback binding, **not** in every `CaptureRecord` (schema consequence: `rp11-capture-index/3`, `rp11-capture-binding/2`; record schema unchanged; exact-schema readers, no migration because no real pass exists; tests listed in the contract §3 item 5); (2) the entrypoint **may load tested Python modules under the isolated Python 3.14 launcher**. After inspecting `infra/rp11-h1/build.py`, `infra/rp11-h1/rp11_h1.py` and `python3.14 -I -S` (stdlib-only `sys.path`, no script directory, `PYTHONPATH` ignored), the contract §3a selects the existing SA-2 mechanism: a fixed, root-owned, digest-bound dependency closure in `lib/` beside the entry, named by the entry itself after the root tree check, with no cwd, environment, site or repository lookup. **Scope:** these decisions authorize reversible implementation and testing on `oracle-test` only. They do **not** accept or authorize the DRAFT Pass A operational commands (G1), an operational run, any production or staging mutation, the production service identity, sandbox or timeout, the SA-2 rebuild or install, activation, or S4 probes 2, 3, 5 and 6. **Implemented (2026-11-22); independent Codex review passed (final review of the G11/G12 code and tests, no remaining blocking findings):** G11 `INVOCATION_ID` provenance is in the tree (`rp11-capture-index/3`, `rp11-capture-binding/2`, genesis/advance/final states, binding, X-4; `CaptureRecord` unchanged). G12 is an **inert** bootstrap `infra/rp11-h1/rp11_entry.py` plus a digest-bound `ENTRY_SOURCES` closure in `infra/rp11-h1/build.py` (root-owned tree check before any import, exit 77/64/69; `INVOCATION_ID` read only from the raw `/proc/self/environ`, failing closed when unreadable). See the [G11/G12 handback](../review/rp11-entry-bootstrap-g11-g12-handback.md). **Boundaries unchanged:** no operational Pass A, no safety-sentinel (G8) amendment, no SA-2 production rebuild or install, no production or staging access, no activation. **Final evidence (post-remediation; independent Codex review of the code and final tests passed, no blocking findings; focused runs, not the canonical full suites):** local Python 3.14.4 repository `venv-web`, unprivileged: entry/artifact/H1/install tests **520 passed, 2 skipped** (`RLIMIT_NOFILE` cannot be raised above the hard limit); capture/retention/cleanup **696 passed, 0 skipped**. `oracle-test`, root, Python 3.14.4 `venv-web`, pytest basetemp under protected `/root`: `tests/test_rp11_entry.py tests/test_rp11_entry_artifact.py tests/test_rp11_h1_artifact.py` **354 passed, 3 skipped** (each an expected identity-specific case: root-owned objects accepted, a tree-root-owned case, a non-root marker control). `oracle-test`, unprivileged `ubuntu`, grammar-compatible `/tmp` basetemp: capture/retention/cleanup **696 passed, 0 skipped**. Failed exploratory runs (wrong basetemp or identity) are disclosed and dispositioned in the handback. `rp11_h1.py` source changed, but the installed production SA-2 artifact was **not** changed or rebuilt; any future bundle use needs the separately authorized and reviewed artifact rebuild and digest update. Host activity was `oracle-test` testing only; no production or staging action. G1–G10 stay open.

**G1 candidate-command review (2026-11-22): NOT ACCEPTED.** Codex reviewed the
[draft operational evidence prompt](review/phase-5-0-p5-r5-operational-evidence-authorization-prompt.md);
Claude corrected its documentation and Codex reviewed the remediation. G1 has
not passed. The draft's repository host is the production Ubuntu server, so
its local A0 tests, capture-root creation and `rsync`/`ssh` activity cannot run
under the current boundary. No commands were run or authorized by this review.
Reconsider G1 only after a maintainer-approved execution/capture topology and
source-delivery method are documented; the stale harness pins and review
manifest are re-pinned for Python 3.14, PostgreSQL 18 and current kernel facts;
and RP-11, C-11, the child environment, independent A-6, clean pinned-tree and
owner-input blockers are resolved. This review grants no AUTH-SYNC, AUTH-READ,
AUTH-DBREAD or A-2 authority. Full disposition:
[entry-contract proposal §0a](review/rp11-pass-a-entry-contract-proposal.md).

**Update 2026-11-22 (proposal only):** the recommended single-host `oracle-test` topology is now documented as an **unaccepted proposal** in [entry-contract proposal §0b](review/rp11-pass-a-entry-contract-proposal.md#0b-g4-topology-proposal--single-host-oracle-test-2026-11-22); it was reviewed by Codex on 2026-11-22 with no blocking documentation finding, but it is not accepted by Peter and not authorized. Acceptance and re-derivation remain open: its acceptance, the checkout and capture-root path values, source-publication/acquisition authorization (exact-source acquisition from the canonical GitHub remote is **not** authorized by OP1 or A-2; it is a separately controlled pre-pass action), re-derivation of the sync row, C-11, the child environment and the AUTH rows, and G1 itself. G1 stayed NOT ACCEPTED then (historical; accepted for review only since 2026-11-23); no A-2; AUTH-SYNC, AUTH-READ and AUTH-DBREAD remain ungranted; nothing runs on production.

**Owner clarification 2026-11-22 (runtime host; scope only):** Peter clarified that production runtime must run on the production Ubuntu server; `oracle-test` is proof-of-concept, feasibility passes and testing only and has **no ongoing or production role**. The eventual production RP-11 capture runtime therefore belongs on production Ubuntu, but this clarifies scope only: production installation, access, activation and any real pass remain **unauthorized and separately gated** (identity, sandbox, timeout, SA-2 build, installation, activation and real-run gates all open). The §0b topology applies to the disposable feasibility exercise only and cannot decide or move a production runtime onto `oracle-test` ([entry-contract proposal §0b](review/rp11-pass-a-entry-contract-proposal.md#0b-g4-topology-proposal--single-host-oracle-test-2026-11-22)). G1 stayed NOT ACCEPTED then (historical; accepted for review only since 2026-11-23); no A-2; AUTH-SYNC, AUTH-READ and AUTH-DBREAD remain ungranted; the source-acquisition authorization boundary is unchanged (exact-source acquisition is not authorized by OP1 or A-2).

**Live records.**
[Active handover](review/Handover%20information) ·
[Status](project-management/status.md) ·
[Active delivery plan](project-management/active-delivery-plan.md) ·
[Reboot and continuation runbook](operations/production-reboot-and-route-3-continuation-runbook.md) ·
[Provisioning runbook](operations/executor-supervisor-provisioning-runbook.md) ·
[Route 3 handback](review/route-3-production-readiness-handback.md) ·
[Disposable test server](operations/disposable-test-server.md) ·
[Historical review index](review/README.md).
