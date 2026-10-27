"""Demo data for the Awareness layer, so the dashboard has something to show.

	bench --site samvidhaan.localhost execute fellowship_tool.nyaaya_fellowship.demo.seed_awareness

Idempotent: every record is looked up before it is inserted, so running twice
changes nothing. Everything here is invented — @example.com addresses, unassigned
phone numbers, made-up organisations — because this ships next to a system that
holds real data about vulnerable people. Never seed a production site.
"""

import frappe
from frappe.utils import add_days, nowdate

from fellowship_tool.nyaaya_fellowship.setup import (
	CENTRAL_ROLE,
	COORDINATOR_ROLE,
	FELLOW_ROLE,
	MANAGER_ROLE,
)

KARNATAKA = "Karnataka"
BIHAR = "Bihar"

ASHA = "asha.fellow@example.com"
RAVI = "ravi.fellow@example.com"
PRIYA = "priya.coordinator@example.com"

# Dev sites only; the module docstring already forbids seeding production.
DEMO_PASSWORD = "nyaaya@Demo1"

USERS = (
	{
		"email": ASHA,
		"first_name": "Asha",
		"last_name": "Kulkarni",
		"mobile_no": "919000000001",
		"assigned_state": KARNATAKA,
		# Fellows cannot be saved without an enrolment number — see onboarding.validate_user.
		"bar_council_id": "KAR/1042/2019",
		"role": FELLOW_ROLE,
	},
	{
		"email": RAVI,
		"first_name": "Ravi",
		"last_name": "Prasad",
		"mobile_no": "919000000002",
		"assigned_state": BIHAR,
		"bar_council_id": "BIH/2213/2020",
		"role": FELLOW_ROLE,
	},
	{
		"email": "meera.manager@example.com",
		"first_name": "Meera",
		"last_name": "Rao",
		"mobile_no": "919000000003",
		"assigned_state": KARNATAKA,
		"role": MANAGER_ROLE,
	},
	{
		"email": "sunil.manager@example.com",
		"first_name": "Sunil",
		"last_name": "Jha",
		"mobile_no": "919000000004",
		"assigned_state": BIHAR,
		"role": MANAGER_ROLE,
	},
	{
		"email": PRIYA,
		"first_name": "Priya",
		"last_name": "Singh",
		"mobile_no": "919000000005",
		"assigned_state": BIHAR,
		"role": COORDINATOR_ROLE,
	},
	{
		"email": "nidhi.central@example.com",
		"first_name": "Nidhi",
		"last_name": "Menon",
		"mobile_no": "919000000006",
		"assigned_state": "",
		"role": CENTRAL_ROLE,
	},
)

PARTNERS = (
	{
		"organisation_name": "Belagavi Mahila Samiti",
		"organisation_type": "CBO",
		"state": KARNATAKA,
		"district": "Karnataka-Belagavi",
		"contact_person": "Shobha Patil",
		"contact_number": "919000000011",
	},
	{
		"organisation_name": "Vidhi Shiksha Kendra",
		"organisation_type": "NGO",
		"state": KARNATAKA,
		"district": "Karnataka-Kalaburagi",
		"contact_person": "Imran Sheikh",
		"contact_number": "919000000012",
	},
	{
		"organisation_name": "Muzaffarpur Gram Vikas Sangh",
		"organisation_type": "NGO",
		"state": BIHAR,
		"district": "Bihar-Muzaffarpur",
		"contact_person": "Kiran Devi",
		"contact_number": "919000000013",
	},
)

