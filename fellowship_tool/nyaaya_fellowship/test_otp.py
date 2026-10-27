"""Number handling and the MSG91 reply mapping.

	bench --site samvidhaan.localhost run-tests --module \
		fellowship_tool.nyaaya_fellowship.test_otp

The live MSG91 path cannot be exercised against the real account from here, so
it is driven with the replies MSG91 documents. The two things worth pinning:
MSG91 answers HTTP 200 whether it worked or not, so a status-code check would
read every failure as a success; and the auth key must never reach a log, URL
or error message.

Nothing here touches the database. `_log_msg91` is replaced in the MSG91 tests
so the suite writes no Error Log rows.
"""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import otp

AUTH_KEY = "test-authkey-never-logged"
CONF = {"msg91_auth_key": AUTH_KEY, "msg91_template_id": "702095"}


class FakeResponse:
	def __init__(self, body):
		self._body = body

	def json(self):
		return self._body


class TestNumbers(FrappeTestCase):
	def test_accepts_the_shapes_a_fellow_might_type(self):
		for typed in (
			"8015320210",
			"918015320210",
			"+918015320210",
			"+91 80153 20210",
			"08015320210",
			"0918015320210",
			" 80153-20210 ",
		):
			with self.subTest(typed=typed):
				self.assertEqual(otp._normalise(typed), "8015320210")

	def test_rejects_anything_that_is_not_an_indian_mobile(self):
		for typed in ("", None, "12345", "5015320210", "80153202101", "801532021", "12918015320210"):
			with self.subTest(typed=typed):
				with self.assertRaises(frappe.ValidationError) as cm:
					otp._normalise(typed)
				self.assertEqual(str(cm.exception), otp.ERR_NUMBER)

	def test_matches_a_user_whatever_format_the_number_is_stored_in(self):
		rows = [
			frappe._dict(name="fellow@example.com", full_name="A Fellow", mobile_no="+91 80153 20210"),
			frappe._dict(name="other@example.com", full_name="Someone", mobile_no="9999900001"),
		]
		with patch.object(frappe, "get_all", return_value=rows):
			self.assertEqual(otp._find_user("8015320210").name, "fellow@example.com")
			self.assertIsNone(otp._find_user("9000000001"))

	def test_never_matches_administrator_or_guest(self):
		rows = [frappe._dict(name="Administrator", full_name="Admin", mobile_no="918015320210")]
		with patch.object(frappe, "get_all", return_value=rows):
			self.assertIsNone(otp._find_user("8015320210"))

	def test_two_users_on_one_number_is_treated_as_unknown(self):
		rows = [
			frappe._dict(name="a@example.com", full_name="A", mobile_no="8015320210"),
			frappe._dict(name="b@example.com", full_name="B", mobile_no="918015320210"),
		]
		with patch.object(frappe, "get_all", return_value=rows):
			self.assertIsNone(otp._find_user("8015320210"))


class TestMsg91(FrappeTestCase):
	def setUp(self):
		self.logged = []
		patcher = patch.object(otp, "_log_msg91", lambda stage, body: self.logged.append((stage, body)))
		patcher.start()
		self.addCleanup(patcher.stop)

	def _request(self, body):
		return patch.object(otp.requests, "request", return_value=FakeResponse(body))

	def test_a_sent_code_is_a_success_body_not_a_status_code(self):
		with patch.dict(frappe.local.conf, CONF), self._request(
			{"type": "success", "message": "3763646c3058373530393938"}
		) as req:
			otp._msg91_send("8015320210", 6)
		params = req.call_args.kwargs["params"]
		self.assertEqual(params["mobile"], "918015320210")
		self.assertEqual(params["otp_expiry"], otp.OTP_MINUTES)
		self.assertEqual(req.call_args.kwargs["headers"]["authkey"], AUTH_KEY)
		self.assertNotIn("authkey", params)  # a key in the URL lands in access logs
		self.assertEqual(self.logged, [])

	def test_a_200_with_an_error_body_is_a_failure(self):
		with patch.dict(frappe.local.conf, CONF), self._request(
			{"type": "error", "message": "Invalid template id"}
		):
			with self.assertRaises(frappe.ValidationError) as cm:
				otp._msg91_send("8015320210", 6)
		self.assertEqual(str(cm.exception), otp.ERR_SEND)
		self.assertEqual(self.logged[0][1]["message"], "Invalid template id")

	def test_a_wrong_code_and_an_expired_code_read_differently(self):
		cases = [
			({"type": "success", "message": "OTP verified success"}, None),
			({"type": "error", "message": "OTP expired"}, otp.ERR_EXPIRED),
			({"type": "error", "message": "OTP not match"}, otp.ERR_WRONG),
		]
		for body, expected in cases:
			with self.subTest(body=body):
				with patch.dict(frappe.local.conf, CONF), self._request(body):
					if expected is None:
						otp._msg91_verify("8015320210", "123456")
						continue
					with self.assertRaises(frappe.ValidationError) as cm:
						otp._msg91_verify("8015320210", "123456")
					self.assertEqual(str(cm.exception), expected)

	def test_a_network_failure_does_not_leak_the_key(self):
		with patch.dict(frappe.local.conf, CONF), patch.object(
			otp.requests, "request", side_effect=otp.requests.Timeout("timed out")
		):
			with self.assertRaises(frappe.ValidationError) as cm:
				otp._msg91_send("8015320210", 6)
		self.assertEqual(str(cm.exception), otp.ERR_SEND)
		self.assertNotIn(AUTH_KEY, self.logged[0][1]["message"])


class TestModeSwitch(FrappeTestCase):
	def test_a_key_without_a_template_is_not_configured(self):
		with patch.dict(frappe.local.conf, {"msg91_auth_key": AUTH_KEY, "msg91_template_id": ""}):
			with self.assertRaises(frappe.ValidationError) as cm:
				otp._dev_mode()
		self.assertEqual(str(cm.exception), otp.ERR_UNCONFIGURED)

	def test_no_key_on_a_live_site_is_not_configured(self):
		with patch.dict(frappe.local.conf, {"msg91_auth_key": "", "developer_mode": 0}):
			with self.assertRaises(frappe.ValidationError) as cm:
				otp._dev_mode()
		self.assertEqual(str(cm.exception), otp.ERR_UNCONFIGURED)

	def test_no_key_on_a_dev_site_falls_back_to_the_console(self):
		with patch.dict(frappe.local.conf, {"msg91_auth_key": "", "developer_mode": 1}):
			self.assertTrue(otp._dev_mode())

	def test_otp_length_defaults_to_six(self):
		with patch.dict(frappe.local.conf, {"msg91_otp_length": None}):
			self.assertEqual(otp._otp_length(), 6)
		with patch.dict(frappe.local.conf, {"msg91_otp_length": 4}):
			self.assertEqual(otp._otp_length(), 4)
