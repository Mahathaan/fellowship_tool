# Build Spec — Awareness (re-map) + Counselling + Client Onboarding

Read CLAUDE.md first. Rebuild/modify three DocTypes in module `nyaaya_fellowship` to match the client's real Google Forms exactly. Backend + Frappe desk forms, working end to end. Use project skills. Hard rules: any phone/number = Data not Phone; any date-with-time = Datetime, plain dates = Date; Fellows can create/edit but NEVER delete; no invented fields beyond what's listed. After each DocType, run `bench --site samvidhaan.localhost migrate` and confirm clean.

## Fellow field — applies to ALL THREE DocTypes
`fellow` is a **Link to User**, required — NOT a Select of names. Default it to the logged-in user (`frappe.session.user`). For users whose only role is Samvidhaan Fellow, make it read-only so a fellow can only log their own records. State Managers and above can pick any fellow. This matches the existing permission scoping.

## 1. LLP Session — MODIFY to match the real Awareness form

Replace the existing field set with exactly these, grouped by Section Break in this order.

**Header**
- `fellow` — Link to User, reqd (see Fellow field rule above)
- `partner_organisation` — Data (free text short answer — NOT a Link here)
- `point_of_contact` — Data (name and number)
- `session_date` — Date, reqd
- `venue` — Data, reqd
- `number_of_attendees` — Int, reqd
- `topic` — Small Text, reqd (Topic of Awareness Session/Discussion)

**Scope of Engagement**
- `kind_of_engagement` — Select, reqd. Options: Community Legal Awareness Session; Community Champion Legal Awareness Session; Panel Discussion Participation; Stakeholder Meeting/Consultation/Roundtable discussion; Other
- `kind_of_engagement_other` — Data, depends_on kind_of_engagement == Other
- `participants_profile` — Select, reqd. Options: Students/Children; Women's group; Persons with disability; Local Authorities; Senior Citizens; SC/ST/OBC communities; Musahar community; Community (Men, Women, Children- all together); Other
- `participants_profile_other` — Data, depends_on participants_profile == Other

**Immediate Outcome / Feedback**
- `participant_learnings` — Small Text (what participants learned/asked/expressed)
- `follow_up_required` — Select: Yes, No
- `follow_up_steps` — Select, depends_on follow_up_required == Yes. Options: Connect to Legal Aid; Client counselling; Schedule follow-up session; Refer to authority; Other
- `challenges_learnings` — Small Text
- `systemic_issues` — Small Text

**Documentation**
- `photos` — Attach
- `feedback_videos` — Attach
- `attendance_sheet` — Attach

Keep `status` (Select: Planned, Conducted, Reported; default Planned) and keep `state`/`district` fields for permission scoping even though the form omits them — populate from the fellow or leave editable. Naming: LLP-{YYYY}-{#####}.

## 2. Client Counselling — NEW DocType

Fill after every client counselling.

- `fellow` — Link to User, reqd (see Fellow field rule above)
- `date_of_counselling` — Date, reqd
- `partner_organisation` — Data (If Any)
- `venue_location` — Select. Options: CNLU Legal Aid Clinic; Didi Adhikaar Kendra; Awareness Session; Field visit; Other
- `venue_other` — Data, depends_on venue_location == Other
- `mode_of_interaction` — Select. Options: In-Person; Phone; Online; Other
- `mode_other` — Data, depends_on mode_of_interaction == Other

Naming: CC-{YYYY}-{#####}. Same permissions as LLP Session. Add `state`/`district` for scoping.

## 3. New Client Onboarding — NEW DocType (part of Litigation; NO eCourts yet)

Basic onboarding capture for litigation by fellows. eCourts API is OUT of scope for this milestone.

- `fellow` — Link to User, reqd (see Fellow field rule above)
- `date_of_allotment` — Date, reqd (Date of allotment of case)
- `case_referred_by` — Data (Partner Organisation, e.g. CNLU, Jeevika)
- `district_block_location` — Data, reqd
- `mode_of_interaction` — Select, reqd. Options: In-Person; Mobile/Telephone; Didi Adhikar Kendra; CNLU Legal Aid Clinic; Online; Referral; Other
- `mode_other` — Data, depends_on mode_of_interaction == Other

Naming: ONB-{YYYY}-{#####}. Same permissions and scoping.

## After all three
Reuse the existing permission hooks (Fellow no-delete, state scoping). Update the seed script if present so each new DocType has 2-3 demo rows for the dashboard. Print a summary and the URLs to view each DocType's list.