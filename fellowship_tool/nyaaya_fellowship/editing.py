"""Changing a record after it was sent in.

The fellow who filed a record, or a State Manager in that state, can correct it.
When a fellow changes a record that was already checked, it waits for a check
again; a manager's correction stands. Frappe's Version log keeps every change,
and `changes` turns that log into "who changed what" for the record's page.
"""

import json
import re

import frappe
from frappe import _

from fellowship_tool.nyaaya_fellowship.permissions import FLAGGED, PENDING, VALIDATED, is_unrestricted
from fellowship_tool.nyaaya_fellowship.pwa import _options
from fellowship_tool.nyaaya_fellowship.records import FILE_TYPES, HIDDEN, LABELLED, LAYOUT
from fellowship_tool.nyaaya_fellowship.setup import MANAGER_ROLE
from fellowship_tool.nyaaya_fellowship.validation import CHECKED, EDITABLE, _close_flags, _doc, open_flags

# What the app's own forms ask. Other fields appear only if they already hold an
# answer, so old imported records can be corrected without padding every form.
FORM_FIELDS = {
	"LLP Session": (
		"partner_organisation", "point_of_contact", "session_date", "scheduled_date", "venue", "topic",
		"kind_of_engagement", "kind_of_engagement_other", "participants_profile", "participants_profile_other",
		"number_of_attendees", "participant_learnings", "follow_up_required", "follow_up_steps",
		"follow_up_steps_other", "challenges_learnings", "systemic_issues", "photos", "feedback_videos",
		"attendance_sheet", "district",
	),
	"Client Counselling": (
		"date_of_counselling", "partner_organisation", "venue_location", "venue_other", "mode_of_interaction",
		"mode_other", "subject_matter", "advice_given", "follow_up_required", "follow_up_steps",
		"follow_up_date", "supporting_documents",
	),
	"Pre Litigation Support": (
		"date_of_request", "partner_organisation", "support_requested", "action_taken", "outcome",
		"follow_up_required", "follow_up_date", "supporting_documents",
	),
	"New Client Onboarding": (
		"date_of_allotment", "case_referred_by", "district_block_location", "block_location",
		"mode_of_interaction", "mode_other", "case_type", "case_type_other", "cnr_number", "court_name",
		"case_number", "date_of_filing", "case_stage", "next_hearing_date", "petitioner", "respondent",
	),
}
# Answers that only make sense once the session is held.
AFTER = {
	"session_date", "number_of_attendees", "participant_learnings", "follow_up_required", "follow_up_steps",
	"follow_up_steps_other", "challenges_learnings", "systemic_issues", "photos", "feedback_videos", "attendance_sheet",
}
# The client's name belongs to the Client record.
FIXED = HIDDEN | {"client_name"}
DEPENDS = re.compile(r"""^eval:\s*doc\.(\w+)\s*==\s*["'](.+)["']\s*$""")


def can_edit(doc, user=None):
	"""Flagged fields have their own way back: the fellow fixes just those. Sent back
	with only written feedback, the record is edited here."""
	user = user or frappe.session.user
	if doc.doctype not in CHECKED or not frappe.has_permission(doc.doctype, "write", doc, user=user):
		return False
	if is_unrestricted(user) or MANAGER_ROLE in frappe.get_roles(user):
		return True
	if doc.get("fellow") != user:
		return False
	return doc.get("validation_status") != FLAGGED or not open_flags(doc.doctype, doc.name)


def _fields(doc):
	planned = doc.get("status") == "Planned"
	asked = set(FORM_FIELDS[doc.doctype])
	out = []
	for df in frappe.get_meta(doc.doctype).fields:
		if df.fieldtype in LAYOUT or df.fieldtype not in EDITABLE or df.hidden or df.read_only or df.fieldname in FIXED:
			continue
		if doc.doctype == "LLP Session" and df.fieldname in (AFTER if planned else {"scheduled_date"}):
			continue
		if df.fieldname in asked or doc.get(df.fieldname) not in (None, "", 0):
			out.append(df)
	return out


