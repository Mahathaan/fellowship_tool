"""State Managers keep their own choice lists, and the central team's dashboard.

What matters here is that one state's change never leaks into another state's
forms, and that nothing in use can disappear from under old records.
"""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import lists, office, pwa
from fellowship_tool.nyaaya_fellowship.test_milestone1_feedback import ensure_user

KA_MANAGER = "test.lists.ka@example.com"
BR_MANAGER = "test.lists.br@example.com"
KA_FELLOW = "test.lists.fellow@example.com"
CENTRAL = "test.lists.central@example.com"
SHARED = "Test shared session type"


class TestLists(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		for s in ("Karnataka", "Bihar"):
			if not frappe.db.exists("State", s):
				frappe.get_doc({"doctype": "State", "state_name": s}).insert(ignore_permissions=True)
		ensure_user(KA_MANAGER, "Test KA", ["State Manager"], "919000000031", state="Karnataka")
		ensure_user(BR_MANAGER, "Test BR", ["State Manager"], "919000000032", state="Bihar")
		ensure_user(KA_FELLOW, "Test Fellow", ["Samvidhaan Fellow"], "919000000033", state="Karnataka")
		ensure_user(CENTRAL, "Test Central", ["Central Team"], "919000000034")
		if not frappe.db.exists("Engagement Kind", SHARED):
			frappe.get_doc(
				{"doctype": "Engagement Kind", "option": SHARED, "label": SHARED, "enabled": 1}
			).insert(ignore_permissions=True)

	def tearDown(self):
		frappe.set_user("Administrator")

	def offered(self, user):
		frappe.set_user(user)
		values = [o["value"] for o in pwa.form_options()["kind_of_engagement"]]
		frappe.set_user("Administrator")
		return values

	def items(self, data, key="session_types"):
		return {i["name"]: i for i in next(x for x in data["lists"] if x["key"] == key)["items"]}

	def test_an_added_type_reaches_only_that_state(self):
		frappe.set_user(KA_MANAGER)
		data = lists.add_item("session_types", "Test legal aid camp")
		self.assertTrue(self.items(data)["Test legal aid camp"]["own"])
		self.assertIn("Test legal aid camp", self.offered(KA_FELLOW))
		frappe.set_user(BR_MANAGER)
		self.assertNotIn("Test legal aid camp", self.items(lists.lists()))

	def test_hiding_a_shared_type_hides_it_in_one_state_only(self):
		frappe.set_user(KA_MANAGER)
		lists.set_shown("session_types", SHARED, 0)
		self.assertNotIn(SHARED, self.offered(KA_FELLOW))
		frappe.set_user(BR_MANAGER)
		self.assertTrue(self.items(lists.lists())[SHARED]["shown"])
		frappe.set_user(KA_MANAGER)
		lists.set_shown("session_types", SHARED, 1)
		self.assertIn(SHARED, self.offered(KA_FELLOW))

	def test_renaming_a_shared_type_makes_a_copy_for_the_state(self):
		frappe.set_user(KA_MANAGER)
		data = lists.rename_item("session_types", SHARED, "Test shared, Karnataka words")
		mine = self.items(data)
		self.assertTrue(mine["Test shared, Karnataka words"]["own"])
		self.assertFalse(mine[SHARED]["shown"])
		self.assertTrue(frappe.db.exists("Engagement Kind", SHARED))
		frappe.set_user(BR_MANAGER)
		self.assertTrue(self.items(lists.lists())[SHARED]["shown"])
		frappe.set_user(KA_MANAGER)
		lists.set_shown("session_types", SHARED, 1)

	def test_a_shared_type_cannot_be_deleted_by_a_state(self):
		frappe.set_user(KA_MANAGER)
		self.assertRaises(frappe.ValidationError, lists.delete_item, "session_types", SHARED)

	def test_a_fellow_cannot_change_lists(self):
		frappe.set_user(KA_FELLOW)
		self.assertRaises(frappe.PermissionError, lists.add_item, "session_types", "Fellow's own type")

	def test_a_manager_adds_and_removes_an_unused_district(self):
		frappe.set_user(KA_MANAGER)
		data = lists.add_item("districts", "Test district")
		self.assertIn("Karnataka-Test district", self.items(data, "districts"))
		data = lists.delete_item("districts", "Karnataka-Test district")
		self.assertNotIn("Karnataka-Test district", self.items(data, "districts"))

	def test_the_central_dashboard_answers_for_all_states_and_one(self):
		frappe.set_user(CENTRAL)
		every = office.national()
		self.assertTrue(every["by_state"])
		one = office.national(state="Karnataka", period="quarter")
		self.assertEqual(one["by_state"], [])
		self.assertEqual(len(one["trend"]), office.TREND_MONTHS)
		frappe.set_user(KA_MANAGER)
		self.assertRaises(frappe.PermissionError, office.national)
