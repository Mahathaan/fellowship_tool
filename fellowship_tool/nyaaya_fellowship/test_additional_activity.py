"""Who took part is required of awareness sessions only.

These tests build sessions in memory and never save them, so running them on a
site with real data leaves nothing behind.
"""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship.doctype.llp_session.llp_session import is_awareness


def session(kind, profile=None):
	return frappe.get_doc(
		{
			"doctype": "LLP Session",
			"status": "Conducted",
			"kind_of_engagement": kind,
			"participants_profile": profile,
			"venue": "District Collectorate, Hajipur",
			"topic": "Met the District Labour Officer.",
		}
	)


class TestAdditionalActivity(FrappeTestCase):
	def test_awareness_kinds(self):
		self.assertTrue(is_awareness("Community Legal Awareness Session"))
		self.assertTrue(is_awareness("Community Champion Legal Awareness Session"))
		self.assertFalse(is_awareness("Panel Discussion Participation"))
		self.assertFalse(is_awareness("Stakeholder Meeting/Consultation/Roundtable discussion"))
		self.assertFalse(is_awareness("Other"))
		self.assertFalse(is_awareness(None))

	def test_activity_needs_no_profile(self):
		session("Panel Discussion Participation")._check_participants()

	def test_awareness_session_needs_profile(self):
		with self.assertRaises(frappe.MandatoryError):
			session("Community Legal Awareness Session")._check_participants()
		session("Community Legal Awareness Session", "Women's group")._check_participants()

	def test_profile_not_required_in_doctype(self):
		df = frappe.get_meta("LLP Session").get_field("participants_profile")
		self.assertFalse(df.reqd)