def _choices(df, doc):
	"""The list a Link field may pick from, as {value, label}."""
	state = doc.get("state")
	if df.options in LABELLED:
		rows = _options(df.options, state)
	elif df.options == "District":
		rows = [
			{"value": r.name, "label": r.district_name}
			for r in frappe.get_all("District", filters={"state": state}, fields=["name", "district_name"], order_by="district_name")
		]
	elif df.options == "Partner Organisation":
		rows = [{"value": n, "label": n} for n in frappe.get_list("Partner Organisation", filters={"state": state}, pluck="name", order_by="name", limit=0)]
	else:
		return None
	value = doc.get(df.fieldname)
	if value and value not in {r["value"] for r in rows}:
		# Hidden or renamed since: the record keeps its answer.
		rows.insert(0, {"value": value, "label": value})
	return rows


def _required(df, doc):
	if df.reqd:
		return True
	return doc.doctype == "LLP Session" and doc.status != "Planned" and df.fieldname in ("session_date", "number_of_attendees")


@frappe.whitelist()
def form(slug, name):
	"""The record's fields as inputs: value, choices and when each one applies."""
	doc = _editable(slug, name)
	fields = []
	for df in _fields(doc):
		depends = DEPENDS.match(df.depends_on or "")
		value = doc.get(df.fieldname)
		fields.append({
			"fieldname": df.fieldname,
			"label": _(df.label or df.fieldname),
			"type": df.fieldtype,
			"value": str(value) if df.fieldtype in ("Date", "Datetime") and value else value,
			"required": _required(df, doc),
			"options": [{"value": o, "label": _(o)} for o in (df.options or "").split("\n") if o]
			if df.fieldtype == "Select"
			else _choices(df, doc) if df.fieldtype == "Link" else None,
			"show_if": {"field": depends[1], "value": depends[2]} if depends else None,
		})
	return {
		"title": doc.get("venue") or doc.get("client_name") or doc.name,
		"modified": str(doc.modified),
		"checked": doc.get("validation_status") == VALIDATED and doc.get("fellow") == frappe.session.user,
		"fields": fields,
	}


@frappe.whitelist(methods=["POST"])
def save(slug, name, values, modified=None):
	doc = _editable(slug, name)
	if modified and str(doc.modified) != str(modified):
		frappe.throw(_("Someone else changed this record while you were editing. Open it again to see the latest."))
	values = frappe.parse_json(values) if isinstance(values, str) else (values or {})
	allowed = {df.fieldname: df for df in _fields(doc)}
	for fieldname, value in values.items():
		df = allowed.get(fieldname)
		if not df:
			frappe.throw(_("{0} cannot be changed here.").format(fieldname), frappe.PermissionError)
		if _required(df, doc) and value in (None, ""):
			frappe.throw(_("Fill in {0}.").format(_(df.label)))
		doc.set(fieldname, value if value != "" or df.fieldtype not in ("Date", "Datetime", "Int", "Link") else None)
	if doc.validation_status in (VALIDATED, FLAGGED) and doc.get("fellow") == frappe.session.user:
		doc.validation_status = PENDING
	# Imported records miss answers the forms now require; fixing one must not demand the rest.
	doc.flags.ignore_mandatory = True
	doc.save()
	if doc.validation_status == PENDING:
		_close_flags(doc.doctype, doc.name)
	return {"name": doc.name, "validation_status": doc.validation_status}


def _editable(slug, name):
	doc = _doc(slug, name)
	if not can_edit(doc):
		frappe.throw(_("You cannot change this record."), frappe.PermissionError)
	return doc


def changes(doc, limit=20):
	"""Corrections to the answers, newest first. Status moves are shown elsewhere."""
	if doc.doctype not in CHECKED:
		return []
	meta, out = frappe.get_meta(doc.doctype), []
	for v in frappe.get_all(
		"Version", filters={"ref_doctype": doc.doctype, "docname": doc.name},
		fields=["owner", "creation", "data"], order_by="creation desc", limit=limit,
	):
		for fieldname, old, new in json.loads(v.data or "{}").get("changed") or []:
			df = meta.get_field(fieldname)
			if not df or df.hidden or fieldname in FIXED or (not old and not new):
				continue
			is_file = df.fieldtype in FILE_TYPES
			out.append({
				"label": _(df.label or fieldname),
				"old": "" if is_file else str(old or ""),
				"new": "" if is_file else str(new or ""),
				"by": frappe.utils.get_fullname(v.owner),
				"on": str(v.creation),
			})
	return out
