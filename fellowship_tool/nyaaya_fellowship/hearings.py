"""Daily: keep each court case's next hearing in step with eCourts.

Fellows type the next hearing date once, when they take the case on, and courts
move it at every listing. This job asks eCourts again and writes back what has
changed (next hearing, stage, court, case number, filing date), then updates the
calendar the same way saving the record would.

Kept within reason for the API: a case whose hearing is unknown, past, or within
the coming week is checked every day; every other open case once a week, on a day
fixed by its name so the load spreads out. Disposed cases are left alone.
"""

import time
import zlib

import frappe
from frappe.utils import add_days, getdate, nowdate

from fellowship_tool.nyaaya_fellowship import gcal
from fellowship_tool.nyaaya_fellowship.pwa import ecourts_case

DOCTYPE = "New Client Onboarding"
FIELDS = ("court_name", "case_number", "date_of_filing", "case_stage", "next_hearing_date")
MAX_PER_RUN = 300
PAUSE_SECONDS = 1


def refresh_hearings(pause=PAUSE_SECONDS, today=None):
	"""scheduler_events daily. Returns a summary, also written to the log."""
	if not frappe.conf.get("ecourts_api_token"):
		return {"skipped": "ecourts_api_token is not set"}

	today = getdate(today or nowdate())
	summary = {"checked": 0, "updated": 0, "failed": []}

	for case in due_cases(today)[:MAX_PER_RUN]:
		summary["checked"] += 1
		try:
			found = ecourts_case(case.cnr_number.strip().upper())
		except Exception as e:  # one bad CNR must not stop the rest
			summary["failed"].append(f"{case.name} ({case.cnr_number}): {e}")
			frappe.local.message_log = []
			continue

		changed = {f: found[f] for f in FIELDS if found.get(f) and str(found[f]) != str(case.get(f) or "")}
		if changed:
			# Courts move the date on; keep the one that passed, so a missing update still shows.
			if "next_hearing_date" in changed and case.next_hearing_date and getdate(case.next_hearing_date) <= today:
				changed["last_hearing_date"] = case.next_hearing_date
			# Direct write: older imported records can miss fields that are mandatory
			# today, and a full save would refuse them for reasons unrelated to the date.
			frappe.db.set_value(DOCTYPE, case.name, changed)
			try:
				gcal.sync_hearing_event(frappe.get_doc(DOCTYPE, case.name))
			except Exception:
				frappe.log_error(title="eCourts refresh: calendar update failed", message=frappe.get_traceback())
			summary["updated"] += 1
		frappe.db.commit()
		if pause:
			time.sleep(pause)

	if summary["failed"]:
		frappe.log_error(
			title=f"eCourts refresh: {len(summary['failed'])} case(s) not found",
			message="\n".join(summary["failed"]),
		)
	frappe.logger("ecourts").info(
		f"Hearing refresh: checked {summary['checked']}, updated {summary['updated']}, failed {len(summary['failed'])}"
	)
	return summary


def due_cases(today):
	"""Open cases with a CNR that are due a check today, soonest hearing first."""
	soon = add_days(today, 7)
	rows = frappe.get_all(
		DOCTYPE,
		filters=[["cnr_number", "is", "set"]],
		fields=["name", "cnr_number", *FIELDS],
		order_by="next_hearing_date asc",
	)
	due = []
	for r in rows:
		if "disposed" in (r.case_stage or "").lower():
			continue
		hearing = getdate(r.next_hearing_date) if r.next_hearing_date else None
		urgent = hearing is None or hearing <= soon
		weekly_turn = zlib.crc32(r.name.encode()) % 7 == today.weekday()
		if urgent or weekly_turn:
			due.append(r)
	return due
