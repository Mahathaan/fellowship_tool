"""Import Nyaaya's real reporting-form exports into the fellowship DocTypes.

	bench --site samvidhaan.localhost execute \\
		fellowship_tool.nyaaya_fellowship.import_forms.import_all \\
		--kwargs "{'folder': '/workspace/forms'}"

The folder holds the Google Form CSV exports exactly as downloaded:

	Copy of Karnataka 2026 Reporting Forms - Legal awareness Programmes.csv
	Copy of Karnataka 2026 Reporting Forms - Client Counselling Form.csv
	Copy of Karnataka 2026 Reporting Forms - Client onboarding form.csv
	Copy of Karnataka 2026 Reporting Forms - Case status update.csv
	Fellow Details - Sheet1.csv          (the roster; read from `roster.py` instead)

Idempotent: every row is hashed into `source_reference`, which is unique on each
DocType, so re-running skips what is already in. Nothing is ever overwritten —
a fellow who edits an imported record keeps their edit.

This is real case data about real people, including caste, religion, disability
and location. Run it on Nyaaya's own site only, never on a shared demo site, and
keep the CSVs out of the repository.
"""

import csv
import hashlib
import os

import frappe
from frappe.utils import get_datetime

from fellowship_tool.nyaaya_fellowship import roster
from fellowship_tool.nyaaya_fellowship.setup import DISTRICTS, _resolve_district

PREFIX = "Copy of Karnataka 2026 Reporting Forms - "
AWARENESS_CSV = PREFIX + "Legal awareness Programmes.csv"
COUNSELLING_CSV = PREFIX + "Client Counselling Form.csv"
ONBOARDING_CSV = PREFIX + "Client onboarding form.csv"
STATUS_CSV = PREFIX + "Case status update.csv"

# The forms are the Karnataka cohort's; the Bihar cohort reports elsewhere.
FORM_STATE = roster.KARNATAKA

# Every form asks for the fellow's name under the same bilingual heading.
FELLOW_COLUMN = (
	"Name of the Fellow or Consultant who has been allotted the case | "
	"ಪ್ರಕರಣವನ್ನು ಹಂಚಿಕೆ ಮಾಡಲಾದ ಫೆಲೋ ಅಥವಾ ಸಲಹೆಗಾರನ ಹೆಸರು"
)


def import_all(folder):
	"""Roster first, then the four forms. Returns a count per step."""
	frappe.flags.in_import = True
	counts = {"users": import_roster()}
	counts["awareness"] = import_awareness(folder)
	counts["counselling"] = import_counselling(folder)
	counts["onboarding"] = import_onboarding(folder)
	counts["case_updates"] = import_case_updates(folder)
	counts["linked_updates"] = link_case_updates()
	frappe.db.commit()
	frappe.flags.in_import = False
	for line in report_missing_login_details():
		print(f"[fellowship_tool] {line}")
	print(f"[fellowship_tool] imported {counts}")
	return counts


# --------------------------------------------------------------------------- roster


def import_roster():
	"""Create the fellowship's accounts. Existing accounts are left alone except
	for the state, district and role they are supposed to have."""
	created = 0
	for full_name, email, state, district, language, role, _aliases in roster.ROSTER:
		email = roster.email_for(full_name, email)
		first_name, _, last_name = full_name.partition(" ")
		if frappe.db.exists("User", email):
			user = frappe.get_doc("User", email)
		else:
			user = frappe.new_doc("User")
			user.email = email
			user.send_welcome_email = 0
			created += 1
		user.update(
			{
				"first_name": first_name,
				"last_name": last_name,
				"full_name": full_name,
				"user_type": "System User",
				"enabled": 1,
				"language": language,
				"assigned_state": state,
			}
		)
		if not user.get("roles"):
			user.append("roles", {"role": role})
		user.flags.ignore_permissions = True
		user.save()
		_set_district_defaults(user.name, state, district)
	frappe.db.commit()
	return created


def _set_district_defaults(user, state, district):
	"""The fellow's district, so an imported record with unreadable free-text
	location still lands somewhere real."""
	name = f"{state}-{district}"
	if not frappe.db.exists("District", name):
		return
	frappe.defaults.set_user_default("district", name, user)


