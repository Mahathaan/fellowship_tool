# ASSUMPTION: no field-level spec exists for Pre-Litigation (Architecture.pdf Layer 3
# page is blank). Fields follow its summary line — support request, approval step,
# action taken, supporting documents — plus the standard fellow/state scoping fields.
import frappe
from frappe import _
from frappe.model.document import Document

from fellowship_tool.nyaaya_fellowship.permissions import VALIDATOR_ROLES, block_delete, is_unrestricted

PENDING = "Pending"
APPROVED = "Approved"
DECIDED = (APPROVED, "Rejected")

# What the fellow adds once a manager has approved the request. Status fields are
# left out: they carry defaults, so they are "set" on every new record.
ACTION_FIELDS = ("action_taken", "supporting_documents")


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
		self._guard_action()
		self._guard_validation()

	def _guard_action(self):
		"""The fellow asks first and acts once the request is approved.

		Only the fellow's own edits are held to this: managers and imports of older
		records (which carry an action and no approval) are left alone.
		"""
		if can_decide() or self.approval_status == APPROVED:
			return
		changed = [f for f in ACTION_FIELDS if self.get(f) and (self.is_new() or self.has_value_changed(f))]
		if changed:
			frappe.throw(_("Wait for the request to be approved before adding the action taken."))

	def _guard_validation(self):
		"""Validating signs off the work done, so there must be work, on a request
		that was not turned down."""
		if self.is_new() or not self.has_value_changed("validation_status") or self.validation_status != "Validated":
			return
		if self.approval_status == "Rejected":
			frappe.throw(_("A rejected request cannot be validated."))
		if not self.action_taken:
			frappe.throw(_("The fellow has not added the action taken yet."))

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

	def on_update(self):
		before = self.get_doc_before_save()
		if before and before.approval_status != self.approval_status and self.approval_status in DECIDED:
			from fellowship_tool.nyaaya_fellowship import push

			push.notify([self.fellow], "Request decided", "A manager decided on your request.", f"/fellowship/records/prelitigation/{self.name}")

	def on_trash(self):
		block_delete(self.doctype, self)
