"""The record list and one record's page, for the app's Records tab.

Everything is read through frappe.get_list / doc.check_permission, so a fellow sees
only their own records and a manager only their state — the same scoping as the
dashboard. Nothing here writes.
"""

import frappe
from frappe import _
from frappe.utils import getdate

from fellowship_tool.nyaaya_fellowship import client_names
from fellowship_tool.nyaaya_fellowship.doctype.llp_session.llp_session import is_awareness
from fellowship_tool.nyaaya_fellowship.permissions import may_check

# The app's name for each kind of record, as it appears in URLs and filter chips.
# "activity" is an LLP Session that is not an awareness session.
KIND_DOCTYPE = {
	"awareness": "LLP Session",
	"activity": "LLP Session",
	"counselling": "Client Counselling",
	"prelitigation": "Pre Litigation Support",
	"onboarding": "New Client Onboarding",
	"video": "Video Documentation",
}
SLUG = {
	"LLP Session": "session",
	"Client Counselling": "counselling",
	"Pre Litigation Support": "prelitigation",
	"New Client Onboarding": "onboarding",
	"Video Documentation": "video",
}
DOCTYPE_OF_SLUG = {v: k for k, v in SLUG.items()}

# The day a record is about, and what it is called in a list.
DATE_FIELD = {
	"LLP Session": "session_date",
	"Client Counselling": "date_of_counselling",
	"Pre Litigation Support": "date_of_request",
	"New Client Onboarding": "date_of_allotment",
	"Video Documentation": "deadline",
}
TITLE_FIELD = {
	"LLP Session": "venue",
	"Client Counselling": "client_name",
	"Pre Litigation Support": "client_name",
	"New Client Onboarding": "client_name",
	"Video Documentation": "video_title",
}
# What the search box looks in: "client, venue or topic".
SEARCH_FIELDS = {
	"LLP Session": ("venue", "topic"),
	"Client Counselling": ("client_name", "subject_matter"),
	"Pre Litigation Support": ("client_name",),
	"New Client Onboarding": ("client_name", "cnr_number"),
	"Video Documentation": ("video_title", "topic"),
}
EXTRA_FIELDS = {
	"LLP Session": ("status", "kind_of_engagement", "scheduled_date"),
	"Pre Litigation Support": ("approval_status", "action_taken"),
	"Video Documentation": ("status",),
}

AWARENESS_LIKE = "%awareness session%"


@frappe.whitelist()
def records(kind=None, search=None, start=0, limit=30, status=None, fellow=None):
	"""One page of the caller's records, newest first, and how many there are.

	`status="flagged"` keeps only records sent back for fixing; `fellow` one person's."""
	start, limit = int(start or 0), min(int(limit or 30), 100)
	doctypes = [KIND_DOCTYPE[kind]] if kind in KIND_DOCTYPE else list(SLUG)
	search = (search or "").strip()

	rows, total = [], 0
	for doctype in doctypes:
		filters, or_filters = _filters(doctype, kind), _search(doctype, search)
		if fellow:
			filters = [*filters, ["fellow", "=", fellow]]
		meta = frappe.get_meta(doctype)
		if status == "flagged":
			if not meta.has_field("validation_status"):
				continue
			filters = filters + [["validation_status", "=", "Flagged"]]
		total += frappe.get_list(
			doctype, filters=filters, or_filters=or_filters, fields=["count(name) as n"]
		)[0].n
		fields = ["name", "modified", f"`{DATE_FIELD[doctype]}` as date", f"`{TITLE_FIELD[doctype]}` as title"]
		fields += [f for f in EXTRA_FIELDS.get(doctype, ()) if meta.has_field(f)]
		if meta.has_field("validation_status"):
			fields.append("validation_status")
		# Enough of each to fill this page once merged; dates are compared below.
		for r in frappe.get_list(
			doctype,
			filters=filters,
			or_filters=or_filters,
			fields=fields,
			order_by=f"`{DATE_FIELD[doctype]}` desc, modified desc",
			limit=start + limit,
		):
			rows.append(_row(doctype, r))
	rows.sort(key=lambda r: (r["date"] or "", r["modified"]), reverse=True)
	return {"total": total, "records": rows[start : start + limit]}


