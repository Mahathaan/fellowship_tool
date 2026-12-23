"""A typed partner name becomes a pending partner; a manager decides what happens to it."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import partners


def _state(name="Bihar"):
	if not frappe.db.exists("State", name):
		frappe.get_doc({"doctype": "State", "state_name": name}).insert(ignore_permissions=True)
	return name


def _session(name, state):
	return frappe.get_doc({"doctype": "LLP Session", "fellow": "Administrator", "state": state, "partner_organisation": name})


def _partner(name, state, approval="Approved"):
	return frappe.get_doc(
		{"doctype": "Partner Organisation", "organisation_name": name, "organisation_type": "NGO", "state": state, "approval": approval}
	).insert(ignore_permissions=True)


class TestPartners(FrappeTestCase):
	def test_typed_name_becomes_pending(self):
		state = _state()
		doc = _session("  Test   Mahila Samiti ", state)
		partners.adopt(doc)
		self.assertEqual(doc.partner_organisation, "Test Mahila Samiti")
		row = frappe.get_doc("Partner Organisation", "Test Mahila Samiti")
		self.assertEqual((row.approval, row.state), ("Pending", state))

	def test_typed_name_passes_link_check(self):
		# Frappe checks Links before before_validate; the session must adopt first.
		state = _state()
		doc = _session("Test K.C. Law College", state)
		doc._action = "save"
		doc._validate_links()
		self.assertEqual(frappe.db.get_value("Partner Organisation", "Test K.C. Law College", "approval"), "Pending")

	def test_existing_name_is_reused(self):
		state = _state()
		_partner("Test Gram Vikas", state)
		doc = _session("test gram vikas", state)
		partners.adopt(doc)
		self.assertEqual(doc.partner_organisation, "Test Gram Vikas")
		self.assertEqual(frappe.db.count("Partner Organisation", {"organisation_name": ["like", "test gram vikas"]}), 1)

	def test_blank_name_is_left_alone(self):
		doc = _session("   ", _state())
		partners.adopt(doc)
		self.assertFalse(doc.partner_organisation.strip())

	def test_approve_merge_remove(self):
		state = _state()
		_partner("Test Keep", state)
		_partner("Test Typo", state, "Pending")
		_partner("Test Spare", state, "Pending")

		partners.approve("Test Typo")
		self.assertEqual(frappe.db.get_value("Partner Organisation", "Test Typo", "approval"), "Approved")

		with self.assertRaises(frappe.ValidationError):
			partners.merge("Test Typo", "Test Typo")

		partners.merge("Test Typo", "Test Keep")
		self.assertFalse(frappe.db.exists("Partner Organisation", "Test Typo"))
		self.assertTrue(frappe.db.exists("Partner Organisation", "Test Keep"))
		self.assertEqual(frappe.session.user, "Administrator")

		partners.remove("Test Spare")
		self.assertFalse(frappe.db.exists("Partner Organisation", "Test Spare"))

	def test_queue_puts_pending_first(self):
		state = _state()
		_partner("Test Waiting", state, "Pending")
		out = partners.queue()
		self.assertIn("Test Waiting", [r.name for r in out["pending"]])
		self.assertTrue(all(r.approval != "Pending" for r in out["approved"]))

	def test_others_are_refused(self):
		frappe.set_user("Guest")
		try:
			for call in (partners.queue, lambda: partners.approve("x"), lambda: partners.remove("x")):
				with self.assertRaises(frappe.PermissionError):
					call()
		finally:
			frappe.set_user("Administrator")
