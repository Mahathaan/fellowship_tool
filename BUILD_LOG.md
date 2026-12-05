# BUILD_LOG — React PWA, Milestones 1 + 2

App lives at **http://samvidhaan.localhost:8000/fellowship**. Rebuild with `cd frontend && yarn build` (outputs to `fellowship_tool/public/frontend` + `www/fellowship.html`). Demo logins: `asha.fellow@` / `ravi.fellow@` / `priya.coordinator@` / `meera.manager@` / `sunil.manager@` / `nidhi.central@example.com`, password `nyaaya@Demo1` (dev only, set by the seed).

## Backend

| Item | Status | Note |
|---|---|---|
| Pre Litigation Support DocType | **Built** | PLS-{YYYY}-{#####}; fellow/state scoping, no-delete, migrate clean |
| eCourts fields on Onboarding | **Built** | cnr_number, court/case/filing/stage/next-hearing/petitioner/respondent — all manually editable |
| `validation_status` on all 4 DocTypes | **Built + Assumption** | Pending/Validated; powers the SM/Coordinator validation queue — no spec field list existed for validation |
| Coordinator role + `assigned_coordinator` on User | **Built** | Role created in setup.py; permission query scopes to `fellow in (users assigned to me)` — verified: Priya sees exactly her two fellows |
| Central Team / Central Team IT roles | **Built** | Central = national read-only; IT = unrestricted (delete allowed) |
| `pwa.bootstrap` / `pwa.dashboard` / `pwa.report` endpoints | **Built** | One round-trip per screen; all counts go through `frappe.get_list` so row-level scoping applies automatically |
| eCourts `fetch_ecourts_case` | **Built, live** | Bearer token from `ecourts_api_token` in site_config. Response mapping rewritten 2026-08-27 against the real schema (see the eCourts section below) and covered by `test_pwa.py`; 404 / other-error / unreadable-payload each get their own honest message |
| Google Calendar sync | **Built (skeleton live)** | `on_update` hook upserts an Event per hearing date (verified: 2 Events created by seed); sets `sync_with_google_calendar` when a Google Calendar record matching site_config `google_calendar_id` exists — OAuth itself uses Frappe's built-in Google Settings, not yet authorised |
| Demo seed extended | **Built** | Coordinator, Central user, 3 pre-litigation rows, hearing dates + CNRs, idempotent, sets demo passwords |

## Frontend (Vite + React + TS + Tailwind + Zustand + react-i18next + Workbox)

| Screen / feature | Status | Note |
|---|---|---|
| Login (username/password → `/api/method/login`) | **Built** | OTP untouched per instruction; full reload after login so the page re-renders with the session CSRF token |
| Role loader → per-role landing | **Built** | `bootstrap` picks highest app role |
| Bottom-tab shell (Home, Records, Add, Reports, Profile) | **Built** | No Alerts tab — notifications module is Milestone 4; missing feature = missing button |
| Fellow dashboard | **Built** | Greeting, 4 quick-add cards, month stats, upcoming hearings, recent work |
| Coordinator dashboard | **Built** | Hearings grouped by date, pending-validation queue, fellows' recent records |
| State Manager dashboard | **Built** | State stats, validation queue (Mark validated verified end-to-end), hearings, recent |
| Central Team dashboard | **Built** | National number cards + sessions/attendees by-state bar charts (dependency-free divs) |
| IT/Admin dashboard | **Built** | Backend ping, national stats, shortcuts into the Frappe desk for user/role management (not rebuilt in the PWA) |
| Awareness multi-step form (4 steps) | **Built** | Exact LLP Session fields; progress dots, back/next, per-step required validation, depends-on fields, 3 attachments uploaded after insert |
| Client Counselling form (2 steps) | **Built** | Exact DocType fields |
| Client Onboarding form (3 steps) + eCourts | **Built** | CNR + "Fetch case" auto-fills; manual fields always editable underneath; graceful errors |
| Pre-Litigation form (3 steps) | **Built** | Includes attachment step |
| Fellow field default + read-only for Fellow role | **Built** | Server also forces state from the fellow |
| Records list (per-doctype tabs) + detail view | **Built** | All data live from `/api/resource`; scoping server-side; empty states everywhere, zero mocked arrays |
| Reports tab (4 reports) | **Built** | Engagement by state, follow-up conversion, systemic issues log, hearing schedule |
| i18n English + Hindi from the login screen | **Built** | English strings are the keys (Frappe `_()` convention); full Hindi catalogue incl. field labels and select options |
| PWA install (manifest + Workbox SW) | **Built + Assumption** | SW served via `pwa.service_worker` with `Service-Worker-Allowed: /fellowship` (an assets-scoped worker can't control the app); solid-teal placeholder icons — final logo needs Nyaaya's approval per brand guidelines |
| Offline banner + NetworkFirst shell caching | **Built** | Honest state only; full offline queue/sync is explicitly out of scope this milestone |
| Nyaaya palette | **Built** | Reused the teal token set already pulled from nyaaya.org for the /awareness screen (page #f2f7f6, ink #212e31, teal #1c806f, layer ramp → #37bdcc) — consistency with the approved M1 screen over the prompt's "olive" description |

## Location masters — State and District (2026-08-25)

State and district stopped being free text. Two master DocTypes now back them, and the PWA
picks from those instead of accepting typed input.

| Item | Status | Note |
|---|---|---|
| `State` DocType | **Built** | One field, `state_name` (Data, reqd, unique). Named by `state_name`, so a State's name *is* its name — that is what keeps the permission query a plain string match |
| `District` DocType | **Built** | `district_name` (Data, reqd) + `state` (Link → State, reqd). Named `format:{state}-{district_name}`, so duplicates inside a state are rejected by the naming itself — no extra validation |
| Master permissions | **Built** | Read/report for all five app roles (the PWA reads them over `/api/resource`); write/delete for System Manager and Central Team IT only |
| Seed | **Built** | `setup.seed_location_masters`, idempotent, on `after_migrate` + `after_install`. Karnataka: Bengaluru Urban, Mysuru, Belagavi, Kalaburagi · Bihar: Patna, Gaya, Muzaffarpur, Sitamarhi · Maharashtra: Mumbai, Pune, Nagpur |
| `state` → Link on all four layer DocTypes | **Built** | LLP Session, Client Counselling, New Client Onboarding, Pre Litigation Support |
| `district` → Link on the other three; `district_block_location` → Link on Onboarding | **Built** | Onboarding's field keeps its fieldname, relabelled "District" |
| **Duplicate district removed** | **Built** | Onboarding rendered *and stored* both `district_block_location` and `district`. The `district` field is gone from the DocType and from the PWA form; `district_block_location` is the one district field. The other three forms had no duplication — one `district` each, matching their DocTypes |
| Permission scoping | **Unchanged, verified** | `_state_condition` still compares `` `tabX`.`state` `` to `User.assigned_state`. Because State is named by `state_name`, the link column holds the state's name and the comparison needs no join. Comment added in `permissions.py` so the next reader knows it is by construction, not by luck |
| PWA state/district dropdowns | **Built** | New `link` field type in `forms/defs.ts`; `Field.tsx` loads options from `/api/resource/{doctype}`. District filters on the chosen state — until a state is picked the district select is disabled and reads "Choose a state first". Changing the state clears the district. State defaults to the session's state and is locked for Fellows (unless their account has no state, in which case they must pick one, or the record saves invisible to their manager) |
| Load failure | **Honest** | A failed options fetch shows "Could not load the list…" under the field rather than an empty dropdown |
| Hindi strings | **Built** | Both new strings translated; the now-unused "District / block / location" key removed |

### Migration of existing records

`setup._migrate_location_values` rewrites free-text values into link names on every migrate,
idempotently. Resolution order: exact link name → district name within the record's state →
district name appearing as a substring (Onboarding held things like "Kittur block, Belagavi").

**All 25 existing records migrated cleanly. Nothing was orphaned, nothing was blanked.**

| DocType | Rows | Result |
|---|---|---|
| LLP Session | 10 | Karnataka-Belagavi, Karnataka-Kalaburagi, Bihar-Muzaffarpur, Bihar-Sitamarhi |
| Client Counselling | 6 | Karnataka-Belagavi, Bihar-Muzaffarpur, Bihar-Sitamarhi |
| New Client Onboarding | 6 | Same three, resolved from "…block, <district>" free text |
| Pre Litigation Support | 3 | Same three |
| Users with `assigned_state` | 5 | All five match a State record |

Kalaburagi and Sitamarhi are **not** in the three-per-state list the brief named — they were
added to the seed because the existing data uses them. Seeding them was the alternative to
flagging six records as unmappable, and keeping the data intact won. Anything that still fails
to resolve is left in place and printed as `[fellowship_tool] unmapped location: …` during
migrate, never silently emptied.

### Known gaps

- **`User.assigned_state` stays Data.** Frappe refuses a Data → Link fieldtype change on an existing Custom Field, and dropping/recreating it would drop the column with the live values in it. `_flag_unmapped_user_states` reports any value that stops matching a State instead. Making it a real Link needs a deliberate patch (copy values out, recreate the field, copy back).
- **Partner Organisation still has free-text `state`/`district`.** Out of the four DocTypes named in this change. Its state-scoped permission query is unaffected (same string comparison), but it should get the same treatment.
- **Onboarding no longer captures block/locality.** `district_block_location` used to hold "Kittur block, Belagavi"; as a Link it holds only the district. If block-level detail matters to the client, that needs its own field — flag it.
- **`demo.seed_awareness` de-duplicates on (fellow, date) where date is relative to the run date**, so running it on a later day inserts a second copy of every dated row. Pre-existing, unrelated to this change, but it bites anyone who reseeds.

## eCourts "Fetch case" fixed — real response schema (2026-08-27)

**Reported:** a real CNR returns "No details came back. Enter the case manually", while the
provider's dashboard shows the request succeeding with data in it.

**Cause.** Not a connection or credit problem — the API was answering `200` with the full case
every time. The mapping was written from guesswork against an undocumented API (flagged as
Assumption 3 at the time) and got the shape wrong twice over:

1. **Wrong level.** The case sits at `data.courtCaseData`. The old code tried `data.case`, then `data.data`, and settled on the wrapper — an object holding `courtCaseData`, `entityInfo`, `descriptions`. Every field lookup missed.
2. **Wrong key names.** The API is camelCase (`courtName`, `filingDate`, `nextHearingDate`, `registrationNumber`); the guesses were snake_case (`court_name`, `filing_date`). Parties are **lists** (`petitioners`, `respondents`), not strings.

Both misses returned `""`, so all seven fields came back blank — and blank is what the UI
reports as "no details", which reads to a fellow as "this case does not exist".

**Fixed** in `pwa.map_ecourts_case`, written against the live response rather than guessed:

| Field | Source | Note |
|---|---|---|
| `court_name` | `descriptions.enumLookup.courtCode[cnrCourtCode]`, else `courtName` | The lookup gives the full "Judicial Magistrate & Civil Judge Court, Challakere, Chitradurga, Karnataka"; `courtName` alone is the terse "PRL.CIVIL JUDGE AND JMFC, CHALLAKERE". Keyed by `cnrCourtCode` — `courtCode` is a *different*, numeric field, an easy trap |
| `case_number` | `registrationNumber` → `filingNumber` → `caseNumber` | "179/2026", the number the court and client use; `caseNumber` is the internal long form "201900001792026" |
| `date_of_filing` | `filingDate` | |
| `case_stage` | `purpose`, else labelled `caseStatus` | `purpose` is the specific stage ("ORDERS", "EVIDENCE"); caseStatus is the coarser Pending/Disposed |
| `next_hearing_date` | `nextHearingDate`, else `entityInfo.nextDateOfHearing` | Trimmed to 10 chars — the fallback is an ISO timestamp and the field is Date |
| `petitioner` / `respondent` | `petitioners` / `respondents` lists, joined | |

**Also fixed: the error messages lied.** `raise_for_status()` turned every HTTP failure into
"Could not reach eCourts", so a mistyped digit (the API returns a clean `404`
`CASE_NOT_FOUND`) sent the fellow looking at their signal instead of their typing. Now: `404`
→ "No case found for CNR X. Check the number, or enter the case manually"; other statuses →
the status code; a genuinely unreadable payload → "eCourts replied in an unexpected format"
rather than seven silent blanks.

**Dropped `raw` from the response.** It existed as insurance against the shape being wrong, the
frontend discarded it, and it shipped the full payload — including party names — to the
browser on every fetch. The shape is known now and an unreadable one raises instead.

**Not carried over:** the API also returns hearing history, interim orders, judgments,
advocates, FIR details, disposal type and case-duration stats. The DocType has no fields for
any of it and this build invents none — worth asking Nyaaya which of it they want stored.

Regression test: `nyaaya_fellowship/test_pwa.py`, 5 tests, built from the real payload with the
party names replaced by placeholders (real case data about real people does not go in the
repo). One test asserts the original bug specifically: an unreadable payload must raise, not
return blanks.

**Note on ONB-2026-00011** (the record from the reported attempt): its court fields were typed
by hand and are correct; nothing was backfilled. Re-fetching the CNR now fills all seven.

## Blocked / deferred

| Item | Why |
|---|---|
| Google OAuth authorisation | Needs client's Google credentials in Google Settings + `google_calendar_id` in site_config; Events already flow and will sync the moment creds land |
| ~~eCourts live fetch~~ | **Live as of 2026-08-27** — token is in site_config, verified against a real Karnataka CNR end to end |
| WhatsApp OTP login | Untouched per instruction (Meta #402 billing block); password login in its place |
| PWA icons / logo | Placeholder solid teal — brand guidelines require Nyaaya approval before final logo usage |

## Assumptions (also marked in code)

1. **Pre-Litigation fields invented from the architecture summary** (`pre_litigation_support.py`) — the Layer 3 page in Architecture.pdf is blank; fields = request, client, approval status, action taken, outcome, documents. Confirm with client.
2. **`validation_status` (Pending/Validated)** added to all four DocTypes to power the validation queues the brief asks for.
3. ~~**eCourts response mapping is best-effort**~~ — **resolved 2026-08-27.** The guessed mapping was wrong and returned blank fields for every real case; `pwa.map_ecourts_case` is now written against the live response and covered by `test_pwa.py`. The assumption that remains is which *extra* data (hearings, orders, advocates) Nyaaya wants stored.
4. **Coordinator = read + write (validate), no create/delete** — role isn't in the original architecture hierarchy.
5. **Central Team = national read-only** per architecture page 2 ("view the dashboard").

## Verified end-to-end (curl, real site)

Login → CSRF → insert LLP Session as fellow (state auto-filled, validation Pending) · fellow sees only own records · coordinator sees exactly her 2 fellows · manager sees only Karnataka · fellow DELETE → 403 · coordinator "Mark validated" → Validated · reports return scoped data · 2 hearing Events created by the calendar hook · app shell, assets, manifest and SW all serve 200.

**Location masters (2026-08-25):** two clean `bench migrate` runs, the second a no-op (idempotent seed, no unmapped rows) · as Asha (Fellow) `/api/resource/State` returns 3 and `/api/resource/District?filters=[["state","=","Karnataka"]]` returns 4 · insert with `district: "Karnataka-Belagavi"` succeeds, insert with `district: "Belagavi"` is rejected server-side with `LinkValidationError: Could not find District: Belagavi` · as Meera (Karnataka manager) the LLP Session list is 7 rows, all Karnataka, districts `Karnataka-*` only · `demo.seed_awareness` re-runs with the new link values and passes link validation · `tsc --noEmit` clean, `yarn build` 279.85 kB (86.88 kB gzipped) · `test_district` 2 tests OK, `test_client_counselling` 3 tests OK (scoping unbroken by the Link conversion).

## Real data imported (2026-09-03)

Nyaaya's Karnataka reporting-form exports replaced the invented demo data.

- `roster.py` — the 26-fellow roster plus the Karnataka state manager, the two Bihar managers and one coordinator, with every spelling of each name that appears in the forms ("DC Manjesha" / "Manjesh Mavinakere"). Karnataka emails come from the invoicing sheet; Bihar has none on file, so those accounts carry an unroutable `@roster.invalid` address.
- `import_forms.py` — reads the four Google Form CSV exports and creates LLP Session, Client Counselling, New Client Onboarding and Case Status Update records. Idempotent: each row is hashed into a unique `source_reference`, so a re-run inserts nothing.
- `demo.purge_demo()` — removes the seeded `@example.com` users and their records. Run on this site; the demo seeder stays for fresh dev sites and the tests.

**Imported (samvidhaan.localhost):** 197 LLP Session · 618 Client Counselling · 103 New Client Onboarding · 211 Case Status Update · 69 case updates linked to their onboarding record by case number · 26 fellow accounts. Re-run afterwards: all zeros.

**Skipped, not guessed:** 2 awareness rows with no readable date (the form's own timestamp was blank too), and a few dozen free-text answers that did not match a Select option — those keep the fellow's own words in the matching `*_other` field, and blank mandatory Selects become `Other` / "Not recorded" rather than a category nobody chose.

**New fields.** Client Counselling and New Client Onboarding had no client or case fields at all — added per the Layer 2/4 field lists (name, phone, address, gender, description, disability, occupation, literacy, subject matter, ADR scope, outcome, documents). New DocType **Case Status Update** carries the case-monitoring form (forum, case title, case number, update, next date, client informed) and links back to the onboarding record.

**Open with Nyaaya.**
1. No fellow can log in yet: the roster carries no mobile numbers (the OTP identity) and no Bar Council enrolment numbers. `import_forms.report_missing_login_details()` prints exactly who is missing what. `validate_user` skips those two checks under `frappe.flags.in_import` only.
2. Gagana M's role is a guess (Coordinator) — she runs sessions alongside the Karnataka manager but is not on the fellow roster.
3. The Bihar cohort has no reporting-form exports yet; only their accounts exist.
4. "Occupation" in the counselling form reads `Option 1` for 271 rows — the Google Form's dropdown was never filled in. Imported as-is; the form needs fixing before the data means anything.

## The five fellow tasks — LLP pre/post-event, pre-litigation, litigation, videos, Ask Nyaaya (2026-09-03)

Built against the workflow document ("Once the Fellows are onboarded, their tasks and workflow is as follows"),
alongside the roster/import work in the other session. Frontend restyled onto
[Oat](https://oat.ink) (`@knadh/oat`, 7 KB CSS + 3 KB JS) with the Nyaaya palette mapped onto its
CSS variables, so a plain `<button>` and a Tailwind-classed div cannot disagree about what teal is.

### Task 1 — LLP, split into plan and report

| Item | Status | Note |
|---|---|---|
| Pre-event = the record itself | **Built** | Creating an Awareness Session now asks only what is known while planning: fellow, date, venue, topic, partner, point of contact, engagement type, participants. Two steps, not four |
| Post-event fields | **Built** | New on LLP Session: `legal_questions_received`, `support_seekers`, `support_sought`, `participants_demography`, `consent_form` (Attach), `photos_url`, `feedback_videos_url`. `number_of_attendees` is **no longer required** — it cannot be known at planning time, and a required Int would have blocked the planning save |
| Post-event editing | **Built** | New `FollowUp` component: the form def marks which fields belong to the later visit, and the record's own screen renders exactly those with a Save. Same mechanism serves pre-litigation, videos and answers |
| Calendar for planned sessions | **Built** | `gcal.sync_llp_event` upserts an Event per session date (verified: "LLP: Maintenance rights for women — Panchayat hall" on 2026-09-12). Same Google path as hearings: it syncs the moment Google Settings has credentials, and works locally meanwhile |

### Task 2 — Pre-Litigation Support

Added `client_age`, `client_gender`, `client_phone`, `task_status` (Open/In Progress/Completed/Dropped),
`follow_up_required`, `follow_up_notes`. Action-taken and outcome moved into the follow-up section, since
they are filled after the request, not with it.

### Task 3 — Litigation Support

`case_type` and `forum_type` added to New Client Onboarding (which already held the client, CNR, court,
case number, filing date, stage, next hearing and parties). **Litigation was not made a separate DocType** —
onboarding already is the litigation record, and splitting it would have duplicated every client field and
forced a migration of the 103 live rows.

**NCDRC / consumer commissions: not integrated, deliberately.** `cms.nic.in` has no API and no
third-party mirror comparable to the eCourts provider; `forum_type` names the forum and every case field
stays typed by hand for those. eCourts CNR fetch is unchanged and still live.

### Task 4 — Video Documentation (new DocType, `VID-{YYYY}-{#####}`)

Title, topic, self-assigned `deadline`, `status` (Planned → Raw Uploaded → Feedback Given → Revised →
Final Uploaded → Published), raw and edited **links** plus small-file Attach fallbacks, caption suggestions,
published link and date, and a `Video Feedback` child table (comment, reviewer, given_on, addressed) that the
record screen renders as a thread with an "Add feedback" box.

Links, not uploads, are the primary path: the brief puts this at 500 GB+ a year, which does not belong in
the site's file table. **A status cannot outrun its evidence** — marking a video "Raw Uploaded" with no raw
link throws, and the same for the edited link.

Permissions: fellow-owned like every other layer, plus the **Video Editor** role sees every video
(`permissions.video_query_conditions`) — one editor cuts for all three states, so state scoping would hide
their own queue.

### Task 5 — Ask Nyaaya Question (new DocType, `ANQ-{YYYY}-{#####}`)

Question, source (website comment / form / WhatsApp helpline / social media / LLP session / other),
source link, asker name and contact, assigned `fellow`, `assigned_by`, `due_date`, comma-separated `tags`,
`status` (Assigned → Draft Answer → Under Review → Needs Revision → Approved → Sent to Asker → Closed),
answer with `answered_on`, reviewer with `review_comment` and `reviewed_on`, `sent_on`, and
`parent_question` for follow-ups.

- **Notifications both ways.** Moving to "Under Review" raises a Notification Log entry for the manager who
  assigned it; a review verdict raises one for the fellow. Nobody watches a list view all day
- **The reviewer is stamped on the transition only**, so re-saving a reviewed question does not rewrite the
  reviewer to whoever happened to save it
- **Thread**: the record screen lists follow-up questions and links back to the master; "Add a follow-up
  question" opens the form with `parent_question` pre-filled from the URL
- `fellow` is deliberately the assignee's fieldname, so the existing row-level scoping applies unchanged

### Frontend

Two new form definitions (so New, Records, and the detail screen all pick them up), the Add screen split into
"A person's case" and "Your other work", fellow dashboard gained "Questions waiting on you" and "Videos you
owe" (late deadlines in red) plus two stats, and `pwa.dashboard` gained `videos_due` / `questions_open`
(the queue flips to "Under Review" for a Project Manager — a reviewer's queue is not a fellow's).
93 new Hindi strings. `Project Manager` and `Video Editor` added to `_app_role`.

### Verified

`bench migrate` clean, three times · `test_fellow_modules.py`, 4 tests, OK (fellow creates a video, state
inherited from the fellow; status guard throws without a link; fellow delete → PermissionError; the whole
question round trip including both notifications) · `tsc --noEmit` clean, `yarn build` 291 kB (89.7 kB
gzipped), CSS 54.9 kB (10.7 kB gzipped) · in the browser: Add screen, both new forms, both new record
screens, and a fellow correctly refused another fellow's LLP session · post-event save of LLP-2026-00219
wrote all seven new fields and created the calendar Event.

The throwaway account used for the UI pass (`ui.check@nyaaya.test`) and every record it made were deleted;
so were the two test users. No real record was read, edited or exported.

### Not built, and why

| Item | Why |
|---|---|
| NCDRC / consumer case fetch | No API exists; manual entry, as with eCourts before the third-party provider |
| Google Drive upload from the app | Videos and photos are Drive links. Drive OAuth is the same credentials blocker as Calendar; storage target is still an open question for Nyaaya (500 GB+, pricing unclear) |
| Ask Nyaaya export to Google Sheets | Frappe's list-view export (CSV/Excel) already covers "get the answers out"; a live Sheets sync needs the Google credentials that are not in place |
| Push / email notification | Notification Log only — in-app. Email or WhatsApp needs the channel decision Nyaaya has not made |

## Status check — 2026-09-08

No code has changed since the 2026-09-03 entry above. The only files touched since are Frappe's own
rebuilt desk bundles (`public/dist/awareness.bundle.*`), regenerated when the container restarted — no
source edit behind them. Everything described in the sections above is what is currently on the site.

**Live counts on `samvidhaan.localhost`:** 197 LLP Session · 618 Client Counselling · 103 New Client
Onboarding · 211 Case Status Update · 0 Pre Litigation Support · 1 Video Documentation ·
0 Ask Nyaaya Question · 3 State · 39 District · 36 enabled users. No `@example.com` demo accounts remain —
`demo.purge_demo()` held.

Two things worth reading into those numbers:

- **The district masters are now the real Karnataka list, not the 2026-08-25 seed of four.** `setup.DISTRICTS`
  carries 23 Karnataka districts (Bagalkote through Yadgir) plus Bihar and Maharashtra, seeded on
  `after_migrate`. The "Location masters" table above still describes the original four-per-state seed; the
  count of 39 is the current truth.
- **`VID-2026-00001` is a real fellow's record**, created 2026-09-03 13:05 by `adv.kpnadsar@gmail.com`,
  status Planned. It is not test residue — the throwaway UI-check account and its records were deleted before
  it existed. The video module has been used once and no further.

Pre-Litigation and Ask Nyaaya are both at zero rows: built, migrated, never yet used by a fellow. That is
expected — neither had a Google Form feeding it, so there was nothing to import, and adoption starts with a
fellow being told to use them.

**Nothing has moved on the external blockers.** Google OAuth still needs Nyaaya's credentials; WhatsApp OTP
is still behind the Meta #402 billing block, so password login remains the way in; PWA icons are still
placeholder pending logo approval. The four questions opened on 2026-09-03 — fellow mobile numbers and
enrolment numbers for OTP login, Gagana M's role, the missing Bihar form exports, and the broken "Occupation"
dropdown behind 271 `Option 1` rows — are all still open with the client.

---

# Milestone 1 feedback changes (2026-09-08)

Built from `docs/milestone-1-feedback-spec.md`, section by section, with a `bench migrate`
between each. `docs/PM_Tool_Feedback.md` — named in the spec's reading list — **does not exist
in the repo**; the spec's own section text was the only feedback source available.

## Section 1 — Client, the spine

| Item | Status | Note |
|---|---|---|
| `Client` DocType | **Built** | `CLI-{YYYY}-{#####}`, exactly the 18 fields in the spec, no more. `contact_number` is Data, `disability` a Check with `disability_notes` depending on it, `created_from_awareness` read-only (the session sets it, not the fellow) |
| Client permissions | **Built** | Same scoping as the layer DocTypes, reusing `fellow_owned_query_conditions`/`fellow_owned_has_permission`. Client names its owner `first_fellow`, not `fellow`, so `permissions.FELLOW_FIELD` now maps DocType → owner column and both the query and the single-document check read it. Fellow: create + write, **no delete** |
| `client` link on Counselling / Pre-Litigation / Onboarding | **Built** | Link to Client, `reqd`, filtered by the record's state in the PWA |
| `flagged_participants` on LLP Session | **Built** | Child table `LLP Flagged Participant`: `client` (Link, reqd), `client_name` (fetched, read-only, so the grid is readable), `target_layer` (Counselling / Pre-Litigation / Litigation / Legal Aid). No client link on LLP Session itself — a session is a group event |
| Flag → Client propagation | **Built** | `LLPSession.on_update` stamps `created_from_awareness` on each flagged Client and moves `current_layer` to the target layer, via `db.set_value` (a full save from inside the session's own save cycle would re-validate a document the fellow never touched) |
| Backfill of the 724 existing records | **Built** | `setup.backfill_clients`, on `after_migrate`, idempotent (skips rows that already carry a `client`). **721 linked, 0 skipped, 673 Client records** — 48 records shared a client with another record |
| PWA | **Built** | New Client form (2 steps) with its own Add-screen section, "The people you work with"; `client` link field on the three case forms with a "Not in the list? Add the client first." way out; a **Participants seeking further support** panel on the awareness-session screen that flags a client and picks their next layer; new `check` field type for `disability` |

**Assumptions, all deliberate:**

1. **Clients are de-duplicated on name + phone + state**, not created one-per-record. The spec says
   "for each existing record, create a Client", but the same section calls Client a database shared
   across layers — one person counselled and then litigated is one client, not two. The guard is that
   **both** name and phone must be non-empty and match: name alone merges people who are not the same
   person. 724 records collapsed to 673 clients. If Nyaaya wants strict one-per-record, this is one
   condition to remove.
2. **`target_layer` "Legal Aid" does not move `current_layer`.** Legal Aid is a referral out of the
   fellowship, not one of the five `current_layer` values, and picking one would misreport the journey.
   The flag is recorded on the session; the client keeps the layer they had. **Open question below.**
3. **`literacy` "No" → "Illiterate" and nothing else.** The layer forms ask "is this person literate?";
   Client asks how far they got in school. Only that one answer carries across without inventing a level.
   271 counselling rows also carry the broken `Option 1` occupation value flagged on 2026-09-03.
4. **`gender` "Transgender" → "Other".** Client's Select, per the spec, has no Transgender option; the
   layer DocTypes do. Nothing is lost — the layer record keeps the original answer. Worth fixing on
   Client rather than in the mapping.
5. **A record whose state cannot be resolved gets no Client** and is printed rather than half-created:
   Client.state is mandatory and drives every permission query, so a stateless client is invisible to
   the manager who has to validate it. Nothing hit this path on the live site (0 skipped).

**Not done, deliberately:** the demographic fields on Counselling / Pre-Litigation / Onboarding were
**not** given `fetch_from` and **not** removed. They hold the real imported answers, and `fetch_from`
on a populated field rewrites the fellow's own words the next time the record is saved — 721 rows of
real client data. They are documented as duplicates in `setup.py` and should be read from Client from
here on. Retiring them needs its own patch and a client decision.

## Section 2 — Record Comment, the validation thread

| Item | Status | Note |
|---|---|---|
| `Record Comment` DocType | **Built** | `CMT-{#####}`; `posted_at` is Datetime, stamped with `now_datetime()`. `parent_comment` gives one level of replies and only one — a second level throws, because a thread read one-handed outdoors stops being readable past that and nothing in the workflow needs it |
| Immutability | **Built** | No `write` DocPerm for any field role, and `validate` throws on any edit by a non-IT user. Two locks: permission config drifts, and this is part of a legal record's history |
| Permission by parent | **Built** | `record_comment_query_conditions` composes the parent DocTypes' own conditions into one `parent_doctype = X and parent_name in (select … where <that DocType's rule>)` per commentable type, so a fellow sees threads on their records and a manager sees their state's. `record_comment_has_permission` defers to `frappe.has_permission` on the parent. Falls closed |
| `pwa.add_comment` / `pwa.get_comments` | **Built** | `add_comment` runs through the DocType, so the parent-permission check is not something the endpoint can forget. `get_comments` returns the thread oldest-first **and stamps the read receipt** — opening the record is what "read" means, so it is not a second call the PWA could skip |
| `pwa.unread_comments` | **Built** | Grouped counts per record for the list badge. Which receipt counts depends on the reader's role, so the endpoint picks it rather than trusting the caller |
| PWA comments panel | **Built** | On **every** record screen, not only the four the spec listed — same component, no extra cost, and a question about a video or a client needs the same place to live. Thread, one-level replies, author name, timestamp, post box, live refresh after posting |
| Unread badge on the record list | **Built** | "{{n}} new" pill on the row; one grouped call per tab, merged by name |

**Assumption:** `read_by_coordinator` is stamped for **every** reviewer role — Coordinator, State
Manager, Central Team, Project Manager and IT — not for coordinators alone. The DocType has one
non-fellow receipt, so a State Manager reading a thread marks the same flag. Splitting it needs a
field per role and a decision from Nyaaya about whose read matters.

## Section 3 — Session planning

| Item | Status | Note |
|---|---|---|
| `scheduled_date` on LLP Session | **Built** | Datetime, nullable. `session_date` keeps its meaning — the day it was actually held — and is now `mandatory_depends_on` `status != "Planned"`, since a planned session has no date it happened on yet |
| `expected_attendees` | **Built + Assumption** | Int. The spec's plan flow names "expected attendees" as one of its four fields and no existing field means that; `number_of_attendees` is the actual head count and is required the moment the status leaves Planned |
| Status evidence guard | **Built + deviation** | `number_of_attendees` and `session_date` are enforced by `mandatory_depends_on`. The **photo** is enforced in `validate` — either an uploaded file or a folder link satisfies it, so neither field could carry the rule alone. It fires **when the status moves**, and deliberately not on insert or on an ordinary edit: an uploaded photo is a second HTTP request that cannot happen before the record has a name, so demanding one at insert would delete the attachment path entirely and leave only the Drive-link path; and the 197 imported sessions arrived Conducted without photos, so retro-enforcing would lock a fellow out of fixing a typo in their own record. Moving Planned → Conducted → Reported does require it |
| Calendar | **Built** | `gcal.sync_llp_event` now falls back to `scheduled_date`, so a session is on the calendar from the moment it is planned and the Event moves to the real date once it is reported |
| `pwa.dashboard.upcoming` | **Built** | One merged, date-sorted list of the next seven days — planned sessions and hearings, each tagged with its `kind` so one component renders all of them. Follow-ups join it in Section 4 |
| "Plan a session" flow | **Built** | Its own slug (`/new/plan-session`), four fields plus fellow/state/district, `status` fixed to Planned without asking. Deliberately **not** in `FORMS`: it shares a DocType with the awareness form, and `formByDoctype` has to keep resolving an LLP Session to the full record form. New `datetime` field type; the native control speaks `YYYY-MM-DDTHH:mm` and Frappe stores `YYYY-MM-DD HH:mm:ss`, translated once in `Field` |
| "Record a session" | **Changed** | Now fixes `status` to Conducted. It previously inherited the DocType default, Planned, so every session a fellow reported after the fact was stored as still-planned |
| Upcoming on the fellow's home | **Built** | Above Recent work, per Section 7 |
| Upcoming on the coordinator's home | **Built** | "Your fellows' week", grouped by date, with the fellow's name on each row |

## Section 4 — The in-app calendar

| Item | Status | Note |
|---|---|---|
| `follow_up_date` | **Built** | Date, on Client Counselling and Pre Litigation Support, shown only when `follow_up_required` is Yes |
| `pwa.calendar(from_date, to_date)` | **Built** | Planned sessions, hearings and follow-ups in a date range, merged and sorted. All three go through `frappe.get_list`, so a fellow gets their own month, a coordinator her fellows', a State Manager the state and Central the country — the same scoping, no per-role branch |
| `/calendar` screen | **Built** | Month grid with a week toggle, ‹ › navigation, today ringed, the selected day highlighted, coloured dots per event kind (sessions teal, hearings amber, follow-ups blue) and the day's events listed underneath. Tapping one opens the record |
| No date library | **Deliberate** | Native `Date` and `toLocaleDateString`. A calendar library is tens of kilobytes to draw a seven-column grid, and this screen loads on 2G |
| Local dates, not UTC | **Built** | `toISOString().slice(0,10)` reports the *previous* day for every user east of Greenwich — India is +05:30, so local midnight is 18:30 the day before in UTC. The grid formats from `getFullYear/getMonth/getDate` instead. Worth knowing before anyone "simplifies" it back |
| Bottom tab | **Built** | Between Records and Reports, as specified. **Section 7 moves it** — see the tab-bar note there |
| No Google sync | **As specified** | Internal only. Google is Section 5, per coordinator, opt-in |

**Colours added to the palette:** `--color-amber: #a2650b` and `--color-sky: #23628f`. The only
non-teal hues in the app; both are dark enough to read as text on white, not only as a dot, because
the point is telling a hearing from a session in sunlight.

## Section 5 — Per-coordinator Google Calendar (opt-in)

| Item | Status | Note |
|---|---|---|
| `User Google Calendar Connection` DocType | **Built** | `user` (Link, unique, and the record's name), `google_calendar_id`, `oauth_refresh_token` (Password — encrypted at rest, never returned to the browser), `connected_at` (Datetime). **No DocPerm for any field role**: the PWA never reads it over `/api/resource`, only through the endpoints, so a refresh token has no path out |
| Central `google_calendar_id` sync | **Removed** | As instructed. It meant one shared Google account nobody owned, holding every fellow's hearings and their case numbers |
| OAuth flow | **Built** | `gcal.connect_google_calendar` returns the consent URL (`access_type=offline` + `prompt=consent`, which is what makes Google return a *refresh* token at all); `gcal.google_calendar_callback` exchanges the code, stores the token and redirects to `/fellowship/profile?google=connected`. Scope is `calendar.events` only — not `calendar`, which would also let the app read a coordinator's personal life |
| Redirect URI | **Built** | `frappe.utils.get_url(...)`, which resolves to `host_name` in site_config — already `https://nyaaya.mahathaan.com`, the tunnel. Google rejects `.localhost`, as we found before. **This exact URL has to be added to the OAuth client's authorised redirect URIs** |
| CSRF-ish guard on the callback | **Built** | The `state` Google returns must equal the session user. A callback arriving in someone else's browser is refused rather than storing their consent against our user |
| Push to supervisors | **Built** | On save of a hearing or a session: the fellow's `assigned_coordinator` plus every State Manager whose `assigned_state` matches the record's state, and only those who actually connected. Deterministic event id (SHA-1 of `doctype:name`, whose hex digest is already valid base32hex for Google), so a rescheduled hearing **moves** rather than duplicating: insert, and on `409` update |
| Failure is silent, on purpose | **Built** | Every push is wrapped: a coordinator's calendar is a convenience, a fellow's record is not, and a save must never fail because Google was unreachable. Failures go to the error log |
| State Managers | **Built** | Same button, same flow, scoped to their state — as specified |
| Fellows | **Excluded** | No button. Their own work is already the whole of their in-app calendar |
| Profile UI | **Built** | Shows only for connectable roles. Not connected → "Connect Google Calendar"; connected → the account's calendar id (which for `primary` is the account's email address) and "Disconnect". A failed OAuth round trip says so instead of showing a connected state |

**Data note.** The Google copy carries case number, court, stage and the fellow's id — **never the
client's name**. A hearing entry naming the woman bringing the case is precisely the leak the DPDP
section of CLAUDE.md warns about, and a personal Google calendar is the least controlled place it
could land.

**Blocked, unchanged:** Google Settings still has no client id or secret, so the flow cannot be
completed on this site — `connect_google_calendar` says so plainly rather than opening a broken
consent screen. Verification step 4 of the spec (complete OAuth, confirm the event appears in
Priya's Google Calendar) **could not be run**. Everything up to the token exchange is in place and
the exchange itself is four lines of `requests`; it needs Nyaaya's OAuth client.

## Section 6 — Partner Organisation master

The DocType already existed from earlier work, so this was an upgrade, not a build.

| Item | Status | Note |
|---|---|---|
| `focus_area` | **Built** | Small Text |
| `Legal Aid Clinic` | **Built** | Added to `organisation_type` |
| `state` and `district` → Link | **Built** | Were Data. This closes the "Partner Organisation still has free-text state/district" gap recorded on 2026-08-25 |
| `partner_organisation` → Link on LLP Session and Client Counselling | **Built** | Both were Data |
| Migration | **Built** | `setup.migrate_partner_organisations`, on `after_migrate`, idempotent — a second run reports 0 links, 0 cleared |

**What came out of the free-text box.** 214 distinct values across 727 records. **185 became Partner
Organisation records; 226 record values were cleared.** The cleared ones are not organisations —
"NA", "N/A", "No", "Self", "Independent", "Indipendent", "-" — a fellow answering a box that felt
mandatory when there was no partner at all. Creating a Partner Organisation called "NA" and offering
it in a dropdown forever is worse than recording the truth, which is that there was no partner.
The full list is `setup.NOT_AN_ORGANISATION` and it is one line to change.

**`organisation_type` for every migrated organisation is `Other`, deliberately.** Guessing "School"
from a name containing the word "school" would classify 185 real organisations off a keyword. They
need one human pass. Freshly added ones, from the PWA, pick a real type.

**The 5–6 seeded organisations were NOT created, deliberately.** The intent was "so the dropdown
isn't empty" — it now has 185 real entries. Inventing fictional NGOs and putting them in a live
partner master that a fellow could link a real session to is worse than an empty list. Say the word
and they go in, but they should be real organisations Nyaaya actually works with.

**Left alone:** `partner_organisation` on Pre Litigation Support is still free text. The section named
LLP Session and Client Counselling only, and this build does not go past what was asked. It has 0 rows
with a value in it, so converting it later costs nothing.

## Section 7 — UI polish

| Item | Status | Note |
|---|---|---|
| Fellow home "Upcoming" | **Built** | Above Recent work. Planned sessions, hearings and follow-ups in the next 7 days, one merged, date-sorted list |
| Coordinator home | **Built** | The validation queue is now the **first** section ("Waiting on you"), **oldest first** — the queue is a backlog, and the row that has waited longest is the one someone is still waiting on. Each row: record type, fellow, date submitted, and a **days-waiting** count that turns red past a week |
| State Manager home | **Built** | Same queue treatment, plus a "Systemic issues log" card that opens the report already selected |
| Systemic issues log | **Built, one gap** | Filterable by **state** and **month**. **Not by category — no category field exists**, and this build does not invent a taxonomy for what a fellow wrote as a paragraph. Free-text search over the fellows' own words is the honest stand-in and it works (139 issues in the log; 135 in Karnataka; 10 mentioning "police"). **Open question below** |
| Records list filters | **Built** | Fellow (from the fellows this user can already see), status, and a date range — all applied **server-side**, so they narrow a scoped query rather than filtering a truncated page. Search box over the record number |
| Empty states | **Built** | Every list and table audited. "No data" is gone: "No sessions yet", "No clients flagged for follow-up", "No hearings tomorrow", "Nothing matches those filters.", "Nothing recorded in any state yet". All through the translation helper |
| Alerts tab | **Built** | Unread comments, records awaiting this user's validation, hearings in the next 24 hours. Badge counts comments + validations — **not hearings**, because a hearing tomorrow is not something you clear, and a badge that never reaches zero stops meaning anything |
| Hindi | **Built** | 121 new strings. Every label, select option and empty state added in these seven sections is translated; a re-scan of the form definitions and every `<Empty>` finds nothing untranslated |

**The bottom bar changed shape.** Section 4 asked for Calendar between Records and Reports; Section 7
asked for Alerts as "a fifth" tab. Together that is seven, which does not fit one-handed on a
mid-range phone. The bar is **Home · Records · Add · Calendar · Alerts · Profile**, and **Reports
moved off it** — it is one tap from the bottom of every dashboard and it was the tab a fellow never
opened. Say the word if Reports should displace something instead.

## Verified

`bench --site samvidhaan.localhost migrate` after every section, **seven clean runs**, the later
ones no-ops (`0 record links, 0 placeholders cleared`) — the migrations are idempotent.

**Tests: 32, all passing.**

| Module | Tests | Covers |
|---|---|---|
| `test_milestone1_feedback.py` (new) | 11 | A fellow creates a Client and cannot delete it · a fellow **cannot** see another fellow's client, by list and by direct name · a coordinator can see her fellows' · flagging a participant sets `created_from_awareness` and moves the layer · "Legal Aid" is recorded but does **not** fake a layer · a planned session needs no attendees but does need a date · a session **cannot** be moved to Conducted without a photo, and can once there is one · commenting is refused to someone who cannot see the record, and their list does not contain it · opening a record marks the thread read for that side and clears the unread count · a posted comment cannot be edited and a reply-to-a-reply is refused · placeholder partner values never become organisations, and one with no state is reported rather than half-created |
| `test_pwa.py` | 5 | eCourts mapping, unchanged |
| `test_fellow_modules.py` | 4 | Videos and Ask Nyaaya, unchanged |
| `test_import_forms.py` | 7 | Form import, unchanged |
| `test_client_counselling.py` | 3 | Fellow/state scoping still holds with `client` required |
| `test_district.py` | 2 | Location masters, unchanged |

**Against the live data**, read-only, as Administrator: `dashboard` returns the merged upcoming list ·
`calendar("2026-09-01","2026-09-30")` returns events · `alerts` returns 50 pending validations and a
consistent badge count · the systemic-issues report filters correctly (139 → 135 Karnataka → 10 on
"police") · `google_calendar_status` reports `can_connect: true, connected: false` · **0 Client
Counselling and 0 New Client Onboarding rows are left without a client**.

`tsc --noEmit` clean. `yarn build` 335.5 kB (99.7 kB gzipped), CSS 59.0 kB (11.4 kB gzipped) — up
from 291 kB for a calendar, an alerts screen, a comment thread, list filters and two more forms, with
no new runtime dependency.

**Live counts, unchanged from where the day started plus the new spine:** 673 Client · 185 Partner
Organisation · 197 LLP Session · 618 Client Counselling · 103 New Client Onboarding · 0 Record
Comment · 0 User Google Calendar Connection. No test or demo residue: `demo.purge_demo()` was run
after the test pass and the counts are back to baseline.

### Not verified, and why

- **The spec's five end-to-end steps were run as tests, not through the browser.** The dev web server
  in the container has been up since before these changes and is stale — it 404s `/fellowship` *and*
  `/awareness`, a route this session never touched, and throws on every whitelisted method in this
  app. The same route resolves correctly in-process (`PathResolver("fellowship").resolve()` returns
  its TemplatePage). **Restart it — stop and re-run `bench start` in the container — and the browser
  pass can be done.** Nothing in the code needs to change for it.
- **Step 4 (connect Google, confirm the event lands) is blocked**, as it was before: Google Settings
  has no client id or secret. Everything up to the token exchange is in place.

### Two hazards worth knowing about

- **`test_client_counselling.py` commits demo data to whatever site it runs on.** Its `setUpClass`
  calls `demo.seed_awareness()`, which ends in `frappe.db.commit()` — outside the test transaction.
  Running it on `samvidhaan.localhost` inserts 6 users, 3 clients, 10 sessions and 9 layer records
  into the real data. This is pre-existing, but it now creates Clients too, so it matters more.
  `demo.purge_demo()` cleans it up and was extended here to remove Clients, Record Comments and
  calendar connections as well. **The test should stop committing** — it needs its own fixtures, not
  the demo seeder.
- **`Client Counselling.client` and the other two links are `reqd`.** Existing rows are fine, but any
  script that inserts one of these without a client will now fail. `import_forms.py` has not been
  re-run since; if Nyaaya sends the Bihar exports, it needs a client created per row first.

## Open questions — for Nyaaya, not for us to answer

These are the places the spec ran out of information. Nothing was invented to cover them; each one is
either left visible in the data or flagged in the UI.

1. **"Legal Aid" is not one of the five client layers.** A fellow can flag a participant as moving to
   Legal Aid, and the flag is recorded on the session — but `Client.current_layer` has no such value,
   so the client keeps the layer they had. Is a legal-aid referral an exit from the fellowship
   (`Closed`), a kind of pre-litigation support, or a sixth value on `current_layer`?
2. **Systemic issues have no category.** Section 7 asks for the log to be filterable by category, and
   there is no such field — the issue is a paragraph a fellow typed. We are not inventing the
   taxonomy for a legal-policy organisation. **What are the categories?** Once there is a list, it is
   one Select on LLP Session, one filter, and a pass over the 139 existing entries.
3. **Should one person be one Client across layers, or one per record?** The backfill merged on name
   + phone + state, taking "a shared database across layers" at its word: 724 records became 673
   clients. If Nyaaya wants strictly one client per record, that is one condition to remove — but
   then the same woman counselled in June and litigating in August is two people on every dashboard.
4. **Client has no "Transgender" option**, though Client Counselling, Pre-Litigation and Onboarding
   all do. The spec's field list gives Female / Male / Other / Prefer not to say, so the backfill maps
   Transgender → Other. That looks like an oversight rather than a decision; confirm.
5. **Literacy is asked two different ways.** The layer forms ask "is this person literate? Yes / No /
   Maybe"; Client asks for a school level. Only "No" → "Illiterate" carries across without inventing
   an education level. Which question does Nyaaya actually want to report on?
6. **The duplicate demographic fields.** Name, phone, gender, age, occupation, literacy and disability
   now exist on both Client and on the three layer DocTypes, holding the same person's details. The
   layer copies were kept because they hold 721 rows of what fellows actually typed, and putting
   `fetch_from` on them would overwrite that on the next save. Retiring them is a one-way migration
   and needs a decision.
7. **Whose "read" counts on a comment?** There is one `read_by_coordinator` flag and five roles that
   are not the fellow. A State Manager reading a thread currently marks it read for the coordinator
   too. One flag per role is easy; whether that is wanted is not ours to decide.
8. **Who may connect a Google calendar?** Built for Coordinator, State Manager, Central Team, Project
   Manager and IT — the spec named coordinators and State Managers explicitly and was silent on the
   rest. Fellows are excluded on purpose.
9. **The four questions opened on 2026-09-03 are all still open** — fellow mobile numbers and
   enrolment numbers for OTP login, Gagana M's role, the missing Bihar form exports, and the broken
   "Occupation" dropdown behind 271 `Option 1` rows.

---

# Calendar fix, 4 September review items, and the visual pass (2026-09-08, later)

## Why the calendar was empty

Not a calendar bug. Every one of its three sources was reading a column nobody fills in.

| Source | What it read | What is actually in the data |
|---|---|---|
| Hearings | `New Client Onboarding.next_hearing_date` | **1 of 103** records has one, and it is in the past. The **case-monitoring form** is where the date is kept current: **210 of 211** `Case Status Update` rows carry a `next_date` |
| Sessions | `status = "Planned"` **and** `scheduled_date` | `scheduled_date` was added this morning, so it is empty on all 197 sessions, and **0** are marked Planned. The filter could not match anything |
| Follow-ups | `follow_up_date` | Added this morning too. 329 counsellings say a follow-up is required; none of them can carry a date yet, because the field did not exist when they were filled in |

Nothing was wrong with the screen; it was faithfully drawing an empty list.

## What changed

| Item | Status | Note |
|---|---|---|
| Hearings read both sources | **Fixed** | `_hearing_rows` reads `Case Status Update.next_date` **first** — that is the live date — and falls back to the onboarding record's own `next_hearing_date`, which is the date typed when the case was taken on and then never touched. One row per case: a case with a monitoring update does not also appear under its stale onboarding date. The row opens the case where the update names one, because the case is what a fellow needs in court |
| Same fix reaches the dashboards and the report | **Fixed** | `_upcoming_hearings` and the hearing-schedule report read the same function, over a 180-day horizon. They were blind in exactly the same way — this was one root cause with four symptoms, not four bugs |
| `hearings_this_week` | **Fixed** | Counted the onboarding column only, so it read 0 on a site with 210 monitoring dates |
| Sessions in the calendar | **Fixed** | A session is upcoming whichever date column holds it. `_session_rows` reads `scheduled_date` **and** `session_date`, any status, deduped by name with `scheduled_date` winning |
| **The calendar shows every kind of work, not only hearings** | **Built** | Awareness sessions, counselling, pre-litigation requests, hearings, follow-ups due, and video and question deadlines. **562 events in 2026** where there were none: 200 counselling, 194 sessions, 167 hearings, 1 video |
| Colour code, and a key for it | **Built** | Six hues, one per kind — awareness green, counselling blue, pre-litigation violet, hearing amber, follow-up rose, deadlines slate (a video and a question are both "something you owe by a date", so they share a hue and are told apart by their label). A legend sits under the grid: a colour-coded calendar with no key is a puzzle. Every hue passes 4.5:1 as **text** on white, because the legend prints the name in its own colour and a fellow reads it outdoors |
| "Hearings ahead" back on the fellow's home | **Fixed** | Replacing it with a 7-day "Upcoming" had hidden a hearing three weeks out from the person who has to attend it |

## The 4 September review — what is now done

| From the notes | Status |
|---|---|
| Dashboard statistics on session counts and turnout | **Was already done** — "Sessions held" and "People reached" |
| Shortcuts to create counselling / litigation from the homepage | **Was already done** — the quick-add grid, which now also carries "Plan a session" |
| Inbuilt calendar for all users | **Done** — role-scoped, all six kinds of work |
| Google Calendar sync for central team and manager accounts | **Built, blocked** — per-user OAuth, opt-in, for Coordinator / State Manager / Central Team / PM / IT. Still needs Nyaaya's Google client id and secret |
| Video editors provide links rather than uploads | **Was already done** — `final_video_url` |
| Planning form: event date and partner organisation mandatory | **Done** — both required on the "Plan a session" form; partner organisation is now a **link to the master**, not a typed name |
| Validation restricted to State Managers, central excluded | **Done** — the central team no longer receives a validation queue in the dashboard or in Alerts, and `permissions.stamp_validation` refuses the change **server-side**, so a Project Manager's write (which they need for Ask Nyaaya) cannot become a validation |
| Record who performed a validation | **Done** — `validated_by` and `validated_on` on all five queued DocTypes, stamped on the transition and **cleared when a record is sent back**, so an old signature never stands on a record that has changed. Shown on the record screen |
| Conversational comment section for validation | **Was done this morning** — Record Comment, threaded, on every record |
| Reports filterable by month and year | **Done** — one period control applies to all four reports. Verified: systemic issues 139 all-time → 136 in 2026 → 19 in June; engagement by state 200 Karnataka sessions in 2026 → 27 in June |
| Save-and-exit on every form | **Done** — every keystroke is kept in `localStorage` per form, restored on return with "Picked up where you left off. / Start again", and cleared the moment the record saves. No server round trip, so it works with no signal — which is the case it exists for |

### Still not done, and why

| From the notes | Why not |
|---|---|
| "Miscellaneous section for tracking non-recurring sessions" | **Needs a definition.** `kind_of_engagement` already separates panel discussions, stakeholder meetings and roundtables from community sessions. Is "miscellaneous" a new engagement type, a new DocType, or a homepage filter over what exists? Guessing here means a section nobody asked for |
| "Fellows' dashboards display performance against cohort deliverables and targets" | **No targets exist anywhere in the system or the architecture.** Four videos a month is the only number ever written down, and it is in a caption. This needs the deliverables list — per fellow, per month or per cohort — before a single number can be shown honestly |
| Fellows upload video files directly | **Waiting on the storage answer**, which is your own next step ("Calculate video size and storage costs"). The Attach field already exists as a fallback; making it the primary path is a one-line change to the form, and the reason it is not the primary path is 500 GB a year |
| "Flagging feature" for data validation | **Ambiguous.** There is already a `flagged_participants` table meaning something else entirely. Is this a fellow flagging a record for a coordinator's attention, a coordinator flagging a field as wrong, or a status between Pending and Validated? |
| AI integration | Not in scope, pending the cost discussion |

## The visual pass

A **system** pass, not a screen-by-screen redesign — CLAUDE.md is explicit that UI screens go one at a
time and under review, so what changed here is the shared layer every screen already draws from.

- **White page.** The old tinted `#f2f7f6` ground sat too close to a white card to read as separate in
  sunlight, and was doing no work. Depth is now a hairline (`#e3e5e9`) and an inset fill (`#f4f5f7`),
  never a shadow.
- **Green stays Nyaaya's own `#1c806f`.** The brand guidelines are contractual, so the accent is not a
  free choice — that colour already reads as green. **If you meant a different green, say which and it
  is one token.**
- iOS grouped-list shape: 14px cards, hairlines *inside* a card instead of a box around every row,
  10px controls, `active:` press states, 16px input text so iOS Safari stops zooming on focus, 44pt
  minimum on every tap target.
- Large screen titles (28px, tight tracking) in the content rather than in a bar.
- Six-item tab bar with a hairline top, 22px icons and 10px labels — six fit a 360px screen without
  truncating.
- Record cards lost the heavy coloured left bar for a small layer dot; stat tiles sit on the fill
  instead of carrying their own border; empty states are a soft fill panel rather than a dashed box.

**Next, one screen at a time and on your say-so:** Fellow home, the multi-step form, the record
screen. Those are where layout judgement matters and where generated UI goes wrong.

## Verified

`bench migrate` clean. **36 tests, all passing** — `test_milestone1_feedback.py` grew to 15 with four
new ones: validation records who did it and refuses a fellow, the central team has no validation
queue, the calendar carries all four kinds of work, and **a hearing is found through the monitoring
form when the case record has no date** — which is the bug this entry is about, pinned so it cannot
come back. `tsc` clean; build 339.5 kB (100.8 kB gzipped), CSS 61.6 kB (11.9 kB gzipped).

Live counts back to baseline after the test pass: 673 Client · 185 Partner Organisation · 197 LLP
Session · 618 Client Counselling · 103 New Client Onboarding.

**One record was not touched:** `CMT-00001`, a comment on `LLP-2026-00051` by
`central.demo@roster.invalid`, posted 14:16 today. It is not test residue from this session — every
test account here is `test.*@example.com` and rolls back — so it was left alone.

## Open question, and it is yours to settle

**Can Coordinators validate?** The 4 September note says validation is "restricted to state managers,
excluding central management" — it names State Managers and excludes central, and says nothing about
coordinators. Coordinators were already validating (Assumption 4, from the original build) and are
still able to. **Removing that is one entry in `permissions.VALIDATOR_ROLES` and one in
`pwa.VALIDATOR_ROLES_UI`** — say the word. Leaving a capability in place and asking beat taking one
away on a guess.

---

# MSG91 SMS OTP login

WhatsApp OTP has been blocked on Meta error #402 since the billing problem on Nyaaya's WhatsApp
Business account. SMS does not wait on that, so login now goes through MSG91: phone number, code,
dashboard. The Glific path in `api.py` is untouched and still works if the billing clears — this is
a second door, not a replacement.

## What was built

`nyaaya_fellowship/otp.py` — `send_otp(mobile)` and `verify_otp(mobile, otp)`, both guest-allowed
POST endpoints with a per-IP rate limit on top of the per-number caps. MSG91 generates, stores and
checks the code; we keep only the counters.

- **Numbers normalise to ten digits.** `+91 80153 20210`, `918015320210`, `08015320210` and
  `8015320210` are one number. `mobile_no` on User is free text and has been filled in several
  shapes, so the user lookup matches on the **last ten digits**, not the stored string.
- **An unknown number gets the identical response and no SMS.** Every check that can throw —
  configuration, the send cap — runs *before* the user lookup, so the endpoint never reveals which
  numbers belong to users. Two users on one number counts as unknown: nobody logs in until the data
  is fixed.
- **Caps:** 3 sends per number per 15 minutes; 5 wrong codes, then that number is locked for 15
  minutes, the correct code included. Counters live in the cache, not the database, because
  `frappe.throw` rolls the transaction back and would undo a recorded attempt.
- **MSG91 answers HTTP 200 whether it worked or not**, so the code reads `body["type"]` and never
  the status code. A status-code check would have read every failure as a success. "expired" in the
  message means expired; anything else is read as a mistyped code.
- **Nothing secret reaches a log.** The auth key travels in a header, never in the URL where it
  would land in access logs, and the Error Log gets MSG91's message only — no key, no code.

**Dev fallback:** with no `msg91_auth_key` and `developer_mode` on, the code is generated here and
**printed to the bench console only**. Not in the API response, not in the Error Log — this site
answers on a public Cloudflare tunnel, and a code in either place is a code an outsider can read.
That is the fix for the debt item about the old `frappe.log_error` OTP fallback; this one does not
repeat it. With no key and developer mode off, login says "OTP login is not set up yet."

**Frontend:** `Login.tsx` is two steps in one component, same Tailwind classes as before — phone
(fixed `+91`, ten digits, `tel-national`), then code (`one-time-code`, `maxLength` from the server's
`otp_length`, 30-second resend countdown, "Change number"). Email and password stays behind a "Sign
in with email instead" link for the users who have no `mobile_no` yet — which today is most of them.
After verify: a full reload to `/fellowship`, so the page comes back with the logged-in CSRF token.
20 new strings in `en.json` and `hi.json`, including the server's error sentences, so they are
translated client-side rather than shown in English.

## Verified

13 new tests in `test_otp.py`, all passing — number normalisation, the user match across stored
formats, Administrator and Guest never matching, two-users-one-number, and the MSG91 reply mapping
driven with MSG91's own documented bodies. Run them with the module runner, **not** `bench
run-tests` without `--skip-before-tests`: on this site that fires erpnext's and hrms's `before_tests`
hooks, which create records.

Against the live dev site over curl: send, wrong code, correct code (a real `sid` cookie and the
right user), the used code refused on replay, bad numbers rejected, the sixth attempt locked, the
fourth send inside 15 minutes refused, and an unknown number returning a byte-identical response
with nothing printed to the console.

In Chrome against `/fellowship`: phone login as `fellow.karnataka.demo` lands on the Fellow
dashboard — "Good afternoon, Demo Fellow · Samvidhaan Fellow · Karnataka". Email and password still
signs in and loads its own dashboard. Hindi renders both screens and the server's error sentences.
The resend countdown runs down and the button appears.

`tsc` clean; build 345.4 kB (102.1 kB gzipped), CSS 61.7 kB (11.9 kB gzipped). No DocType changes,
no migrate, no records touched.

## Before this can carry real users

**Three accounts out of 49 have a `mobile_no`, and all three are demo or test accounts.** Every real
fellow — all 46 of them — has an empty `mobile_no` and **cannot log in by phone at all**. They get
the same "code sent" screen and no SMS, by design, because the endpoint will not say who is
registered. Filling in those numbers is the gate, and it is yours: this build touched no user
records.

Then set the account keys and the SMS goes out instead of the console:

```bash
bench --site samvidhaan.localhost set-config msg91_auth_key "YOUR_KEY"
bench --site samvidhaan.localhost set-config msg91_template_id "YOUR_TEMPLATE_ID"
bench --site samvidhaan.localhost set-config msg91_otp_length 6   # optional, 6 is the default
```

The template must be an approved DLT template on the MSG91 panel; an unapproved one returns
`type: error` and the fellow sees "Couldn't send the code."

**Known residue:** `verify_otp` on a number that never requested a code answers "incorrect" for an
unknown number and "expired" for a known one, which is a thin oracle. The five-attempt lockout caps
it at five guesses per number per fifteen minutes. Closing it fully needs a per-number "a code is
outstanding" marker, which is worth doing only if the numbers themselves become worth protecting.

## Vue rebuild — phone + OTP login (branch `vue-app`)

React is gone: `frontend/` (React), the root `package.json`/`yarn.lock`, `public/{frontend,dist,js,css}`, the
awareness page and its spec, the Glific `api.py`, and the service worker. The new app is Vue 3 + vue-router +
Oat CSS (about 36 kB of JS gzipped, fonts self-hosted), in `frontend/`, served at `/fellowship`.

Screens, from the Figma design: Login (phone with +91), Verification code (6 boxes on one real input, so paste
and autofill work; resend countdown), Success, and a placeholder home with Log out. Errors are words, tap
targets are 48 px or more, contrast is AA.

`otp.py` now sends by the WhatsApp Cloud API (`/v23.0/{phone_number_id}/messages`): a template when
`whatsapp_template_name` is set, else plain text (works only inside the 24 h window, error 131047 otherwise).
MSG91 stays as the other channel; dev prints to the bench console only when developer mode is on. Codes we send
ourselves are stored hashed in the cache for 5 minutes. Neither the token nor the code is ever logged.

Checked: OTP unit stubs pass; the full flow ran in a headless browser against mocked API answers (valid
number, wrong number, wrong code, right code, success, home). Not yet run against the live bench.

Build: `cd frontend && npm ci && npm run build`. The build output is committed so the server needs no Node.

## Vue: app shell, fellow home, awareness session form

- Tabs (Home, Records, Calendar, Alerts, Profile), fellow home on `pwa.dashboard`, Add new picker,
  Profile with Log out. Unbuilt screens say so plainly.
- Awareness session form from the Figma file: Details, Scope, Outcome, Documentation, Review,
  Submitted. A planned session has two steps; the outcome is added after it is held.
- Offline-first: every keystroke is kept on the phone (IndexedDB, files included) as a draft that
  the home screen lists with a Draft label. Submitting puts the record in an outbox that sends now
  if there is signal, or when the phone is back online. A record is inserted once, then its files
  are uploaded and the first file of each kind is set on its Attach field.
- Photos are shrunk on the phone to 1600px JPEG before upload (2G).
- Status on submit: Planned, or Conducted for a held session (the photo rule only bites on a
  status change, so the upload after insert is fine).
- The Musahar option shows only for fellows whose state is Bihar.
- Needs on the user: `assigned_state` set, or the form shows no partners and the server refuses
  the record (state is mandatory and comes from the fellow).

## Vue: counselling, pre-litigation with approval, new client onboarding (3 Nov 2026)

- Shared form frame (`Wizard.vue`) for every multi-step record; client counselling and new
  client screens on it. Option lists Nyaaya edits in the desk: Engagement Kind, Participant
  Profile, Case Type (each with Enabled, Display order, States).
- Pre-litigation is two moments on one record: the fellow sends the request; a State Manager
  or Coordinator approves or rejects it (desk buttons, refused server-side for anyone else,
  stamped with who and when); then the fellow adds the action taken, and validation follows.
  A fellow cannot add the action before approval; a request without its action, or rejected,
  cannot be validated. The fellow's Home shows the decision as a notice, the approval on each
  request, and a "Waiting for you" list. The outbox can now update an existing record.
- New client onboarding: case allotment, court details with the eCourts lookup (all fields
  editable), documents (case papers, consent form, vakalatnama). New field `block_location`.
- `hearings.refresh_hearings` runs daily: re-asks eCourts for open cases with a CNR and writes
  back a moved hearing, stage or court, then updates the calendar. Needs `ecourts_api_token`.
- Install prompt (manifest, icons, service worker for the offline shell); Firefox and iPhone
  get how-to text instead of the native prompt.
- Checked: each flow in a headless browser at 390px against mocked answers; the eCourts lookup
  against the live API on the dev bench. Server tests written (`test_prelitigation_approval`,
  `test_hearings`) but not yet run here. Needs `bench migrate`.
- Open with Nyaaya: the case type list; whether "Moved to litigation" should move the client
  to the court layer.

### Additional activity form (3 Nov 2026, evening)
- `/fellowship/add/activity`: one page from Figma 815:847 — type of activity, date, venue, partner, what happened, photos or minutes — then straight to Submit (new `direct` and `intro` props on Wizard; no review page, as in the design).
- Saved as an **LLP Session** with status Conducted; the type is the Engagement Kind (any kind not named "… Awareness Session", so new kinds Nyaaya adds in the desk appear here). "What happened?" goes to `topic`; files to `photos` (first fills the field, the rest stay attached).
- `participants_profile` is no longer `reqd` on LLP Session; `LLPSession._check_participants` requires it only for awareness kinds (`is_awareness`). Kept in Python, not `mandatory_depends_on`, so desk and API agree.
- Home labels these "Additional activity" (`_recent_records` now returns `kind_of_engagement` for sessions). The dashboard's "Awareness sessions" count still includes them — open question.
- Tests: `test_additional_activity` (4) — builds sessions in memory only, never saves, safe on a site with real data.

### Upload a video (3 Nov 2026, night)
- `/fellowship/add/video`: one page from Figma 815:917 — title, topic, target date, video, caption suggestion — straight to Submit.
- **Deviation from the design, decided with Hari:** the video is a **Drive link**, not a file picked in the app. The fellow uploads to Nyaaya's shared Drive and pastes the link; the app checks it is an http(s) link and adds `https://` when a phone copies it without one. Reason unchanged from Sept: ~500 GB a year does not belong on the Frappe Cloud site, and Nyaaya has not settled storage. Moving to in-app upload later is the `Files` component plus `raw_video` (Attach), and raising `max_file_size`.
- Saved as Video Documentation with status **Raw Uploaded** (the link is there at insert, so the evidence guard passes); `deadline` = "My target date", `caption_suggestions`.
- **Video Topic**: new managed list (same shape as Case Type), 13 starting topics in `patches/seed_video_topics.py` for Nyaaya to edit; served by `form_options().video_topic`. `Video Documentation.topic` stays Small Text, so the existing video record cannot break a migrate.
- Tests: `test_video_upload` (3) — reads and in-memory validation only, nothing saved.

### Records tab and record page (3 Nov 2026, night)
- **My records** (`/fellowship/records`, Figma 818:822): search ("client, venue or topic", debounced), kind chips (All, Awareness, Counselling, Pre-litigation, Onboarding, Activities, **Videos** — added; the design's Videos screen is not built), status chips (Any status, Drafts, Waiting to sync). Drafts and unsent records come from the phone; server records are grouped Coming up / This week / Earlier this month / by month, 30 at a time with "Show more". The first page is cached on the phone and shown with a note when there is no signal.
- **Record page** (`/fellowship/records/<kind>/<name>`, Figma 818:932): header with status and "Checked by … · date", the record's fields in labelled cards (sections and labels from the DocType, bookkeeping fields hidden, managed lists shown by their label), every attached file and Drive link, and the comment thread with one level of replies and a reply box (uses the existing `get_comments`/`add_comment`). An approved pre-litigation request without an action shows "Add action taken".
- Home's recent records now open their record page.
- Server: new `records.py` — `records(kind, search, start, limit)` and `record(slug, name)`, read-only, scoped by `get_list` / `check_permission` like the dashboard.
- **Not built, needs the manager side first:** the design's **Flagged** status, per-field flags with the reviewer's note, and **Fix and resubmit**. The server has only Pending/Validated today; flagging belongs with the manager's "Validate a record" screen (829:1194), and editing a submitted record with it.
- Tests: `test_records` (4) — reads only.

### Calendar and Alerts tabs (3 Nov 2026, night)
- **Calendar** (`/fellowship/calendar`, Figma 819:990): Month / Agenda switch (remembered on the phone). Month: Monday-first grid, today circled, chosen day filled, up to three dots per day — teal for sessions, counselling and follow-ups, amber for hearings, grey for video and question deadlines — and the chosen day's list below. Agenda: the next 60 days grouped by day. Rows open their record page where there is one. "Plan a session" opens the awareness form. Each range is cached on the phone for no signal. Uses the existing `pwa.calendar`.
- **Alerts** (`/fellowship/alerts`, Figma 825:1112): New / Earlier. Decisions on pre-litigation requests (opening one marks it seen, as on Home), unread comments (open the record; opening marks them read), hearings today or tomorrow, and records validated in the last 14 days. "New" for validated records is judged against the last visit, kept on the phone. The tab's red dot is unchanged (comments + approvals + validations to do).
- Server (`pwa.py`): planned sessions carry `time` ("11:00") from `scheduled_date`; `alerts()` adds `validated` (`_recently_validated`, fellows only, not counted in the badge).
- **Not built:** the design's "Record flagged" alert (needs flagging, see Records) and "New question assigned" (Ask Nyaaya has no app screen yet).
- Tests: `test_calendar_alerts` (3) — reads only.

### Flagging: check a record, send it back, fix and resubmit (3 Nov 2026, night)
- **New status `Flagged`** on the four checked records (LLP Session, Client Counselling, New Client Onboarding, Pre Litigation Support) and Case Status Update. Options are now Pending / Flagged / Validated.
- **New DocType `Record Flag`** (`FLG-#####`): one row per field sent back — record, fieldname, label, the manager's note, flagged by/on, resolved/on. Scoped like Record Comment (whoever can see the record; `_parent_scoped` now serves both), never deleted.
- **`validation.py`**: `decide(slug, name, decision, flags, feedback)` — State Manager/Coordinator (or IT/System Manager) only; Validated closes any open flags; Flagged needs at least one field, writes the flags, and posts the feedback as a Record Comment so it sits in the thread. Saves with `ignore_mandatory` so imported records missing old fields can still be checked. `resubmit(slug, name, values)` — the record's own fellow, only while Flagged, only the flagged fields; back to Pending, flags closed.
- **`stamp_validation`**: the one change a fellow may make is their own record Flagged → Pending (`_is_resubmit`); everything else is still validators only.
- `records.record` returns open flags with what's needed to edit each (type, Select options, Link target, current value), `can_fix`, `can_validate`, `fellow_name`, `submitted_on`; rows carry `fieldname`. `records.records(status="flagged")`.
- `pwa.alerts` adds `flagged` (fellows; counted in the badge). `_pending_validations` rows add title, fellow name, creation and `waiting_since`.
- **App, manager**: Home shows "Waiting for validation" (first three, "See all") when the server sends a queue; `/validate` is the queue; `/validate/<kind>/<name>` (Figma 829:1194) — tick fields (each with an optional note), feedback, Validate or "Send back · N flagged". A record page shows "Check this record" to a validator.
- **App, fellow**: a Flagged record's page says how many fields need fixing and shows each flagged field as an input in red with the note under it, then "Fix and resubmit" (file fields take a new upload). "Flagged" badge everywhere, a Flagged filter on My records, and "Record flagged" in Alerts.
- The full manager home (Figma 829:1100: stats, hearings this week, inactive fellows) is not built; only its validation queue is.
- Tests: `test_flagging` (6) — in-memory and refusals only, nothing saved. `test_calendar_alerts` updated for `flagged`.

### Manager's home (3 Nov 2026, night)
- State Managers, Coordinators and Central Team IT now land on their own home (Figma 829:1100); fellows keep theirs. `HomeSwitch.vue` picks by role.
- Four counts (waiting for you to validate — opens the queue — sessions and counselling this month, cases in court), the first three records waiting for a check with "See all", hearings in the next seven days with the fellow's first name, and **Needs attention**: fellows with no new record for 10 days or more (never filed first, then the longest quiet), each with a call link when their mobile number is on file.
- Server (`pwa.dashboard`, validators only): `stats.validations_waiting` (the true count, not the queue's page of 20), `hearings_week`, `team` = { fellows, inactive }. A State Manager's fellows are enabled users with the Samvidhaan Fellow role in their assigned state; a Coordinator's are those with them as `assigned_coordinator`; IT sees all.
- Labels say "this month" where the design leaves the period unsaid.
- Tests: `test_manager_home` (3) — reads only.

### My account, clients, cases, videos, state screens (10 Nov 2026)
- **My account** (`/fellowship/profile`, Figma 825:1197 / 796:313): name, number, role, state (and district and Bar Council ID for fellows) shown read-only with "Ask your state manager to change this"; a language picker (English / हिन्दी) that saves `User.language` and reloads; fellows get Training material, My videos and Ask Nyaaya (Training and Ask Nyaaya are placeholders); managers get Connect / Disconnect Google Calendar (existing `gcal` endpoints; `?google=connected|failed` is shown). Server: `account.py` (`me`, `set_language`). **Note:** the Vue app's own strings have no Hindi catalogue yet, so choosing हिन्दी translates only Frappe's strings until one is written.
- **Clients** (`/fellowship/clients`, from a "My clients" row on the fellow Home), **client profile** (`/clients/<name>`: details, journey from awareness to court with each step's status, what's next, cases, and "+ Counselling / + Pre-litigation / + Take the case to court" which open those forms with the client chosen), **case detail** (`/cases/<onboarding>`: next hearing, CNR/case number/filed on, hearing history from Case Status Updates, client and documents). Server: `clients.py`.
- **Client stage now moves with the work** (`clients.advance_layer`, `on_update` of counselling, pre-litigation and onboarding): to the deepest stage reached, never back. **"Moved to Litigation" takes the client to court** (Litigation), and the pre-litigation record page offers "Take the case to court" (onboarding with the client chosen). Record pages also link to the client and, for onboarding, the case.
- **My videos** (`/fellowship/videos`, Figma 819:1189): "This month: n of 4", each video's stage (Planned, In review, Changes requested, With editor, Published), latest feedback, and handing in a link — the first for a planned video, or a new version after changes were requested (marks the feedback addressed, status Revised). Server: `videos.py`.
- **State screens** (Figma 830:1165–1326): `StateBlock` (empty / loading skeleton / error with Try again), `OfflineBanner` (with the count waiting to sync), and the **Leave without saving?** sheet when backing out of a started form (Save draft and leave / Keep editing / Discard). Used on My records, clients, client, case and videos.
- Additional activities stay counted with awareness sessions (decided 10 Nov).
- Tests: `test_clients_account` (5) — reads only.

### Desktop screens for managers and the central team (10 Nov 2026)
- **`/fellowship/office`**: a sidebar frame (Home, Validation with a count, Records, Fellows, Calendar, Systemic issues, Reports, Ask Nyaaya, Videos; the user's name opens My account). State Managers and Coordinators land here on a screen 1024 px or wider and keep the phone app on a phone; the **central team always lands here** (it has no phone home), and the frame folds its sidebar into a top bar on narrow screens. Phone links to records, the check screen, calendar, clients, cases and profile open inside the frame.
- **Home** (Figma 826:1100 / 827:1383): five count cards with "View list" (records filtered by kind); for a manager the validation queue, hearings this week and **Fellows this month** (sessions, counselling, pre-lit, cases, videos of 4, last active, red when quiet 10+ days, Export CSV); for the central team **By state** (fellows, this month's work, validation waiting, state managers), open Ask Nyaaya questions with due status, and videos this month by stage.
- **Validation queue** (826:1324): table with type chips, district, submitted, waiting (amber from 5 days), Review. **Validate a record** reuses the phone check screen inside the frame (single column, not the design's two columns).
- **Fellows** (827:1100): district filter, needs-attention filter, partner organisations (from their sessions), records this month, flagged and inactive tags, last active, Export.
- **Systemic issues** (827:1262): search, district and month filters, Export to CSV, each row opens its session. **No category** — the issues are free text and no taxonomy exists; search stands in.
- **Reports** (828:1100): measures over a date range (default this fellowship year from 1 April) and state; target and progress bar only where Nyaaya has set one in site config `fellowship_targets` ({"sessions": 150, ...}); Export (CSV) and Download PDF (print). **No funder breakdown** — no funder data exists.
- **Ask Nyaaya** (828:1278): questions with status (In review / Changes asked / overdue / due today), a side panel with the answer and **Approve / Ask for changes** (comment required to ask for changes) for Project Manager, Central Team, IT and State Managers. "+ Add a question" is not built: questions are added in the desk.
- **Video pipeline** (828:1389): columns Raw uploaded, Feedback given, Revised, With editor, Published; state and month filters; cards open the video's record. "Assign to editor" is not built: there is no editor field on a video.
- Server: `office.py` (`home`, `fellows`, `queue`, `issues`, `report`, `questions`, `review_question`, `video_pipeline`), all scoped through get_list or the reader's own fellows.
- Fixed on the way: a scoped `:global(.office) …` rule compiled to a bare `.office` selector, which would have collapsed the frame when the check screen loaded; now an unscoped block.
- Tests: `test_office` (5) — reads only.

### Training material and Ask Nyaaya for fellows (13 Nov 2026)
- **Training material** (`/fellowship/training`, Figma 825:1043): grouped by section, each item with its format, size or length and language, opening in a new tab; cached on the phone for no signal. New DocType **Training Material** (`TRN-#####`): title, section, kind (Document / Video / Link), file *or* link (videos and anything large go on Drive or YouTube as a link, so the site never stores them), language, length, description, display order, enabled, optional states. Nyaaya fills it in the desk (State Manager, Central Team, Project Manager, IT can write). Server: `training.materials`.
- **Ask Nyaaya, fellow side** (`/fellowship/ask`, Figma 819:1236; `/ask/<name>`, 825:1010): To answer / In review / Sent, each question with its topic (first tag), source and a due badge (due in n days, due today, overdue, changes requested). The question page quotes what was asked, shows the reviewer's comment when changes were asked, and has **Save** (Draft Answer) and **Send for review** (Under Review); follow-up questions are listed. Approving or asking for changes stays on the desktop Ask Nyaaya screen. Server: `ask.py` (`my_questions`, `question`, `save_answer` — only the assigned fellow, only while it is theirs to answer).
- **Alerts**: "New question assigned" and "Changes requested on your answer" (`alerts().questions`, counted in the badge).
- Tests: `test_training_ask` (5) — reads and refusals only.

### The app in 12 languages (16 Nov 2026)
- **Languages**: English plus Hindi, Bengali, Marathi, Telugu, Tamil, Gujarati, Kannada, Malayalam, Odia, Punjabi and Assamese. Each is named in its own script in My account. Urdu is left out until the layout can run right to left.
- **How it works**: Frappe's own translation system. One catalogue per language in `fellowship_tool/translations/<code>.csv` (1,193 strings each): every piece of the app's own text, the desk's labels, options and help text for our DocTypes, the server's messages (`_()`), the seeded case types, video topics and session options, role names and the 36 states and UTs. The app gets the user's catalogue at start-up (`frappe.translate.get_all_translations`), so a correction made in the desk's **Translation** list reaches phones too; the desk uses the same catalogues.
- **App**: values the server sends (field labels on record pages, option lists, statuses, roles, states, report and pipeline labels) now pass through the catalogue as well (`tv()` in `i18n.js`). Stat-card labels may break inside a long word so long Malayalam or Tamil words stay inside their card; English is unchanged.
- **Server**: `account.LANGUAGES` lists the 12; `account.ensure_languages` (after install and every migrate) adds any missing Language record.
- Tests: `test_translations` (4) — catalogues complete and aligned, placeholders kept, languages exist, Frappe serves our strings.
- The translations are machine-quality first drafts; a fellow per language should skim the app before rollout, and fixes go in the desk's Translation list or the CSV.

### Video editor screens and Send to editor (17 Nov 2026)
- **Send to editor** on the Video pipeline: cards in Raw uploaded and Revised carry the button for the Project Manager, Central Team, IT and State Managers (`office.send_to_editor`). It stamps the new read-only field `sent_to_editor_on` on Video Documentation; the status does not change. Giving feedback (status Feedback Given) clears the stamp, so a video waiting on the fellow is never in the editor's queue, and the team sends it again after the fellow revises.
- **Pipeline columns** are now Raw uploaded, Feedback given, Revised, **With editor** (in review and sent), **Edited** (Final Uploaded, waiting to be published), Published. The central home's videos-by-stage counts follow the same split. The fellow's own Videos list shows "With editor" once a video is sent.
- **Video editor** (`/fellowship/office/editor`): a user whose app role is Video Editor always lands here, on any screen, with one sidebar item. Tabs **To edit** (oldest sent first, waiting days amber from 5), **Edited**, **Published**. A video's page shows the fellow, topic, target date, when it was sent, **Open the raw video**, caption suggestions and all feedback; the form takes the **edited video link** (Drive) and an optional note for the team, which is added to the video's feedback. Sending sets the edited link and status Final Uploaded; the editor can replace the link until the team publishes. Publishing stays with the team on the video's record.
- Server: `editor.py` (`queue`, `video`, `submit`) for the Video Editor and IT; the editor already reads every video (`permissions.video_query_conditions`).
- 43 new strings in all 11 catalogues (1,236 each).
- Tests: `test_editor` (6) — reads, refusals and the stage logic.

### Feedback from the 17 Nov sync, first part (20 Nov 2026)
- **Email when a record waits for a check** (`notify.py`, on_update of the four checked DocTypes): when a fellow's own save makes a record wait for a check (a new record, a planned session marked conducted, a pre-litigation action added, a flagged record fixed), the State Managers of the record's state and the fellow's Coordinator get one email each, in the language they chose in the app, with a link to the check screen (`/fellowship/validate/<kind>/<name>`). No client names in the subject or body; the link opens behind the login. Saves by anyone other than the fellow, imports and later saves of a record already waiting send nothing; a mail error is logged and never stops the save. Needs outgoing email on the site (Frappe Cloud's default sender works).
- **"Coming up" holds only planned work**: a session or video still Planned. A record of something already done with a later date (usually a mistyped date) now sits under This week instead of passing for a plan.
- **Records list for managers and the central team**: empty states speak to them ("Nothing flagged — records you send back to a fellow stay here until they fix them"; "Records your fellows add will show here") and they get no "Add new record" button there.
- 9 new strings in all 11 catalogues (1,245 each).
- Tests: `test_notify` (4).

### Feedback from the 17 Nov sync, second part (23 Nov 2026)
- **Partner organisation per state, with "Not in the list?"**: the partner dropdown on the awareness, additional-activity, counselling and pre-litigation forms lists the partners of the fellow's state and ends with **Not in the list? Add it**, which opens a text box. A typed name is saved with the record (so it works offline) and `partners.adopt` (before_validate) creates it as a **Pending** partner in the fellow's state, or reuses the existing one when the name matches ignoring case and spacing. New fields on Partner Organisation: `approval` (Approved / Pending, default Approved) and `added_by`.
- **Partner organisations screen** (`/fellowship/office/partners`, State Managers, Programme Manager, IT; a count on the sidebar item): new names wait under **Waiting for you** with **Add to the list**, **Merge into** (an approved partner of the same state; every record naming it moves, then the name is dropped) and **Remove** (only when no record names it). `partners.py`: `queue`, `approve`, `merge`, `remove`. Merge and remove run as Administrator after the caller's role and state are checked, because only IT may delete a partner.
- **Plan a session for someone else**: for a State Manager the awareness form is "Plan a session" and starts as planned. **Who is running it** is Me, a fellow of their state, or **A resource person** (name in the new LLP Session field `resource_person`). The session belongs to the chosen fellow, so it shows on their calendar. `LLPSession.validate` refuses a new session whose fellow is in another state.
- **Video kind and audio**: Upload a video becomes **Upload a video or audio** with **Explainer video / Feedback video from participants / Audio only** (new field `kind` on Video Documentation, default Explainer video). Links stay Drive links. Explainers and audio go to the editor; a feedback video is kept as it is and cannot be sent (`office.send_to_editor` refuses it). Audio is tagged in the editor's queue and the pipeline.
- **Resources**: Training material is now **Resources** with **From Nyaaya** and **Shared by fellows**. **Upload a resource** (`/fellowship/training/share`: kind Toolkit / Opinion piece / Session material / Other, title, Drive link, description, language) shares a link with the fellows of the sharer's state; the sharer or the state's manager can remove it. New fields on Training Material: `shared_by`, `state`. `training.share`, `training.unshare`; `materials` returns `sections`, `shared` and `can_share`. Sharing needs a connection.
- **Ask Nyaaya: Add a question** (`office.add_question`): question, how it came in, topic, the fellow it goes to and an answer-by date; a State Manager can give it only to a fellow of their own state. The fellow sees it under To answer as before.
- 81 new strings in all 11 catalogues (1,326 each).
- Tests: `test_partners` (6), `test_resources` (5), reads, refusals and the partner decisions. Not yet run on a bench.
- Not built: cleaning up the duplicate and misspelt partner names already in the data (needs the live list), and tracking clients by case number.

### Add fellows from a spreadsheet (2 Dec 2026)
- **Add fellows** (`/fellowship/office/fellows/add`, button on the Fellows page for Project Managers, IT and State Managers): download a template (Excel with dropdowns for role, state, district and language, or CSV), upload it, see every row checked, then add the clean ones. Designed in Figma first (frames "Add fellows" 0 to 3 and three state frames).
- **Server** (`fellow_import.py`): `template`, `check`, `recheck`, `add`. The upload is read from memory and never stored. `check` creates nothing; `add` checks the rows again, then creates each account inside a savepoint so one bad row cannot leave a half-made user. Project Managers and IT may add fellows, coordinators and state managers to any state; a State Manager may add fellows to their own state only, enforced here and not by hiding the button.
- Row checks: name, mobile (10 digits, not already an account, not repeated in the file), email (valid, unique; no email gives the usual `roster.invalid` address, and two people with the same name must have emails), Bar Council ID for fellows, state and district (a near miss such as "Mumbay" offers "Use Mumbai"), language, coordinator. At most 500 rows.
- The check screen's progress is a plain "Checking…" bar, not a row count, because the server answers once. Cancel drops the answer; nothing had been created.
- 70 new strings in all 11 catalogues (1,396 each).
- Tests: `test_fellow_import` (16). The row checks were run against a stub of Frappe; the full set has not been run on a bench.
- Not done: nothing here deletes or changes existing users; a mobile number already on an account is reported, never overwritten.

### Fellows apply to join; their State Manager approves (4 Dec 2026)
- **Apply to join** (`/fellowship/apply`, linked from the login screen): full name, WhatsApp number, Bar Council ID (optional), state, district, email (optional), app language. The number is proven with a WhatsApp code inside the form before "Send application" unlocks. Designed in Figma first ("Fellow applications · phone" and "· office" rows).
- **Fellow Application** DocType holds each application (Waiting, Approved, Rejected). A State Manager sees their own state; the central team, Project Manager and IT see all states, read-only. Nobody below IT can delete one.
- **Approval** (`/fellowship/office/fellows/applications`, a Fellows/Applications switch on the Fellows page, a count on the Fellows sidebar item, a banner on the State Manager's home): only the State Manager of the applicant's state approves or rejects. Approving creates the fellow's login (Samvidhaan Fellow role, state, district, language); rejecting needs a reason.
- **Telling the applicant**: an email in their chosen language if they gave one, sent through Frappe's outgoing Email Account (set up Brevo SMTP there; the key never goes in the repo). Either way, logging in shows "Waiting for approval" or "Application not approved" with the reason, after the WhatsApp code proves the number. Login still says nothing about a number before that code.
- **Bar Council ID is optional for fellows everywhere**: `onboarding.validate_user`, the bulk import check and the missing-details report no longer ask for it.
- `otp.py`: the send and check steps are shared (`send_code`, `check_code`) so the form uses the same rate limits, lockouts and channels as login.
- 55 new strings in all 11 catalogues (1,451 each).
- Tests: `test_applications` (6). Not yet run on a bench. Front end checked in a browser against mocked responses.

### New partner names were rejected on save (5 Dec 2026)
- A fellow typing a partner that is not in the list got "Could not find Partner organisation". Frappe v15 checks Link fields (`Document._validate_links`) before it runs `before_validate`, so the hook that adds the name as a Pending partner never got to run. The unit tests called `adopt` directly and missed it.
- LLP Session and Client Counselling now adopt the name from `_validate_links` (`partners.LinkAdopter`), on insert and on save. Pre Litigation Support keeps the hook: its partner field is Data, not a Link.
- A pending partner takes the record's state, else the fellow's, else the saver's, so a State Manager planning for a fellow works too.
- Tests: `test_partners` gains a link-check case. Not yet run on a bench.
