"""Checks for the two modules a fellow works in outside the case layers:
video documentation and Ask Nyaaya questions.

What is worth testing here is the part that is easy to get wrong and expensive to
find out about later: a fellow must be able to create their own rows, must not be
able to delete them, a status must not run ahead of the evidence for it, and the
programme manager must actually be told when an answer is waiting.
"""

import frappe
from frappe.tests.utils import FrappeTestCase

FELLOW = "test.fellow.modules@example.com"
MANAGER = "test.pm.modules@example.com"


def ensure_user(email, first_name, roles, mobile, state=None):
	if not frappe.db.exists("User", email):
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": first_name,
				"send_welcome_email": 0,
				# validate_user requires both of these of a fellow.
				"mobile_no": mobile,
				"bar_council_id": "KAR/TEST/0001",
			}
		)
		user.insert(ignore_permissions=True)
	else:
		user = frappe.get_doc("User", email)
	user.add_roles(*roles)
	if state:
		user.db_set("assigned_state", state)
	return user


class TestFellowModules(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not frappe.db.exists("State", "Karnataka"):
			frappe.get_doc({"doctype": "State", "state_name": "Karnataka"}).insert(ignore_permissions=True)
		ensure_user(FELLOW, "Test Fellow", ["Samvidhaan Fellow"], "919000000001", state="Karnataka")
		ensure_user(MANAGER, "Test PM", ["Project Manager"], "919000000002")

	def tearDown(self):
		frappe.set_user("Administrator")

	def video(self, **kwargs):
		fields = {
			"doctype": "Video Documentation",
			"fellow": FELLOW,
			"video_title": "Maintenance rights",
			"deadline": "2026-09-20",
		}
		fields.update(kwargs)
		return frappe.get_doc(fields)

	def test_fellow_creates_video_and_state_comes_from_the_fellow(self):
		frappe.set_user(FELLOW)
		doc = self.video().insert()
		self.assertEqual(doc.state, "Karnataka")
		self.assertEqual(doc.status, "Planned")

	def test_status_cannot_claim_a_video_that_has_no_link(self):
		frappe.set_user(FELLOW)
		doc = self.video().insert()
		doc.status = "Raw Uploaded"
		self.assertRaises(frappe.ValidationError, doc.save)

		doc.reload()
		doc.raw_video_url = "https://drive.google.com/file/raw"
		doc.status = "Raw Uploaded"
		doc.save()
		self.assertEqual(doc.status, "Raw Uploaded")

	def test_fellow_cannot_delete_a_video(self):
		frappe.set_user(FELLOW)
		doc = self.video().insert()
		self.assertRaises(frappe.PermissionError, doc.delete)

	def test_answer_under_review_notifies_the_manager_who_assigned_it(self):
		frappe.set_user(MANAGER)
		question = frappe.get_doc(
			{
				"doctype": "Ask Nyaaya Question",
				"question": "Can a tenant be evicted without notice?",
				"fellow": FELLOW,
				"source": "WhatsApp helpline",
			}
		).insert()
		self.assertEqual(question.assigned_by, MANAGER)
		self.assertEqual(question.state, "Karnataka")

		frappe.set_user(FELLOW)
		question.reload()
		question.status = "Under Review"
		self.assertRaises(frappe.ValidationError, question.save)  # no answer written yet

		question.reload()
		question.answer = "No. The landlord has to serve a written notice first."
		question.status = "Under Review"
		question.save()
		self.assertTrue(question.answered_on)
		self.assertEqual(
			frappe.db.count("Notification Log", {"document_name": question.name, "for_user": MANAGER}), 1
		)

		frappe.set_user(MANAGER)
		question.reload()
		question.status = "Needs Revision"
		question.review_comment = "Add the notice period."
		question.save()
		self.assertEqual(question.reviewer, MANAGER)
		self.assertTrue(question.reviewed_on)
		self.assertEqual(
			frappe.db.count("Notification Log", {"document_name": question.name, "for_user": FELLOW}), 1
		)
