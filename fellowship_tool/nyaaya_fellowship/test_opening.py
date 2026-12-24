"""What the app asks for each time it opens."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import pwa


class TestOpening(FrappeTestCase):
	def test_the_words_are_sent_only_when_they_changed(self):
		frappe.local.lang = "hi"
		self.addCleanup(setattr, frappe.local, "lang", "en")
		first = pwa.bootstrap()
		self.assertTrue(first["messages"])
		self.assertIsNone(pwa.bootstrap(have=first["version"])["messages"])
		self.assertTrue(pwa.bootstrap(have="an older one")["messages"])
