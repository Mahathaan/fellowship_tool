import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from fellowship_tool.nyaaya_fellowship.permissions import block_delete, is_unrestricted


class RecordComment(Document):
	def validate(self):
		if not self.author:
			self.author = frappe.session.user
		if not self.posted_at:
			self.posted_at = now_datetime()

		if not self.is_new() and not is_unrestricted(frappe.session.user):
			# A validation thread is part of the record's history. DocPerm already
			# withholds write from every field role; this is the second lock, because
			# permission config drifts and these are legal records.
			frappe.throw(_("A comment cannot be edited once posted."), frappe.PermissionError)

		if not frappe.db.exists(self.parent_doctype, self.parent_name):
			frappe.throw(_("{0} {1} does not exist.").format(_(self.parent_doctype), self.parent_name))

		# Commenting is a permission on the parent record, not on the comment.
		frappe.has_permission(self.parent_doctype, doc=self.parent_name, throw=True)

		if self.parent_comment:
			self._validate_reply()

	def after_insert(self):
		from fellowship_tool.nyaaya_fellowship import notify, push
		from fellowship_tool.nyaaya_fellowship.records import SLUG

		parent = frappe.get_doc(self.parent_doctype, self.parent_name)
		fellow = parent.get("fellow")
		# The fellow writing goes to the people who check; anyone else goes to the fellow.
		to = notify.recipients(parent) if self.author == fellow else [fellow]
		slug = SLUG.get(self.parent_doctype)
		if not slug:
			path = "/fellowship/alerts"
		elif self.author == fellow:
			path = f"/fellowship/validate/{slug}/{self.parent_name}"
		else:
			path = f"/fellowship/records/{slug}/{self.parent_name}"
		push.notify(to, "New comment", "Someone commented on a record.", path)

	def _validate_reply(self):
		parent = frappe.db.get_value(
			"Record Comment", self.parent_comment, ["parent_doctype", "parent_name", "parent_comment"],
			as_dict=True,
		)
		if parent.parent_doctype != self.parent_doctype or parent.parent_name != self.parent_name:
			frappe.throw(_("A reply must be on the same record as the comment it answers."))
		if parent.parent_comment:
			# One level of indentation. A thread a fellow reads outdoors on a phone
			# stops being readable past that, and nothing in the workflow needs it.
			frappe.throw(_("Replies go one level deep. Reply to the first comment instead."))

	def on_trash(self):
		block_delete(self.doctype)