# `days_ago` is relative to the run date; negative means upcoming.
SESSIONS = (
	{
		"topic": "Panchayat legal help desk",
		"kind_of_engagement": "Stakeholder Meeting/Consultation/Roundtable discussion",
		"participants_profile": "Local Authorities",
		"days_ago": -6,
		"fellow": ASHA,
		"state": KARNATAKA,
		"district": "Karnataka-Belagavi",
		"venue": "Gram Panchayat office, Kittur",
		"number_of_attendees": 0,
		"partner_organisation": "Belagavi Mahila Samiti",
		"point_of_contact": "Shobha Patil, 919000000011",
		"status": "Planned",
	},
	{
		"topic": "Know your maintenance rights",
		"kind_of_engagement": "Community Legal Awareness Session",
		"participants_profile": "Women's group",
		"days_ago": 2,
		"fellow": ASHA,
		"state": KARNATAKA,
		"district": "Karnataka-Belagavi",
		"venue": "Anganwadi hall, Kittur",
		"number_of_attendees": 42,
		"partner_organisation": "Belagavi Mahila Samiti",
		"point_of_contact": "Shobha Patil, 919000000011",
		"participant_learnings": "Most had never heard that a maintenance order can be executed. "
		"Several asked what an execution petition costs.",
		"follow_up_required": "Yes",
		"follow_up_steps": "Client counselling",
		"challenges_learnings": "Two women want help filing execution petitions.",
		"systemic_issues": "Maintenance orders exist on paper but are not enforced.",
		"status": "Reported",
	},
	{
		"topic": "Wages, muster rolls and MGNREGA",
		"kind_of_engagement": "Community Legal Awareness Session",
		"participants_profile": "Community (Men, Women, Children- all together)",
		"days_ago": 5,
		"fellow": RAVI,
		"state": BIHAR,
		"district": "Bihar-Muzaffarpur",
		"venue": "Community hall, Bochaha block",
		"number_of_attendees": 74,
		"partner_organisation": "Muzaffarpur Gram Vikas Sangh",
		"point_of_contact": "Kiran Devi, 919000000013",
		"participant_learnings": "Workers asked how to read a muster roll and who holds it.",
		"follow_up_required": "Yes",
		"follow_up_steps": "Refer to authority",
		"challenges_learnings": "The session ran long because attendance records were disputed on the spot.",
		"systemic_issues": "Muster rolls are not displayed at the worksite, so nobody can check "
		"whether their days were recorded.",
		"status": "Conducted",
	},
	{
		"topic": "The Domestic Violence Act, in plain words",
		"kind_of_engagement": "Community Legal Awareness Session",
		"participants_profile": "Women's group",
		"days_ago": 9,
		"fellow": ASHA,
		"state": KARNATAKA,
		"district": "Karnataka-Belagavi",
		"venue": "Zilla Parishad school, Belagavi",
		"number_of_attendees": 63,
		"partner_organisation": "Belagavi Mahila Samiti",
		"point_of_contact": "Shobha Patil, 919000000011",
		"participant_learnings": "Four anganwadi workers asked to be trained to explain this themselves.",
		"follow_up_required": "Yes",
		"follow_up_steps": "Schedule follow-up session",
		"challenges_learnings": "Plain-language handouts ran out in the first ten minutes.",
		"systemic_issues": "Protection officers are understaffed across the district. "
		"Complaints take weeks to reach one.",
		"status": "Reported",
	},
	{
		"topic": "Child marriage: the law and where to report it",
		"kind_of_engagement": "Community Champion Legal Awareness Session",
		"participants_profile": "Students/Children",
		"days_ago": 14,
		"fellow": RAVI,
		"state": BIHAR,
		"district": "Bihar-Muzaffarpur",
		"venue": "Government high school, Kanti",
		"number_of_attendees": 88,
		"partner_organisation": "Muzaffarpur Gram Vikas Sangh",
		"point_of_contact": "Kiran Devi, 919000000013",
		"participant_learnings": "Students knew the law. Not one knew a safe way to report.",
		"follow_up_required": "Yes",
		"follow_up_steps": "Client counselling",
		"challenges_learnings": "A teacher raised a case involving a student. Needs counselling, urgently.",
		"systemic_issues": "No confidential reporting route exists that does not go through the family.",
		"status": "Reported",
	},
	{
		"topic": "Pension and ration card clinic",
		"kind_of_engagement": "Stakeholder Meeting/Consultation/Roundtable discussion",
		"participants_profile": "Senior Citizens",
		"days_ago": 18,
		"fellow": ASHA,
		"state": KARNATAKA,
		"district": "Karnataka-Kalaburagi",
		"venue": "Taluk office grounds, Kalaburagi",
		"number_of_attendees": 28,
		"partner_organisation": "Vidhi Shiksha Kendra",
		"point_of_contact": "Imran Sheikh, 919000000012",
		"participant_learnings": "Several brought rejection slips they had never had read to them.",
		"follow_up_required": "Yes",
		"follow_up_steps": "Refer to authority",
		"challenges_learnings": "Half the group could not climb to the first-floor office. Ground floor next time.",
		"systemic_issues": "Applications keep failing on Aadhaar seeding mismatches that nobody "
		"at the taluk office will explain.",
		"status": "Reported",
	},
	{
		"topic": "Caste atrocity complaints: first steps",
		"kind_of_engagement": "Community Champion Legal Awareness Session",
		"participants_profile": "SC/ST/OBC communities",
		"days_ago": 23,
		"fellow": RAVI,
		"state": BIHAR,
		"district": "Bihar-Sitamarhi",
		"venue": "Collective's office, Sitamarhi town",
		"number_of_attendees": 31,
		"participant_learnings": "Members wanted to know how to contest the sections at the time of filing.",
		"follow_up_required": "Yes",
		"follow_up_steps": "Connect to Legal Aid",
		"challenges_learnings": "Trust in the local police station is low enough that some will not file at all.",
		"systemic_issues": "Police repeatedly record atrocity complaints under lesser sections.",
		"status": "Reported",
	},
	{
		"topic": "Filing an FIR, start to finish",
		"kind_of_engagement": "Community Legal Awareness Session",
		"participants_profile": "Students/Children",
		"days_ago": 29,
		"fellow": ASHA,
		"state": KARNATAKA,
		"district": "Karnataka-Kalaburagi",
		"venue": "Government first grade college, Kalaburagi",
		"number_of_attendees": 35,
		"partner_organisation": "Vidhi Shiksha Kendra",
		"point_of_contact": "Imran Sheikh, 919000000012",
		"participant_learnings": "Nobody had seen a copy of an FIR before. Walking through a real one changed the room.",
		"follow_up_required": "No",
		"challenges_learnings": "Ninety minutes was not enough to cover refusal to register.",
		"status": "Reported",
	},
	{
		"topic": "Land records and mutation",
		"kind_of_engagement": "Panel Discussion Participation",
		"participants_profile": "Community (Men, Women, Children- all together)",
		"days_ago": 35,
		"fellow": RAVI,
		"state": BIHAR,
		"district": "Bihar-Sitamarhi",
		"venue": "Block development office, Runnisaidpur",
		"number_of_attendees": 46,
		"participant_learnings": "Every dispute raised in the room traced back to one unresolved survey.",
		"follow_up_required": "Yes",
		"follow_up_steps": "Schedule follow-up session",
		"challenges_learnings": "Almost no women attended. The venue and the hour both worked against it.",
		"systemic_issues": "Mutation entries from the last survey are still unresolved.",
		"status": "Reported",
	},
	{
		"topic": "Property rights for daughters",
		"kind_of_engagement": "Community Legal Awareness Session",
		"participants_profile": "Women's group",
		"days_ago": 41,
		"fellow": ASHA,
		"state": KARNATAKA,
		"district": "Karnataka-Belagavi",
		"venue": "Mahila Samiti hall, Belagavi",
		"number_of_attendees": 51,
		"partner_organisation": "Belagavi Mahila Samiti",
		"point_of_contact": "Shobha Patil, 919000000011",
		"participant_learnings": "Several of their fathers and brothers came too, and stayed to argue.",
		"follow_up_required": "Yes",
		"follow_up_steps": "Schedule follow-up session",
		"challenges_learnings": "Family pressure to sign away shares came up repeatedly.",
		"systemic_issues": "The 2005 amendment is widely known by name and widely ignored in practice.",
		"status": "Reported",
	},
)


