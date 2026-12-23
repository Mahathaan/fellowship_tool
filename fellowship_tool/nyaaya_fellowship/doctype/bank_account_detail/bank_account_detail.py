import re

import frappe
from frappe import _
from frappe.model.document import Document

IFSC = re.compile(r"[A-Z]{4}0[A-Z0-9]{6}")


class BankAccountDetail(Document):
	def validate(self):
		self.account_name = " ".join((self.account_name or "").split())
		self.ifsc = "".join((self.ifsc or "").split()).upper()
		if not IFSC.fullmatch(self.ifsc):
			frappe.throw(_("Check the IFSC code. It has 11 letters and numbers, like ABCD0123456."))
		# Once saved the field holds only asterisks; the number itself is in Frappe's encrypted store.
		if self.is_new():
			number = "".join((self.account_number or "").split())
			if not re.fullmatch(r"\d{9,18}", number):
				frappe.throw(_("Check the account number. It has 9 to 18 digits."))
			self.account_number, self.last_four = number, number[-4:]
