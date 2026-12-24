"""WhatsApp alerts: who gets one, what Meta is asked to send, and what is never in it."""

import re
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import whatsapp
from fellowship_tool.nyaaya_fellowship.test_milestone1_feedback import ensure_user

YES, NO = "test.wa.yes@example.com", "test.wa.no@example.com"
CONF = {"whatsapp_alerts": 1, "whatsapp_token": "t", "whatsapp_phone_number_id": "1", "whatsapp_business_account_id": "2"}
HEARING = ("fellowship_hearing_tomorrow", "/fellowship/calendar?day=2026-12-25")


class TestWhatsApp(FrappeTestCase):
	def setUp(self):
		ensure_user(YES, "Wa Yes", ["Samvidhaan Fellow"], "919000000171", state="Karnataka")
		ensure_user(NO, "Wa No", ["Samvidhaan Fellow"], "919000000172", state="Karnataka")
		frappe.db.set_value("User", YES, {"whatsapp_alerts": "On", "language": "kn"})
		frappe.db.set_value("User", NO, "whatsapp_alerts", "Off")
		frappe.cache.delete_value(f"whatsapp:fellowship_records_to_check:{YES}")
		conf = patch.dict(frappe.local.conf, CONF)
		conf.start()
		self.addCleanup(conf.stop)
		self.addCleanup(frappe.set_user, "Administrator")

	def test_only_those_who_said_yes_in_their_language(self):
		with patch.object(whatsapp, "post", return_value=None) as post:
			whatsapp.send([YES, NO], *HEARING)
		self.assertEqual(post.call_count, 1)
		number, message = post.call_args.args
		self.assertEqual(number, "9000000171")
		self.assertEqual(message["template"]["language"]["code"], "kn")
		self.assertEqual(message["template"]["components"][-1]["parameters"][0]["text"], "calendar?day=2026-12-25")

	def test_english_when_a_language_is_not_approved(self):
		with patch.object(whatsapp, "post", side_effect=[{"code": whatsapp.NO_SUCH_TEMPLATE}, None]) as post:
			whatsapp.send([YES], *HEARING)
		self.assertEqual([c.args[1]["template"]["language"]["code"] for c in post.call_args_list], ["kn", "en"])

	def test_many_records_make_one_message(self):
		check = ("fellowship_records_to_check", "/fellowship/office/validation")
		with patch.object(whatsapp, "post", return_value=None) as post:
			whatsapp.send([YES], *check, quiet_hours=3)
			whatsapp.send([YES], *check, quiet_hours=3)
		self.assertEqual(post.call_count, 1)

	def test_nothing_goes_out_until_switched_on(self):
		frappe.flags.in_test = False
		self.addCleanup(setattr, frappe.flags, "in_test", True)
		with patch.object(frappe, "enqueue") as enqueue:
			with patch.dict(frappe.local.conf, {"whatsapp_alerts": 0}):
				whatsapp.notify([YES], *HEARING)
				self.assertIsNone(whatsapp.choice(YES))
			enqueue.assert_not_called()
			whatsapp.notify([YES], *HEARING)
			enqueue.assert_called_once()

	def test_a_person_chooses_for_themselves(self):
		frappe.set_user(NO)
		self.assertEqual(whatsapp.choice(NO), "Off")
		self.assertEqual(whatsapp.choose(1), "On")
		self.assertEqual(whatsapp.choice(NO), "On")

	def test_templates_are_ones_meta_accepts(self):
		for name, texts in whatsapp.TEMPLATES.items():
			holes = {lang: re.findall(r"{{\d}}", text) for lang, text in texts.items()}
			for lang, text in texts.items():
				self.assertEqual(holes[lang], holes["en"], f"{name} {lang}")
				self.assertFalse(text.startswith("{{") or text.endswith("}}"), f"{name} {lang}")
				self.assertLessEqual(len(whatsapp.FOOTER[lang]), 60)
				self.assertLessEqual(len(whatsapp.BUTTON[lang]), 25)
		with patch.object(whatsapp, "_graph", return_value={"status": "PENDING"}) as graph:
			done = whatsapp.create_templates()
		self.assertEqual((len(done), graph.call_count), (20, 20))
