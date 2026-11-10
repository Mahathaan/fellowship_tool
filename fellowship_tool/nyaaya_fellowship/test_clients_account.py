"""My account, clients, cases and videos. Reads only, except the layer rule,
which is checked on a document built in memory against a Client that is never
changed (no client named here exists)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import account, clients, videos


class TestClientsAccount(FrappeTestCase):
	def test_account(self):
		me = account.me()
		self.assertIn("languages", me)
		self.assertEqual(account._pretty("09876543210"), "+91 98765 43210")
		with self.assertRaises(frappe.ValidationError):
			account.set_language("xx")

	def test_clients_list(self):
		page = clients.clients(limit=5)
		self.assertLessEqual(len(page["clients"]), 5)
		for c in page["clients"]:
			self.assertTrue({"name", "client_name", "layer"} <= set(c))

	def test_one_client_and_case(self):
		rows = clients.clients(limit=1)["clients"]
		if rows:
			out = clients.client(rows[0]["name"])
			self.assertEqual(out["name"], rows[0]["name"])
		onb = frappe.get_all("New Client Onboarding", limit=1, pluck="name")
		if onb:
			self.assertEqual(clients.case(onb[0])["name"], onb[0])

	def test_layer_rule_ignores_unknown_client(self):
		doc = frappe.get_doc({"doctype": "Pre Litigation Support", "client": "CLI-NOT-THERE", "outcome": "Moved to Litigation"})
		clients.advance_layer(doc)  # nothing to move; must not raise

	def test_videos_shape(self):
		out = videos.my_videos()
		self.assertEqual(out["target"], videos.MONTHLY_TARGET)
		self.assertIn("videos", out)
