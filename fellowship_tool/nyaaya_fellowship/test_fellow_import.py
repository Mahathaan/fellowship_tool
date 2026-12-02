"""The bulk add reports every row before creating anything, and creates only the clean ones."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import fellow_import
from fellowship_tool.nyaaya_fellowship.setup import FELLOW_ROLE

CSV = "Full name,Mobile number,Email,Bar Council ID,Role,State,District,Language,Coordinator email\n"


def _ref(**over):
	ref = {
		"roles": (FELLOW_ROLE,),
		"states": {"Maharashtra": ["Mumbai", "Thane"]},
		"languages": {"Hindi": "hi"},
		"mobiles": {"9820000001"},
		"emails": {"taken@example.com"},
		"coordinators": set(),
	}
	return ref | over


def _row(**over):
	row = {"row": 2, "full_name": "Asha Patil", "mobile": "9820000002", "email": "", "bar_council_id": "MAH/1/2016",
		"role": "", "state": "Maharashtra", "district": "Mumbai", "language": "", "coordinator": ""}
	return row | over


def _errors(**over):
	return fellow_import.check_rows([_row(**over)], _ref())[0]


class TestCheckRows(FrappeTestCase):
	def test_clean_row_is_ready_and_normalised(self):
		row = _errors()
		self.assertEqual((row["errors"], row["mobile"], row["role"]), ([], "919820000002", FELLOW_ROLE))

	def test_mobile_must_be_ten_digits(self):
		self.assertTrue(_errors(mobile="98200 1234")["errors"])
		self.assertTrue(_errors(mobile="")["errors"])
		self.assertTrue(_errors(mobile="129820000002")["errors"])
		self.assertEqual(_errors(mobile="+91 98200 00002")["errors"], [])

	def test_mobile_already_in_use(self):
		self.assertEqual(len(_errors(mobile="9820000001")["errors"]), 1)

	def test_fellow_needs_bar_council_id(self):
		self.assertEqual(len(_errors(bar_council_id="")["errors"]), 1)

	def test_misspelt_district_gets_a_suggestion(self):
		row = _errors(district="Mumbay")
		self.assertEqual((len(row["errors"]), row["suggestion"]), (1, "Mumbai"))

	def test_district_must_belong_to_the_state(self):
		self.assertEqual(len(_errors(district="Patna")["errors"]), 1)

	def test_state_outside_the_callers_scope(self):
		self.assertEqual(len(_errors(state="Bihar")["errors"]), 1)

	def test_duplicates_inside_the_file(self):
		rows = fellow_import.check_rows([_row(), _row(row=3, email="x@example.com")], _ref())
		self.assertEqual(len(rows[1]["errors"]), 1)

	def test_no_email_collides_on_name(self):
		rows = fellow_import.check_rows([_row(), _row(row=3, mobile="9820000003")], _ref())
		self.assertEqual(len(rows[1]["errors"]), 1)

	def test_role_outside_what_the_caller_may_add(self):
		self.assertEqual(len(_errors(role="State Manager")["errors"]), 1)


class TestReadRows(FrappeTestCase):
	def test_csv_rows_carry_their_row_number(self):
		body = CSV + "Asha Patil,9820000002,,MAH/1/2016,,Maharashtra,Mumbai,,\n,,,,,,,,\nRohan,9820,,,,Maharashtra,Thane,,\n"
		rows = fellow_import.read_rows("f.csv", body.encode())
		self.assertEqual([r["row"] for r in rows], [2, 4])

	def test_missing_column_is_named(self):
		with self.assertRaises(frappe.ValidationError) as ctx:
			fellow_import.read_rows("f.csv", b"Full name,Mobile number\nA,1\n")
		self.assertIn("Bar Council ID", str(ctx.exception))

	def test_other_file_types_are_refused(self):
		with self.assertRaises(frappe.ValidationError):
			fellow_import.read_rows("fellows.pdf", b"%PDF")

	def test_too_many_rows(self):
		body = CSV + "A,9820000002,,B,,Maharashtra,Mumbai,,\n" * (fellow_import.MAX_ROWS + 1)
		with self.assertRaises(frappe.ValidationError):
			fellow_import.read_rows("f.csv", body.encode())


class TestAdd(FrappeTestCase):
	def setUp(self):
		for name in ("Maharashtra",):
			if not frappe.db.exists("State", name):
				frappe.get_doc({"doctype": "State", "state_name": name}).insert(ignore_permissions=True)
		if not frappe.db.exists("District", "Maharashtra-Mumbai"):
			frappe.get_doc({"doctype": "District", "district_name": "Mumbai", "state": "Maharashtra"}).insert(
				ignore_permissions=True)
		frappe.set_user("Administrator")

	def test_creates_clean_rows_and_skips_the_rest(self):
		rows = [_row(full_name="Test Bulk One", mobile="9820055501", email="bulk.one@example.com"),
			_row(row=3, full_name="Test Bulk Two", mobile="982005", email="bulk.two@example.com")]
		res = fellow_import.add(frappe.as_json(rows))
		self.assertEqual([a["full_name"] for a in res["added"]], ["Test Bulk One"])
		self.assertEqual(res["skipped"][0]["row"], 3)
		user = frappe.get_doc("User", "bulk.one@example.com")
		self.assertEqual((user.mobile_no, user.assigned_state, user.location), ("919820055501", "Maharashtra", "Mumbai"))
		self.assertEqual([r.role for r in user.roles], [FELLOW_ROLE])
		self.assertFalse(frappe.db.exists("User", "bulk.two@example.com"))

	def test_a_fellow_cannot_add_fellows(self):
		frappe.set_user("Guest")
		self.assertRaises(frappe.PermissionError, fellow_import.add, "[]")
