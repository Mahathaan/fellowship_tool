import frappe
from frappe import _
from frappe.model.document import Document


class TrainingMaterial(Document):
	def validate(self):
		if not (self.file or self.url):
			frappe.throw(_("Upload a file or paste a link."))
		if self.url and not self.url.lower().startswith(("http://", "https://")):
			self.url = f"https://{self.url.strip()}"
