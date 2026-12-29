"""Karnataka's notes of 28 December: undoing a validation, case updates a manager can
read, correcting a claim or one's own name, every district, and a court lookup that is down."""

from unittest.mock import Mock, patch

import frappe
from frappe.utils import nowdate

from fellowship_tool.nyaaya_fellowship import account, case_updates, finance, office, pwa, records, validation
from fellowship_tool.nyaaya_fellowship.test_december_review import ASHA, FAR, MANAGER, STATE, December


class TestKarnatakaFeedback(December):
	def test_a_validation_given_by_mistake_can_be_undone(self):
		session = self.session()
		frappe.set_user(MANAGER)
		validation.decide("session", session.name, "Validated")
		self.assertTrue(records.record("session", session.name)["can_reopen"])
		frappe.set_user(ASHA)
		self.assertFalse(records.record("session", session.name)["can_reopen"])
		self.assertRaises(frappe.PermissionError, validation.reopen, "session", session.name)
		frappe.set_user(MANAGER)
		validation.reopen("session", session.name)
		seen = records.record("session", session.name)
		self.assertEqual((seen["validation_status"], seen["validated_by"]), ("Pending", None))
		self.assertTrue(seen["can_validate"])
		self.assertRaises(frappe.ValidationError, validation.reopen, "session", session.name)
		self.assertTrue(frappe.db.exists("Version", {"docname": session.name}))

	def test_a_manager_reads_the_case_updates_of_their_state(self):
		case, far = self.case(), self.case(fellow=FAR)
		mine = self.update(case, hearing_date=nowdate())
		theirs = self.update(far, fellow=FAR, hearing_date=nowdate())
		frappe.set_user(MANAGER)
		rows = {r["name"]: r for r in case_updates.recent()}
		self.assertEqual(rows[mine.name]["case"], case.name)
		self.assertNotIn(theirs.name, rows)
		pwa.add_comment("New Client Onboarding", case.name, "What did the judge say?")
		frappe.set_user(ASHA)
		self.assertEqual(len(pwa.get_comments("New Client Onboarding", case.name)), 1)

	def test_a_manager_can_pick_any_district_of_the_state(self):
		frappe.set_user(MANAGER)
		every = set(frappe.get_all("District", filters={"state": STATE}, pluck="district_name"))
		self.assertEqual(set(office.fellows()["districts"]), every)

	def test_a_claim_can_be_corrected_until_it_is_approved(self):
		frappe.set_user(ASHA)
		claim = frappe.get_doc({"doctype": "Finance Claim", "claim_type": "Invoice", "invoice_date": "2026-11-20"}).insert()
		frappe.get_doc({"doctype": "File", "file_name": "bill.txt", "content": claim.name, "is_private": 1,
			"attached_to_doctype": "Finance Claim", "attached_to_name": claim.name}).insert()
		frappe.set_user(MANAGER)
		seen = {claim.name: finance.claim(claim.name)["modified"]}
		self.assertFalse(finance.claim(claim.name)["can_change"])
		self.assertRaises(frappe.PermissionError, finance.send_again, claim.name, invoice_date="2026-12-01")

		frappe.set_user(ASHA)
		self.assertTrue(finance.claim(claim.name)["can_change"])
		finance.send_again(claim.name, invoice_date="2026-12-20")
		now = finance.claim(claim.name)
		self.assertEqual((now["invoice_date"], now["status"]), ("2026-12-20", "Submitted"))

		# Approving what is no longer there is refused; looking again allows it.
		frappe.set_user(MANAGER)
		self.assertRaises(frappe.ValidationError, finance.approve, [claim.name], seen)
		finance.approve([claim.name], {claim.name: finance.claim(claim.name)["modified"]})
		frappe.set_user(ASHA)
		self.assertFalse(finance.claim(claim.name)["can_change"])
		self.assertRaises(frappe.ValidationError, finance.send_again, claim.name, invoice_date="2026-12-01")

	def test_a_fellow_corrects_their_own_name_and_nothing_else(self):
		frappe.set_user(ASHA)
		before = frappe.db.get_value("User", ASHA, ["mobile_no", "assigned_state"])
		account.set_details("  Asha   Rani K ", "KAR/1/2020")
		me = account.me()
		self.assertEqual((me["full_name"], me["bar_council_id"]), ("Asha Rani K", "KAR/1/2020"))
		self.assertEqual(frappe.db.get_value("User", ASHA, ["mobile_no", "assigned_state"]), before)
		self.assertRaises(frappe.ValidationError, account.set_details, " ")
		frappe.set_user(MANAGER)
		self.assertRaises(frappe.PermissionError, account.set_details, "New Name")

	def test_a_court_lookup_that_is_down_says_so_plainly(self):
		with patch.dict(frappe.conf, {"ecourts_api_token": "x"}), patch.object(pwa.requests, "get", return_value=Mock(status_code=402, ok=False)):
			with self.assertRaises(frappe.ValidationError) as e:
				pwa.ecourts_case("KAUK010000002025")
		self.assertNotIn("402", str(e.exception))