def report_missing_login_details():
	"""Fellows who cannot log in yet: OTP login needs a mobile number, and the
	DocType needs an enrolment number before anyone edits the account by hand."""
	lines = []
	for full_name, email, *_rest in roster.ROSTER:
		address = roster.email_for(full_name, email)
		row = frappe.db.get_value("User", address, ["mobile_no", "bar_council_id"], as_dict=True)
		if not row:
			continue
		missing = [
			label
			for label, value in (("mobile number", row.mobile_no), ("Bar Council ID", row.bar_council_id))
			if not (value or "").strip()
		]
		if address.endswith(roster.PLACEHOLDER_DOMAIN):
			missing.append("email address")
		if missing:
			lines.append(f"{full_name}: missing {', '.join(missing)}")
	return lines


# --------------------------------------------------------------------------- forms


def import_awareness(folder):
	count = 0
	for row in _rows(folder, AWARENESS_CSV):
		fellow = _fellow(row)
		if not fellow:
			continue
		session_date = _date(row.get("Date of the Session")) or _date(row.get("Timestamp"))
		if not session_date:
			print(f"[fellowship_tool] awareness row has no readable date, skipped: {row.get('Venue')!r}")
			continue
		attendees = _int(row.get("Number of attendees"))
		doc = _new(
			"LLP Session",
			row,
			fellow,
			{
				"partner_organisation": _text(row.get("Partner Organisation")),
				"point_of_contact": _text(row.get("Point of contact (Name and Number)")),
				"session_date": session_date,
				"venue": _text(row.get("Venue")) or "Not recorded",
				"number_of_attendees": attendees,
				"topic": _text(row.get("Topic of Awareness Session/Discussion")) or "Not recorded",
				"participant_learnings": _text(
					row.get(
						"What did participants learn, ask, or express interest in? "
						"Were there recurring questions or issues?"
					)
				),
				"follow_up_required": _select(row.get("Follow-up Required"), ("Yes", "No")),
				"challenges_learnings": _text(row.get("Challenges/ Learnings from the Session")),
				"systemic_issues": _text(
					row.get(
						"Identified Systemic Issues (if any) (Short paragraph): E.g., “Participants "
						"reported denial of ration due to Aadhaar mismatch,” or “Police not registering "
						"FIRs in domestic violence cases. "
					)
				),
				"photos": _first_link(row.get("Photos")),
				"feedback_videos": _first_link(row.get("Feedback videos")),
				"attendance_sheet": _first_link(row.get("Attendance Sheet")),
				"status": "Reported",
			},
		)
		if not doc:
			continue
		_choose(
			doc,
			"kind_of_engagement",
			row.get("Kind of Engagement"),
			ENGAGEMENT_MAP,
			other_field="kind_of_engagement_other",
			default="Other",
			blank="Other",
		)
		_choose(
			doc,
			"participants_profile",
			row.get("Participants Profile"),
			PROFILE_MAP,
			other_field="participants_profile_other",
			default="Other",
			blank="Other",
		)
		_choose(
			doc,
			"follow_up_steps",
			row.get(
				"If yes, specify next steps (e.g., connect to legal aid, schedule follow-up session, "
				"refer to authority)"
			),
			FOLLOW_UP_MAP,
			other_field="follow_up_steps_other",
		)
		_save(doc, row.get(FELLOW_COLUMN), _extra_links(row))
		count += 1
	frappe.db.commit()
	return count


def _extra_links(row):
	"""The uploads beyond the first one, per attachment question."""
	extra = []
	for label in ("Photos", "Feedback videos", "Attendance Sheet"):
		links = [link.strip() for link in _text(row.get(label)).split(",") if link.strip()]
		if len(links) > 1:
			extra.append((f"Further {label.lower()}", ", ".join(links[1:])))
	return extra


