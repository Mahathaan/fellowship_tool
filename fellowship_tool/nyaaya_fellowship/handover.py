"""Moving a leaving fellow's open work to the fellow who takes over.

A State Manager picks what moves: sessions still to be held, cases in court, and
pre-litigation requests. The client goes with their case, so the new fellow can
work with them. Work already finished stays with the person who did it.
"""

from collections import Counter

import frappe
from frappe import _

from fellowship_tool.nyaaya_fellowship import gcal, push
from fellowship_tool.nyaaya_fellowship.permissions import assigned_state, is_unrestricted
from fellowship_tool.nyaaya_fellowship.records import SLUG
from fellowship_tool.nyaaya_fellowship.setup import FELLOW_ROLE, MANAGER_ROLE
from fellowship_tool.nyaaya_fellowship.validation import write_only

# doctype: (what counts as open, date field, title field)
OPEN = {
	"LLP Session": ([["status", "=", "Planned"]], "scheduled_date", "venue"),
	"New Client Onboarding": ([["case_stage", "not like", "%disposed%"]], "next_hearing_date", "client_name"),
	"Pre Litigation Support": (
		[["outcome", "not in", ("Closed", "Moved to Litigation")], ["approval_status", "!=", "Rejected"]],
		"date_of_request",
		"client_name",
	),
}


def _state():
	"""The state this person may move work in; None for IT, who may in any."""
	user = frappe.session.user
	if is_unrestricted(user):
		return None
	state = assigned_state(user) if MANAGER_ROLE in frappe.get_roles(user) else None
	if not state:
		frappe.throw(_("Only a State Manager can move a fellow's work."), frappe.PermissionError)
	return state


@frappe.whitelist()
def fellows():
	"""Fellows of the state with how much open work each holds. A fellow whose
	login is already closed is listed while they still hold some."""
	state = _state()
	members = frappe.get_all("Has Role", filters={"role": FELLOW_ROLE, "parenttype": "User"}, pluck="parent")
	filters = {"name": ["in", members or ["-"]], **({"assigned_state": state} if state else {})}
	users = frappe.get_all("User", filters=filters, fields=["name", "full_name", "assigned_state", "enabled"], order_by="full_name")
	held = Counter(f for d, spec in OPEN.items() for f in frappe.get_all(d, filters=spec[0], pluck="fellow"))
	rows = [{**u, "open": held[u.name]} for u in users]
	return [r for r in rows if r["enabled"] or r["open"]]


@frappe.whitelist()
def work(fellow):
	_check_fellow(fellow, _state())
	return [
		{
			"doctype": doctype,
			"slug": SLUG[doctype],
			"name": r.name,
			"title": r.title or r.name,
			"date": str(r.date or "")[:10],
		}
		for doctype, (filters, date, title) in OPEN.items()
		for r in frappe.get_all(
			doctype,
			filters=[["fellow", "=", fellow], *filters],
			fields=["name", f"`{date}` as date", f"`{title}` as title"],
			order_by=f"`{date}` asc",
		)
	]


@frappe.whitelist(methods=["POST"])
def move(from_fellow, to_fellow, items):
	"""`items` = [{doctype, name}], all still open and still with `from_fellow`."""
	state = _state()
	if from_fellow == to_fellow:
		frappe.throw(_("Choose two different fellows."))
	if _check_fellow(from_fellow, state) != _check_fellow(to_fellow, state, active=True):
		frappe.throw(_("Work can only move to a fellow in the same state."))
	items = frappe.parse_json(items) if isinstance(items, str) else items
	if not items:
		frappe.throw(_("Choose what to move."))
	still_open = {(w["doctype"], w["name"]) for w in work(from_fellow)}
	for item in items:
		if (item["doctype"], item["name"]) not in still_open:
			frappe.throw(_("Some of this work has changed since you opened the page. Open it again."))
	for item in items:
		doc = frappe.get_doc(item["doctype"], item["name"])
		write_only(doc, {"fellow": to_fellow})
		if doc.get("client") and frappe.db.get_value("Client", doc.client, "first_fellow") == from_fellow:
			write_only(frappe.get_doc("Client", doc.client), {"first_fellow": to_fellow})
		_move_event(doc)
	push.notify([to_fellow], "Work moved to you", "Your State Manager gave you work from another fellow.", "/fellowship/records")
	return {"moved": len(items)}


def _check_fellow(user, state, active=False):
	row = frappe.db.get_value("User", user, ["assigned_state", "enabled"], as_dict=True)
	if not row or FELLOW_ROLE not in frappe.get_roles(user) or (state and row.assigned_state != state) or (active and not row.enabled):
		frappe.throw(_("Choose a fellow of your state."), frappe.PermissionError)
	return row.assigned_state


def _move_event(doc):
	sync = {"LLP Session": gcal.sync_llp_event, "New Client Onboarding": gcal.sync_hearing_event}.get(doc.doctype)
	if not sync:
		return
	try:
		sync(doc)
	except Exception:
		frappe.log_error(title="Moved work: calendar not updated", message=frappe.get_traceback())
