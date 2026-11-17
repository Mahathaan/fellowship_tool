"""The video editor's screens and the team's Send to editor. Reads and refusals only."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import editor, office


def _video(**kw):
	return frappe.get_doc(
		{
			"doctype": "Video Documentation",
			"fellow": "Administrator",
			"state": "Bihar",
			"video_title": "How to claim maternity benefit",
			"deadline": "2026-11-15",
			"status": "Revised",
			"raw_video_url": "https://drive.google.com/file/d/1AbCdEf/view",
			**kw,
		}
	)


class TestEditor(FrappeTestCase):
	def test_stage_follows_sent_to_editor(self):
		row = frappe._dict(status="Revised", sent_to_editor_on=None)
		self.assertEqual(office._stage(row), "Revised")
		row.sent_to_editor_on = "2026-11-17 10:00:00"
		self.assertEqual(office._stage(row), "With editor")
		row.status = "Final Uploaded"
		self.assertEqual(office._stage(row), "Final Uploaded")

	def test_pipeline_has_every_stage(self):
		out = office.video_pipeline()
		self.assertEqual([c["status"] for c in out["columns"]], [s for s, _l in office.VIDEO_STAGES])
		self.assertTrue(out["can_send"])  # Administrator counts as Central Team IT

	def test_feedback_takes_it_back_from_the_editor(self):
		doc = _video(status="Feedback Given", sent_to_editor_on="2026-11-17 10:00:00")
		doc.run_method("validate")
		self.assertIsNone(doc.sent_to_editor_on)

	def test_queue_tabs(self):
		for tab in editor.TABS:
			out = editor.queue(tab)
			self.assertEqual(set(out["counts"]), set(editor.TABS))
		with self.assertRaises(frappe.ValidationError):
			editor.queue("everything")

	def test_send_needs_a_video_in_review(self):
		with self.assertRaises(frappe.DoesNotExistError):
			office.send_to_editor("VID-NOT-THERE")

	def test_others_are_refused(self):
		frappe.set_user("Guest")
		try:
			for call in (lambda: editor.queue(), lambda: editor.video("VID-X"), lambda: editor.submit("VID-X", "https://x.y")):
				with self.assertRaises(frappe.PermissionError):
					call()
		finally:
			frappe.set_user("Administrator")
