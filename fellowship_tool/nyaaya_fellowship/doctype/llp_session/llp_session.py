import frappe
from frappe import _
from frappe.model.document import Document

from fellowship_tool.nyaaya_fellowship.partners import LinkAdopter
from fellowship_tool.nyaaya_fellowship.permissions import block_delete

# A flagged participant's next layer, as it is named on Client.current_layer.
# "Legal Aid" is deliberately absent: it is a referral out of the fellowship, not
# one of the four layers, and guessing which layer it maps to would misreport the
# client journey. Those clients keep the layer they already have — see BUILD_LOG.
TARGET_LAYER = {
	"Counselling": "Counselling",
	"Pre-Litigation": "Pre-Litigation",
	"Litigation": "Litigation",
}


def is_awareness(kind):
	"""An awareness session, as opposed to an additional activity. Matches the app."""
	return "awareness session" in (kind or "").lower()


class LLPSession(LinkAdopter, Document):
	def validate(self):
		self._check_participants()
		self._check_date()
		self._reopen_when_held()
		# The fellow's form has no state field, but every permission query filters on
		# one. Take it from the fellow. Left blank it stays mandatory and fails loudly,
		# which is the right outcome: a session nobody's manager can see is worse.
		home = frappe.db.get_value("User", self.fellow, "assigned_state")
		if not self.state:
			self.state = home
		elif self.is_new() and home and self.state != home:
			# A manager plans for a fellow of their own state only.
			frappe.throw(_("{0} is in another state.").format(frappe.utils.get_fullname(self.fellow)))

	def _check_participants(self):
		"""Who took part is asked of awareness sessions only.

		Panel discussions, stakeholder meetings and other events are logged on the
		app's "Additional activity" form, which has no such question. The rule lives
		here rather than as mandatory_depends_on so the desk and the API agree.
		A record imported without the answer can still be corrected elsewhere.
		"""
		if not any(self.has_value_changed(f) for f in ("participants_profile", "kind_of_engagement", "status")):
			return
		if is_awareness(self.kind_of_engagement) and not self.participants_profile:
			frappe.throw(_("Choose who took part in the session."), frappe.MandatoryError)

	def _check_date(self):
		"""`mandatory_depends_on` covers the date and head count of a held session.
		Photos stay optional: Nyaaya asked for that in the December review."""
		if self.status == "Planned" and not self.scheduled_date and not self.session_date:
			frappe.throw(_("A planned session needs a date. Set when it is scheduled for."))

	def _reopen_when_held(self):
		"""A plan someone validated early still needs a check once there is a session to check."""
		before = self.get_doc_before_save()
		if before and before.status == "Planned" and self.status != "Planned" and self.validation_status == "Validated":
			self.validation_status = "Pending"

	def on_update(self):
		self._stamp_flagged_participants()

	def _stamp_flagged_participants(self):
		"""Point each flagged participant's Client back at this session and move
		them to the layer the fellow chose.

		db_set on the Client rather than a full save: this runs inside the session's
		own save cycle, and rewriting the whole client document from here would
		re-run its validation against fields the fellow never touched.
		"""
		for row in self.flagged_participants:
			if not row.client:
				continue
			values = {"created_from_awareness": self.name}
			layer = TARGET_LAYER.get(row.target_layer)
			if layer:
				values["current_layer"] = layer
			frappe.db.set_value("Client", row.client, values, update_modified=False)

	def on_trash(self):
		block_delete(self.doctype, self)
