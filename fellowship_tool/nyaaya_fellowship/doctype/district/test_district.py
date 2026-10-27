"""The free-text → District mapping used by the location migration.

	bench --site samvidhaan.localhost run-tests --module \
		fellowship_tool.nyaaya_fellowship.doctype.district.test_district

One test class, because only one thing here can silently go wrong: a district
that fails to map and orphans a record. The resolver must map what it can and
return None — never a wrong district — for what it can't.
"""

from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship.setup import _resolve_district, seed_location_masters


class TestDistrict(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		seed_location_masters()

	def test_resolves_link_name_district_name_and_free_text(self):
		self.assertEqual(_resolve_district("Karnataka-Belagavi", "Karnataka"), "Karnataka-Belagavi")
		self.assertEqual(_resolve_district("Belagavi", "Karnataka"), "Karnataka-Belagavi")
		self.assertEqual(_resolve_district("Kittur block, Belagavi", "Karnataka"), "Karnataka-Belagavi")

	def test_refuses_to_guess(self):
		# Right district name, wrong state — mapping it would move the record.
		self.assertIsNone(_resolve_district("Belagavi", "Bihar"))
		self.assertIsNone(_resolve_district("Somewhere else", "Karnataka"))
		self.assertIsNone(_resolve_district("Belagavi", None))
