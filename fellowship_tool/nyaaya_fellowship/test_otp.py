"""Number handling, channel choice, and the MSG91 and WhatsApp reply mapping.

	bench --site samvidhaan.localhost run-tests --module \
		fellowship_tool.nyaaya_fellowship.test_otp

The live MSG91 path cannot be exercised against the real account from here, so
it is driven with the replies MSG91 documents. The two things worth pinning:
MSG91 answers HTTP 200 whether it worked or not, so a status-code check would
read every failure as a success; and the auth key must never reach a log, URL
or error message.

Nothing here touches the database. Logging is replaced in the MSG91 and
WhatsApp tests so the suite writes no Error Log rows.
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


class TestChannel(FrappeTestCase):
	def _conf(self, **kw):
		base = {"otp_channel": "", "msg91_auth_key": "", "msg91_template_id": "", "whatsapp_token": "", "whatsapp_phone_number_id": "", "developer_mode": 0}
		base.update(kw)
		return patch.dict(frappe.local.conf, base)

	def test_whatsapp_credentials_pick_whatsapp(self):
		with self._conf(whatsapp_token="t", whatsapp_phone_number_id="1"):
			self.assertEqual(otp._channel(), "whatsapp")

	def test_msg91_credentials_pick_msg91(self):
		with self._conf(**CONF):
			self.assertEqual(otp._channel(), "msg91")

	def test_otp_channel_overrides_the_guess(self):
		with self._conf(otp_channel="msg91", whatsapp_token="t", whatsapp_phone_number_id="1", **CONF):
			self.assertEqual(otp._channel(), "msg91")

	def test_a_chosen_channel_without_credentials_is_not_configured(self):
		for kw in ({"otp_channel": "whatsapp"}, {"otp_channel": "msg91"}, {"msg91_auth_key": AUTH_KEY}):
			with self.subTest(kw=kw), self._conf(**kw):
				with self.assertRaises(frappe.ValidationError) as cm:
					otp._channel()
				self.assertEqual(str(cm.exception), otp.ERR_UNCONFIGURED)

	def test_nothing_set_on_a_live_site_is_not_configured(self):
		with self._conf():
			with self.assertRaises(frappe.ValidationError):
				otp._channel()

	def test_nothing_set_on_a_dev_site_falls_back_to_the_console(self):
		with self._conf(developer_mode=1):
			self.assertEqual(otp._channel(), "dev")

	def test_otp_length_defaults_to_six(self):
		with patch.dict(frappe.local.conf, {"msg91_otp_length": None}):
			self.assertEqual(otp._otp_length(), 6)
		with patch.dict(frappe.local.conf, {"msg91_otp_length": 4}):
			self.assertEqual(otp._otp_length(), 4)


WA_CONF = {"whatsapp_token": "test-token-never-logged", "whatsapp_phone_number_id": "1440253765841626", "whatsapp_template_name": ""}


class FakeHTTP(FakeResponse):
	def __init__(self, body, ok=True):
		super().__init__(body)
		self.ok = ok


class TestWhatsApp(FrappeTestCase):
	def setUp(self):
		self.logged = []
		patcher = patch.object(otp.frappe, "log_error", lambda title, message: self.logged.append(message))
		patcher.start()
		self.addCleanup(patcher.stop)

	def test_sends_plain_text_without_a_template(self):
		with patch.dict(frappe.local.conf, WA_CONF), patch.object(
			otp.requests, "post", return_value=FakeHTTP({"messages": [{"id": "wamid.1"}]})
		) as post:
			otp._whatsapp_send("8015320210", "482913")
		sent = post.call_args.kwargs["json"]
		self.assertEqual(sent["to"], "918015320210")
		self.assertEqual(sent["type"], "text")
		self.assertIn("482913", sent["text"]["body"])
		self.assertIn("/1440253765841626/messages", post.call_args.args[0])
		self.assertEqual(self.logged, [])

	def test_sends_the_code_in_body_and_button_with_a_template(self):
		conf = dict(WA_CONF, whatsapp_template_name="nyaaya_login_code")
		with patch.dict(frappe.local.conf, conf), patch.object(
			otp.requests, "post", return_value=FakeHTTP({"messages": [{"id": "wamid.1"}]})
		) as post:
			otp._whatsapp_send("8015320210", "482913")
		tpl = post.call_args.kwargs["json"]["template"]
		self.assertEqual(tpl["name"], "nyaaya_login_code")
		self.assertEqual([c["parameters"][0]["text"] for c in tpl["components"]], ["482913", "482913"])

	def test_a_refusal_is_logged_without_the_token_or_code(self):
		body = {"error": {"code": 190, "message": "Invalid OAuth access token."}}
		with patch.dict(frappe.local.conf, WA_CONF), patch.object(
			otp.requests, "post", return_value=FakeHTTP(body, ok=False)
		):
			with self.assertRaises(frappe.ValidationError) as cm:
				otp._whatsapp_send("8015320210", "482913")
		self.assertEqual(str(cm.exception), otp.ERR_SEND)
		self.assertIn("190", self.logged[0])
		self.assertNotIn("test-token-never-logged", self.logged[0])
		self.assertNotIn("482913", self.logged[0])

	def test_the_24_hour_window_error_says_what_to_do(self):
		body = {"error": {"code": 131047, "message": "Re-engagement message"}}
		with patch.dict(frappe.local.conf, WA_CONF), patch.object(
			otp.requests, "post", return_value=FakeHTTP(body, ok=False)
		):
			with self.assertRaises(frappe.ValidationError):
				otp._whatsapp_send("8015320210", "482913")
		self.assertIn("message the business number first", self.logged[0])
