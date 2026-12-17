# Nyaaya Samvidhaan Fellowship Tool

Field companion + case management tool for ~40 Samvidhaan Fellows (practising district lawyers) across Karnataka, Bihar, Maharashtra, scaling to 150. Built by Mahathaan Technologies for Nyaaya (Vidhi Centre for Legal Policy, Section 8 non-profit).

**Nyaaya's mission is SARAL — Simple, Actionable, Reliable, Accessible Legal information.** This tool serves that mission. Every design decision should be judged against it.

## Reference documents

Read these before building any module. They are the source of truth over anything summarised here.

- `docs/architecture.pdf` — full field-level spec for all four layers, roles, and user journey
- `docs/brand-guidelines.pdf` — Nyaaya branding and content licence terms (contractual)
- `docs/workflow.png` — end-to-end flow diagram
- Brand reference: **https://nyaaya.org** — match its visual language: clean, warm, icon-led, generous whitespace, plain language

## Visual reference — wireframe

`docs/wireframe-reference.png` is the design north star for the app (now Vue — the Figma file is the current design). It shows the intended look and screen flow. Treat it as **direction, not spec** — the field lists in docs/architecture.pdf and the build specs override it wherever they differ.

**Two hard cautions:**
- The wireframe is greyscale placeholder. It is NOT the Nyaaya palette. Real colours come from nyaaya.org and the Nyaaya style guide — pull them before styling anything.
- The wireframe's form screens (Awareness steps, Counselling, etc.) are approximate. Build forms from the architecture field lists, not from the picture. The picture is missing and inventing fields.

### Screen-to-milestone map

Do NOT build all of this at once. Build the screen only when its milestone is active, one screen per review cycle, never unattended.

**Milestone 1 — Awareness (current):** backend + Frappe desk forms only. None of the wireframe's phone screens. The wireframe does not change the M1 plan.

**Milestone 2 — app shell + auth + Fellow flow (Vue, replaced the React PWA):**
- Auth flow (splash → phone → OTP → role loader) — wire to the existing send_otp/verify_otp
- Bottom-tab navigation (Home, Cases, Add, Alerts, Profile)
- Fellow Dashboard (2.1)
- Awareness multi-step form (A1–A4) — fields from architecture, not the frame
- Offline states (offline banner, sync-pending, last-synced)

**Milestone 3 — remaining roles + client journey:**
- State Manager, Central Team, IT/Admin dashboards (2.2–2.4)
- Cases list + client profile + client details + notes/activities (3.1–3.4)
- Client journey tracker (Awareness → Counselling → Pre-Litigation → Litigation → Closed)

**Milestone 4 — remaining layers + support modules:**
- Counselling, Pre-Litigation, Litigation forms (B, C, D) — Litigation carries the eCourts integration, the hardest piece
- Notifications, Documents, Reports, Profile/Settings (5.1–5.5)

### Rule for building from the wireframe
Hand Claude Code ONE screen at a time: "build screen 2.1 Fellow Dashboard to match docs/wireframe-reference.png, using the real data from the LLP Session DocType." Review each before the next. UI is where unsupervised generation produces slop — this is the one place auto-accept is banned.

## Non-negotiables

1. **Use the skills.** Apply the project skills — caveman, frappe, frontend, backend, ponytail — on every piece of code. Read the skill before writing, every time. Not optional.
2. **No AI slop.** No generic component soup, no speculative abstractions, no placeholder comments. Every line justifies itself. If a file reads generated rather than written, rewrite it.
3. **Offline-first.** Fellows work in districts with no signal. Every form fillable and savable offline, syncing when the network returns.
4. **21 languages.** Every string translatable from the login screen onward. No hardcoded English.
5. **Lightweight.** Mid-range Android phones on 2G-3G. Bundle size and cold-start are features.
6. **Brand guidelines are contractual.** Breaching them breaches the MoU.

## Roles and access

Hierarchy: **Central Team (Nyaaya)** → **State Managers** → **Samvidhaan Fellows**, with **Central Team IT / Super Admin** alongside.