def import_counselling(folder):
	count = 0
	for row in _rows(folder, COUNSELLING_CSV):
		fellow = _fellow(row)
		if not fellow:
			continue
		counselling_date = _date(row.get("Date of counselling")) or _date(row.get("Timestamp"))
		if not counselling_date:
			print("[fellowship_tool] counselling row has no readable date, skipped")
			continue
		doc = _new(
			"Client Counselling",
			row,
			fellow,
			{
				"date_of_counselling": counselling_date,
				"partner_organisation": _text(row.get("Partner Organisation (If Any)")),
				"client_name": _text(row.get("Name of the Client (mention Undisclosed in case of sensetive info)")),
				"client_phone": _text(row.get("Phone Number")),
				"client_address": _text(row.get("Address")),
				"gender": _select(
					row.get("Gender of client "), ("Female", "Male", "Transgender", "Prefer not to say")
				),
				"client_description": _text(row.get("Client's Description (please choose all that applies)")),
				"disability": _select(row.get("Disability"), ("Yes", "No", "Not Disclosed/NA")),
				"disability_type": _text(row.get("Type of Disability, if applicable")),
				"occupation": _text(row.get("Occupation/Source of Livelihood")),
				"literacy": _select(
					row.get("Is the client able to read and write without any assistance?"),
					("Yes", "No", "Maybe"),
				),
				"nature_of_support": _text(row.get("Nature of Support")),
				"subject_matter": _text(row.get("Subject Matter of the case")),
				"adr_scope": _select(
					row.get("Whether there is scope of alternative dispute resolution?"), ("Yes", "No", "Maybe")
				),
				"immediate_outcome": _text(row.get("Immediate Outcome")),
				"follow_up_required": _select(row.get("Follow-up Required?"), ("Yes", "No")),
				"follow_up_steps": _text(row.get("Is Yes, describe next steps briefly")),
				"case_description": _text(row.get("Brief description of the case or impact created ")),
				"case_description_english": _text(
					row.get("BRIEF DESCRIPTION (ENGLISH/GOOGLE TRANSLATE VERSION)")
				),
				"client_feedback": _text(row.get("Feedback from clients for the impact created")),
				"supporting_documents": _text(row.get("Relevant Supporting Documents")),
			},
		)
		if not doc:
			continue
		_choose(doc, "venue_location", row.get("Venue/Location"), VENUE_MAP, other_field="venue_other")
		_choose(
			doc,
			"mode_of_interaction",
			row.get("Mode of Interaction"),
			{"in-person": "In-Person", "phone": "Phone", "online": "Online"},
			other_field="mode_other",
		)
		_save(doc, row.get(FELLOW_COLUMN))
		count += 1
	frappe.db.commit()
	return count


