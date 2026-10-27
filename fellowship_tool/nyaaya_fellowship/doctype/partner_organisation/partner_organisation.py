from frappe.model.document import Document

from fellowship_tool.nyaaya_fellowship.permissions import block_delete


class PartnerOrganisation(Document):
	def on_trash(self):
		block_delete(self.doctype)
