"""Email the people who check a record when a fellow sends one in.

A record is waiting for a check when it is Pending and has something to check:
a pre-litigation request once its action is in, an awareness session once it
has happened. The email goes out the moment a fellow's save makes a record
waiting (a new record, a planned session marked conducted, a flagged record
fixed), to the State Managers of the record's state and the fellow's
Coordinator, with a link straight to the check screen.
"""

import frappe
from frappe import _
from frappe.utils import get_url

from fellowship_tool.nyaaya_fellowship import push
from fellowship_tool.nyaaya_fellowship.permissions import checked_by_central
from fellowship_tool.nyaaya_fellowship.records import SLUG
from fellowship_tool.nyaaya_fellowship.setup import CENTRAL_ROLE, MANAGER_ROLE

LABEL = {
	"LLP Session": "Awareness session",
	"Client Counselling": "Client counselling",
	"Pre Litigation Support": "Pre-litigation support",
	"New Client Onboarding": "New client onboarding",
}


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
	if doc.doctype not in LABEL or frappe.flags.in_import or frappe.flags.in_test:
		return
	# Only a fellow sending in their own work; edits by managers or imports stay quiet.
	if doc.get("fellow") != frappe.session.user:
		return
	if not _waiting(doc) or _waiting(doc.get_doc_before_save()):
		return

	to = recipients(doc)
	if not to:
		return
	# No client names in email: the link opens the record behind the app's login.
	# Each person reads it in the language they chose in the app.
	before = doc.get_doc_before_save()
	fixed = bool(before and before.validation_status == "Flagged")
	fellow = frappe.utils.get_fullname(doc.fellow)
	link = get_url(f"/fellowship/validate/{SLUG[doc.doctype]}/{doc.name}")
	push.notify(
		to,
		"Record to check again" if fixed else "New record to check",
		"A flagged record was fixed." if fixed else "A record was sent for checking.",
		f"/fellowship/validate/{SLUG[doc.doctype]}/{doc.name}",
	)
	for user in to:
		lang = frappe.db.get_value("User", user, "language") or None
		kind = _(LABEL[doc.doctype], lang=lang)
		if fixed:
			subject = _("{0} fixed a flagged record", lang=lang).format(fellow)
			line = _("{0} fixed the fields you flagged on a record: {1}, {2}.", lang=lang).format(fellow, kind, doc.name)
		else:
			subject = _("New record to check from {0}", lang=lang).format(fellow)
			line = _("{0} sent a record for checking: {1}, {2}.", lang=lang).format(fellow, kind, doc.name)
		message = '<p>{}</p><p><a href="{}">{}</a></p>'.format(
			frappe.utils.escape_html(line), link, _("Open it in the app", lang=lang)
		)
		try:
			frappe.sendmail(
				recipients=[user], subject=subject, message=message,
				reference_doctype=doc.doctype, reference_name=doc.name,
			)
		except Exception:
			# A mail problem must never stop a fellow's record from saving.
			frappe.log_error(title="Record email failed", message=frappe.get_traceback())