def import_onboarding(folder):
	count = 0
	for row in _rows(folder, ONBOARDING_CSV):
		fellow = _fellow(row)
		if not fellow:
			continue
		allotment_date = _date(row.get("Date of allotment of case")) or _date(row.get("Timestamp"))
		if not allotment_date:
			print("[fellowship_tool] onboarding row has no readable date, skipped")
			continue
		location = _district(row.get("District/Block/Location"), fellow)
		doc = _new(
			"New Client Onboarding",
			row,
			fellow,
			{
				"date_of_allotment": allotment_date,
				"case_referred_by": _text(
					row.get("Case referred by (Partner Organisation Eg- SJS, Hasirudala)")
				),
				"district_block_location": location,
				"client_name": _text(row.get("Name of the Client (mention Undisclosed in case of sensitive info)")),
				"age_or_dob": _text(row.get("Age/Date of Birth (DD/MM/YYYY)")),
				"client_phone": _text(row.get("Phone Number")),
				"alternative_contact": _text(
					row.get("Alternative Contact/Reference Person (if applicable) with Contact")
				),
				"client_address": _text(row.get("Address")),
				"gender": _select(
					row.get("Gender of client "), ("Female", "Male", "Transgender", "Prefer not to say")
				),
				"client_description": _text(row.get("Client's Description (please choose all that applies)")),
				"disability": _select(row.get("Disability"), ("Yes", "No", "Not Disclosed/NA")),
				"disability_type": _text(row.get("Type of Disability, if applicable")),
				"occupation": _text(row.get("Occupation/Source of Livelihood")),
				"literacy": _select(
					row.get("Is the client able to read and write without any assistance?"),
					("Yes", "No", "Maybe"),
				),
				"case_support_required": _text(row.get("Case Support Required")),
				"subject_matter": _text(row.get("Subject Matter of the case")),
				"applicable_law": _text(row.get("Applicable Law")),
				"case_stage": _text(row.get("Stage of matter at Onboarding time")),
				"other_counsel": _text(row.get("Any other engaged counsel (If yes, mention details)")),
				"court_name": _text(row.get("Court (District, Court Name) Eg- Davanagere District Court")),
				"case_number": _text(row.get("Case Number")),
				"date_of_filing": _date(row.get("Date of filing")),
				"adr_scope": _select(
					row.get("Whether there is scope of alternative dispute resolution?"), ("Yes", "No", "Maybe")
				),
				"immediate_next_steps": _text(
					row.get(
						"Immediate Next Steps (e.g., file bail application, follow up with DLSA, "
						"gather evidence, draft representation)"
					)
				),
				"tentative_timeline": _text(row.get("Tentative timeline for next steps")),
				"partner_coordination": _select(
					row.get("Any coordination needed with partner organisation"), ("Yes", "No")
				),
				"partner_name": _text(row.get("If yes, specify partner name")),
				"vakalatnama_executed": _select(
					row.get("Is a Vakatnama executed?"), ("Yes", "No", "Not Applicable")
				),
				"consent_form_signed": _select(row.get("Is Consent Form signed?"), ("Yes", "No")),
				"consent_form_url": _text(row.get("Consent Forms")),
				"vakalatnama_url": _text(row.get("Vakalatnama")),
				"documents_collected": _text(row.get("List of Documents collected")),
				"case_documents_url": _text(row.get("Relevant Case Documents")),
			},
		)
		if not doc:
			continue
		_choose(
			doc,
			"mode_of_interaction",
			row.get("Mode of Interaction"),
			ONBOARDING_MODE_MAP,
			other_field="mode_other",
			default="Other",
			blank="Other",
		)
		_save(doc, row.get(FELLOW_COLUMN))
		count += 1
	frappe.db.commit()
	return count


def import_case_updates(folder):
	count = 0
	for row in _rows(folder, STATUS_CSV):
		fellow = _fellow(row)
		if not fellow:
			continue
		doc = _new(
			"Case Status Update",
			row,
			fellow,
			{
				"forum": _text(
					row.get(
						"Forum (High Court, District Court of _______) | "
						"ವೇದಿಕೆ (ಉಚ್ಚ ನ್ಯಾಯಾಲಯ, _______ ಜಿಲ್ಲಾ ನ್ಯಾಯಾಲಯ)"
					)
				)
				or "Not recorded",
				"case_title": _text(row.get("Case title | ಪ್ರಕರಣದ ಶೀರ್ಷಿಕೆ")) or "Not recorded",
				"client_name": _text(row.get("Name of the Client")),
				"case_number": _text(row.get("Case Number | ಪ್ರಕರಣ ಸಂಖ್ಯೆ")) or "Not recorded",
				"update_comment": _text(row.get("Update/Comment | ಅಪ್ಡೇಟ್/ಕಾಮೆಂಟ್")) or "Not recorded",
				"next_date": _date(row.get("Next Date | ಮುಂದಿನ ದಿನಾಂಕ")),
				"client_informed": _select(
					row.get(
						"Has the client been informed about the update? | "
						"ಅಪ್ಡೇಟ್ ಬಗ್ಗೆ ಕ್ಲೈಂಟ್‌ಗೆ ತಿಳಿಸಲಾಗಿದೆಯೇ?"
					),
					("Yes", "No"),
				),
				"documentation": _text(row.get("Relevant Documentation | ಸಂಬಂಧಿತ ದಾಖಲೆ")),
			},
		)
		if not doc:
			continue
		_save(doc, row.get(FELLOW_COLUMN))
		count += 1
	frappe.db.commit()
	return count


