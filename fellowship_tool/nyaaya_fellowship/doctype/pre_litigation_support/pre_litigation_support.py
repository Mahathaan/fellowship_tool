# ASSUMPTION: no field-level spec exists for Pre-Litigation (Architecture.pdf Layer 3
# page is blank). Fields follow its summary line — support request, approval step,
# action taken, supporting documents — plus the standard fellow/state scoping fields.
import frappe
from frappe.model.document import Document

from fellowship_tool.nyaaya_fellowship.permissions import block_delete


class PreLitigationSupport(Document):
	def validate(self):
		# Permission queries filter on state; take it from the fellow when the
		# form omits it. Blank stays mandatory and fails loudly.
		if not self.state:
			self.state = frappe.db.get_value("User", self.fellow, "assigned_state")

	def on_trash(self):
		block_delete(self.doctype)
