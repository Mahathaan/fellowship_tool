from frappe.model.document import Document

from fellowship_tool.nyaaya_fellowship.permissions import block_delete


class RecordFlag(Document):
	"""Written only by validation.decide and validation.resubmit, which check who
	may flag and who may fix. Part of the record's history, so never deleted."""

	def on_trash(self):
		block_delete(self.doctype)
