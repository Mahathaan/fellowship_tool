# Build Spec — Milestone 1 Feedback Changes

Read CLAUDE.md, docs/architecture.pdf, docs/PM_Tool_Feedback.md, and docs/BUILD_LOG.md before starting. Use all project skills (frontend, frappe, backend, caveman). Work through the sections in order — do NOT jump ahead. After each section, run `bench --site samvidhaan.localhost migrate` and confirm no errors before continuing.

Hard rules (from CLAUDE.md — do not violate):
- Any phone/number = Data, never Phone
- Any date-with-time = Datetime, plain dates = Date
- Fellows can create/edit but NEVER delete
- No hardcoded English in user-facing strings — everything through the translation helper
- Server-side permissions, not just UI-hidden
- No invented fields beyond what's listed

Update `BUILD_LOG.md` after each section with Built / Blocked / Assumptions.

---

## Section 1 — Client DocType (the spine)

The single most important change. Every subsequent section depends on this.

Create a new DocType **Client** in module `nyaaya_fellowship`.

Fields:
- `client_name` — Data, reqd
- `contact_number` — Data (NOT Phone)
- `age` — Int
- `gender` — Select: Female, Male, Other, Prefer not to say
- `religion` — Data
- `social_category` — Select: General, OBC, SC, ST, EWS, Not disclosed
- `literacy_level` — Select: Illiterate, Primary, Secondary, Higher secondary, Graduate, Postgraduate, Not disclosed
- `occupation` — Data
- `disability` — Check
- `disability_notes` — Small Text, depends_on `disability`
- `state` — Link to State, reqd (for scoping)
- `district` — Link to District
- `location_notes` — Small Text (village, block, landmark)
- `how_they_reached_us` — Select: Awareness Session, Partner Referral, Walk-in, Phone, Online, Other
- `first_fellow` — Link to User, reqd (the fellow who first met them)
- `current_layer` — Select: Awareness, Counselling, Pre-Litigation, Litigation, Closed — default Awareness
- `status_notes` — Small Text
- `created_from_awareness` — Link to LLP Session (nullable — set when a fellow flags a participant for follow-up)

Naming: `CLI-{YYYY}-{#####}`.

Permissions: same pattern as LLP Session. Fellow sees clients they created (`first_fellow == current user`), State Manager sees clients in their state, Coordinator sees clients created by their fellows, Central sees national.

**Link the four existing DocTypes to Client:**

- **Client Counselling** — add `client` field, Link to Client, reqd. Auto-fetch client demographics for display (do NOT duplicate the fields on Counselling — read them via fetch_from where they need to display).
- **Pre-Litigation Support** — add `client` field, Link to Client, reqd.
- **New Client Onboarding** — add `client` field, Link to Client, reqd.
- **LLP Session** — no client link (sessions are group events, not per-client). But update the "participants seeking further support" flag: when a fellow flags a session, they should be able to add multiple Client records inline — a child table `flagged_participants` on LLP Session, each row linking to a new/existing Client with a `target_layer` Select (Counselling / Pre-Litigation / Litigation / Legal Aid).

When a client is created from an awareness session, set `created_from_awareness` on the Client and set `current_layer` = the target_layer chosen.

Migration: existing seeded Counselling/Pre-Lit/Onboarding records need Client records generated from their embedded demographic fields. Do this in the migration — for each existing record, create a Client with matching demographics, link it, then optionally clean up the duplicate demographic fields on the child records (keep them for now, mark as deprecated in comments).

---

## Section 2 — Record Comment DocType + validation comment thread

Nyaaya wants a comment thread on every record so coordinators and fellows can discuss during validation.

Create DocType **Record Comment**:

Fields:
- `parent_doctype` — Link to DocType, reqd
- `parent_name` — Data, reqd
- `author` — Link to User, reqd (default: session.user)
- `comment_text` — Small Text, reqd
- `posted_at` — Datetime, reqd (default: now)
- `parent_comment` — Link to Record Comment (for threaded replies, nullable)
- `read_by_fellow` — Check
- `read_by_coordinator` — Check

Naming: `CMT-{#####}`.

