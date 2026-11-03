"""Sending a record back and resubmitting it. Nothing here is saved: the rules are
checked on documents built in memory, and the endpoints are called only in ways
they refuse before writing."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship.permissions import _is_resubmit
from fellowship_tool.nyaaya_fellowship.validation import decide, resubmit


def session(status, before, fellow="asha@example.com"):
	doc = frappe.get_doc({"doctype": "LLP Session", "fellow": fellow, "validation_status": status})
	doc._doc_before_save = frappe.get_doc({"doctype": "LLP Session", "fellow": fellow, "validation_status": before})
	return doc


class TestFlagging(FrappeTestCase):
	def test_fellow_may_resubmit_own_flagged_record(self):
		self.assertTrue(_is_resubmit(session("Pending", "Flagged"), "asha@example.com"))

	def test_not_someone_elses(self):
		self.assertFalse(_is_resubmit(session("Pending", "Flagged"), "ravi@example.com"))

	def test_fellow_may_not_validate_or_flag(self):
		self.assertFalse(_is_resubmit(session("Validated", "Flagged"), "asha@example.com"))
		self.assertFalse(_is_resubmit(session("Flagged", "Pending"), "asha@example.com"))
		self.assertFalse(_is_resubmit(session("Pending", "Validated"), "asha@example.com"))

	def test_status_option_exists(self):
		for doctype in ("LLP Session", "Client Counselling", "New Client Onboarding", "Pre Litigation Support"):
			options = frappe.get_meta(doctype).get_field("validation_status").options.split("\n")
			self.assertIn("Flagged", options, doctype)

	def test_only_validators_decide(self):
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				decide("session", "LLP-0000-00000", "Validated")
		finally:
			frappe.set_user("Administrator")

	def test_unknown_kind_refused(self):
		with self.assertRaises(frappe.ValidationError):
			decide("video", "VID-0000-00000", "Validated")
		with self.assertRaises(frappe.ValidationError):
			resubmit("video", "VID-0000-00000", {})
