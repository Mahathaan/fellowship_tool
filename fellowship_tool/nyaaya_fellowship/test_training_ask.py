"""Training material and Ask Nyaaya for fellows. Reads only, and refusals that
happen before anything is written."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import ask, training


class TestTrainingAsk(FrappeTestCase):
	def test_training_shape(self):
		for section in training.materials()["sections"]:
			self.assertTrue(section["title"])
			for item in section["items"]:
				self.assertTrue(item["url"])

	def test_material_needs_file_or_link(self):
		doc = frappe.get_doc({"doctype": "Training Material", "title": "x", "section": "Getting started"})
		with self.assertRaises(frappe.ValidationError):
			doc.run_method("validate")

	def test_buckets(self):
		self.assertEqual(ask._bucket("Assigned"), "answer")
		self.assertEqual(ask._bucket("Needs Revision"), "answer")
		self.assertEqual(ask._bucket("Under Review"), "review")
		self.assertEqual(ask._bucket("Sent to Asker"), "sent")

	def test_my_questions_shape(self):
		self.assertIn("questions", ask.my_questions())

	def test_only_the_assigned_fellow_answers(self):
		name = frappe.get_all("Ask Nyaaya Question", limit=1, pluck="name")
		if not name:
			self.skipTest("No questions on this site")
		fellow = frappe.db.get_value("Ask Nyaaya Question", name[0], "fellow")
		if fellow == "Administrator":
			self.skipTest("Question assigned to Administrator")
		with self.assertRaises(frappe.PermissionError):
			ask.save_answer(name[0], "x")