Permissions:
- Any user who has permission on the parent record can read/create comments on it (use `has_permission` hook that checks parent record's permission)
- Comments cannot be edited or deleted by anyone except IT Admin
- Coordinator, State Manager, and Central can comment on any record in their scope
- Fellow can comment on their own records (to reply to coordinator comments)

Backend endpoint:
- `pwa.add_comment(parent_doctype, parent_name, comment_text, parent_comment=None)` — creates a Record Comment, returns it
- `pwa.get_comments(parent_doctype, parent_name)` — returns comment thread for a record, ordered by posted_at

Frontend — add a comments panel at the bottom of every record's detail view (LLP Session, Counselling, Pre-Lit, Onboarding):
- Shows the thread with author name, timestamp, comment text
- Threaded replies indented one level (no deeper nesting for now)
- Text input + Post button
- Live-refresh after posting

Read receipts: mark `read_by_fellow` true when the fellow opens the record; `read_by_coordinator` true when the coordinator opens it. Use these to badge unread comments on the record list.

---

## Section 3 — Session planning (Awareness scheduled + conducted)

Currently LLP Sessions are recorded after they happen. Fellows need to plan sessions ahead too.

Changes to LLP Session:
- Add `scheduled_date` — Datetime (nullable) — when the session is planned
- The existing `session_date` becomes the actual date when it was conducted
- `status` already exists (Planned / Conducted / Reported) — enforce workflow: Planned records don't need attendees/photos yet; Conducted records do. Add conditional required fields based on status.

Frontend:
- Add a "Plan a session" flow separate from "Record a session" — it takes minimum fields (date, venue, topic, expected attendees) and creates a Planned status record
- The fellow can later open the planned record and fill in the actuals, moving status to Conducted → Reported
- Planned sessions appear on the fellow's home under "Upcoming"
- Planned sessions appear on the coordinator's home too

---

## Section 4 — Fellow's in-app calendar view

Build a calendar screen for fellows. No Google sync — internal only.

New route `/calendar` on the fellow's PWA. Bottom-tab entry between Records and Reports.

The calendar reads from:
- Planned LLP Sessions (`scheduled_date`)
- Upcoming hearings from Onboarding records (`next_hearing_date`)
- Follow-ups due from Counselling / Pre-Litigation (add a `follow_up_date` field on both if it doesn't exist, Date, nullable)

Month view with tap-to-see-day. Week view toggle. Today highlighted. Each event colour-coded by type: sessions green, hearings amber, follow-ups blue.

Tap an event → opens the record. Nothing complicated.

Coordinators, State Managers, and Central see the same calendar but scoped wider (Coordinator sees her fellows' events; State Manager sees state; Central sees national).

---

## Section 5 — Per-coordinator Google Calendar (opt-in)

Coordinators can optionally connect their personal Google Calendar so their fellows' hearings and sessions appear in their normal Google view.

**Not** for fellows. **Not** for Nyaaya's central calendar (remove the site_config-based `google_calendar_id` central sync from Section 4 of the original build — replace with per-user).

Backend:
- Store per-user Google OAuth tokens: create a **User Google Calendar Connection** DocType with `user` (Link to User), `google_calendar_id` (Data), `oauth_refresh_token` (Password field, encrypted), `connected_at` (Datetime)
- OAuth flow endpoint: `pwa.connect_google_calendar` initiates OAuth, callback stores the token
- Sync hook: when a hearing or session is saved, look up the coordinator(s) supervising the fellow. For each coordinator with a connected calendar, push an event to their calendar.

Frontend:
- Add a "Google Calendar" section to Profile
- If not connected: shows "Connect Google Calendar" button → triggers OAuth
- If connected: shows connected email + "Disconnect" button
- Only shown for Coordinator, State Manager, and Central roles (not Fellow)

The Cloudflare Tunnel URL should be used as the OAuth redirect URI (not `.localhost` — Google rejects it, as we already discovered).

Also: State Managers get the same button and flow — same behaviour as coordinators but scoped to their state.

---

## Section 6 — Partner Organisation master

Currently `partner_organisation` is free text on LLP Session (and possibly others). Convert to a proper master.

The DocType may already exist from earlier work — check and use it. If not, create:

**Partner Organisation** — fields: `organisation_name` (Data, reqd), `organisation_type` (Select: NGO, CBO, School, College, Government, Legal Aid Clinic, Other), `state` (Link to State), `district` (Link to District), `contact_person` (Data), `contact_number` (Data — NOT Phone), `focus_area` (Small Text). Naming by `organisation_name`.

Update forms to use it:
- LLP Session — `partner_organisation` becomes Link to Partner Organisation
- Client Counselling — `partner_organisation` becomes Link to Partner Organisation

Migration: for each existing record with a free-text partner_organisation value, create a Partner Organisation record if not exists, then convert the value to the link.

Seed 5–6 real-looking Partner Organisations across the three states so the dropdown isn't empty.

---

## Section 7 — UI polish

Focused frontend pass. Only touch what's listed.

**Fellow home** — add an "Upcoming" section above "Recent Work":
- Planned sessions in the next 7 days
- Hearings in the next 7 days (from Onboarding records where they are the fellow)
- Follow-ups due in the next 7 days

**Coordinator home** — validation queue must be the top section, not below other cards. Show oldest first. Each row: record type, fellow name, date submitted, "days waiting" count.

**State Manager home** — add a "Systemic Issues Log" card that opens the full log view. Filterable by state, category, month.

**Records lists** — add filters: fellow (dropdown), date range, status. Search box at top for text search across record identifiers.

**Empty states** — audit every list/table. Replace generic "No data" text with human phrases: "No sessions yet", "No clients flagged for follow-up", "No hearings this week". Use the translation helper so these are translatable.

**Alerts tab** — add a fifth bottom-tab entry called "Alerts". Shows unread comments (from Section 2), items awaiting the user's validation (for coordinators/managers), and any hearings in the next 24 hours. Badge the tab with unread count.

---

## After all sections

Verify end-to-end:
1. Log in as Asha (fellow). Flag a participant on a new Awareness session → confirm a Client record is created and linked.
2. Log in as Priya (coordinator). Comment on Asha's session. Log back in as Asha — see the comment badge, reply.
3. Plan a session for next week as Asha. Confirm it appears on her home under Upcoming and on Priya's calendar.
4. As Priya, go to Profile → Connect Google Calendar → complete OAuth → confirm connection stored. Save a hearing on an Onboarding record where Priya supervises the fellow — confirm event appears in Priya's Google Calendar.
5. As Meera (state manager), open the systemic issues log. Filter by category. Confirm data flows through.

Print final summary. List anything you were unsure about as open questions in BUILD_LOG.md rather than guessing.
