"""Checks for the daily eCourts hearing refresh, with eCourts itself replaced.

Worth a test: a moved hearing reaches the record, a case that cannot be found does
not stop the others, disposed cases are left alone, and nothing runs unconfigured.
"""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import hearings

TODAY = "2026-11-03"


def make_case(cnr, **fields):
	doc = frappe.get_doc({"doctype": "New Client Onboarding", "cnr_number": cnr, "fellow": "Administrator", **fields})
	# Only the court fields matter here; skip the rest of the form's requirements.
	doc.flags.ignore_mandatory = True
	doc.flags.ignore_links = True
	doc.flags.ignore_validate = True
	return doc.insert(ignore_permissions=True)


def fake_ecourts(cnr):
	if cnr == "MISSING000000001":
		frappe.throw("No case found")
	return {"court_name": "Family Court, Hajipur", "case_stage": "EVIDENCE", "next_hearing_date": "2026-11-20"}


class TestHearingRefresh(FrappeTestCase):
	def setUp(self):
		frappe.conf.ecourts_api_token = "test-token"

	def tearDown(self):
		frappe.conf.pop("ecourts_api_token", None)
		frappe.db.rollback()

	@patch.object(hearings.gcal, "sync_hearing_event")
	@patch.object(hearings, "ecourts_case", side_effect=fake_ecourts)
	def test_a_moved_hearing_reaches_the_record_and_the_calendar(self, lookup, sync):
		moved = make_case("BRVS010012342024", next_hearing_date="2026-11-02")
		missing = make_case("MISSING000000001", next_hearing_date="2026-11-02")
		disposed = make_case("BRVS010099992024", next_hearing_date="2026-11-02", case_stage="Disposed")

		summary = hearings.refresh_hearings(pause=0, today=TODAY)

		self.assertEqual(str(frappe.db.get_value("New Client Onboarding", moved.name, "next_hearing_date")), "2026-11-20")
		self.assertTrue(any(missing.name in f for f in summary["failed"]))
		self.assertNotIn("BRVS010099992024", [c.args[0] for c in lookup.call_args_list])
		self.assertTrue(sync.called)
		self.assertEqual(str(frappe.db.get_value("New Client Onboarding", disposed.name, "next_hearing_date")), "2026-11-02")

	@patch.object(hearings, "ecourts_case", side_effect=fake_ecourts)
	def test_a_case_far_ahead_waits_for_its_weekly_turn(self, lookup):
		far = make_case("BRVS010055552024", next_hearing_date="2027-02-01")
		due_days = [d for d in range(7) if far.name in [c.name for c in hearings.due_cases(frappe.utils.getdate(f"2026-11-0{2 + d}"))]]
		self.assertEqual(len(due_days), 1)

	def test_nothing_runs_without_the_key(self):
		frappe.conf.pop("ecourts_api_token", None)
		self.assertIn("skipped", hearings.refresh_hearings(pause=0, today=TODAY))