| Role | Permissions |
|---|---|
| Samvidhaan Fellow | Add, edit, replace own data. **Cannot delete.** |
| State Manager | Everything within their state; validates fellows' layer transitions |
| Central Team | View dashboards — national, state, district |
| Central Team IT / Super Admin | National update, delete, replace |

Enforce in Frappe permissions **server-side**, never only in the UI. A fellow must never see another state's data. Deletion is structurally unavailable to fellows — this is a legal-records system.

## The four layers (client-facing work)

The heart of the product. A person enters at Layer 1 and may progress through to Layer 4. At the end of each layer the fellow marks which layer the person moves to next, **and/or the State Manager validates it**. Potential clients flow into a shared database across layers.

### Layer 1 — Awareness / Legal Literacy Programmes
Kind of engagement (dropdown) · session name · partner organisation (type + name) · session details (fellow, kind of work, number of attendees, participant profile) · fellow's inputs on challenges and systemic problems identified · success questionnaire (active participation, questions asked, repeat session requested) · **GIS-tagged photo as proof of session** · optional participant survey uploaded offline (doc/video/audio)

### Layer 2 — Client Counselling
Fellow name · client details: name, age, gender, religion, EWS/SC/ST, literacy level, occupation, disability, location, how the aggrieved person reached us · subject and case details: nature of support, subject matter (both dropdowns)

### Layer 3 — Pre-Litigation Support
Support requests, approval step, action taken, supporting documents. Feeds Layer 4 or closes.

### Layer 4 — Client Litigation
Client details (as Layer 2) · case details: date of allotment to Nyaaya, nature of litigation, subject matter, stage at onboarding, any other counsel, applicable sections and acts · **eCourts API integration**: court name, case number, date of filing · whether there is scope for ADR · case monitoring · documents: vakalatnama, consent form, others

## Organisational work

- **Videos** — localised awareness materials. Fellow uploads raw → PM/editor feedback loop → Nyaaya branding → publish
- **Ask Nyaaya** — PM assigns question → fellow drafts → PM legal review → answer sent → threaded follow-ups → export to Sheets

## Dashboards

Every layer and activity converges into role-scoped dashboards: **national** (Central Team), **state** (State Manager), **district**. Plus a coordinator calendar showing their fellows' hearings.

Dashboards are for oversight, not decoration. Show what needs action: pending validations, upcoming hearings, overdue reports, unanswered questions.

## Open questions — ask, don't invent

The architecture doc marks several items "to be discussed together". Do not guess:
- What national-level team content is visible
- What State Managers see
- What Samvidhaan Fellows see
- "Review and monitoring ??" on the potential-client database
- Whether the Layer 1 participant survey is required or optional

Flag these to the client rather than inventing behaviour.

## Offline-first

- Every form fillable and savable **fully offline**
- Queue writes locally (IndexedDB), sync when network returns
- Photo and document uploads queue too — never block a form on an upload
- Show sync state honestly: pending, syncing, synced, failed. Never fake success
- Conflicts: last-write-wins per field, but flag for State Manager review rather than silently overwriting
- Service worker caches app shell and reference data (dropdowns, taxonomies) aggressively
- Test with network off and on a throttled connection before calling anything done

## Languages

21 Frappe languages, from the first screen. Every user-facing string through Frappe's translation layer — `_()` server-side, translation hook client-side. Nyaaya already publishes in Hindi (hindi.nyaaya.org) and Kannada (kannada.nyaaya.org); match their terminology where it exists. Test in Hindi, Kannada, and Marathi (the fellowship states) plus one long-string language to catch layout breakage.

## Brand (contractual)

From `docs/brand-guidelines.pdf`:

- Nyaaya content is **CC BY-NC-SA 2.5 IN**. Attribution must be prominent. Never behind a paywall or restricted access. Derived content carries the same licence with no added restrictions
- Logo must stay **intact**, correctly placed, official palette or reversed to white, with adequate clear space
- Nyaaya's logo **equal in size and profile** to any other contributor's
- **Final logo usage needs Nyaaya's approval before publication**
- Brand names (`Nyaaya`, `न्याया`, `ನ್ಯಾಯ`) and social handles only per MoU or explicit written permission
- Digital uses of name or logo need a **linkback to nyaaya.org**
- Credit as **Knowledge partner** (content contribution) or **Brand partner** (co-creation)

