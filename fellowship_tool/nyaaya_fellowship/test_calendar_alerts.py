"""Calendar and Alerts endpoints. Reads only; nothing is saved."""

from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from fellowship_tool.nyaaya_fellowship.pwa import _time_of, alerts, calendar


class TestCalendarAlerts(FrappeTestCase):
	def test_time_of(self):
		self.assertEqual(_time_of("2026-11-05 11:00:00"), "11:00")
		self.assertEqual(_time_of("2026-11-05 00:00:00"), "")
		self.assertEqual(_time_of("2026-11-05"), "")
		self.assertEqual(_time_of(None), "")

	def test_calendar_shape(self):
		events = calendar(nowdate(), add_days(nowdate(), 31))
		self.assertEqual([e["date"] for e in events], sorted(e["date"] for e in events))
		for e in events:
			self.assertTrue({"kind", "doctype", "name", "date", "title"} <= set(e))
			if e["kind"] == "session":
				self.assertIn("time", e)

	def test_alerts_shape(self):
		out = alerts()
		for key in ("comments", "validations", "hearings", "approvals", "validated", "flagged", "questions", "count"):
			self.assertIn(key, out)
		# News is never counted in the badge.
		self.assertEqual(
			out["count"],
			len(out["comments"]) + len(out["validations"]) + len(out["approvals"]) + len(out["flagged"]) + len(out["questions"]),
		)
