"""Money: who may send, see, approve and pay, and what each of them is shown."""

import io
import zipfile

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import finance, pwa
from fellowship_tool.nyaaya_fellowship.test_milestone1_feedback import ensure_user

ASHA = "test.fin.asha@example.com"
RAVI = "test.fin.ravi@example.com"
MANAGER = "test.fin.manager@example.com"
ELSEWHERE = "test.fin.bihar@example.com"
CENTRAL = "test.fin.central@example.com"
PAYER = "test.fin.payer@example.com"
NUMBER = "001122334455"


class TestFinance(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_user(ASHA, "Fin Asha", ["Samvidhaan Fellow"], "919000000061", state="Karnataka")
		ensure_user(RAVI, "Fin Ravi", ["Samvidhaan Fellow"], "919000000062", state="Karnataka")
		ensure_user(MANAGER, "Fin Manager", ["State Manager"], "919000000063", state="Karnataka")
		ensure_user(ELSEWHERE, "Fin Bihar", ["State Manager"], "919000000064", state="Bihar")
		ensure_user(CENTRAL, "Fin Central", ["Central Team"], "919000000065")
		ensure_user(PAYER, "Fin Payer", ["Finance Team"], "919000000066")

	def tearDown(self):
		frappe.set_user("Administrator")

	def account(self, user=ASHA):
		frappe.set_user(user)
		return (finance.mine()["accounts"] or finance.save_account("Test Name", NUMBER, "abcd0123456"))[0]["name"]

	def invoice(self, user=ASHA, file=True, **values):
		account = self.account(user)
		doc = frappe.get_doc({
			"doctype": "Finance Claim", "claim_type": "Invoice", "invoice_date": "2026-12-01", "account": account, **values,
		}).insert()
		if file:
			self.attach(doc.name)
		return doc

	def attach(self, name, filename="bill.txt"):
		return frappe.get_doc({
			"doctype": "File", "file_name": filename, "content": f"bill for {name} {frappe.generate_hash(length=6)}",
			"is_private": 1, "attached_to_doctype": "Finance Claim", "attached_to_name": name,
		}).insert()

	def status(self, name):
		return frappe.db.get_value("Finance Claim", name, "status")

	def test_a_fellows_claim_goes_from_manager_to_finance_to_paid(self):
		doc = self.invoice()
		frappe.set_user(PAYER)
		self.assertRaises(frappe.PermissionError, finance.claim, doc.name)

		frappe.set_user(MANAGER)
		self.assertIn(doc.name, [r["name"] for r in finance.claims("approve")["rows"]])
		finance.approve([doc.name])
		self.assertRaises(frappe.ValidationError, finance.approve, [doc.name])
		self.assertRaises(frappe.PermissionError, finance.mark_paid, [doc.name])

		frappe.set_user(PAYER)
		self.assertIn(doc.name, [r["name"] for r in finance.claims("pay")["rows"]])
		finance.mark_paid([doc.name])
		self.assertRaises(frappe.ValidationError, finance.mark_paid, [doc.name])

		for user in (ASHA, MANAGER, CENTRAL):
			frappe.set_user(user)
			self.assertEqual(finance.claim(doc.name)["status"], "Paid")

	def test_a_managers_claim_is_approved_by_the_central_team(self):
		doc = self.invoice(MANAGER)
		self.assertRaises(frappe.PermissionError, finance.approve, [doc.name])
		self.assertNotIn(doc.name, [r["name"] for r in finance.claims("approve")["rows"]])
		frappe.set_user(CENTRAL)
		self.assertIn(doc.name, [r["name"] for r in finance.claims("approve")["rows"]])
		finance.approve([doc.name])
		self.assertEqual(self.status(doc.name), "Approved")

	def test_the_central_team_leaves_fellows_to_their_manager(self):
		doc = self.invoice()
		frappe.set_user(CENTRAL)
		self.assertIn(doc.name, [r["name"] for r in finance.claims("all")["rows"]])
		self.assertRaises(frappe.PermissionError, finance.approve, [doc.name])

	def test_others_see_nothing(self):
		doc = self.invoice()
		for user in (RAVI, ELSEWHERE):
			frappe.set_user(user)
			self.assertRaises(frappe.PermissionError, finance.claim, doc.name)
			self.assertFalse(frappe.get_list("Finance Claim", filters={"name": doc.name}))
		frappe.set_user(ELSEWHERE)
		self.assertRaises(frappe.PermissionError, finance.approve, [doc.name])
		frappe.set_user(RAVI)
		for view in ("approve", "all", "pay", "paid"):
			self.assertRaises(frappe.PermissionError, finance.claims, view)

	def test_files_follow_the_claim(self):
		doc = self.invoice(file=False)
		bill = self.attach(doc.name)
		for user, may in ((ASHA, True), (MANAGER, True), (RAVI, False), (ELSEWHERE, False), (PAYER, False)):
			self.assertEqual(bool(frappe.has_permission("File", "read", doc=bill, user=user)), may, user)

	def test_nobody_sets_their_own_status(self):
		doc = self.invoice(status="Paid", person=RAVI, from_manager=1, state="Bihar")
		self.assertEqual((doc.status, doc.person, doc.from_manager, doc.state), ("Submitted", ASHA, 0, "Karnataka"))
		for field, value in (("status", "Approved"), ("person", RAVI), ("from_manager", 1)):
			fresh = frappe.get_doc("Finance Claim", doc.name)
			fresh.set(field, value)
			self.assertRaises(frappe.PermissionError, fresh.save)

	def test_an_approved_claim_cannot_be_changed(self):
		doc = self.invoice()
		frappe.set_user(MANAGER)
		finance.approve([doc.name])
		frappe.set_user(ASHA)
		fresh = frappe.get_doc("Finance Claim", doc.name)
		fresh.invoice_date = "2026-12-02"
		self.assertRaises(frappe.PermissionError, fresh.save)

	def test_no_file_no_approval(self):
		doc = self.invoice(file=False)
		frappe.set_user(MANAGER)
		self.assertRaises(frappe.ValidationError, finance.approve, [doc.name])

	def test_sent_back_and_sent_again(self):
		doc = self.invoice()
		frappe.set_user(MANAGER)
		self.assertRaises(frappe.ValidationError, finance.send_back, doc.name, " ")
		finance.send_back(doc.name, "The bill is not readable.")
		frappe.set_user(ASHA)
		self.assertEqual(finance.waiting()["sent_back"], 1)
		self.assertEqual(finance.claim(doc.name)["reason"], "The bill is not readable.")
		self.attach(doc.name, "clear.txt")
		finance.send_again(doc.name, invoice_date="2026-12-03")
		self.assertEqual(self.status(doc.name), "Submitted")

	def test_a_reimbursement_belongs_to_your_own_record(self):
		account = self.account()
		session = frappe.get_doc({
			"doctype": "LLP Session", "fellow": ASHA, "venue": "Hall", "topic": "Rights", "status": "Conducted",
			"kind_of_engagement": "Community Legal Awareness Session", "participants_profile": "Women's group",
			"session_date": "2026-12-01", "number_of_attendees": 10,
		}).insert()
		self.assertIn(session.name, [r["value"] for r in finance.my_records()["Awareness session"]])

		def claim(user, account, **values):
			frappe.set_user(user)
			return frappe.get_doc({
				"doctype": "Finance Claim", "claim_type": "Reimbursement", "category": "Awareness session",
				"record_name": session.name, "amount": 640, "account": account, **values,
			}).insert()

		self.assertEqual(claim(ASHA, account).record_doctype, "LLP Session")
		self.assertIsNone(claim(ASHA, account, category="Relocation").record_name)
		self.assertRaises(frappe.ValidationError, claim, ASHA, account, amount=0)
		self.assertRaises(frappe.ValidationError, claim, ASHA, account, record_name=None)
		self.assertRaises(frappe.ValidationError, claim, RAVI, self.account(RAVI))
		self.assertRaises(frappe.ValidationError, claim, RAVI, account, category="Relocation")

	def test_account_numbers_reach_only_the_finance_team(self):
		doc = self.invoice()
		self.assertNotIn(NUMBER, frappe.as_json(finance.mine()))
		self.assertNotEqual(frappe.db.get_value("Bank Account Detail", doc.account, "account_number"), NUMBER)
		for user in (MANAGER, CENTRAL):
			frappe.set_user(user)
			self.assertNotIn(NUMBER, frappe.as_json([finance.claim(doc.name), finance.claims("all")]))
			self.assertRaises(frappe.PermissionError, frappe.get_list, "Bank Account Detail")
		frappe.set_user(MANAGER)
		finance.approve([doc.name])
		frappe.set_user(PAYER)
		self.assertEqual(finance.claim(doc.name)["account"]["account_number"], NUMBER)

	def test_a_bad_account_is_refused(self):
		frappe.set_user(RAVI)
		self.assertRaises(frappe.ValidationError, finance.save_account, "Name", "12", "ABCD0123456")
		self.assertRaises(frappe.ValidationError, finance.save_account, "Name", NUMBER, "ABCD1")
		frappe.set_user(PAYER)
		self.assertRaises(frappe.PermissionError, finance.save_account, "Name", NUMBER, "ABCD0123456")

	def test_correcting_an_account_moves_what_is_unpaid(self):
		doc = self.invoice()
		frappe.set_user(MANAGER)
		finance.approve([doc.name])
		frappe.db.set_value("Finance Claim", doc.name, "decided_on", "2026-12-01 10:00:00")
		frappe.set_user(ASHA)
		accounts = finance.save_account("Test Name", "999988887777", "ABCD0123456", name=doc.account)
		self.assertNotIn(doc.account, [a["name"] for a in accounts])
		frappe.set_user(RAVI)
		self.assertRaises(frappe.PermissionError, finance.save_account, "x", NUMBER, "ABCD0123456", name=accounts[0]["name"])
		frappe.set_user(PAYER)
		shown = finance.claim(doc.name)["account"]
		self.assertEqual((shown["account_number"], shown["changed"]), ("999988887777", True))

	def test_the_finance_team_sees_no_client_and_nothing_else(self):
		frappe.set_user(PAYER)
		self.assertEqual(pwa.bootstrap()["role"], "Finance Team")
		for doctype in ("LLP Session", "Client", "Client Counselling", "New Client Onboarding"):
			self.assertFalse(frappe.has_permission(doctype, "read", user=PAYER), doctype)

	def test_download_holds_a_sheet_and_the_files(self):
		doc = self.invoice()
		frappe.set_user(MANAGER)
		finance.download("approve", names=frappe.as_json([doc.name]))
		z = zipfile.ZipFile(io.BytesIO(frappe.response.filecontent))
		self.assertIn("claims.xlsx", z.namelist())
		self.assertEqual(len([n for n in z.namelist() if n.startswith(doc.name)]), 1)
		frappe.set_user(ELSEWHERE)
		self.assertRaises(frappe.ValidationError, finance.download, "approve", names=frappe.as_json([doc.name]))

	def test_filters(self):
		doc = self.invoice()
		frappe.set_user(MANAGER)
		names = lambda **f: [r["name"] for r in finance.claims("all", **f)["rows"]]  # noqa: E731
		self.assertIn(doc.name, names(person=ASHA, claim_type="Invoice", month=str(doc.submitted_on)[:7]))
		self.assertNotIn(doc.name, names(person=RAVI))
		self.assertNotIn(doc.name, names(month="2020-01"))
		self.assertRaises(frappe.ValidationError, names, month="x' or 1=1")

	def test_a_claim_needs_no_account_until_it_is_paid(self):
		frappe.set_user(RAVI)
		for a in finance.mine()["accounts"]:
			frappe.db.set_value("Bank Account Detail", a["name"], "retired", 1)
		doc = frappe.get_doc({
			"doctype": "Finance Claim", "claim_type": "Invoice", "invoice_date": "2026-12-01", "person": RAVI,
		}).insert()
		self.assertIsNone(finance.claim(doc.name)["account"]["name"])
		self.assertEqual(finance._bank_cells(finance.claim(doc.name)["account"]), ["", "", ""])
		added = finance.save_account("Ravi", NUMBER, "ABCD0123456")[0]["name"]
		self.assertEqual(frappe.db.get_value("Finance Claim", doc.name, "account"), added)