CLIENTS = (
	{
		"client_name": "Lakshmi B",
		"first_fellow": ASHA,
		"state": KARNATAKA,
		"district": "Karnataka-Belagavi",
		"age": 34,
		"gender": "Female",
		"social_category": "SC",
		"literacy_level": "Primary",
		"occupation": "Agricultural labourer",
		"how_they_reached_us": "Awareness Session",
		"current_layer": "Pre-Litigation",
	},
	{
		"client_name": "Ramesh Sahni",
		"first_fellow": RAVI,
		"state": BIHAR,
		"district": "Bihar-Muzaffarpur",
		"age": 41,
		"gender": "Male",
		"social_category": "OBC",
		"literacy_level": "Secondary",
		"occupation": "MGNREGA worker",
		"how_they_reached_us": "Partner Referral",
		"current_layer": "Litigation",
	},
	{
		"client_name": "Sunita Devi",
		"first_fellow": RAVI,
		"state": BIHAR,
		"district": "Bihar-Sitamarhi",
		"age": 27,
		"gender": "Female",
		"social_category": "General",
		"literacy_level": "Illiterate",
		"occupation": "Homemaker",
		"how_they_reached_us": "Walk-in",
		"current_layer": "Litigation",
	},
)


COUNSELLINGS = (
	{
		"fellow": ASHA,
		"days_ago": 3,
		"state": KARNATAKA,
		"district": "Karnataka-Belagavi",
		"partner_organisation": "Belagavi Mahila Samiti",
		"client": "Lakshmi B",
		"venue_location": "Awareness Session",
		"mode_of_interaction": "In-Person",
	},
	{
		"fellow": RAVI,
		"days_ago": 8,
		"state": BIHAR,
		"district": "Bihar-Muzaffarpur",
		"client": "Ramesh Sahni",
		"venue_location": "Didi Adhikaar Kendra",
		"mode_of_interaction": "In-Person",
	},
	{
		"fellow": RAVI,
		"days_ago": 16,
		"state": BIHAR,
		"district": "Bihar-Sitamarhi",
		"client": "Sunita Devi",
		"venue_location": "Other",
		"venue_other": "Caller's home village, over the phone",
		"mode_of_interaction": "Phone",
	},
)

