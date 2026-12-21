"""Checks for the Client spine, the comment thread, and session planning.

What is worth a test here is what is easy to get wrong and expensive to discover
in the field: a fellow seeing another fellow's client, a comment being editable
after it is posted, a session claiming it happened with no proof, and a flagged
participant not actually moving to the next layer.
"""

import frappe
from frappe.tests.utils import FrappeTestCase

from fellowship_tool.nyaaya_fellowship import pwa
from fellowship_tool.nyaaya_fellowship.setup import NOT_AN_ORGANISATION, _ensure_partner

ASHA = "test.asha.m1@example.com"
RAVI = "test.ravi.m1@example.com"
PRIYA = "test.priya.m1@example.com"
MEERA = "test.meera.m1@example.com"
SUNIL = "test.sunil.m1@example.com"


def ensure_user(email, first_name, roles, mobile, state=None, coordinator=None):
	if not frappe.db.exists("User", email):
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": first_name,
				"send_welcome_email": 0,
				"mobile_no": mobile,
				"bar_council_id": "KAR/TEST/0002",
			}
		).insert(ignore_permissions=True)
	else:
		user = frappe.get_doc("User", email)
	user.add_roles(*roles)
	if state:
		user.db_set("assigned_state", state)
	if coordinator:
		user.db_set("assigned_coordinator", coordinator)
	return user


