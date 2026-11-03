"""Fill Engagement Kind and Participant Profile with the options the LLP Session
Select fields used to carry, under the same names, so every existing session's
value is already a valid link."""

import frappe

ENGAGEMENT_KINDS = [
	("Community Legal Awareness Session", "Community legal awareness session"),
	("Community Champion Legal Awareness Session", "Community champion session (e.g. Jeevika cadres, partner staff)"),
	("Panel Discussion Participation", "Panel discussion"),
	("Stakeholder Meeting/Consultation/Roundtable discussion", "Stakeholder meeting, consultation or roundtable"),
	("Other", "Other"),
]

PARTICIPANT_PROFILES = [
	("Students/Children", "Students or children", None),
	("Women's group", "Women's group", None),
	("Persons with disability", "Persons with disability", None),
	("Local Authorities", "Local authorities", None),
	("Senior Citizens", "Senior citizens", None),
	("SC/ST/OBC communities", "SC/ST/OBC communities", None),
	("Musahar community", "Musahar community", "Bihar"),
	("Community (Men, Women, Children- all together)", "Community (men, women and children)", None),
	("Other", "Other", None),
]


def execute():
	for order, (option, label) in enumerate(ENGAGEMENT_KINDS, start=1):
		_insert("Engagement Kind", option, label, order * 10)
	for order, (option, label, state) in enumerate(PARTICIPANT_PROFILES, start=1):
		_insert("Participant Profile", option, label, order * 10, state)


def _insert(doctype, option, label, order, state=None):
	if frappe.db.exists(doctype, option):
		return
	doc = frappe.get_doc({"doctype": doctype, "option": option, "label": label, "display_order": order})
	# "Other" stays last whatever is added later, until someone reorders it.
	if option == "Other":
		doc.display_order = 1000
	if state and frappe.db.exists("State", state):
		doc.append("states", {"state": state})
	doc.insert(ignore_permissions=True)


def check():
	"""Values on existing sessions that are not in the lists. Should be empty.

	bench --site <site> execute fellowship_tool.nyaaya_fellowship.patches.seed_form_options.check
	"""
	missing = {}
	for field, doctype in (("kind_of_engagement", "Engagement Kind"), ("participants_profile", "Participant Profile")):
		values = frappe.get_all("LLP Session", pluck=field, distinct=True)
		missing[field] = sorted(v for v in values if v and not frappe.db.exists(doctype, v))
	return missing
