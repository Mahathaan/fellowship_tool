"""The parsing the reporting-form import turns on: dates, case numbers, and the
roster's name aliases. Everything here runs without a site.

	bench --site samvidhaan.localhost run-tests --module \
		fellowship_tool.nyaaya_fellowship.test_import_forms
"""

import unittest

from fellowship_tool.nyaaya_fellowship import roster
from fellowship_tool.nyaaya_fellowship.import_forms import _case_key, _date, _name_candidates


class TestImportParsing(unittest.TestCase):
	def test_dates_are_read_as_month_first(self):
		self.assertEqual(_date("2/8/2026"), "2026-02-08")
		self.assertEqual(_date("2/8/2026 11:43:21"), "2026-02-08")

	def test_day_first_rows_are_recognised_by_an_impossible_month(self):
		self.assertEqual(_date("17/2/2026"), "2026-02-17")

	def test_unreadable_dates_stay_empty_rather_than_guessed(self):
		for value in ("", "Nil", "13/13/2026", "2026", "1/1/1899"):
			self.assertIsNone(_date(value), value)

	def test_case_numbers_match_through_punctuation_and_case(self):
		self.assertEqual(_case_key("CRL.MISC 78/2026"), _case_key("crl misc 78/2026"))
		self.assertEqual(_case_key("C. Miss 88/2025"), "cmiss882025")
		self.assertNotEqual(_case_key("78/2026"), _case_key("79/2026"))

	def test_a_shared_session_offers_each_name_in_turn(self):
		self.assertEqual(
			list(_name_candidates("Sandarshini,Shirisha Reddy & Gagana M")),
			[
				"sandarshini,shirisha reddy & gagana m",
				"sandarshini",
				"shirisha reddy",
				"gagana m",
			],
		)

	def test_no_alias_points_at_two_different_people(self):
		seen = {}
		for entry in roster.ROSTER:
			for name in (entry[0], *entry[6]):
				key = name.strip().lower()
				self.assertNotIn(key, seen, f"{name} is claimed by {seen.get(key)} and {entry[0]}")
				seen[key] = entry[0]

	def test_a_fellow_without_an_email_gets_an_unusable_address(self):
		address = roster.email_for("Sunita Kumari", None)
		self.assertEqual(address, f"sunita.kumari@{roster.PLACEHOLDER_DOMAIN}")
		self.assertEqual(roster.email_for("Sireen Bani", "shireenbani121@gmail.com"), "shireenbani121@gmail.com")


if __name__ == "__main__":
	unittest.main()
