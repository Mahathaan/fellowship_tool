"""Who hears about a record waiting for a check, and when. Nothing is saved."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import notify


def _doc(doctype="Client Counselling", **kw):
	return frappe.get_doc({"doctype": doctype, "fellow": "Administrator", "validation_status": "Pending", **kw})


class TestNotify(FrappeTestCase):
	def test_waiting(self):
		self.assertTrue(notify._waiting(_doc()))
		self.assertFalse(notify._waiting(_doc(validation_status="Validated")))
		self.assertFalse(notify._waiting(_doc("LLP Session", status="Planned")))
		self.assertTrue(notify._waiting(_doc("LLP Session", status="Conducted")))
		self.assertFalse(notify._waiting(_doc("Pre Litigation Support")))
		self.assertTrue(notify._waiting(_doc("Pre Litigation Support", action_taken="RTI filed")))
		self.assertFalse(notify._waiting(None))

	def test_fellow_is_never_told_about_their_own_record(self):
		self.assertNotIn("Administrator", notify.recipients(_doc(state="Bihar")))

	def test_tells_once_when_a_record_starts_waiting(self):
		doc = _doc(state="Bihar")
		frappe.flags.in_test = False
		try:
			with (
				patch.object(notify, "recipients", return_value=["manager@example.com"]),
				patch.object(type(doc), "get_doc_before_save", return_value=None),
				patch.object(notify.push, "notify") as phone,
				patch.object(notify.whatsapp, "notify") as chat,
			):
				notify.record_waiting(doc)
				self.assertEqual((phone.call_count, chat.call_count), (1, 1))
				# Saved again while still waiting: nothing new to say.
				with patch.object(type(doc), "get_doc_before_save", return_value=_doc(state="Bihar")):
					notify.record_waiting(doc)
				self.assertEqual((phone.call_count, chat.call_count), (1, 1))
		finally:
			frappe.flags.in_test = True

	def test_someone_else_saving_stays_quiet(self):
		doc = _doc(fellow="someone@example.com")
		frappe.flags.in_test = False
		try:
			with patch.object(notify.push, "notify") as phone:
				notify.record_waiting(doc)
			phone.assert_not_called()
		finally:
			frappe.flags.in_test = True
