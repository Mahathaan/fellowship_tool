"""Tell the people who check a record when a fellow sends one in.

A record is waiting for a check when it is Pending and has something to check:
a pre-litigation request once its action is in, an awareness session once it
has happened. The alert goes out the moment a fellow's save makes a record
waiting (a new record, a planned session marked conducted, a flagged record
fixed), to the State Managers of the record's state and the fellow's
Coordinator.
"""

import frappe

from fellowship_tool.nyaaya_fellowship import push, whatsapp
from fellowship_tool.nyaaya_fellowship.permissions import checked_by_central
from fellowship_tool.nyaaya_fellowship.records import SLUG
from fellowship_tool.nyaaya_fellowship.setup import CENTRAL_ROLE, MANAGER_ROLE

CHECKED = ("LLP Session", "Client Counselling", "Pre Litigation Support", "New Client Onboarding")


def _waiting(doc):
	if not doc or doc.get("validation_status") != "Pending":
		return False
	if doc.doctype == "Pre Litigation Support" and not doc.get("action_taken"):
		return False
	if doc.doctype == "LLP Session" and doc.get("status") == "Planned":
		return False
	return True


def managers_of(state):
	users = frappe.get_all("User", filters={"enabled": 1, "assigned_state": state}, pluck="name")
	return set(
		frappe.get_all("Has Role", filters={"role": MANAGER_ROLE, "parenttype": "User", "parent": ["in", users or ["-"]]}, pluck="parent")
	)


def central_team():
	users = frappe.get_all("Has Role", filters={"role": CENTRAL_ROLE, "parenttype": "User"}, pluck="parent")
	return set(frappe.get_all("User", filters={"enabled": 1, "name": ["in", users or ["-"]]}, pluck="name"))


def recipients(doc):
	"""State Managers of the record's state, and the fellow's Coordinator. For a
	State Manager's own record, the Central Team."""
	if checked_by_central(doc.get("fellow")):
		return sorted(u for u in central_team() - {doc.fellow} if "@" in u)
	out = set()
	if doc.get("state"):
		out |= managers_of(doc.state)
	coordinator = frappe.db.get_value("User", doc.get("fellow"), "assigned_coordinator") if doc.get("fellow") else None
	if coordinator and frappe.db.get_value("User", coordinator, "enabled"):
		out.add(coordinator)
	out.discard(doc.get("fellow"))
	return sorted(u for u in out if "@" in u)


def record_waiting(doc, method=None):
	"""`on_update` on the checked DocTypes."""
	if doc.doctype not in CHECKED or frappe.flags.in_import or frappe.flags.in_test:
		return
	# Only a fellow sending in their own work; edits by managers or imports stay quiet.
	if doc.get("fellow") != frappe.session.user:
		return
	if not _waiting(doc) or _waiting(doc.get_doc_before_save()):
		return

	before = doc.get_doc_before_save()
	fixed = bool(before and before.validation_status == "Flagged")
	to = recipients(doc)
	push.notify(
		to,
		"Record to check again" if fixed else "New record to check",
		"A flagged record was fixed." if fixed else "A record was sent for checking.",
		f"/fellowship/validate/{SLUG[doc.doctype]}/{doc.name}",
	)
	# A fellow often sends several in a row: one message covers them.
	whatsapp.notify(to, "fellowship_records_to_check", "/fellowship/office/validation", quiet_hours=3)
