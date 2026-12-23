import frappe
from frappe import _
from frappe.model.document import Document

from fellowship_tool.nyaaya_fellowship.permissions import block_delete


class CaseStatusUpdate(Document):
	def validate(self):
		# Same rule as the layer DocTypes: every permission query filters on state,
		# so take it from the fellow rather than asking for it twice.
		self._fill_from_case()
		if not self.state:
			self.state = frappe.db.get_value("User", self.fellow, "assigned_state")

	def _fill_from_case(self):
		"""The app sends only which case it is; its details come from the case."""
		if not self.onboarding or not self.is_new() or frappe.flags.in_import:
			return
		case = frappe.get_doc("New Client Onboarding", self.onboarding)
		home = frappe.db.get_value("User", self.fellow, "assigned_state")
		if home and case.state != home:
			frappe.throw(_("This case is in another state."), frappe.PermissionError)
		self.state = case.state
		self.client_name = case.client_name
		self.case_title = case.client_name or case.name
		self.forum = case.court_name
		self.case_number = case.case_number

	def on_trash(self):
		block_delete(self.doctype, self)
