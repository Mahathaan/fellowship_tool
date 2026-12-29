"""What happened at a hearing, and the cases where nobody has said.

Any fellow of the state may report on any case in it, because a colleague often
stands in at court. The update carries the next date onto the case, so calendars
and reminders follow it.
"""

import frappe
from frappe import _
from frappe.utils import cint, date_diff, getdate, nowdate

from fellowship_tool.nyaaya_fellowship import notify, push, whatsapp
from fellowship_tool.nyaaya_fellowship.permissions import assigned_state

CASE = "New Client Onboarding"
UPDATE = "Case Status Update"

# Reminders stop after a month; the case stays on the overdue list.
REMIND_EVERY, REMIND_FOR = 7, 30


@frappe.whitelist()
def cases():
	"""The cases the caller may report on: enough to pick one, nothing more."""
	if not frappe.has_permission(UPDATE, "create"):
		frappe.throw(_("You cannot add a case update."), frappe.PermissionError)
	state = assigned_state(frappe.session.user)
	# Reaches colleagues' cases on purpose, so it is held to the caller's state here.
	fetch = frappe.get_all if state else frappe.get_list
	rows = fetch(
		CASE,
		filters={"state": state} if state else {},
		fields=["name", "client_name", "case_number", "court_name", "next_hearing_date", "fellow"],
		order_by="next_hearing_date desc, modified desc",
		limit=0,
	)
	names = _full_names(r.fellow for r in rows)
	return [
		{
			"name": r.name,
			"client_name": r.client_name or r.name,
			"case_number": r.case_number or "",
			"court": r.court_name or "",
			"hearing": str(r.next_hearing_date or ""),
			"fellow": names.get(r.fellow, ""),
			"mine": r.fellow == frappe.session.user,
		}
		for r in rows
	]


def _full_names(users):
	users = {u for u in users if u}
	return dict(frappe.get_all("User", filters={"name": ["in", users or ["-"]]}, fields=["name", "full_name"], as_list=True))


@frappe.whitelist()
def overdue():
	"""Cases whose hearing has passed with no update since, latest hearing first.
	Scoped like every list: a fellow's own, a manager's state, all for the centre."""
	rows = frappe.get_list(
		CASE,
		fields=[
			"name", "fellow", "state", "client_name", "case_number", "court_name", "case_stage",
			"next_hearing_date", "last_hearing_date",
		],
		limit=0,
	)
	rows = [r for r in rows if "disposed" not in (r.case_stage or "").lower()]
	updates = {}
	for u in frappe.get_all(
		UPDATE,
		filters={"onboarding": ["in", [r.name for r in rows] or ["-"]]},
		fields=["onboarding", "hearing_date", "next_date", "reported_on", "creation"],
	):
		updates.setdefault(u.onboarding, []).append(u)

	today, late = getdate(nowdate()), []
	for r in rows:
		filed = updates.get(r.name, [])
		dates = [r.next_hearing_date, r.last_hearing_date, *(u.next_date for u in filed)]
		held = max((getdate(d) for d in dates if d and getdate(d) < today), default=None)
		if not held or any(getdate(d) >= held for u in filed for d in (u.hearing_date, u.reported_on or u.creation) if d):
			continue
		late.append((held, r))
	late.sort(key=lambda x: (x[0], x[1].name), reverse=True)
	names = _full_names(r.fellow for _held, r in late)
	return [
		{
			"name": r.name,
			"client_name": r.client_name or r.name,
			"case_number": r.case_number or "",
			"court": r.court_name or "",
			"state": r.state,
			"fellow": r.fellow,
			"fellow_name": names.get(r.fellow, ""),
			"hearing": str(held),
			"days": date_diff(today, held),
		}
		for held, r in late
	]


@frappe.whitelist()
def recent(limit=50):
	"""The newest updates on cases the caller looks after. To read and comment on, not to approve."""
	rows = frappe.get_list(
		UPDATE,
		filters=[["onboarding", "is", "set"]],
		fields=["name", "onboarding", "client_name", "fellow", "hearing_date", "next_date", "update_comment", "reported_on", "creation"],
		order_by="creation desc",
		limit=min(cint(limit) or 50, 100),
	)
	names = _full_names(r.fellow for r in rows)
	return [
		{
			"name": r.name,
			"case": r.onboarding,
			"client_name": r.client_name or r.onboarding,
			"fellow_name": names.get(r.fellow, ""),
			"hearing": str(r.hearing_date or r.reported_on or r.creation)[:10],
			"next_date": str(r.next_date or ""),
			"text": (r.update_comment or "")[:200],
		}
		for r in rows
	]


def remind():
	"""Daily: the day after a hearing nobody reported, then weekly for a month."""
	due = [r for r in overdue() if r["days"] <= REMIND_FOR and r["days"] % REMIND_EVERY == 1]
	if not due:
		return
	fellows = {r["fellow"] for r in due}
	push.notify(fellows, "Add your case update", "A hearing date has passed. Say what happened in court.", "/fellowship/alerts")
	whatsapp.notify(fellows, "fellowship_case_update_due", "/fellowship/alerts")
	push.notify(notify.central_team(), "Cases without an update", "Some hearings have passed with no update from the fellow.", "/fellowship/office/hearings-due")


def carry_next_date(doc, method=None):
	"""`after_insert` of an update: the case, and the calendar, move to the new date."""
	if frappe.flags.in_import or not doc.onboarding:
		return
	from fellowship_tool.nyaaya_fellowship import gcal

	case = frappe.get_doc(CASE, doc.onboarding)
	if doc.next_date and getdate(doc.next_date) >= getdate(nowdate()):
		values = {"next_hearing_date": doc.next_date}
		if case.next_hearing_date and getdate(case.next_hearing_date) <= getdate(nowdate()):
			values["last_hearing_date"] = case.next_hearing_date
		# Direct write, like the eCourts refresh: an old record may miss what is required today.
		case.db_set(values)
		try:
			gcal.sync_hearing_event(case)
		except Exception:
			frappe.log_error(title="Case update: calendar not updated", message=frappe.get_traceback())
	push.notify([case.fellow], "Case updated", "A colleague added an update to one of your cases.", f"/fellowship/cases/{case.name}")
