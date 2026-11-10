"""The desktop screens' endpoints. Reads only; nothing is saved."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import office


class TestOffice(FrappeTestCase):
	def test_home_national(self):
		# Administrator counts as Central Team IT: the national view.
		out = office.home()
		self.assertTrue(out["national"])
		for key in ("sessions", "counselling", "prelitigation", "cases", "waiting", "questions_open"):
			self.assertIn(key, out["stats"])
		self.assertEqual(len(out["videos"]), len(office.VIDEO_STAGES))

	def test_lists(self):
		self.assertIn("fellows", office.fellows())
		self.assertIn("records", office.queue())
		self.assertIn("issues", office.issues())
		self.assertIn("columns", office.video_pipeline())
		self.assertIn("questions", office.questions())

	def test_report_measures(self):
		out = office.report()
		self.assertEqual([m["key"] for m in out["measures"]], [k for k, _l in office.MEASURES])

	def test_review_refuses_bad_decision(self):
		with self.assertRaises(frappe.ValidationError):
			office.review_question("ANQ-NOT-THERE", "Maybe")

	def test_fellows_are_refused(self):
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				office.home()
		finally:
			frappe.set_user("Administrator")
