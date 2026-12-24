"""The evening note to managers: how much tomorrow holds, and a way to see whose it is.

A State Manager hears about their state, the Central Team about every state, and
nobody when the day is empty.
"""

from frappe.utils import add_days, nowdate

from fellowship_tool.nyaaya_fellowship import notify, push, pwa, whatsapp


def tell_managers():
	date = add_days(nowdate(), 1)
	events = [e for e in pwa.calendar(date, date) if e["fellow_name"]]
	for state in {e["state"] for e in events if e["state"]}:
		_tell(notify.managers_of(state), [e for e in events if e["state"] == state], date)
	_tell(notify.central_team(), events, date)


def _tell(users, events, date):
	if not events:
		return
	path = f"/fellowship/calendar?day={date}"
	counts = (len(events), len({e["fellow"] for e in events}))
	push.notify(users, "Coming up tomorrow", "On the calendar: {0}. Fellows: {1}. Tap to see who has what.", path, args=counts)
	whatsapp.notify(users, "fellowship_day_ahead", path, args=counts)
