"""A fellow applies with a proven number; only their own State Manager decides."""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import applications
from fellowship_tool.nyaaya_fellowship.setup import CENTRAL_ROLE, FELLOW_ROLE, MANAGER_ROLE

NUMBER = "9820077701"


def _place(state, district):
	if not frappe.db.exists("State", state):
		frappe.get_doc({"doctype": "State", "state_name": state}).insert(ignore_permissions=True)
	if not frappe.db.exists("District", {"state": state, "district_name": district}):
		frappe.get_doc({"doctype": "District", "state": state, "district_name": district}).insert(ignore_permissions=True)


def _user(email, role, state=None):
	if not frappe.db.exists("User", email):
		user = frappe.get_doc({"doctype": "User", "email": email, "first_name": email.split("@")[0],
			"send_welcome_email": 0, "assigned_state": state})
		user.append("roles", {"role": role})
		user.insert(ignore_permissions=True)
	return email


def _apply(number=NUMBER, **over):
	frappe.cache.set_value(applications._verified_key(number), 1)
	args = {"full_name": "Test Applicant", "mobile": number, "state": "Maharashtra", "district": "Mumbai"} | over
	return applications.submit(**args)


class TestApplications(FrappeTestCase):
	def setUp(self):
		_place("Maharashtra", "Mumbai")
		_place("Bihar", "Patna")
		self.manager = _user("test.sm.mh@example.com", MANAGER_ROLE, "Maharashtra")
		self.other = _user("test.sm.br@example.com", MANAGER_ROLE, "Bihar")
		self.central = _user("test.central@example.com", CENTRAL_ROLE)
		frappe.set_user("Guest")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_unverified_number_is_refused(self):
		frappe.cache.delete_value(applications._verified_key("9820077799"))
		with self.assertRaises(frappe.ValidationError):
			applications.submit("Someone", "9820077799", "Maharashtra", "Mumbai")

	def test_district_must_belong_to_the_state(self):
		with self.assertRaises(frappe.ValidationError):
			_apply("9820077702", district="Patna")

	def test_one_waiting_application_per_number(self):
		_apply("9820077703")
		with self.assertRaises(frappe.ValidationError):
			_apply("9820077703")

	def test_own_state_manager_approves_and_login_exists(self):
		name = _apply("9820077704")["name"]
		frappe.set_user(self.other)
		self.assertRaises(frappe.PermissionError, applications.approve, name)
		frappe.set_user(self.central)
		self.assertRaises(frappe.PermissionError, applications.approve, name)
		self.assertFalse(applications.queue()["can_decide"])
		frappe.set_user(self.manager)
		user = applications.approve(name)["user"]
		doc = frappe.get_doc("User", user)
		self.assertEqual((doc.mobile_no, doc.assigned_state, doc.location), ("919820077704", "Maharashtra", "Mumbai"))
		self.assertEqual([r.role for r in doc.roles], [FELLOW_ROLE])
		self.assertFalse(doc.bar_council_id)
		self.assertIsNone(applications.latest_for("9820077704"))

	def test_rejection_needs_a_reason_and_is_shown_at_login(self):
		name = _apply("9820077705")["name"]
		frappe.set_user(self.manager)
		self.assertRaises(frappe.ValidationError, applications.reject, name, " ")
		applications.reject(name, "Bar Council ID does not match.")
		seen = applications.latest_for("9820077705")
		self.assertEqual((seen["status"], seen["reason"]), ("Rejected", "Bar Council ID does not match."))
		self.assertRaises(frappe.ValidationError, applications.approve, name)

	def test_managers_see_only_their_state(self):
		_apply("9820077706")
		frappe.set_user(self.other)
		rows = applications.queue()["rows"]
		self.assertFalse([r for r in rows if r.mobile == "919820077706"])
		frappe.set_user(self.manager)
		rows = applications.queue()["rows"]
		self.assertTrue([r for r in rows if r.mobile == "919820077706"])
