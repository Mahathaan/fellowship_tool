"""Reporting a planned session and correcting a record after it was sent in."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import editing, pwa, records, validation
from fellowship_tool.nyaaya_fellowship.test_milestone1_feedback import ensure_user

FELLOW = "test.edit.fellow@example.com"
OTHER = "test.edit.other@example.com"
MANAGER = "test.edit.manager@example.com"
ELSEWHERE = "test.edit.bihar@example.com"
CENTRAL = "test.edit.central@example.com"


class TestEditing(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_user(FELLOW, "Edit Fellow", ["Samvidhaan Fellow"], "919000000051", state="Karnataka")
		ensure_user(OTHER, "Edit Other", ["Samvidhaan Fellow"], "919000000052", state="Karnataka")
		ensure_user(MANAGER, "Edit Manager", ["State Manager"], "919000000053", state="Karnataka")
		ensure_user(ELSEWHERE, "Edit Bihar", ["State Manager"], "919000000054", state="Bihar")
		ensure_user(CENTRAL, "Edit Central", ["Central Team"], "919000000055")

	def tearDown(self):
		frappe.set_user("Administrator")

	def session(self, **values):
		frappe.set_user(FELLOW)
		return frappe.get_doc({
			"doctype": "LLP Session", "fellow": FELLOW, "venue": "Panchayat hall", "topic": "Maintenance rights",
			"kind_of_engagement": "Community Legal Awareness Session", "participants_profile": "Women's group",
			"status": "Conducted", "session_date": "2026-09-10", "number_of_attendees": 83, **values,
		}).insert()

	def planned(self):
		return self.session(status="Planned", session_date=None, number_of_attendees=None, scheduled_date="2026-09-20 00:00:00")

	def waiting(self):
		frappe.set_user(MANAGER)
		return {r["name"] for r in pwa._pending_validations(limit=500)}

	def test_a_planned_session_waits_for_nobody_until_it_is_held(self):
		doc = self.planned()
		self.assertNotIn(doc.name, self.waiting())
		self.assertFalse(records.record("session", doc.name)["can_validate"])
		self.assertRaises(frappe.ValidationError, validation.decide, "session", doc.name, "Validated")

		# What the app sends when the fellow reports it, with no photo.
		frappe.set_user(FELLOW)
		self.assertTrue(records.record("session", doc.name)["can_report"])
		frappe.client.set_value("LLP Session", doc.name, {
			"status": "Conducted", "session_date": "2026-09-20", "number_of_attendees": 38,
		})
		self.assertIn(doc.name, self.waiting())
		self.assertFalse(records.record("session", doc.name)["can_report"])

	def test_a_plan_checked_too_early_waits_again_once_held(self):
		doc = self.planned()
		frappe.db.set_value("LLP Session", doc.name, "validation_status", "Validated")
		frappe.client.set_value("LLP Session", doc.name, {
			"status": "Conducted", "session_date": "2026-09-20", "number_of_attendees": 38,
		})
		self.assertEqual(frappe.db.get_value("LLP Session", doc.name, "validation_status"), "Pending")

	def test_a_plan_shows_only_what_is_known_before_the_session(self):
		doc = self.planned()
		names = {f["fieldname"] for f in editing.form("session", doc.name)["fields"]}
		self.assertIn("scheduled_date", names)
		self.assertNotIn("number_of_attendees", names)
		editing.save("session", doc.name, {"scheduled_date": "2026-09-25", "venue": "School"})
		self.assertEqual(frappe.db.get_value("LLP Session", doc.name, "venue"), "School")

	def test_a_fellows_correction_is_logged_and_checked_again(self):
		doc = self.session()
		frappe.set_user(MANAGER)
		validation.decide("session", doc.name, "Validated")
		frappe.set_user(FELLOW)
		# Frappe keeps no Version while in_test is set; the change log is the point here.
		frappe.flags.in_test = False
		try:
			with patch("fellowship_tool.nyaaya_fellowship.notify.record_waiting"):
				out = editing.save("session", doc.name, {"number_of_attendees": 38})
		finally:
			frappe.flags.in_test = True
		self.assertEqual(out["validation_status"], "Pending")
		self.assertFalse(frappe.db.get_value("LLP Session", doc.name, "validated_by"))
		change = records.record("session", doc.name)["changes"][0]
		self.assertEqual((change["old"], change["new"], change["by"]), ("83", "38", "Edit Fellow"))

	def test_a_managers_correction_keeps_the_check(self):
		doc = self.session()
		frappe.set_user(MANAGER)
		validation.decide("session", doc.name, "Validated")
		editing.save("session", doc.name, {"number_of_attendees": 40})
		self.assertEqual(frappe.db.get_value("LLP Session", doc.name, "validation_status"), "Validated")

	def test_only_the_fellow_and_their_manager_may_edit(self):
		doc = self.session()
		for user in (OTHER, ELSEWHERE, CENTRAL):
			frappe.set_user(user)
			self.assertRaises(frappe.PermissionError, editing.save, "session", doc.name, {"venue": "x"})

	def test_bookkeeping_and_required_answers_are_protected(self):
		doc = self.session()
		for field in ("validation_status", "fellow", "state", "status", "validated_by"):
			self.assertRaises(frappe.PermissionError, editing.save, "session", doc.name, {field: "x"})
		self.assertRaises(frappe.ValidationError, editing.save, "session", doc.name, {"venue": ""})

	def test_two_people_editing_do_not_overwrite_each_other(self):
		doc = self.session()
		opened = editing.form("session", doc.name)["modified"]
		frappe.db.set_value("LLP Session", doc.name, "venue", "Moved")
		self.assertRaises(frappe.ValidationError, editing.save, "session", doc.name, {"venue": "x"}, opened)
