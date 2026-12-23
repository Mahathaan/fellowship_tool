import frappe
from frappe.model.document import Document

from fellowship_tool.nyaaya_fellowship import client_names
from fellowship_tool.nyaaya_fellowship.permissions import block_delete


class Client(Document):
	def validate(self):
		# Every permission query filters on state. The fellow's own state is the
		# only defensible default: a client nobody's manager can see is worse than
		# a loud failure on the mandatory field.
		if not self.state:
			self.state = frappe.db.get_value("User", self.first_fellow, "assigned_state")
		client_names.set_shown_name(self)

	def on_update(self):
		client_names.update_copies(self)

	def on_trash(self):
		block_delete(self.doctype, self)
