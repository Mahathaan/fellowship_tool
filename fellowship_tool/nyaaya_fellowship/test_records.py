"""The Records tab's endpoints. Reads only; nothing is saved."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship.records import record, records


class TestRecords(FrappeTestCase):
	def test_list_shape_and_paging(self):
		page = records(limit=5)
		self.assertIn("total", page)
		self.assertLessEqual(len(page["records"]), 5)
		dates = [r["date"] or "" for r in page["records"]]
		self.assertEqual(dates, sorted(dates, reverse=True))
		for r in page["records"]:
			self.assertTrue({"doctype", "slug", "name", "title", "kind"} <= set(r))

	def test_kind_filter_splits_sessions(self):
		for r in records(kind="activity", limit=20)["records"]:
			self.assertEqual(r["kind"], "activity")
		for r in records(kind="awareness", limit=20)["records"]:
			self.assertEqual(r["kind"], "awareness")

	def test_one_record(self):
		rows = records(limit=1)["records"]
		if not rows:
			self.skipTest("No records on this site")
		r = rows[0]
		out = record(r["slug"], r["name"])
		self.assertEqual(out["name"], r["name"])
		self.assertIsInstance(out["sections"], list)
		labels = [row["label"] for s in out["sections"] for row in s["rows"]]
		self.assertNotIn("Validation Status", labels)

	def test_unknown_kind(self):
		with self.assertRaises(frappe.ValidationError):
			record("nothing", "X")