class TestMilestoneOneFeedback(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not frappe.db.exists("State", "Karnataka"):
			frappe.get_doc({"doctype": "State", "state_name": "Karnataka"}).insert(ignore_permissions=True)
		ensure_user(PRIYA, "Test Priya", ["Coordinator"], "919000000013", state="Karnataka")
		ensure_user(ASHA, "Test Asha", ["Samvidhaan Fellow"], "919000000011", "Karnataka", PRIYA)
		ensure_user(RAVI, "Test Ravi", ["Samvidhaan Fellow"], "919000000012", state="Karnataka")
		if not frappe.db.exists("State", "Bihar"):
			frappe.get_doc({"doctype": "State", "state_name": "Bihar"}).insert(ignore_permissions=True)
		ensure_user(MEERA, "Test Meera", ["State Manager"], "919000000014", state="Karnataka")
		ensure_user(SUNIL, "Test Sunil", ["State Manager"], "919000000015", state="Bihar")

	def tearDown(self):
		frappe.set_user("Administrator")

	def client(self, fellow=ASHA, **kwargs):
		fields = {
			"doctype": "Client",
			"client_name": "Test Client",
			"first_fellow": fellow,
			"state": "Karnataka",
		}
		fields.update(kwargs)
		return frappe.get_doc(fields)

	def session(self, **kwargs):
		fields = {
			"doctype": "LLP Session",
			"fellow": ASHA,
			"session_date": "2026-09-10",
			"venue": "Panchayat hall",
			"topic": "Maintenance rights",
			"kind_of_engagement": "Community Legal Awareness Session",
			"participants_profile": "Women's group",
			"status": "Conducted",
			"number_of_attendees": 40,
		}
		fields.update(kwargs)
		return frappe.get_doc(fields)

	# --- Client ------------------------------------------------------------

	def test_fellow_creates_a_client_and_cannot_delete_it(self):
		frappe.set_user(ASHA)
		doc = self.client().insert()
		self.assertEqual(doc.current_layer, "Awareness")
		self.assertRaises(frappe.PermissionError, doc.delete)

	def test_a_state_manager_deletes_a_record_in_their_own_state_only(self):
		frappe.set_user(ASHA)
		mine = self.client(client_name="Asha's client to delete").insert()

		frappe.set_user(SUNIL)
		self.assertRaises(frappe.PermissionError, frappe.delete_doc, "Client", mine.name)

		frappe.set_user(MEERA)
		frappe.delete_doc("Client", mine.name)
		self.assertFalse(frappe.db.exists("Client", mine.name))

	def test_a_manager_may_start_a_record_before_its_state_is_filled_in(self):
		# Create permission is checked before the controller sets the state.
		new = frappe.get_doc({"doctype": "Client Counselling", "fellow": MEERA})
		self.assertTrue(frappe.has_permission("Client Counselling", "create", doc=new, user=MEERA))
		self.assertFalse(frappe.has_permission("Client Counselling", "create", doc=new, user=SUNIL))

	def test_a_fellow_cannot_see_another_fellows_client(self):
		frappe.set_user(ASHA)
		mine = self.client(client_name="Asha's client").insert()

		frappe.set_user(RAVI)
		visible = [r.name for r in frappe.get_list("Client", fields=["name"], limit=500)]
		self.assertNotIn(mine.name, visible)
		self.assertFalse(frappe.has_permission("Client", doc=mine.name))

	def test_the_coordinator_sees_her_fellows_clients(self):
		frappe.set_user(ASHA)
		mine = self.client(client_name="Asha's client for Priya").insert()

		frappe.set_user(PRIYA)
		self.assertTrue(frappe.has_permission("Client", doc=mine.name))

	# --- Flagging a participant --------------------------------------------

	def test_flagging_a_participant_moves_them_to_the_chosen_layer(self):
		frappe.set_user(ASHA)
		client = self.client(client_name="Flagged person").insert()
		session = self.session(photos_url="https://drive.google.com/folder/photos")
		session.append("flagged_participants", {"client": client.name, "target_layer": "Counselling"})
		session.insert()

		client.reload()
		self.assertEqual(client.created_from_awareness, session.name)
		self.assertEqual(client.current_layer, "Counselling")

	def test_legal_aid_is_a_referral_out_not_a_layer(self):
		frappe.set_user(ASHA)
		client = self.client(client_name="Referred to legal aid").insert()
		session = self.session(photos_url="https://drive.google.com/folder/photos")
		session.append("flagged_participants", {"client": client.name, "target_layer": "Legal Aid"})
		session.insert()

		client.reload()
		self.assertEqual(client.created_from_awareness, session.name)
		# Recorded on the session, but not pretended to be one of the four layers.
		self.assertEqual(client.current_layer, "Awareness")

	# --- Session planning ---------------------------------------------------

	def test_a_planned_session_needs_no_attendees_but_needs_a_date(self):
		frappe.set_user(ASHA)
		planned = self.session(
			status="Planned", session_date=None, number_of_attendees=None,
			scheduled_date="2026-09-20 10:00:00",
		).insert()
		self.assertEqual(planned.status, "Planned")

		orphan = self.session(status="Planned", session_date=None, scheduled_date=None)
		self.assertRaises(frappe.ValidationError, orphan.insert)

	def test_a_session_cannot_be_marked_conducted_without_a_photo(self):
		frappe.set_user(ASHA)
		doc = self.session(
			status="Planned", session_date=None, number_of_attendees=None,
			scheduled_date="2026-09-20 10:00:00",
		).insert()

		doc.status = "Conducted"
		doc.session_date = "2026-09-20"
		doc.number_of_attendees = 30
		self.assertRaises(frappe.ValidationError, doc.save)

		doc.reload()
		doc.status = "Conducted"
		doc.session_date = "2026-09-20"
		doc.number_of_attendees = 30
		doc.photos_url = "https://drive.google.com/folder/photos"
		doc.save()
		self.assertEqual(doc.status, "Conducted")

	# --- Comments -----------------------------------------------------------

	def test_the_comment_thread_belongs_to_whoever_can_see_the_record(self):
		frappe.set_user(ASHA)
		client = self.client(client_name="Commented on").insert()

		frappe.set_user(PRIYA)
		posted = pwa.add_comment("Client", client.name, "Please add her age.")
		self.assertEqual(posted["author"], PRIYA)

		# Ravi supervises nobody and owns nothing here.
		frappe.set_user(RAVI)
		self.assertRaises(
			frappe.PermissionError, pwa.add_comment, "Client", client.name, "Nosy comment"
		)
		self.assertEqual(
			[c.name for c in frappe.get_list("Record Comment", fields=["name"], limit=500)].count(
				posted["name"]
			),
			0,
		)

	def test_opening_the_record_marks_the_thread_read_for_that_side(self):
		frappe.set_user(ASHA)
		client = self.client(client_name="Read receipts").insert()

		frappe.set_user(PRIYA)
		posted = pwa.add_comment("Client", client.name, "Add her occupation.")
		self.assertTrue(posted["read_by_coordinator"])
		self.assertFalse(posted["read_by_fellow"])

		frappe.set_user(ASHA)
		self.assertEqual(len(pwa.unread_comments("Client")), 1)
		thread = pwa.get_comments("Client", client.name)
		self.assertTrue(thread[0]["read_by_fellow"])
		self.assertEqual(pwa.unread_comments("Client"), [])

	def test_a_comment_cannot_be_edited_and_replies_go_one_level_deep(self):
		frappe.set_user(ASHA)
		client = self.client(client_name="Immutable thread").insert()
		first = pwa.add_comment("Client", client.name, "First")
		reply = pwa.add_comment("Client", client.name, "Second", parent_comment=first["name"])

		doc = frappe.get_doc("Record Comment", first["name"])
		doc.comment_text = "Rewritten"
		self.assertRaises(frappe.PermissionError, doc.save)

		self.assertRaises(
			frappe.ValidationError,
			pwa.add_comment,
			"Client",
			client.name,
			"Third",
			parent_comment=reply["name"],
		)

	# --- Validation ---------------------------------------------------------

	def test_validating_records_who_did_it_and_refuses_everyone_else(self):
		frappe.set_user(ASHA)
		doc = self.session(photos_url="https://drive.google.com/folder/photos").insert()
		self.assertEqual(doc.validation_status, "Pending")

		# A fellow cannot sign off their own work.
		doc.validation_status = "Validated"
		self.assertRaises(frappe.PermissionError, doc.save)

		frappe.set_user(PRIYA)
		doc.reload()
		doc.validation_status = "Validated"
		doc.save()
		self.assertEqual(doc.validated_by, PRIYA)
		self.assertTrue(doc.validated_on)

		# Sent back for correction: the old signature must not stand.
		doc.validation_status = "Pending"
		doc.save()
		self.assertFalse(doc.validated_by)
		self.assertFalse(doc.validated_on)

	def test_the_central_team_gets_the_data_not_a_validation_queue(self):
		from fellowship_tool.nyaaya_fellowship.pwa import VALIDATOR_ROLES_UI

		self.assertNotIn("Central Team", VALIDATOR_ROLES_UI)
		self.assertNotIn("Project Manager", VALIDATOR_ROLES_UI)

	# --- Calendar -----------------------------------------------------------

	def test_the_calendar_shows_every_kind_of_work_not_only_hearings(self):
		frappe.set_user(ASHA)
		client = self.client(client_name="On the calendar").insert()
		self.session(
			session_date="2026-11-10", photos_url="https://drive.google.com/folder/photos"
		).insert()
		frappe.get_doc(
			{
				"doctype": "Client Counselling",
				"fellow": ASHA,
				"client": client.name,
				"state": "Karnataka",
				"date_of_counselling": "2026-11-11",
				"follow_up_required": "Yes",
				"follow_up_date": "2026-11-12",
			}
		).insert()
		frappe.get_doc(
			{
				"doctype": "Case Status Update",
				"fellow": ASHA,
				"state": "Karnataka",
				"case_title": "Maintenance execution",
				"case_number": "MC/1/2026",
				"forum": "Civil Court, Belagavi",
				"update_comment": "Adjourned for evidence.",
				"next_date": "2026-11-13",
			}
		).insert()

		kinds = {e["kind"] for e in pwa.calendar("2026-11-01", "2026-11-30")}
		self.assertEqual(kinds, {"session", "counselling", "follow_up", "hearing"})

	def test_a_hearing_comes_from_the_monitoring_form_not_only_the_case(self):
		"""The bug this fixes: 210 of 211 monitoring rows carry the next date and
		1 of 103 onboarding records does, so reading only onboarding showed nothing."""
		frappe.set_user(ASHA)
		frappe.get_doc(
			{
				"doctype": "Case Status Update",
				"fellow": ASHA,
				"state": "Karnataka",
				"case_title": "Only on the monitoring form",
				"case_number": "MC/2/2026",
				"forum": "Civil Court, Belagavi",
				"update_comment": "Next date given.",
				"next_date": "2026-12-01",
			}
		).insert()
		hearings = [e for e in pwa.calendar("2026-12-01", "2026-12-31") if e["kind"] == "hearing"]
		self.assertEqual(len(hearings), 1)
		self.assertEqual(hearings[0]["doctype"], "Case Status Update")

	# --- Partner organisation migration -------------------------------------

	def test_placeholders_never_become_partner_organisations(self):
		# The values a fellow types when there was no partner at all.
		for value in ("NA", "n/a", "Self", "Indipendent"):
			self.assertIn(value.lower().strip(". "), NOT_AN_ORGANISATION)
		# And an organisation with no state is reported, not half-created.
		self.assertIsNone(_ensure_partner("Some Trust", None, None))