def _filters(doctype, kind):
	if doctype != "LLP Session" or kind not in ("awareness", "activity"):
		return []
	if kind == "awareness":
		return [["kind_of_engagement", "like", AWARENESS_LIKE]]
	return [["kind_of_engagement", "not like", AWARENESS_LIKE]]


def _search(doctype, search):
	if not search:
		return None
	found = [[f, "like", f"%{search}%"] for f in SEARCH_FIELDS[doctype]]
	if doctype in client_names.COPIES and (clients := client_names.matching(search)):
		found.append(["client", "in", clients])
	return found


def _row(doctype, r):
	date = r.date
	# A planned session has only its scheduled date until it is held.
	if not date and r.get("scheduled_date"):
		date = getdate(r.scheduled_date)
	row = {
		"doctype": doctype,
		"slug": SLUG[doctype],
		"name": r.name,
		"title": (r.title or r.name)[:120],
		"date": str(date) if date else None,
		"modified": str(r.modified),
		"validation_status": r.get("validation_status"),
		"status": r.get("status"),
		"approval_status": r.get("approval_status"),
	}
	if doctype == "LLP Session":
		row["kind"] = "awareness" if is_awareness(r.kind_of_engagement) else "activity"
	else:
		row["kind"] = SLUG[doctype]
	if doctype == "Pre Litigation Support":
		row["needs_action"] = r.approval_status == "Approved" and not r.action_taken
	return row


# --- One record --------------------------------------------------------------

# Bookkeeping a fellow does not need to read on their own record.
HIDDEN = {
	"fellow", "state", "validation_status", "validated_by", "validated_on", "calendar_event",
	"source_reference", "reported_on", "approval_status", "approval_decided_by",
	"approval_decided_on", "approval_seen", "client", "status", "naming_series",
	"amended_from", "flagged_participants", "feedback",
}
LAYOUT = {"Section Break", "Column Break", "Tab Break", "HTML", "Button", "Heading", "Fold"}
FILE_TYPES = {"Attach", "Attach Image"}
# Lists Nyaaya edits in the desk: show the label fellows chose from, not the stored key.
LABELLED = ("Engagement Kind", "Participant Profile", "Case Type", "Video Topic")


@frappe.whitelist()
def record(slug, name):
	"""A record as the app shows it: a header, labelled sections and its documents."""
	doctype = DOCTYPE_OF_SLUG.get(slug)
	if not doctype:
		frappe.throw(_("Unknown kind of record."))
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")
	from fellowship_tool.nyaaya_fellowship import editing

	meta = frappe.get_meta(doctype)

	# The parties to a case usually include the client.
	private = {"petitioner", "respondent"} if client_names.is_hidden(doc.get("client")) else set()
	sections, documents = [], []
	current = {"title": "", "rows": []}
	for df in meta.fields:
		if df.fieldtype in ("Section Break", "Tab Break"):
			if current["rows"]:
				sections.append(current)
			current = {"title": _(df.label or ""), "rows": []}
			continue
		if df.fieldtype in LAYOUT or df.hidden or df.fieldname in HIDDEN | private or df.fieldtype.startswith("Table"):
			continue
		value = doc.get(df.fieldname)
		# An unset count reads as 0 in the database; say nothing rather than "0".
		if value in (None, "", 0):
			continue
		label = _(df.label or df.fieldname)
		if df.fieldtype in FILE_TYPES:
			documents.append({**_document(label, value), "fieldname": df.fieldname})
			continue
		if df.fieldname.endswith("_url") and isinstance(value, str) and value.startswith("http"):
			documents.append({"label": label, "url": value, "name": value, "link": True})
			continue
		current["rows"].append(
			{"fieldname": df.fieldname, "label": label, "value": _value(df, value), "type": df.fieldtype}
		)
	if current["rows"]:
		sections.append(current)

	# Every file attached to the record, not only the one each Attach field points at.
	seen = {d["url"] for d in documents}
	for f in frappe.get_all(
		"File",
		filters={"attached_to_doctype": doctype, "attached_to_name": name, "is_folder": 0},
		fields=["file_url", "file_name", "file_size"],
		order_by="creation asc",
		limit=50,
	):
		if f.file_url not in seen:
			documents.append({"label": "", "url": f.file_url, "name": f.file_name, "size": f.file_size})

	kind = SLUG[doctype]
	if doctype == "LLP Session":
		kind = "awareness" if is_awareness(doc.kind_of_engagement) else "activity"
	checks = _checks(doc, meta)
	planned = doctype == "LLP Session" and doc.status == "Planned"
	can_edit = editing.can_edit(doc)
	return {
		"doctype": doctype,
		"slug": slug,
		"name": doc.name,
		"kind": kind,
		"title": doc.get(TITLE_FIELD[doctype]) or doc.name,
		"date": str(doc.get(DATE_FIELD[doctype]) or "") or None,
		"status": doc.get("status"),
		"validation_status": doc.get("validation_status"),
		"validated_by": frappe.utils.get_fullname(doc.validated_by) if doc.get("validated_by") else None,
		"validated_on": str(doc.validated_on) if doc.get("validated_on") else None,
		"approval_status": doc.get("approval_status"),
		"needs_action": doctype == "Pre Litigation Support"
		and doc.approval_status == "Approved"
		and not doc.action_taken,
		"sections": sections,
		"documents": documents,
		"fellow_name": frappe.utils.get_fullname(doc.fellow) if doc.get("fellow") else None,
		# Where the record leads: the client's page, and court after "Moved to Litigation".
		"client": doc.get("client") or None,
		"outcome": doc.get("outcome") or None,
		"submitted_on": str(doc.creation),
		"can_delete": frappe.has_permission(doctype, "delete", doc),
		"can_edit": can_edit,
		"can_report": planned and can_edit,
		"scheduled": str(getdate(doc.scheduled_date)) if planned and doc.scheduled_date else None,
		"changes": editing.changes(doc),
		**checks,
	}