ONBOARDINGS = (
	{
		"fellow": ASHA,
		"days_ago": 4,
		"state": KARNATAKA,
		"case_referred_by": "Belagavi Mahila Samiti",
		"district_block_location": "Karnataka-Belagavi",
		"client": "Lakshmi B",
		"mode_of_interaction": "Referral",
	},
	{
		"fellow": RAVI,
		"days_ago": 11,
		"state": BIHAR,
		"case_referred_by": "CNLU",
		"district_block_location": "Bihar-Muzaffarpur",
		"client": "Ramesh Sahni",
		"mode_of_interaction": "CNLU Legal Aid Clinic",
		"cnr_number": "BRMZ010012342024",
		"court_name": "Civil Court, Muzaffarpur",
		"case_number": "MC/482/2024",
		"case_stage": "Evidence",
		"hearing_in_days": 3,
	},
	{
		"fellow": RAVI,
		"days_ago": 21,
		"state": BIHAR,
		"case_referred_by": "Jeevika",
		"district_block_location": "Bihar-Sitamarhi",
		"client": "Sunita Devi",
		"mode_of_interaction": "Didi Adhikar Kendra",
		"cnr_number": "BRST020034562024",
		"court_name": "District Court, Sitamarhi",
		"case_number": "DC/119/2024",
		"case_stage": "Appearance",
		"hearing_in_days": 9,
	},
)

