"""Scoping check for both fellow-owned DocTypes.

	bench --site samvidhaan.localhost run-tests --module \
		fellowship_tool.nyaaya_fellowship.doctype.client_counselling.test_client_counselling

Runs against the demo data (`demo.seed_awareness`). One test, not a suite: the
only thing worth proving is that a fellow sees their own rows, a manager sees
their own state, and neither can delete. Use `get_list`, never `get_all` —
`get_all` skips permissions and will pass no matter how broken the rule is.
"""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship.demo import ASHA, BIHAR, KARNATAKA, seed_awareness

DOCTYPES = ("Client Counselling", "New Client Onboarding")
BIHAR_MANAGER = "sunil.manager@example.com"


class TestClientCounselling(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		seed_awareness()

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_fellow_sees_only_own_records(self):
		frappe.set_user(ASHA)
		for doctype in DOCTYPES:
			fellows = frappe.get_list(doctype, pluck="fellow")
			self.assertTrue(fellows, f"{doctype}: no demo rows to check against")
			self.assertEqual(set(fellows), {ASHA}, doctype)

	def test_manager_sees_only_own_state(self):
		frappe.set_user(BIHAR_MANAGER)
		for doctype in DOCTYPES:
			states = frappe.get_list(doctype, pluck="state")
			self.assertTrue(states, f"{doctype}: no demo rows to check against")
			self.assertEqual(set(states), {BIHAR}, doctype)
			self.assertNotIn(KARNATAKA, states, doctype)

	def test_fellow_cannot_delete(self):
		for doctype in DOCTYPES:
			frappe.set_user("Administrator")
			name = frappe.get_all(doctype, filters={"fellow": ASHA}, pluck="name")[0]
			frappe.set_user(ASHA)
			with self.assertRaises(frappe.PermissionError, msg=doctype):
				frappe.delete_doc(doctype, name)
