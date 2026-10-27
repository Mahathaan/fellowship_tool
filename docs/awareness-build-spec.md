# Build Spec — Awareness / LLP Module (Milestone 1 demo)

Read CLAUDE.md and docs/architecture.pdf (Layer 1) before starting. Build the full Awareness module, backend + Frappe desk UI, using the project skills (caveman, frappe, backend). No React, no PWA, no offline — Frappe built-in forms only. Target: a working, demoable Layer 1 for a client call.

Work in the order below. After each numbered step, run `bench --site samvidhaan.localhost migrate` and confirm no errors before continuing.

## Hard rules (from CLAUDE.md — do not violate)

- Any phone/contact number field = **Data** type, never Phone.
- Any timestamp = **Datetime**, never Date.
- Fellows can add/edit but **NEVER delete** — enforce in permissions, server-side.
- State scoping: a Fellow sees only their own records; a State Manager sees only their state.
- No hardcoded English in labels that users see — they must be translatable (standard Frappe labels are, so just use clean labels).
- Do not invent fields not listed here. If something is ambiguous, add a comment and pick the simplest option.

## Step 1 — Partner Organisation (master DocType)

Fields:
- `organisation_name` — Data, reqd
- `organisation_type` — Select: NGO, CBO, School, College, Government, Other — reqd
- `state` — Data, reqd
- `district` — Data
- `contact_person` — Data
- `contact_number` — **Data** (NOT Phone)

Naming: by `organisation_name`. Ship the Select options as-is (no separate fixture needed).

## Step 2 — LLP Session (main DocType)

Use exactly these fields, grouped with Section Breaks in this order.

**Engagement**
- `kind_of_engagement` — Select: Awareness Session, Legal Literacy Programme, Workshop, Community Meeting, Other — reqd
- `session_name` — Data, reqd
- `session_date` — **Datetime**, reqd

**Partner Organisation**
- `partner_organisation` — Link to Partner Organisation
- (pull type/state via fetch_from where useful, read-only)

**Session Details**
- `fellow` — Link to User, reqd (the fellow conducting)
- `kind_of_work` — Select: Legal Awareness, Rights Education, Scheme Awareness, Documentation Help, Other
- `number_of_attendees` — Int
- `participant_profile` — Small Text (who attended — women, students, workers, etc.)
- `state` — Data, reqd (for permission scoping)
- `district` — Data

**Fellow Inputs**
- `challenges_identified` — Text (challenges / systemic problems identified)

**Success of Programme**
- `active_participation` — Select: Yes, No, Partly
- `participants_asked_questions` — Check
- `requested_another_session` — Check
- `proof_photo` — Attach Image (GIS photo / proof of session)

**Participant Survey**
- `participant_survey` — Attach (doc/video/audio, offline-filled then uploaded)

**Further Support**
- `participants_seeking_support` — Check ("any participants seeking further support?")
- `support_notes` — Small Text (who / which layer they should move to — free text for now; the structured Potential Client record comes in a later milestone)

**Status**
- `status` — Select: Planned, Conducted, Reported — default Planned

Naming: format `LLP-{YYYY}-{#####}` (autoincrement series).

## Step 3 — Permissions

Create/confirm two roles: **Samvidhaan Fellow**, **State Manager**.

- Samvidhaan Fellow: read, write, create on both DocTypes. **delete = 0.** Add a permission query so a Fellow sees only rows where `fellow == current user`.
- State Manager: read, write, create, and delete = 0 as well (only Central Team IT deletes, per architecture). Permission query: sees only rows where `state ==` the manager's state. Store the manager's state on their User record (custom field `assigned_state`) and match against it.
- Administrator/System Manager: full (default).

Enforce via a `permission_query_conditions` hook in hooks.py plus `has_permission` where needed. Server-side, not just UI-hidden.

## Step 4 — Demo dashboard

Create a simple Frappe **Dashboard** (or a Workspace) called "Awareness" showing:
- Number cards: total sessions, total attendees, sessions this month
- A bar chart: sessions by state
- A bar chart: sessions by kind_of_work
- A shortcut/list view of recent LLP Sessions

Use Frappe's built-in Dashboard Chart + Number Card DocTypes so it's native and needs no frontend code.

Design note: keep it clean and minimal. A tidy row of number cards, two charts, generous spacing. No chart soup, no decorative noise. Use concise human labels on the form (e.g. "How many attended?" rather than "Number Of Attendees") and group fields into calm, well-labelled sections. List view shows: session name, fellow, state, date, and status as a coloured indicator.

## Step 5 — Seed demo data

Create a script (a bench-executable function, e.g. `fellowship_tool.nyaaya_fellowship.demo.seed_awareness`) that inserts:
- 3 Partner Organisations across 2 states (Karnataka, Bihar)
- 2 demo Fellow users (one per state) with `assigned_state` set, and a State Manager for each
- 8–10 LLP Sessions spread across the two states, varied kinds of work, varied attendee counts, a couple flagged `participants_seeking_support`, mixed statuses, over the last ~6 weeks so the "this month" and charts look alive

Make the seed idempotent (safe to run twice — check-exists before insert). Do NOT attach real photos; leave `proof_photo` empty or use a tiny placeholder.

## After the build

Print a short summary: what was created, how to run the seed (`bench --site samvidhaan.localhost execute fellowship_tool.nyaaya_fellowship.demo.seed_awareness`), and the URL to view the Awareness dashboard. List anything you were unsure about as open questions rather than guessing.