"""The video form's server side. Reads only; nothing is saved."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship.patches.seed_video_topics import VIDEO_TOPICS


class TestVideoUpload(FrappeTestCase):
	def test_topics_seeded(self):
		for option in VIDEO_TOPICS:
			self.assertTrue(frappe.db.exists("Video Topic", option), option)

	def test_form_options_offers_topics(self):
		from fellowship_tool.nyaaya_fellowship.pwa import form_options

		values = [o["value"] for o in form_options()["video_topic"]]
		self.assertIn("Labour rights", values)
		self.assertEqual(values[-1], "Other")

	def test_a_link_counts_as_the_raw_video(self):
		doc = frappe.get_doc(
			{
				"doctype": "Video Documentation",
				"fellow": "Administrator",
				"state": "Bihar",
				"video_title": "How to claim maternity benefit",
				"deadline": "2026-11-15",
				"status": "Raw Uploaded",
				"raw_video_url": "https://drive.google.com/file/d/1AbCdEf/view",
			}
		)
		doc.run_method("validate")  # no throw: the link is the evidence
		doc.raw_video_url = ""
		with self.assertRaises(frappe.ValidationError):
			doc.run_method("validate")