PRELITIGATIONS = (
	{
		"fellow": ASHA,
		"days_ago": 6,
		"state": KARNATAKA,
		"district": "Karnataka-Belagavi",
		"client_name": "Lakshmi B",
		"client": "Lakshmi B",
		"support_requested": "Draft a demand letter for unpaid wages before approaching the labour officer.",
		"approval_status": "Approved",
		"action_taken": "Letter drafted and delivered; employer given 15 days.",
	},
	{
		"fellow": RAVI,
		"days_ago": 13,
		"state": BIHAR,
		"district": "Bihar-Muzaffarpur",
		"client_name": "Ramesh Sahni",
		"client": "Ramesh Sahni",
		"support_requested": "Help filing an RTI for missing MGNREGA muster rolls.",
		"approval_status": "Pending",
	},
	{
		"fellow": RAVI,
		"days_ago": 27,
		"state": BIHAR,
		"district": "Bihar-Sitamarhi",
		"client_name": "Sunita Devi",
		"client": "Sunita Devi",
		"support_requested": "Mediation attempt with in-laws before filing a DV complaint.",
		"approval_status": "Approved",
		"action_taken": "Two mediation sittings held; no agreement.",
		"outcome": "Moved to Litigation",
	},
)


def seed_awareness():
	users = _seed_users()
	partners = _seed_partners()
	sessions = _seed_sessions()
	clients = _seed_clients()
	counsellings = _seed_dated("Client Counselling", "date_of_counselling", COUNSELLINGS)
	onboardings = _seed_dated("New Client Onboarding", "date_of_allotment", ONBOARDINGS)
	prelitigations = _seed_dated("Pre Litigation Support", "date_of_request", PRELITIGATIONS)
	_assign_coordinator()
	frappe.db.commit()

	print(f"Users: {len(users)} created, {len(USERS) - len(users)} already there")
	print(f"Partner Organisations: {len(partners)} created, {len(PARTNERS) - len(partners)} already there")
	print(f"Clients: {len(clients)} created, {len(CLIENTS) - len(clients)} already there")
	print(f"LLP Sessions: {len(sessions)} created, {len(SESSIONS) - len(sessions)} already there")
	print(f"Client Counsellings: {len(counsellings)} created, {len(COUNSELLINGS) - len(counsellings)} already there")
	print(f"New Client Onboardings: {len(onboardings)} created, {len(ONBOARDINGS) - len(onboardings)} already there")
	print(f"Pre Litigation Support: {len(prelitigations)} created, {len(PRELITIGATIONS) - len(prelitigations)} already there")
	print(f"Demo users share the password {DEMO_PASSWORD!r} (dev sites only)")
	return {
		"users": users,
		"partners": partners,
		"sessions": sessions,
		"clients": clients,
		"counsellings": counsellings,
		"onboardings": onboardings,
		"prelitigations": prelitigations,
	}


def _seed_clients():
	"""One Client per demo person, keyed by name and state.

	The seed rows name their client by the person's name; `_seed_dated` swaps that
	for the record's id, so the tuples above stay readable.
	"""
	created = []
	for row in CLIENTS:
		if frappe.db.exists("Client", {"client_name": row["client_name"], "state": row["state"]}):
			continue
		doc = frappe.get_doc({"doctype": "Client", **row})
		doc.insert(ignore_permissions=True)
		created.append(doc.name)
	return created


def _client_id(name):
	return frappe.db.get_value("Client", {"client_name": name}, "name")


def _seed_dated(doctype, date_field, rows):
	"""The dated DocTypes are just a fellow, a date and a few fields, so one seeder does.

	Idempotent on (fellow, date): these have no natural key to match on.
	`hearing_in_days` becomes a future next_hearing_date so the calendar has rows.
	"""
	created = []
	for row in rows:
		on = add_days(nowdate(), -row["days_ago"])
		if frappe.db.exists(doctype, {"fellow": row["fellow"], date_field: on}):
			continue
		fields = {k: v for k, v in row.items() if k not in ("days_ago", "hearing_in_days")}
		if fields.get("client"):
			fields["client"] = _client_id(fields["client"])
		if "hearing_in_days" in row:
			fields["next_hearing_date"] = add_days(nowdate(), row["hearing_in_days"])
		doc = frappe.get_doc({"doctype": doctype, date_field: on, **fields})
		doc.insert(ignore_permissions=True)
		created.append(doc.name)
	return created


