"""The evening note to managers: what tomorrow holds and for which fellow.

A State Manager hears about their state, the Central Team about every state, and
nobody when the day is empty. It goes to the phone; someone who has not turned
notifications on gets an email instead. Neither names a client.
"""

import frappe
from frappe import _
from frappe.utils import add_days, escape_html, get_url, nowdate

from fellowship_tool.nyaaya_fellowship import notify, push, pwa

KIND = {
	"session": "Awareness session",
	"hearing": "Hearing",
	"follow_up": "Follow-up due",
	"counselling": "Client counselling",
	"prelitigation": "Pre-litigation",
	"onboarding": "New client onboarding",
	"video": "Video due",
	"question": "Question due",
}


def tell_managers():
	date = add_days(nowdate(), 1)
	events = [e for e in pwa.calendar(date, date) if e["fellow_name"]]
	for state in {e["state"] for e in events if e["state"]}:
		_tell(notify.managers_of(state), [e for e in events if e["state"] == state], date)
	_tell(notify.central_team(), events, date)


def _tell(users, events, date):
	if not users or not events:
		return
	path = f"/fellowship/calendar?day={date}"
	on_phone = set(frappe.get_all("Push Subscription", filters={"user": ["in", list(users)]}, pluck="user"))
	push.notify(
		on_phone, "Coming up tomorrow", "On the calendar: {0}. Fellows: {1}. Tap to see who has what.", path,
		args=(len(events), len({e["fellow"] for e in events})),
	)
	for user in sorted(u for u in users - on_phone if "@" in u):
		lang = frappe.db.get_value("User", user, "language") or None
		try:
			frappe.sendmail(
				recipients=[user],
				subject=_("Coming up tomorrow", lang=lang),
				message=_summary(events, lang) + f'<p><a href="{get_url(path)}">{_("Open it in the app", lang=lang)}</a></p>',
			)
		except Exception:
			# One bad address must not keep the others from hearing.
			frappe.log_error(title="Evening summary failed", message=frappe.get_traceback())


def _summary(events, lang):
	"""One line a fellow: "Asha Kulkarni (Maharashtra): Hearing 2, Follow-up due 1"."""
	fellows = {}
	for e in events:
		counts = fellows.setdefault((e["fellow_name"], e["state"]), {})
		counts[e["kind"]] = counts.get(e["kind"], 0) + 1
	lines = []
	for (name, state), counts in sorted(fellows.items()):
		who = f"{name} ({_(state, lang=lang)})" if state else name
		work = ", ".join(f"{_(KIND[k], lang=lang)} {n}" for k, n in counts.items())
		lines.append(f"<li><strong>{escape_html(who)}</strong>: {escape_html(work)}</li>")
	return f"<ul>{''.join(lines)}</ul>"
