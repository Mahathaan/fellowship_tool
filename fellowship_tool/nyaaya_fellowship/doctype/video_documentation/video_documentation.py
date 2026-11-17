import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from fellowship_tool.nyaaya_fellowship.permissions import block_delete

# Statuses that claim a raw video exists. Videos live in the shared Drive — a
# 500 GB-a-year workload does not belong in the site's file table — so what we
# check for is a link, not an upload.
NEEDS_RAW = ("Raw Uploaded", "Feedback Given", "Revised", "Final Uploaded", "Published")
NEEDS_FINAL = ("Final Uploaded", "Published")


class VideoDocumentation(Document):
	def validate(self):
		if not self.state:
			self.state = frappe.db.get_value("User", self.fellow, "assigned_state")

		if self.status in NEEDS_RAW and not (self.raw_video_url or self.raw_video):
			frappe.throw(_("Add the raw video link before marking it {0}.").format(_(self.status)))
		if self.status in NEEDS_FINAL and not (self.final_video_url or self.final_video):
			frappe.throw(_("Add the edited video link before marking it {0}.").format(_(self.status)))
		if self.status == "Feedback Given":
			self.sent_to_editor_on = None  # back to the fellow; the team sends it again later
		if self.status == "Published" and not self.published_on:
			self.published_on = frappe.utils.nowdate()

		for row in self.feedback:
			if not row.given_on:
				row.given_on = now_datetime()
			if not row.reviewer:
				row.reviewer = frappe.session.user

	def on_trash(self):
		block_delete(self.doctype)
