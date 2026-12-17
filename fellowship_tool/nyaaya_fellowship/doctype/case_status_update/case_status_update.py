import frappe
from frappe.model.document import Document

from fellowship_tool.nyaaya_fellowship.permissions import block_delete


class CaseStatusUpdate(Document):
	def validate(self):
		# Same rule as the layer DocTypes: every permission query filters on state,
		# so take it from the fellow rather than asking for it twice.
		if not self.state:
			self.state = frappe.db.get_value("User", self.fellow, "assigned_state")

	def on_trash(self):
		block_delete(self.doctype, self)
