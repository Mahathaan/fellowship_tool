import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate, now_datetime, nowdate

from fellowship_tool.nyaaya_fellowship.permissions import assigned_state
from fellowship_tool.nyaaya_fellowship.setup import MANAGER_ROLE

# What a reimbursement can be for, and the kind of record it belongs to. To add
# a category, add it here and to the field's options.
RECORD_OF = {
	"Awareness session": "LLP Session",
	"Client counselling": "Client Counselling",
	"Relocation": None,
}
# Set by the server alone.
MANAGED = (
	"person", "state", "from_manager", "claim_type", "status", "reason", "submitted_on",
	"decided_by", "decided_on", "paid_by", "paid_on",
)


class FinanceClaim(Document):
	def before_insert(self):
		user = frappe.session.user
		for field in MANAGED:
			if field != "claim_type":
				self.set(field, None)
		self.update({
			"person": user,
			"state": assigned_state(user),
			"from_manager": int(MANAGER_ROLE in frappe.get_roles(user)),
			"status": "Submitted",
			"submitted_on": now_datetime(),
			"bills": None,  # uploaded next, once the claim has a name
		})

	def _validate_links(self):
		# Frappe checks links before any hook runs; the record's kind follows from the category.
		self.record_doctype = RECORD_OF.get(self.category)
		if not self.record_doctype:
			self.record_name = None
		super()._validate_links()

	def validate(self):
		# finance.py sets this flag for approving, sending back and paying.
		if self.flags.finance_move:
			return
		if not self.is_new():
			for field in MANAGED:
				if self.has_value_changed(field):
					frappe.throw(_("{0} cannot be changed here.").format(field), frappe.PermissionError)
		self._check_account()
		if self.claim_type == "Invoice":
			self._check_invoice()
		else:
			self._check_reimbursement()
		if self.bills and not self.is_new() and not frappe.db.exists(
			"File", {"file_url": self.bills, "attached_to_doctype": self.doctype, "attached_to_name": self.name}
		):
			frappe.throw(_("Upload the file to this claim."), frappe.PermissionError)

	def _check_account(self):
		# Optional: it can be added any time before the finance team pays.
		if self.account and frappe.db.get_value("Bank Account Detail", self.account, "user") != self.person:
			frappe.throw(_("Choose one of your own bank accounts."))

	def _check_invoice(self):
		self.update({"category": None, "record_doctype": None, "record_name": None, "amount": 0})
		if not self.invoice_date:
			frappe.throw(_("Enter the date on the invoice."))
		if getdate(self.invoice_date) > getdate(nowdate()):
			frappe.throw(_("The invoice date cannot be in the future."))

	def _check_reimbursement(self):
		self.invoice_date = None
		if self.category not in RECORD_OF:
			frappe.throw(_("Choose what the bills were for."))
		if flt(self.amount) <= 0:
			frappe.throw(_("Enter the total of the bills."))
		if self.record_doctype and (not self.record_name or frappe.db.get_value(self.record_doctype, self.record_name, "fellow") != self.person):
			frappe.throw(_("Choose one of your own records."))
