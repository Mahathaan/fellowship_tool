import frappe
from frappe.model.document import Document

from fellowship_tool.nyaaya_fellowship.partners import LinkAdopter
from fellowship_tool.nyaaya_fellowship.permissions import block_delete


class ClientCounselling(LinkAdopter, Document):
	def validate(self):
		# The fellow's form has no state field, but every permission query filters on
		# one. Take it from the fellow; blank stays mandatory and fails loudly.
		if not self.state:
			self.state = frappe.db.get_value("User", self.fellow, "assigned_state")

	def on_trash(self):
		block_delete(self.doctype, self)
