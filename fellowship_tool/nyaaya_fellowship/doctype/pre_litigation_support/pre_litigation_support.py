# ASSUMPTION: no field-level spec exists for Pre-Litigation (Architecture.pdf Layer 3
# page is blank). Fields follow its summary line — support request, approval step,
# action taken, supporting documents — plus the standard fellow/state scoping fields.
import frappe
from frappe import _
from frappe.model.document import Document

from fellowship_tool.nyaaya_fellowship.permissions import VALIDATOR_ROLES, block_delete, is_unrestricted

PENDING = "Pending"
DECIDED = ("Approved", "Rejected")


def can_decide(user=None):
	"""Approval belongs to the same people who validate: State Managers and Coordinators."""
	user = user or frappe.session.user
	return is_unrestricted(user) or bool(set(VALIDATOR_ROLES) & set(frappe.get_roles(user)))


class PreLitigationSupport(Document):
	def validate(self):
		# Permission queries filter on state; take it from the fellow when the
		# form omits it. Blank stays mandatory and fails loudly.
		if not self.state:
			self.state = frappe.db.get_value("User", self.fellow, "assigned_state")
		self._guard_approval()

	def _guard_approval(self):
		"""A request starts Pending; only a State Manager or Coordinator decides it.

		Server-side like validation: a fellow sending approval_status through the API
		gets Pending on a new request and a refusal on an existing one. Each decision
		is stamped and flagged unseen, so the fellow's app can tell them about it.
		"""
		if self.is_new():
			if not self.approval_status or not can_decide():
				self.approval_status = PENDING
		elif self.has_value_changed("approval_status") and not can_decide():
			frappe.throw(
				_("Only a State Manager or a Coordinator can approve or reject a request."),
				frappe.PermissionError,
			)

		if not self.is_new() and not self.has_value_changed("approval_status"):
			return
		if self.approval_status in DECIDED:
			self.approval_decided_by = frappe.session.user
			self.approval_decided_on = frappe.utils.now_datetime()
			self.approval_seen = 0
		else:
			self.approval_decided_by = None
			self.approval_decided_on = None
			self.approval_seen = 0

	def on_trash(self):
		block_delete(self.doctype)