def link_case_updates():
	"""Point each status update at the onboarding record for the same case.

	Case numbers are typed by hand in both forms, so spacing, case and punctuation
	are ignored ("CRL.MISC 78/2026" matches "crl misc 78/2026"). A matter the two
	forms abbreviate differently stays unlinked rather than guessed, and only a
	match within the same fellow's own cases counts.
	"""
	cases = {}
	for row in frappe.get_all(
		"New Client Onboarding", fields=["name", "fellow", "case_number"], limit_page_length=0
	):
		key = (row.fellow, _case_key(row.case_number))
		if key[1]:
			cases.setdefault(key, row.name)

	linked = 0
	for row in frappe.get_all(
		"Case Status Update",
		filters={"onboarding": ("is", "not set")},
		fields=["name", "fellow", "case_number"],
		limit_page_length=0,
	):
		match = cases.get((row.fellow, _case_key(row.case_number)))
		if match:
			frappe.db.set_value("Case Status Update", row.name, "onboarding", match, update_modified=False)
			linked += 1
	frappe.db.commit()
	return linked


def _case_key(value):
	return "".join(ch for ch in (value or "").lower() if ch.isalnum())


# --------------------------------------------------------------------------- helpers


def _rows(folder, filename):
	path = os.path.join(folder, filename)
	if not os.path.exists(path):
		frappe.throw(f"Reporting form not found: {path}")
	with open(path, encoding="utf-8-sig", newline="") as handle:
		yield from csv.DictReader(handle)


def _new(doctype, row, fellow, values):
	"""A document for one form row, or None if that row is already imported."""
	reference = _reference(doctype, row)
	if frappe.db.exists(doctype, {"source_reference": reference}):
		return None
	doc = frappe.new_doc(doctype)
	doc.update(values)
	doc.fellow = fellow[1]
	doc.state = fellow[0][2]
	if doc.meta.has_field("district"):
		doc.district = _district(None, fellow)
	doc.reported_on = _timestamp(row.get("Timestamp"))
	doc.source_reference = reference
	return doc


def _reference(doctype, row):
	"""Identity of a form row: the whole row hashed. An edit in the sheet imports
	as a new record rather than silently replacing the reported one."""
	digest = hashlib.sha1(
		"\x1f".join(f"{key}={value}" for key, value in sorted(row.items()) if value).encode()
	).hexdigest()[:16]
	return f"{doctype}:{digest}"


def _save(doc, raw_fellow_name, extra_links=()):
	doc.flags.ignore_permissions = True
	doc.insert()
	# An Attach field holds one file; the awareness form lets a fellow upload a
	# whole set of photos. The rest are recorded rather than dropped.
	for label, links in extra_links:
		doc.add_comment("Comment", f"{label}: {links}")
	# Sessions run by more than one person name all of them in a single form field.
	# The DocType holds one fellow, so the others are recorded where a reader will
	# see them rather than dropped.
	if raw_fellow_name and _is_shared(raw_fellow_name):
		doc.add_comment("Comment", f"Reported by: {raw_fellow_name.strip()}")


def _is_shared(name):
	return any(sep in name for sep in ("&", ",")) and len(name.split()) > 2


def _fellow(row):
	"""(roster entry, user email) for the name typed on the form, or None.

	Unrecognised names are printed and their row skipped: guessing which fellow a
	record belongs to would put one fellow's client data in another's list.
	"""
	raw = (row.get(FELLOW_COLUMN) or "").strip()
	index = _ALIASES
	for candidate in _name_candidates(raw):
		entry = index.get(candidate)
		if entry:
			return entry, roster.email_for(entry[0], entry[1])
	if raw:
		print(f"[fellowship_tool] unknown fellow, row skipped: {raw!r}")
	return None


def _name_candidates(raw):
	"""The whole name first, then each name in a shared session's list."""
	yield raw.lower()
	for part in raw.replace("&", ",").split(","):
		part = part.strip().lower()
		if part:
			yield part


def _district(raw, fellow):
	"""Free-text location → District, falling back to where the fellow works."""
	entry = fellow[0]
	state = entry[2]
	resolved = _resolve_district((raw or "").strip(), state) if raw else None
	if resolved:
		return resolved
	fallback = f"{state}-{entry[3]}"
	return fallback if frappe.db.exists("District", fallback) else None


def _text(value):
	return (value or "").strip()


def _first_link(value):
	"""Attach fields hold one URL; the form lets a fellow upload several."""
	return _text(value).split(",")[0].strip()


def _int(value):
	digits = "".join(ch for ch in _text(value) if ch.isdigit())
	return int(digits) if digits else 0


