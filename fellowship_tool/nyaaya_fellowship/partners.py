"""Partner organisations: a fellow picks from their state's list or types a new
name, and a State Manager decides what the new name becomes (kept, merged into
an existing one, or removed).

A typed name is saved as a pending partner when the record that names it is
saved, so it works the same for a record filled offline and synced later.
Frappe checks Link fields before `before_validate`, so the records whose field
is a Link call `adopt` from `_validate_links` (see `LinkAdopter`).
"""

from contextlib import contextmanager

import frappe
from frappe import _

from fellowship_tool.nyaaya_fellowship.permissions import assigned_state, is_unrestricted
from fellowship_tool.nyaaya_fellowship.setup import IT_ROLE, MANAGER_ROLE, PM_ROLE

DOCTYPE = "Partner Organisation"
# Records whose `partner_organisation` holds a partner's name (a Link, or Data on Pre Litigation Support).
USED_BY = ("LLP Session", "Client Counselling", "Pre Litigation Support")
DECIDERS = (MANAGER_ROLE, PM_ROLE, IT_ROLE)


def adopt(doc, method=None):
	"""Turn a typed partner name into the partner it names, adding it as Pending if it is new."""
	name = " ".join((doc.get("partner_organisation") or "").split())[:140]
	if not name or frappe.flags.in_import:
		return
	found = frappe.db.exists(DOCTYPE, name)
	if found:
		doc.partner_organisation = found
		return
	# A State Manager or the central team may save a fellow's record: use the fellow's state.
	state = doc.get("state") or assigned_state(doc.get("fellow")) or assigned_state(frappe.session.user)
	if not state:
		return
	frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"organisation_name": name,
			"organisation_type": "Other",
			"state": state,
			"approval": "Pending",
			"added_by": frappe.session.user,
		}
	).insert(ignore_permissions=True)
	doc.partner_organisation = name


class LinkAdopter:
	"""For controllers whose `partner_organisation` is a Link: adopt before the Link is checked."""

	def _validate_links(self):
		adopt(self)
		super()._validate_links()


def _decider():
	if not is_unrestricted(frappe.session.user) and not set(DECIDERS) & set(frappe.get_roles()):
		frappe.throw(_("Only State Managers can manage partner organisations."), frappe.PermissionError)


def _partner(name):
	doc = frappe.get_doc(DOCTYPE, name)
	doc.check_permission("write")
	return doc


def _uses(names):
	out = dict.fromkeys(names, 0)
	if not names:
		return out
	for doctype in USED_BY:
		for name, n in frappe.db.sql(
			f"select partner_organisation, count(*) from `tab{doctype}` where partner_organisation in %s group by 1",
			(tuple(names),),
		):
			out[name] = out.get(name, 0) + n
	return out


@contextmanager
def _elevated():
	"""Merging and removing delete a partner, which only IT may do. The caller has already checked who is asking."""
	user = frappe.session.user
	frappe.set_user("Administrator")
	try:
		yield
	finally:
		frappe.set_user(user)


@frappe.whitelist()
def queue():
	"""Every partner the reader can see, the ones waiting for a decision first."""
	_decider()
	rows = frappe.get_list(
		DOCTYPE,
		fields=["name", "organisation_type", "state", "district", "approval", "added_by", "creation"],
		order_by="approval desc, creation desc",
		limit_page_length=1000,
	)
	uses = _uses([r.name for r in rows])
	for r in rows:
		r["used"] = uses[r.name]
		r["added_by_name"] = frappe.utils.get_fullname(r.added_by) if r.added_by else ""
	return {
		"pending": [r for r in rows if r.approval == "Pending"],
		"approved": [r for r in rows if r.approval != "Pending"],
	}


@frappe.whitelist(methods=["POST"])
def approve(name):
	_decider()
	doc = _partner(name)
	doc.approval = "Approved"
	doc.save()


@frappe.whitelist(methods=["POST"])
def merge(name, into):
	"""Move every record that names `name` to `into`, then drop `name`."""
	_decider()
	if name == into:
		frappe.throw(_("Choose a different organisation to merge into."))
	old, new = _partner(name), _partner(into)
	if old.state != new.state:
		frappe.throw(_("Both organisations must be in the same state."))
	with _elevated():
		frappe.db.sql(
			"update `tabPre Litigation Support` set partner_organisation = %s where partner_organisation = %s",
			(new.name, old.name),
		)
		frappe.rename_doc(DOCTYPE, old.name, new.name, merge=True, ignore_permissions=True, show_alert=False)


@frappe.whitelist(methods=["POST"])
def remove(name):
	_decider()
	doc = _partner(name)
	used = _uses([doc.name])[doc.name]
	if used:
		frappe.throw(_("{0} is named on {1} records. Merge it into another organisation instead.").format(doc.name, used))
	with _elevated():
		frappe.delete_doc(DOCTYPE, doc.name, ignore_permissions=True)
