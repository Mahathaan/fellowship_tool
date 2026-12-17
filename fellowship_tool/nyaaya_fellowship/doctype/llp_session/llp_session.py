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
		self._check_status_evidence()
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
		"""
		if is_awareness(self.kind_of_engagement) and not self.participants_profile:
			frappe.throw(_("Choose who took part in the session."), frappe.MandatoryError)

	def _check_status_evidence(self):
		"""A session cannot claim to have happened without the proof of it.

		`mandatory_depends_on` on the DocType covers the date and the head count.
		The photo is the one piece the architecture calls proof of session, and it
		can arrive as an uploaded file or as a Drive link — either satisfies it, so
		neither field can carry the rule on its own.
		"""
		if self.status == "Planned":
			if not self.scheduled_date and not self.session_date:
				frappe.throw(_("A planned session needs a date. Set when it is scheduled for."))
			return
		# Checked when the status moves, and only then.
		#   - Not on insert: an uploaded photo is a second request that cannot happen
		#     until this record has a name, so demanding one here would make the
		#     attachment path impossible and leave only the Drive-link path.
		#   - Not on an ordinary edit: the 197 sessions imported from the reporting
		#     forms arrived Conducted and mostly without a photo, and a fellow must
		#     still be able to fix a typo in their own record.
		if self.is_new() or not self.has_value_changed("status"):
			return
		if not (self.photos or self.photos_url):
			frappe.throw(
				_("A session marked {0} needs a photo of it — upload one or paste the folder link.").format(
					_(self.status)
				)
			)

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
