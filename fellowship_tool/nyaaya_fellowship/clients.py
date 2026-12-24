"""A fellow's clients: the list, one client's journey, and one case in court.

Read through get_list / check_permission, so a fellow sees the clients they
brought in and a manager their state's. The one thing written here is the
client's stage (`current_layer`), moved forward as work is filed for them.
"""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from fellowship_tool.nyaaya_fellowship import client_names
from fellowship_tool.nyaaya_fellowship.setup import LAYER_DEPTH

LAYER_OF = {
	"Client Counselling": "Counselling",
	"Pre Litigation Support": "Pre-Litigation",
	"New Client Onboarding": "Litigation",
}
MOVED_TO_LITIGATION = "Moved to Litigation"


def advance_layer(doc, method=None):
	"""`on_update` of counselling, pre-litigation and onboarding: the client moves
	to the deepest stage their work has reached, and never back. A pre-litigation
	request that ends "Moved to Litigation" takes the client to court."""
	if not doc.get("client") or not frappe.db.exists("Client", doc.client):
		return
	layer = LAYER_OF.get(doc.doctype)
	if doc.doctype == "Pre Litigation Support" and doc.get("outcome") == MOVED_TO_LITIGATION:
		layer = "Litigation"
	if not layer:
		return
	current = frappe.db.get_value("Client", doc.client, "current_layer") or "Awareness"
	if current not in LAYER_DEPTH or LAYER_DEPTH.index(layer) > LAYER_DEPTH.index(current):
		frappe.db.set_value("Client", doc.client, "current_layer", layer, update_modified=False)


# --- The list ----------------------------------------------------------------


@frappe.whitelist()
def clients(search=None, start=0, limit=30):
	start, limit = int(start or 0), min(int(limit or 30), 100)
	search = (search or "").strip()
	or_filters = None
	if search:
		digits = "".join(c for c in search if c.isdigit())
		or_filters = [["client_name", "like", f"%{search}%"], ["name", "in", client_names.matching(search) or ["-"]]]
		if len(digits) >= 4:
			or_filters.append(["contact_number", "like", f"%{digits}%"])
	total = frappe.get_list("Client", or_filters=or_filters, fields=["count(name) as n"])[0].n
	rows = frappe.get_list(
		"Client",
		or_filters=or_filters,
		fields=["name", "client_name", "contact_number", "current_layer", "district", "location_notes", "creation", "modified"],
		order_by="modified desc",
		start=start,
		limit=limit,
	)
	hearings = _next_hearings([r.name for r in rows if r.current_layer == "Litigation"])
	return {
		"total": total,
		"clients": [
			{
				"name": r.name,
				"client_name": r.client_name,
				"layer": r.current_layer or "Awareness",
				"place": _place(r.district, r.location_notes),
				"since": str(getdate(r.creation)),
				"next_hearing": hearings.get(r.name),
			}
			for r in rows
		],
	}


def _place(district, notes):
	if district:
		return frappe.db.get_value("District", district, "district_name") or ""
	return (notes or "").split(",")[0].strip()[:40]


def _next_hearings(clients):
	if not clients:
		return {}
	out = {}
	for r in frappe.get_list(
		"New Client Onboarding",
		filters=[["client", "in", clients], ["next_hearing_date", ">=", nowdate()]],
		fields=["client", "next_hearing_date"],
		order_by="next_hearing_date asc",
	):
		out.setdefault(r.client, str(r.next_hearing_date))
	return out


# --- One client ----------------------------------------------------------------

JOURNEY = (
	# doctype, date field, what it is about, app kind
	("Client Counselling", "date_of_counselling", "subject_matter", "counselling"),
	("Pre Litigation Support", "date_of_request", "support_requested", "prelitigation"),
	("New Client Onboarding", "date_of_allotment", "subject_matter", "onboarding"),
)


@frappe.whitelist()
def client(name):
	doc = frappe.get_doc("Client", name)
	doc.check_permission("read")

	steps = []
	if doc.created_from_awareness and frappe.has_permission("LLP Session", doc=doc.created_from_awareness):
		s = frappe.db.get_value(
			"LLP Session", doc.created_from_awareness, ["name", "session_date", "topic", "venue"], as_dict=True
		)
		if s:
			steps.append(
				{
					"kind": "awareness", "doctype": "LLP Session", "name": s.name,
					"date": str(s.session_date or ""), "about": s.topic or s.venue or "", "status": _("Attended"),
				}
			)
	for doctype, date_field, about_field, kind in JOURNEY:
		meta = frappe.get_meta(doctype)
		fields = ["name", f"`{date_field}` as date", f"`{about_field}` as about", "validation_status"]
		fields += [f for f in ("follow_up_date", "outcome", "approval_status", "next_hearing_date", "court_name") if meta.has_field(f)]
		for r in frappe.get_list(doctype, filters={"client": name}, fields=fields, order_by=f"`{date_field}` asc"):
			steps.append(
				{
					"kind": kind, "doctype": doctype, "name": r.name,
					"date": str(r.date or ""), "about": (r.about or "")[:120],
					"status": _status(doctype, r), "follow_up": str(r.get("follow_up_date") or ""),
					"next_hearing": str(r.get("next_hearing_date") or ""), "court": r.get("court_name") or "",
				}
			)
	steps.sort(key=lambda s: s["date"] or "9999")

	return {
		"name": doc.name,
		"client_name": doc.client_name,
		"name_hidden": client_names.is_hidden(name),
		# A client aged 18 or below is always shown by initials; for others it is a choice.
		"can_hide_name": not client_names.is_minor(doc) and doc.has_permission("write"),
		"about": [str(doc.age) if doc.age else "", _(doc.gender) if doc.gender else "", doc.occupation or ""],
		"contact_number": doc.contact_number or "",
		"location": ", ".join(
			x for x in (doc.location_notes or "", _place(doc.district, ""), doc.state or "") if x
		),
		"how_they_came": _how_they_came(doc, steps),
		"layer": doc.current_layer or "Awareness",
		"journey": steps,
		"next": _next(steps),
		"cases": [s for s in steps if s["doctype"] == "New Client Onboarding"],
	}


