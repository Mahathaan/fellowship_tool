from unittest.mock import MagicMock, patch

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import gcal


def response(status=200):
	r = MagicMock(status_code=status, ok=status < 400)
	r.raise_for_status.side_effect = None if status < 400 else RuntimeError(status)
	return r


class TestSupervisorCalendar(FrappeTestCase):
	def setUp(self):
		self.doc = frappe._dict(doctype="New Client Onboarding", name="NCO-TEST-1")

	@patch.object(gcal, "_headers", return_value={})
	@patch.object(gcal.requests, "put", return_value=response())
	@patch.object(gcal.requests, "post", return_value=response(409))
	def test_a_rescheduled_hearing_moves_its_entry_instead_of_adding_one(self, post, put, _headers):
		gcal._push_event("cal1", self.doc, "Hearing", "2026-12-20", "Case 1")

		body = put.call_args.kwargs["json"]
		self.assertEqual(put.call_args.args[0].split("/")[-1], gcal._event_id(self.doc))
		self.assertEqual(body["start"], {"date": "2026-12-20"})
		self.assertEqual(body["end"], {"date": "2026-12-21"})
		self.assertEqual(body["status"], "confirmed")

	@patch.object(gcal, "_credentials", return_value=None)
	@patch.object(gcal.requests, "post")
	def test_nothing_is_sent_until_a_service_account_is_configured(self, post, _credentials):
		gcal.push_to_supervisors(self.doc, "Hearing", "2026-12-20", "Case 1")
		post.assert_not_called()

	def test_an_entry_never_names_a_client(self):
		doc = frappe._dict(
			name="NCO-TEST-1", court_name="District Court", district_block_location="X",
			case_number="12/2026", case_stage="Evidence", fellow="f@example.com", client_name="Asha Devi",
		)
		subject, description = gcal._hearing_text(doc)
		self.assertNotIn("Asha", subject + description)
