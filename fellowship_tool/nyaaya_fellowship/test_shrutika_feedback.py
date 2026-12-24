"""Shrutika's notes of 23 December: a fellow's page, whose work a day holds,
hearings gone by, and the evening note to managers."""

from unittest.mock import patch

import frappe
from frappe.utils import add_days, nowdate

from fellowship_tool.nyaaya_fellowship import clients, notify, office, pwa, records, tomorrow
from fellowship_tool.nyaaya_fellowship.test_december_review import ASHA, CENTRAL, FAR, MANAGER, RAVI, STATE, December


class TestShrutikaFeedback(December):
	def test_a_managers_page_for_one_fellow(self):
		mine, other = self.session(venue="Asha hall"), self.session(fellow=RAVI, venue="Ravi hall")
		frappe.set_user(MANAGER)
		self.assertEqual(office.fellow(ASHA)["full_name"], frappe.utils.get_fullname(ASHA))
		names = {r["name"] for r in records.records(fellow=ASHA, limit=100)["records"]}
		self.assertIn(mine.name, names)
		self.assertNotIn(other.name, names)
		events = pwa.calendar("2026-09-10", "2026-09-10", fellow=ASHA)
		self.assertEqual({e["fellow"] for e in events}, {ASHA})
		self.assertIn(mine.name, {e["name"] for e in events})

	def test_another_states_fellow_stays_out_of_reach(self):
		self.session(fellow=FAR)
		frappe.set_user(MANAGER)
		self.assertRaises(frappe.PermissionError, office.fellow, FAR)
		self.assertEqual(records.records(fellow=FAR)["total"], 0)
		self.assertEqual(pwa.calendar("2026-09-10", "2026-09-10", fellow=FAR), [])
		frappe.set_user(ASHA)
		self.assertRaises(frappe.PermissionError, office.fellow, ASHA)

	def test_the_calendar_says_whose_and_which_state(self):
		day = add_days(nowdate(), 40)
		case = self.case(next_hearing_date=day, court_name="")
		frappe.set_user(CENTRAL)
		event = next(e for e in pwa.calendar(day, day) if e["name"] == case.name)
		self.assertEqual((event["fellow_name"], event["state"]), (frappe.utils.get_fullname(ASHA), STATE))
		self.assertEqual(event["title"], case.client_name)

	def test_a_case_says_when_its_date_has_gone_by(self):
		gone, ahead = add_days(nowdate(), -3), add_days(nowdate(), 9)
		case = self.case(next_hearing_date=gone)
		frappe.set_user(MANAGER)
		seen = clients.case(case.name)
		self.assertEqual((seen["next_hearing"], seen["last_hearing"], seen["needs_date"]), ("", gone, True))
		self.assertFalse(seen["mine"])
		self.update(case, hearing_date=gone, next_date=ahead)
		frappe.set_user(ASHA)
		seen = clients.case(case.name)
		self.assertEqual((seen["next_hearing"], seen["needs_date"], seen["mine"]), (ahead, False, True))

	def test_a_hearing_today_is_still_the_next_one(self):
		seen = clients.case(self.case(next_hearing_date=nowdate()).name)
		self.assertEqual((seen["next_hearing"], seen["needs_date"]), (nowdate(), False))

	def test_the_evening_note_goes_to_each_managers_own_state(self):
		day = add_days(nowdate(), 1)
		self.case(next_hearing_date=day)
		self.case(client=self.client(fellow=FAR), fellow=FAR, next_hearing_date=day)
		frappe.get_doc({
			"doctype": "Push Subscription", "endpoint_hash": frappe.generate_hash(), "user": CENTRAL,
			"endpoint": "https://push.example.com/x", "p256dh": "k", "auth": "a",
		}).insert(ignore_permissions=True)
		with patch.object(notify, "central_team", return_value={CENTRAL}), \
			patch.object(tomorrow.push, "notify") as phone, patch("frappe.sendmail") as mail:
			tomorrow.tell_managers()
		mails = {c.kwargs["recipients"][0]: c.kwargs["message"] for c in mail.call_args_list}
		self.assertIn(frappe.utils.get_fullname(ASHA), mails[MANAGER])
		self.assertNotIn(frappe.utils.get_fullname(FAR), mails[MANAGER])
		self.assertNotIn("Sunita", mails[MANAGER])
		self.assertNotIn(CENTRAL, mails)
		central = next(c for c in phone.call_args_list if CENTRAL in c.args[0])
		self.assertGreaterEqual(central.kwargs["args"][1], 2)
		self.assertTrue(central.args[3].endswith(day))
