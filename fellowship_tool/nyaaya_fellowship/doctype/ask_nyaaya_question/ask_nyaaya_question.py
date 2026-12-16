import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from fellowship_tool.nyaaya_fellowship import push
from fellowship_tool.nyaaya_fellowship.permissions import block_delete

REVIEW_STATUSES = ("Needs Revision", "Approved")


class AskNyaayaQuestion(Document):
	def validate(self):
		if not self.state:
			self.state = frappe.db.get_value("User", self.fellow, "assigned_state")
		if not self.assigned_by:
			self.assigned_by = frappe.session.user

		if self.status in ("Under Review", "Approved", "Sent to Asker") and not self.answer:
			frappe.throw(_("Write the answer before marking it {0}.").format(_(self.status)))
		if self.status == "Sent to Asker" and not self.sent_on:
			self.sent_on = frappe.utils.nowdate()

		self.stamp_answer()
		self.stamp_review()

	def stamp_answer(self):
		"""First time an answer appears, record when — the review clock starts here."""
		if self.answer and not self.answered_on:
			self.answered_on = now_datetime()

	def stamp_review(self):
		"""A review verdict names its reviewer, and only on the transition.

		Re-saving an already-reviewed question must not rewrite the reviewer to
		whoever happens to be saving it.
		"""
		before = self.get_doc_before_save()
		if self.status in REVIEW_STATUSES and (not before or before.status != self.status):
			self.reviewer = frappe.session.user
			self.reviewed_on = now_datetime()

	def on_update(self):
		before = self.get_doc_before_save()
		if not before:
			if self.status == "Assigned" and self.fellow:
				push.notify([self.fellow], "New question for you", "A question was assigned to you in Ask Nyaaya.", f"/fellowship/ask/{self.name}")
			return
		if before.status == self.status:
			return

		# The programme manager has to know an answer is waiting; the fellow has to
		# know it came back. Nobody watches a list view all day.
		if self.status == "Under Review" and self.assigned_by:
			self.notify(self.assigned_by, _("Answer ready for review"))
		elif self.status in REVIEW_STATUSES and self.fellow:
			self.notify(self.fellow, _("Your answer was reviewed: {0}").format(_(self.status)))

	def notify(self, user, subject):
		if user == frappe.session.user:
			return
		push.notify([user], subject, "Open Ask Nyaaya to see it.", f"/fellowship/ask/{self.name}")
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"for_user": user,
				"from_user": frappe.session.user,
				"type": "Alert",
				"document_type": self.doctype,
				"document_name": self.name,
				"subject": subject,
			}
		).insert(ignore_permissions=True)

	def on_trash(self):
		block_delete(self.doctype)
