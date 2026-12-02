"""Sharing a resource and adding a question: what is refused. Nothing here saves a record."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import office, training


class TestResources(FrappeTestCase):
	def test_materials_shape(self):
		out = training.materials()
		self.assertEqual(set(out), {"sections", "shared", "can_share"})

	def test_share_refuses_bad_input(self):
		# Administrator has no assigned state, so nothing can be shared as them.
		with self.assertRaises(frappe.PermissionError):
			training.share("Toolkit X", "Toolkit", "https://drive.google.com/x")

	def test_unshare_refuses_what_nyaaya_published(self):
		doc = frappe.get_doc({"doctype": "Training Material", "title": "From Nyaaya", "section": "Guides", "kind": "Link", "url": "https://nyaaya.org"}).insert()
		with self.assertRaises(frappe.PermissionError):
			training.unshare(doc.name)

	def test_add_question_needs_a_question_and_a_fellow(self):
		with self.assertRaises(frappe.ValidationError):
			office.add_question("  ", "Administrator")
		with self.assertRaises(frappe.ValidationError):
			office.add_question("Can a wife claim maintenance?", "nobody@example.com")

	def test_add_question_refused_for_others(self):
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				office.add_question("Can a wife claim maintenance?", "Administrator")
		finally:
			frappe.set_user("Administrator")