def _assign_coordinator():
	"""Priya coordinates both demo fellows; scopes the Coordinator dashboard."""
	for fellow in (ASHA, RAVI):
		if frappe.db.exists("User", fellow):
			frappe.db.set_value("User", fellow, "assigned_coordinator", PRIYA)


def _seed_users():
	from frappe.utils.password import update_password

	created = []
	for row in USERS:
		if not frappe.db.exists("User", row["email"]):
			doc = frappe.get_doc(
				{
					"doctype": "User",
					"user_type": "System User",
					"send_welcome_email": 0,
					"roles": [{"role": row["role"]}],
					**{k: v for k, v in row.items() if k != "role"},
				}
			)
			doc.insert(ignore_permissions=True)
			created.append(doc.name)
		# Every run: demo users must be able to log in to the PWA.
		update_password(row["email"], DEMO_PASSWORD)
	return created


def _seed_partners():
	created = []
	for row in PARTNERS:
		if frappe.db.exists("Partner Organisation", row["organisation_name"]):
			continue
		doc = frappe.get_doc({"doctype": "Partner Organisation", **row})
		doc.insert(ignore_permissions=True)
		created.append(doc.name)
	return created


def _seed_sessions():
	created = []
	for row in SESSIONS:
		if frappe.db.exists("LLP Session", {"topic": row["topic"]}):
			continue
		fields = {k: v for k, v in row.items() if k != "days_ago"}
		doc = frappe.get_doc(
			{
				"doctype": "LLP Session",
				"session_date": add_days(nowdate(), -row["days_ago"]),
				**fields,
			}
		)
		doc.insert(ignore_permissions=True)
		created.append(doc.name)
	return created


def purge_demo():
	"""Remove everything `seed_awareness` created.

	Run it once the site holds Nyaaya's real data — invented clients sitting next
	to real ones corrupt every count on every dashboard.

		bench --site samvidhaan.localhost execute \
			fellowship_tool.nyaaya_fellowship.demo.purge_demo

	Deletion is normally unavailable on these DocTypes; this runs as
	Administrator, which `permissions.is_unrestricted` allows.
	"""
	removed = {}
	demo_users = [row["email"] for row in USERS]
	# Layer records before Clients: a Client with a counselling record still linked
	# to it cannot be deleted, and the link is what makes the order matter.
	for doctype in ("LLP Session", "Client Counselling", "New Client Onboarding", "Pre Litigation Support"):
		names = frappe.get_all(doctype, filters={"fellow": ("in", demo_users)}, pluck="name")
		for name in names:
			frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)
		removed[doctype] = len(names)

	names = frappe.get_all("Client", filters={"first_fellow": ("in", demo_users)}, pluck="name")
	for name in names:
		frappe.delete_doc("Client", name, force=True, ignore_permissions=True)
	removed["Client"] = len(names)

	names = frappe.get_all(
		"Record Comment", filters={"author": ("in", demo_users)}, pluck="name"
	)
	for name in names:
		frappe.delete_doc("Record Comment", name, force=True, ignore_permissions=True)
	removed["Record Comment"] = len(names)

	for email in demo_users:
		if frappe.db.exists("User Google Calendar Connection", email):
			frappe.delete_doc(
				"User Google Calendar Connection", email, force=True, ignore_permissions=True
			)

	removed["Partner Organisation"] = 0
	for row in PARTNERS:
		if frappe.db.exists("Partner Organisation", row["organisation_name"]):
			frappe.delete_doc("Partner Organisation", row["organisation_name"], force=True, ignore_permissions=True)
			removed["Partner Organisation"] += 1

	# Sessions outlive the account. A browser still holding a deleted user's sid
	# gets DoesNotExistError on every page — the login screen never even renders —
	# so the sessions go first.
	frappe.db.sql("delete from tabSessions where user in %(users)s", {"users": tuple(demo_users)})

	removed["User"] = 0
	for email in demo_users:
		if frappe.db.exists("User", email):
			frappe.delete_doc("User", email, force=True, ignore_permissions=True)
			removed["User"] += 1

	frappe.db.commit()
	print(f"[fellowship_tool] purged demo data: {removed}")
	return removed
