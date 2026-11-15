"""The app's languages: every catalogue is complete and well formed, every
language exists in Frappe, and Frappe actually serves our strings."""

import csv
import os
import re

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship.account import LANGUAGES, ensure_languages

FOLDER = frappe.get_app_path("fellowship_tool", "translations")
SLOTS = re.compile(r"\{\d\}")


def _rows(code):
	with open(os.path.join(FOLDER, f"{code}.csv"), encoding="utf-8") as f:
		return list(csv.reader(f))


class TestTranslations(FrappeTestCase):
	def test_every_language_has_a_complete_catalogue(self):
		sources = None
		for code, _label in LANGUAGES[1:]:
			rows = _rows(code)
			keys = [r[0] for r in rows]
			self.assertTrue(all(len(r) == 2 and r[1].strip() for r in rows), code)
			if sources is None:
				sources = keys
			self.assertEqual(keys, sources, f"{code} has different strings")

	def test_placeholders_survive_translation(self):
		for code, _label in LANGUAGES[1:]:
			for source, text in _rows(code):
				self.assertEqual(sorted(SLOTS.findall(source)), sorted(SLOTS.findall(text)), f"{code}: {source}")

	def test_languages_exist_in_frappe(self):
		ensure_languages()
		for code, _label in LANGUAGES:
			self.assertTrue(frappe.db.exists("Language", code), code)

	def test_frappe_serves_our_strings(self):
		for code in ("hi", "ta"):
			messages = frappe.translate.get_all_translations(code)
			expected = dict(_rows(code))
			self.assertEqual(messages.get("Awareness session"), expected["Awareness session"], code)
			self.assertEqual(messages.get("Validation Status"), expected["Validation Status"], code)