@frappe.whitelist()
def delete_record(slug, name):
	"""A State Manager removes a record in their own state. Permission is checked server-side."""
	doctype = DOCTYPE_OF_SLUG.get(slug)
	if not doctype:
		frappe.throw(_("Unknown kind of record."))
	frappe.get_doc(doctype, name).check_permission("delete")
	frappe.delete_doc(doctype, name)


def _checks(doc, meta):
	"""Open flags, with what the fellow needs to fix each one, and who may act."""
	from fellowship_tool.nyaaya_fellowship.validation import CHECKED, EDITABLE, open_flags

	if doc.doctype not in CHECKED:
		return {"flags": [], "can_fix": False, "can_validate": False, "can_reopen": False}
	flags = []
	for f in open_flags(doc.doctype, doc.name):
		df = meta.get_field(f.fieldname)
		if not df:
			continue
		flags.append(
			{
				"fieldname": f.fieldname,
				"label": _(df.label or f.field_label or f.fieldname),
				"note": f.note or "",
				"flagged_by_name": frappe.utils.get_fullname(f.flagged_by) if f.flagged_by else "",
				"flagged_on": str(f.flagged_on or ""),
				"type": df.fieldtype,
				"editable": df.fieldtype in EDITABLE,
				"options": [o for o in (df.options or "").split("\n") if o] if df.fieldtype == "Select" else None,
				"link": df.options if df.fieldtype == "Link" else None,
				"value": doc.get(f.fieldname),
				"required": bool(df.reqd),
			}
		)
	flagged = doc.get("validation_status") == "Flagged"
	return {
		"flags": flags,
		"can_fix": flagged and bool(flags) and doc.get("fellow") == frappe.session.user,
		"can_validate": doc.get("validation_status") in ("Pending", "Flagged")
		and doc.get("status") != "Planned"
		and may_check(doc),
		"can_reopen": doc.get("validation_status") == "Validated" and may_check(doc),
	}


def _document(label, url):
	name = url.rsplit("/", 1)[-1]
	size = frappe.db.get_value("File", {"file_url": url}, "file_size")
	return {"label": label, "url": url, "name": name, "size": size}


def _value(df, value):
	if df.fieldtype == "Check":
		return _("Yes") if value else _("No")
	if df.fieldtype in ("Date", "Datetime"):
		return str(value)
	if df.fieldtype == "Select":
		return _(value)
	if df.fieldtype == "Link" and df.options in LABELLED:
		return _(frappe.db.get_value(df.options, value, "label") or value)
	return value if isinstance(value, (int, float)) else str(value)