def _date(value):
	"""Google Forms exports M/D/YYYY, but a few rows were typed D/M/YYYY and only
	give themselves away when the month is above 12. Anything still ambiguous or
	unparseable is left blank rather than guessed — a wrong hearing date is worse
	than a missing one."""
	value = _text(value).split(" ")[0]
	if not value:
		return None
	parts = value.split("/")
	if len(parts) != 3:
		return None
	try:
		month, day, year = (int(part) for part in parts)
	except ValueError:
		return None
	if month > 12 and day <= 12:
		month, day = day, month
	if not (1 <= month <= 12 and 1 <= day <= 31 and 2000 <= year <= 2100):
		return None
	return f"{year:04d}-{month:02d}-{day:02d}"


def _timestamp(value):
	value = _text(value)
	if not value:
		return None
	date_part, _, time_part = value.partition(" ")
	date = _date(date_part)
	if not date:
		return None
	return get_datetime(f"{date} {time_part or '00:00:00'}")


def _select(value, allowed):
	"""Only an exact option is kept. The forms let fellows type free text into
	several of these, and a half-matched category skews every dashboard count."""
	value = _text(value)
	return value if value in allowed else ""


def _choose(doc, fieldname, value, mapping, other_field=None, default="", blank=""):
	"""Map messy form text onto a Select, keeping the original in the "other" field
	whenever it did not map.

	`blank` is what a mandatory Select gets when the fellow left the question
	empty — "Other", never a guessed category, so the gap stays visible in the
	record and in any count built on it.
	"""
	raw = _text(value)
	choice = mapping.get(raw.lower())
	if not choice:
		for needle, option in mapping.items():
			if needle in raw.lower():
				choice = option
				break
	doc.set(fieldname, choice or (default if raw else blank))
	if other_field and not choice:
		doc.set(other_field, raw[:140] if raw else ("Not recorded" if blank else ""))


# Longest phrasings first: "community champion" must win over "community".
ENGAGEMENT_MAP = {
	"community champion": "Community Champion Legal Awareness Session",
	"panel discussion": "Panel Discussion Participation",
	"stakeholder": "Stakeholder Meeting/Consultation/Roundtable discussion",
	"roundtable": "Stakeholder Meeting/Consultation/Roundtable discussion",
	"community legal awareness": "Community Legal Awareness Session",
	"legal awareness": "Community Legal Awareness Session",
	"awareness": "Community Legal Awareness Session",
}

PROFILE_MAP = {
	"students/children": "Students/Children",
	"student": "Students/Children",
	"school": "Students/Children",
	"college": "Students/Children",
	"children": "Students/Children",
	"women's group": "Women's group",
	"women": "Women's group",
	"persons with disability": "Persons with disability",
	"local authorities": "Local Authorities",
	"senior citizen": "Senior Citizens",
	"sc/st/obc": "SC/ST/OBC communities",
	"musahar": "Musahar community",
	"community (men, women, children- all together)": "Community (Men, Women, Children- all together)",
}

FOLLOW_UP_MAP = {
	"connect to legal aid": "Connect to Legal Aid",
	"client counselling": "Client counselling",
	"schedule follow-up session": "Schedule follow-up session",
	"refer to authority": "Refer to authority",
}

VENUE_MAP = {
	"cnlu legal aid clinic": "CNLU Legal Aid Clinic",
	"didi adhikaar kendra": "Didi Adhikaar Kendra",
	"legal help desk": "Legal Help Desk",
	"mukta counselling centre": "Mukta Counselling Centre",
	"mukta counselling centres": "Mukta Counselling Centre",
	"awareness session": "Awareness Session",
	"field visit": "Field visit",
	"court": "Court",
	"chamber": "Chamber/Office",
	"office": "Chamber/Office",
}

ONBOARDING_MODE_MAP = {
	"in-person": "In-Person",
	"mobile/telephone": "Mobile/Telephone",
	"didi adhikar kendra": "Didi Adhikar Kendra",
	"cnlu legal aid clinic": "CNLU Legal Aid Clinic",
	"legal help desk": "Legal Help Desk",
	"mukta counselling centre": "Mukta Counselling Centre",
	"online": "Online",
	"referral": "Referral",
}

_ALIASES = roster.by_alias()