@frappe.whitelist(methods=["POST"])
def hide_name(name, hide):
	"""Show a sensitive client by initials everywhere, or by name again."""
	doc = frappe.get_doc("Client", name)
	doc.check_permission("write")
	doc.hide_name = frappe.utils.cint(hide)
	# Imported clients may miss what a new one must have.
	doc.flags.ignore_mandatory = True
	doc.save()
	return {"client_name": doc.client_name}


def _status(doctype, r):
	if r.get("validation_status") == "Flagged":
		return _("Flagged")
	if doctype == "Pre Litigation Support":
		if r.get("outcome") == MOVED_TO_LITIGATION:
			return _("Moved to litigation")
		if r.get("approval_status") == "Pending":
			return _("Waiting for approval")
		if r.get("approval_status") == "Rejected":
			return _("Not approved")
	return _("Validated") if r.get("validation_status") == "Validated" else _("Submitted")


def _how_they_came(doc, steps):
	if steps and steps[0]["kind"] == "awareness":
		date = steps[0]["date"]
		return _("Awareness session, {0}").format(frappe.utils.formatdate(date, "d MMM yyyy")) if date else _("Awareness session")
	return _(doc.how_they_reached_us) if doc.how_they_reached_us else ""


def _next(steps):
	"""What comes next for this client: the soonest hearing or follow-up still ahead."""
	today = nowdate()
	ahead = []
	for s in steps:
		if s.get("next_hearing") and s["next_hearing"] >= today:
			ahead.append({"date": s["next_hearing"], "what": "hearing", "court": s.get("court", "")})
		if s.get("follow_up") and s["follow_up"] >= today:
			ahead.append({"date": s["follow_up"], "what": "follow_up"})
	return min(ahead, key=lambda a: a["date"]) if ahead else None


# --- One case in court ----------------------------------------------------------


@frappe.whitelist()
def case(name):
	doc = frappe.get_doc("New Client Onboarding", name)
	doc.check_permission("read")
	hidden = client_names.is_hidden(doc.client)
	parties = "" if hidden else " vs ".join(x for x in (doc.petitioner, doc.respondent) if x)
	title = parties or doc.client_name or doc.name

	# Whoever may read the case may read all of its history, whoever filed it.
	updates = frappe.get_all(
		"Case Status Update",
		filters={"onboarding": name},
		fields=["name", "update_comment", "hearing_date", "next_date", "document", "fellow", "reported_on", "creation"],
		order_by="creation desc",
		limit=50,
	)
	history = [
		{
			"date": str(getdate(u.hearing_date or u.reported_on or u.creation)),
			"text": u.update_comment or "",
			"next_date": str(u.next_date or ""),
			"document": u.document or "",
			"by": frappe.utils.get_fullname(u.fellow) if u.fellow else "",
		}
		for u in updates
	]
	if doc.date_of_filing:
		history.append({"date": str(doc.date_of_filing), "text": _("Case filed."), "next_date": ""})

	documents = [
		{"label": _(label), "url": doc.get(field)}
		for field, label in (
			("consent_form_url", "Consent form"),
			("vakalatnama_url", "Vakalatnama"),
			("case_documents_url", "Case documents"),
		)
		if doc.get(field)
	]
	today = getdate(nowdate())
	dates = [getdate(d) for d in (doc.next_hearing_date, doc.last_hearing_date, *(u.next_date for u in updates)) if d]
	coming = min((d for d in dates if d >= today), default=None)
	last = max((d for d in dates if d < today), default=None)
	case_type = doc.case_type_other if doc.case_type == "Other" and doc.case_type_other else doc.case_type
	if doc.case_type and frappe.db.exists("Case Type", doc.case_type) and doc.case_type != "Other":
		case_type = frappe.db.get_value("Case Type", doc.case_type, "label") or doc.case_type
	return {
		"name": doc.name,
		"title": title,
		"case_type": _(case_type) if case_type else "",
		"court": doc.court_name or "",
		"next_hearing": str(coming or ""),
		"last_hearing": str(last or ""),
		# The last date has gone by and nobody has given the next one.
		"needs_date": bool(last and not coming and "disposed" not in (doc.case_stage or "").lower()),
		"mine": doc.fellow == frappe.session.user,
		"fellow_name": frappe.utils.get_fullname(doc.fellow) if doc.fellow else "",
		"stage": doc.case_stage or "",
		"cnr_number": doc.cnr_number or "",
		"case_number": doc.case_number or "",
		"date_of_filing": str(doc.date_of_filing or ""),
		"history": history,
		"client": doc.client or "",
		"client_name": doc.client_name or "",
		"client_about": [doc.age_or_dob or "", _place(None, doc.district_block_location or "")],
		"documents": documents,
		"documents_collected": doc.documents_collected or "",
		"validation_status": doc.validation_status,
		"can_update": bool(frappe.has_permission("Case Status Update", "create")),
	}