## Design bar

Match nyaaya.org's language: clean, warm, icon-led, generous whitespace, plain words over jargon. Restrained type scale, real spacing rhythm, no decorative noise.

Fellows use this one-handed, outdoors, in sunlight, often in a hurry. Large tap targets, high contrast, forms that survive interruption. Prefer system fonts and CSS over JS animation libraries. If a screen looks like a generic admin template, it is wrong.

## Data sensitivity

Holds legal case data about vulnerable people — women, children, SC/ST, persons with disabilities — plus caste, religion, disability, and literacy fields. **DPDP Act 2023 applies.**

Role-based access server-side. Encrypted transmission. No personal data in logs, commits, or error messages. **GIS photo data is location-sensitive** — a location tag on a woman seeking help against an abuser is dangerous if leaked. Treat accordingly. Never commit credentials; everything in `site_config.json`, gitignored.

## Stack and environment

- **Backend:** Frappe v15 (Python), Docker via frappe_docker devcontainer
- **Frontend:** Vue 3 + vue-router + Oat CSS, in `frontend/`, served by Frappe at `/fellowship`. Build: `cd frontend && npm ci && npm run build` writes `fellowship_tool/public/app/` and `fellowship_tool/www/fellowship.html` (both committed, so the server needs no Node)
- **Login OTP:** WhatsApp Cloud API (Meta) directly; MSG91 SMS as the other channel. Glific is dropped
- **Court data:** eCourts via third-party API — **no official API exists**
- App: `fellowship_tool` · Module: `nyaaya_fellowship` · Site: `samvidhaan.localhost:8000` · Python 3.14

```bash
docker compose -f .devcontainer/docker-compose.yml start   # or stop
docker exec -it devcontainer-frappe-1 bash
cd frappe-bench && bench start
```

After any Python edit: `bench --site samvidhaan.localhost clear-cache`, then restart the console. Editing a file does NOT hot-reload an open console.

## Current state

**Done:** Phone + OTP login, end to end: Vue login, code and success screens at `/fellowship/login`; `otp.py` sends by WhatsApp Cloud API, MSG91, or (developer mode only) the bench console.

**WhatsApp test number:** free-form text only reaches a phone that messaged the business number in the last 24 h (Meta error 131047). For real users, get an approved authentication template and set `whatsapp_template_name`.

**Next:** fellow home, then the forms. The `OTP Request` DocType is unused now; remove it with a migrate when convenient.

## Conventions

- **Phone:** always `918015320210` — country code, no `+`, no spaces. Frontend prepends `91`; fellows type 10 digits
- **Dates:** always `frappe.utils.now_datetime()` / `get_datetime()`. Never raw `datetime.now()` in Frappe
- **Field types:** `mobile_number` must be **Data** (Phone rejects the bare format); `expires_at` must be **Datetime** (Date strips time → instant expiry)
- **DocType field-type changes must be made in the UI** — console `set_value` on DocField does not persist
- `login_manager` exists only in a real web request — guard with `hasattr(frappe.local, "login_manager")`
- **eCourts has no official API.** Manual entry is a first-class path everywhere, never a hidden fallback

## Config keys (site_config.json)

`whatsapp_token` · `whatsapp_phone_number_id` · `whatsapp_template_name` (optional) · `whatsapp_template_lang` (optional, default `en`) · `msg91_auth_key` · `msg91_template_id` · `otp_channel` (optional: `whatsapp`, `msg91` or `dev`) · `google_service_account` (optional: the service-account JSON key; turns on the managers' Google calendars)

Set with `bench --site samvidhaan.localhost set-config KEY "VALUE"`

## Debt before real users

- Most real fellows have no `mobile_no`; they cannot log in until it is filled
- WhatsApp: approved authentication template + permanent system-user token

## Working style

- Explain what broke and why, not just the fix
- Flag client-side blockers plainly rather than coding around them
- When the spec says "to be discussed", ask — don't invent