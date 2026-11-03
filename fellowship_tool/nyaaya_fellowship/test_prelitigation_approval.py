"""Checks for the pre-litigation approval step.

The part worth a test: a fellow must not be able to approve their own request, a
decision must say who made it, and the fellow must be told once and only once.
"""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import pwa
from fellowship_tool.nyaaya_fellowship.test_milestone1_feedback import ensure_user

ASHA = "test.asha.pl@example.com"
MEERA = "test.meera.pl@example.com"  # State Manager


class TestPreLitigationApproval(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not frappe.db.exists("State", "Karnataka"):
			frappe.get_doc({"doctype": "State", "state_name": "Karnataka"}).insert(ignore_permissions=True)
		ensure_user(MEERA, "Test Meera", ["State Manager"], "919000000021", state="Karnataka")
		ensure_user(ASHA, "Test Asha", ["Samvidhaan Fellow"], "919000000022", state="Karnataka")

	def tearDown(self):
		frappe.set_user("Administrator")

	def request(self, **kwargs):
		frappe.set_user(ASHA)
		client = frappe.get_doc(
			{"doctype": "Client", "client_name": "Rekha Devi", "first_fellow": ASHA, "state": "Karnataka"}
		).insert()
		fields = {
			"doctype": "Pre Litigation Support",
			"fellow": ASHA,
			"client": client.name,
			"client_name": client.client_name,
			"date_of_request": "2026-10-30",
			"support_requested": "Draft a legal notice for unpaid wages.",
		}
		fields.update(kwargs)
		return frappe.get_doc(fields).insert()

	def test_a_request_starts_pending_even_if_the_fellow_sends_approved(self):
		doc = self.request(approval_status="Approved")
		self.assertEqual(doc.approval_status, "Pending")
		self.assertFalse(doc.approval_decided_by)

	def test_a_fellow_cannot_approve_their_own_request(self):
		doc = self.request()
		doc.approval_status = "Approved"
		self.assertRaises(frappe.PermissionError, doc.save)

	def test_a_state_manager_decides_and_the_decision_is_stamped(self):
		doc = self.request()
		frappe.set_user(MEERA)
		doc = frappe.get_doc("Pre Litigation Support", doc.name)
		doc.approval_status = "Rejected"
		doc.save()
		self.assertEqual(doc.approval_decided_by, MEERA)
		self.assertTrue(doc.approval_decided_on)
		self.assertEqual(doc.approval_seen, 0)

	def test_the_fellow_is_told_once(self):
		doc = self.request()
		frappe.set_user(MEERA)
		decided = frappe.get_doc("Pre Litigation Support", doc.name)
		decided.approval_status = "Approved"
		decided.save()

		frappe.set_user(ASHA)
		alerts = pwa.alerts()
		self.assertIn(doc.name, [a.name for a in alerts["approvals"]])
		self.assertGreaterEqual(alerts["count"], 1)

		pwa.mark_approval_seen(doc.name)
		self.assertNotIn(doc.name, [a.name for a in pwa.alerts()["approvals"]])

	def test_nobody_else_can_clear_the_fellows_alert(self):
		doc = self.request()
		frappe.set_user(MEERA)
		self.assertRaises(frappe.PermissionError, pwa.mark_approval_seen, doc.name)

	def test_the_action_comes_after_approval(self):
		self.assertRaises(frappe.ValidationError, self.request, action_taken="Sent a notice.")

		doc = self.request()
		doc.action_taken = "Sent a notice."
		self.assertRaises(frappe.ValidationError, doc.save)

		frappe.set_user(MEERA)
		decided = frappe.get_doc("Pre Litigation Support", doc.name)
		decided.approval_status = "Approved"
		decided.save()

		frappe.set_user(ASHA)
		self.assertIn(doc.name, [r.name for r in pwa._prelitigation_to_act()])
		doc = frappe.get_doc("Pre Litigation Support", doc.name)
		doc.action_taken = "Sent a notice by registered post."
		doc.save()
		self.assertNotIn(doc.name, [r.name for r in pwa._prelitigation_to_act()])

	def test_only_a_request_with_its_action_can_be_validated(self):
		doc = self.request()
		frappe.set_user(MEERA)
		doc = frappe.get_doc("Pre Litigation Support", doc.name)
		doc.validation_status = "Validated"
		self.assertRaises(frappe.ValidationError, doc.save)
