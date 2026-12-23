"""Checking a fellow's record: validate it, or send it back with the fields to fix.

A State Manager or Coordinator ticks the fields that are wrong (each with an
optional note) and writes feedback; the record goes to Flagged, one Record Flag
per field, and the feedback is posted as a comment so it sits in the record's
thread. The fellow changes only those fields and resubmits; the record goes back
to Pending and the flags close. Validating closes any flags still open.
"""

import frappe
from frappe import _
from frappe.utils import now_datetime

from fellowship_tool.nyaaya_fellowship import notify, push
from fellowship_tool.nyaaya_fellowship.permissions import (
	FLAGGED,
	PENDING,
	VALIDATED,
	VALIDATOR_ROLES,
	is_unrestricted,
)
from fellowship_tool.nyaaya_fellowship.records import DOCTYPE_OF_SLUG

# Records with a validation queue (videos and questions are reviewed elsewhere).
CHECKED = ("LLP Session", "Client Counselling", "New Client Onboarding", "Pre Litigation Support")

# What a fellow can retype on a phone. Files are replaced by uploading a new one.
EDITABLE = {
	"Data", "Small Text", "Text", "Long Text", "Text Editor", "Int", "Float", "Currency",
	"Date", "Datetime", "Select", "Link", "Phone", "Attach", "Attach Image",
}


def can_validate(user=None):
	user = user or frappe.session.user
	return is_unrestricted(user) or bool(set(VALIDATOR_ROLES) & set(frappe.get_roles(user)))


def _doc(slug, name):
	doctype = DOCTYPE_OF_SLUG.get(slug)
	if doctype not in CHECKED:
		frappe.throw(_("This kind of record is not checked here."))
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")
	return doc


def open_flags(doctype, name):
	return frappe.get_all(
		"Record Flag",
		filters={"parent_doctype": doctype, "parent_name": name, "resolved": 0},
		fields=["name", "fieldname", "field_label", "note", "flagged_by", "flagged_on"],
		order_by="creation asc",
	)


def _close_flags(doctype, name):
	now = now_datetime()
	for f in open_flags(doctype, name):
		frappe.db.set_value("Record Flag", f.name, {"resolved": 1, "resolved_on": now}, update_modified=False)


def _comment(doc, text):
	from fellowship_tool.nyaaya_fellowship.pwa import add_comment

	return add_comment(doc.doctype, doc.name, text)


def _not_own(doc):
	"""A manager's own record is checked by another manager of the state. A state
	with only one manager has no one else, so that manager may check their own."""
	if doc.get("fellow") != frappe.session.user or is_unrestricted(frappe.session.user):
		return
	if notify.managers_of(doc.get("state")) - {frappe.session.user}:
		frappe.throw(_("Another manager of your state checks your own records."), frappe.PermissionError)


@frappe.whitelist()
def decide(slug, name, decision, flags=None, feedback=None):
	"""Validate the record, or send it back with `flags` = [{fieldname, note}]."""
	if not can_validate():
		frappe.throw(_("Only a State Manager or a Coordinator can check a record."), frappe.PermissionError)
	doc = _doc(slug, name)
	_not_own(doc)
	if doc.get("status") == "Planned":
		frappe.throw(_("This session has not been held yet, so there is nothing to check."))
	flags = frappe.parse_json(flags) if isinstance(flags, str) else (flags or [])
	feedback = (feedback or "").strip()
	meta = frappe.get_meta(doc.doctype)

	if decision == VALIDATED:
		if flags:
			frappe.throw(_("Untick the flagged fields to validate, or send the record back."))
		doc.validation_status = VALIDATED
	elif decision == FLAGGED:
		if not flags:
			frappe.throw(_("Tick at least one field that needs fixing."))
		for f in flags:
			df = meta.get_field(f.get("fieldname"))
			if not df or df.hidden:
				frappe.throw(_("{0} is not a field on this record.").format(f.get("fieldname")))
		doc.validation_status = FLAGGED
	else:
		frappe.throw(_("Choose to validate the record or send it back."))

	if doc.doctype == "Pre Litigation Support" and decision == VALIDATED and not doc.action_taken:
		frappe.throw(_("The fellow has not added the action taken yet."))

	# A status change is not the place to enforce fields the fellow left empty
	# years ago; imported records must still be checkable.
	doc.flags.ignore_mandatory = True
	doc.save()

	_close_flags(doc.doctype, doc.name)
	if decision == FLAGGED:
		now = now_datetime()
		for f in flags:
			df = meta.get_field(f["fieldname"])
			frappe.get_doc(
				{
					"doctype": "Record Flag",
					"parent_doctype": doc.doctype,
					"parent_name": doc.name,
					"fieldname": df.fieldname,
					"field_label": df.label,
					"note": (f.get("note") or "").strip(),
					"flagged_by": frappe.session.user,
					"flagged_on": now,
				}
			).insert(ignore_permissions=True)
	if feedback:
		_comment(doc, feedback)
	push.notify(
		[doc.fellow],
		"Record sent back" if decision == FLAGGED else "Record checked",
		"A manager sent a record back with fields to fix." if decision == FLAGGED else "A manager checked your record.",
		f"/fellowship/records/{slug}/{doc.name}",
	)
	return {"name": doc.name, "validation_status": doc.validation_status}


@frappe.whitelist()
def resubmit(slug, name, values=None, message=None):
	"""The fellow's fixes to their flagged record; only flagged fields may change."""
	doc = _doc(slug, name)
	if doc.get("fellow") != frappe.session.user:
		frappe.throw(_("Only the fellow who filed this record can fix it."), frappe.PermissionError)
	if doc.validation_status != FLAGGED:
		frappe.throw(_("This record is not waiting for fixes."))
	values = frappe.parse_json(values) if isinstance(values, str) else (values or {})
	allowed = {f.fieldname for f in open_flags(doc.doctype, doc.name)}
	meta = frappe.get_meta(doc.doctype)
	for fieldname, value in values.items():
		if fieldname not in allowed:
			frappe.throw(_("Only the flagged fields can be changed."), frappe.PermissionError)
		df = meta.get_field(fieldname)
		if not df or df.fieldtype not in EDITABLE:
			frappe.throw(_("{0} cannot be changed here.").format(_(df.label if df else fieldname)))
		doc.set(fieldname, value)
	doc.validation_status = PENDING
	doc.save()
	_close_flags(doc.doctype, doc.name)
	if (message or "").strip():
		_comment(doc, message.strip())
	return {"name": doc.name, "validation_status": doc.validation_status}
