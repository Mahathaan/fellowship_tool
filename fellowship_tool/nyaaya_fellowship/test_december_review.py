"""What Nyaaya asked for on 22 December: checks that old records cannot block,
managers' records checked centrally, initials, handover, and case updates."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from fellowship_tool.nyaaya_fellowship import (
	case_updates,
	client_names,
	clients,
	editing,
	handover,
	hearings,
	notify,
	office,
	pwa,
	records,
	validation,
)
from fellowship_tool.nyaaya_fellowship.test_milestone1_feedback import ensure_user

ASHA, RAVI = "test.dec.asha@example.com", "test.dec.ravi@example.com"
FAR = "test.dec.far@example.com"
MANAGER, SECOND = "test.dec.manager@example.com", "test.dec.second@example.com"
CENTRAL = "test.dec.central@example.com"
STATE = "Karnataka"


class December(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_user(ASHA, "Dec Asha", ["Samvidhaan Fellow"], "919000000161", state=STATE)
		ensure_user(RAVI, "Dec Ravi", ["Samvidhaan Fellow"], "919000000162", state=STATE)
		ensure_user(FAR, "Dec Far", ["Samvidhaan Fellow"], "919000000163", state="Bihar")
		ensure_user(MANAGER, "Dec Manager", ["State Manager"], "919000000164", state=STATE)
		ensure_user(SECOND, "Dec Second", ["State Manager"], "919000000165", state=STATE)
		ensure_user(CENTRAL, "Dec Central", ["Central Team"], "919000000166")

	def tearDown(self):
		frappe.set_user("Administrator")

	def session(self, fellow=ASHA, **values):
		frappe.set_user(fellow)
		return frappe.get_doc({
			"doctype": "LLP Session", "fellow": fellow, "venue": "Hall", "topic": "Rights",
			"kind_of_engagement": "Community Legal Awareness Session", "participants_profile": "Women's group",
			"status": "Conducted", "session_date": "2026-09-10", "number_of_attendees": 20, **values,
		}).insert()

	def client(self, name="Sunita Kumari", fellow=ASHA, **values):
		frappe.set_user(fellow)
		return frappe.get_doc({"doctype": "Client", "client_name": name, "first_fellow": fellow, **values}).insert()

	def case(self, client=None, fellow=ASHA, **values):
		client = client or self.client(fellow=fellow)
		frappe.set_user("Administrator")
		doc = frappe.get_doc({
			"doctype": "New Client Onboarding", "fellow": fellow, "client": client.name, "client_name": "Sunita Kumari",
			"court_name": "Family Court", "case_number": "12/2026", "petitioner": "Sunita Kumari", "respondent": "R", **values,
		})
		doc.flags.ignore_mandatory = True
		return doc.insert()

	def update(self, case, fellow=ASHA, **values):
		frappe.set_user(fellow)
		return frappe.get_doc({
			"doctype": "Case Status Update", "fellow": fellow, "onboarding": case.name, "update_comment": "Heard.", **values,
		}).insert()


class TestChecks(December):
	def test_an_old_incomplete_record_can_be_validated_and_sent_back(self):
		for decision, flags in (("Validated", []), ("Flagged", [{"fieldname": "venue"}])):
			doc = self.session()
			# As imported: answers missing, or no longer on today's lists.
			frappe.db.set_value("LLP Session", doc.name, {
				"participants_profile": None, "number_of_attendees": 0, "kind_of_engagement": "Community Legal Awareness Session (old)",
				"partner_organisation": "Gone", "follow_up_required": "Perhaps",
			})
			frappe.set_user(MANAGER)
			validation.decide("session", doc.name, decision, flags)
			status, by = frappe.db.get_value("LLP Session", doc.name, ["validation_status", "validated_by"])
			self.assertEqual((status, by), (decision, MANAGER if decision == "Validated" else None))

	def test_sent_back_with_only_feedback_the_fellow_edits_the_record(self):
		doc = self.session()
		frappe.set_user(MANAGER)
		self.assertRaises(frappe.ValidationError, validation.decide, "session", doc.name, "Flagged")
		validation.decide("session", doc.name, "Flagged", feedback="Which village was this?")
		frappe.set_user(ASHA)
		rec = records.record("session", doc.name)
		self.assertTrue(rec["can_edit"])
		self.assertFalse(rec["can_fix"])
		self.assertEqual(editing.save("session", doc.name, {"venue": "Hall, Kolar"})["validation_status"], "Pending")

	def test_ticked_fields_survive_the_web_request(self):
		doc = self.session()
		frappe.set_user(MANAGER)
		frappe.call(
			"fellowship_tool.nyaaya_fellowship.validation.decide",
			slug="session", name=doc.name, decision="Flagged", fields=[{"fieldname": "venue", "note": ""}],
		)
		self.assertEqual([f.fieldname for f in validation.open_flags("LLP Session", doc.name)], ["venue"])

	def test_only_the_right_people_check(self):
		doc = self.session()
		for user in (ASHA, RAVI, FAR, CENTRAL):
			frappe.set_user(user)
			self.assertRaises(frappe.PermissionError, validation.decide, "session", doc.name, "Validated")

	def test_a_managers_own_record_is_checked_by_the_central_team(self):
		doc = self.session(fellow=MANAGER)
		theirs = self.session()
		for user in (MANAGER, SECOND):
			frappe.set_user(user)
			self.assertFalse(records.record("session", doc.name)["can_validate"])
			self.assertNotIn(doc.name, {r["name"] for r in pwa._pending_validations(limit=500)})
			self.assertRaises(frappe.PermissionError, validation.decide, "session", doc.name, "Validated")
		self.assertIn(CENTRAL, notify.recipients(doc))
		self.assertNotIn(SECOND, notify.recipients(doc))

		frappe.set_user(CENTRAL)
		queue = {r["name"] for r in office.queue()["records"]}
		self.assertIn(doc.name, queue)
		self.assertNotIn(theirs.name, queue)
		validation.decide("session", doc.name, "Flagged", [{"fieldname": "venue", "note": "Which hall?"}], "See the note")
		frappe.set_user(MANAGER)
		validation.resubmit("session", doc.name, {"venue": "Town hall"})
		frappe.set_user(CENTRAL)
		validation.decide("session", doc.name, "Validated")
		self.assertEqual(frappe.db.get_value("LLP Session", doc.name, "validated_by"), CENTRAL)


class TestInitials(December):
	def test_initials_in_any_script(self):
		self.assertEqual(client_names.initials("sunita kumari"), "S. K.")
		self.assertEqual(client_names.initials("सुनीता कुमारी"), "सु. कु.")

	def test_a_minor_is_never_named_and_still_found(self):
		client = self.client("Zarina Bano", age=18)
		frappe.set_user(ASHA)
		counselling = frappe.get_doc({
			"doctype": "Client Counselling", "fellow": ASHA, "client": client.name, "client_name": "Zarina Bano",
			"date_of_counselling": "2026-09-10", "subject_matter": "Maintenance",
		})
		counselling.flags.ignore_mandatory = True
		counselling.insert()
		case = self.case(client, client_name="Zarina Bano", petitioner="Zarina Bano")
		frappe.set_user(ASHA)
		shown = frappe.as_json([
			records.records(), records.record("counselling", counselling.name), records.record("onboarding", case.name),
			clients.clients(), clients.client(client.name), clients.case(case.name), case_updates.cases(),
		])
		self.assertNotIn("Zarina", shown)
		self.assertIn("Z. B.", shown)
		self.assertIn(counselling.name, {r["name"] for r in records.records(search="zarina")["records"]})
		self.assertEqual([c["name"] for c in clients.clients(search="Zarina")["clients"]], [client.name])
		self.assertFalse(clients.client(client.name)["can_hide_name"])
		# The central team reads records but not the name behind the initials.
		frappe.set_user(CENTRAL)
		self.assertEqual(client_names.matching("Zarina"), [])

	def test_a_sensitive_adult_is_hidden_and_shown_again(self):
		client = self.client("Meena Devi", age=30)
		case = self.case(client, client_name="Meena Devi")
		frappe.set_user(ASHA)
		self.assertEqual(clients.hide_name(client.name, 1)["client_name"], "M. D.")
		self.assertEqual(frappe.db.get_value("New Client Onboarding", case.name, "client_name"), "M. D.")
		self.assertEqual(clients.hide_name(client.name, 0)["client_name"], "Meena Devi")
		self.assertEqual(frappe.db.get_value("New Client Onboarding", case.name, "client_name"), "Meena Devi")
		frappe.set_user(RAVI)
		self.assertRaises(frappe.PermissionError, clients.hide_name, client.name, 1)

	def test_minors_already_on_record_are_hidden_by_the_patch(self):
		from fellowship_tool.nyaaya_fellowship.patches import hide_minor_names

		client = self.client("Old Record", age=30)
		case = self.case(client, client_name="Old Record")
		frappe.db.set_value("Client", client.name, {"age": 12, "full_name": None})
		hide_minor_names.execute()
		hide_minor_names.execute()
		self.assertEqual(frappe.db.get_value("Client", client.name, ["client_name", "full_name"]), ("O. R.", "Old Record"))
		self.assertEqual(frappe.db.get_value("New Client Onboarding", case.name, "client_name"), "O. R.")


class TestHandover(December):
	def test_open_work_moves_with_its_client(self):
		plan = self.session(status="Planned", session_date=None, number_of_attendees=None, scheduled_date="2027-01-20 00:00:00")
		held = self.session()
		client = self.client()
		case = self.case(client)
		closed = self.case(client, case_stage="DISPOSED")
		frappe.set_user(MANAGER)
		listed = handover.work(ASHA)
		self.assertEqual(next(f["open"] for f in handover.fellows() if f["name"] == ASHA), len(listed))
		self.assertIn(plan.name, {w["name"] for w in listed})
		self.assertNotIn(held.name, {w["name"] for w in listed})
		self.assertNotIn(closed.name, {w["name"] for w in listed})

		items = [{"doctype": w["doctype"], "name": w["name"]} for w in listed if w["name"] in (plan.name, case.name)]
		self.assertEqual(handover.move(ASHA, RAVI, items), {"moved": 2})
		self.assertRaises(frappe.ValidationError, handover.move, ASHA, RAVI, items)
		frappe.set_user(RAVI)
		self.assertTrue(records.record("session", plan.name)["can_report"])
		self.assertEqual(clients.client(client.name)["name"], client.name)
		frappe.set_user(ASHA)
		self.assertRaises(frappe.PermissionError, records.record, "onboarding", case.name)

	def test_only_within_the_managers_state(self):
		plan = self.session(status="Planned", session_date=None, number_of_attendees=None, scheduled_date="2027-01-20 00:00:00")
		items = [{"doctype": "LLP Session", "name": plan.name}]
		frappe.set_user(MANAGER)
		self.assertRaises(frappe.PermissionError, handover.move, ASHA, FAR, items)
		self.assertRaises(frappe.PermissionError, handover.work, FAR)
		for user in (ASHA, CENTRAL):
			frappe.set_user(user)
			self.assertRaises(frappe.PermissionError, handover.move, ASHA, RAVI, items)


class TestCaseUpdates(December):
	def test_a_colleague_reports_and_the_case_moves_on(self):
		case = self.case(next_hearing_date=add_days(nowdate(), -3))
		frappe.set_user(RAVI)
		picked = next(c for c in case_updates.cases() if c["name"] == case.name)
		self.assertEqual((picked["fellow"], picked["mine"]), ("Dec Asha", False))
		next_date = add_days(nowdate(), 30)
		doc = self.update(case, RAVI, hearing_date=add_days(nowdate(), -3), next_date=next_date, client_name="Ignored")
		self.assertEqual((doc.case_number, doc.forum, doc.state), ("12/2026", "Family Court", STATE))
		self.assertEqual(str(frappe.db.get_value("New Client Onboarding", case.name, "next_hearing_date")), next_date)
		# The case is still Asha's: she reads the update and holds the hearing.
		frappe.set_user(ASHA)
		self.assertEqual(clients.case(case.name)["history"][0]["by"], "Dec Ravi")
		self.assertTrue(doc.has_permission("read", user=ASHA))
		self.assertFalse(doc.has_permission("write", user=ASHA))
		self.assertEqual([h["fellow"] for h in pwa._hearing_rows(next_date, next_date) if h["name"] == case.name], [ASHA])
		frappe.set_user(RAVI)
		self.assertFalse([h for h in pwa._hearing_rows(next_date, next_date) if h["name"] == case.name])

	def test_not_from_another_state(self):
		case = self.case()
		frappe.set_user(FAR)
		self.assertNotIn(case.name, {c["name"] for c in case_updates.cases()})
		self.assertRaises(frappe.PermissionError, self.update, case, FAR)

	def late(self, user, case):
		frappe.set_user(user)
		return next((r for r in case_updates.overdue() if r["name"] == case.name), None)

	def test_a_passed_hearing_is_overdue_until_someone_reports_it(self):
		case = self.case(next_hearing_date=nowdate())
		self.assertIsNone(self.late(ASHA, case))
		frappe.db.set_value("New Client Onboarding", case.name, "next_hearing_date", add_days(nowdate(), -1))
		for user in (ASHA, MANAGER, CENTRAL):
			self.assertEqual(self.late(user, case)["days"], 1)
		self.assertIsNone(self.late(RAVI, case))

		frappe.set_user("Administrator")
		with patch.object(case_updates.push, "notify") as told:
			case_updates.remind()
		self.assertIn(ASHA, told.call_args_list[0].args[0])
		self.assertIn(CENTRAL, told.call_args_list[1].args[0])

		self.update(case, RAVI, hearing_date=add_days(nowdate(), -1))
		self.assertIsNone(self.late(ASHA, case))

	def test_ecourts_moving_the_date_does_not_hide_a_missing_update(self):
		case = self.case(next_hearing_date=add_days(nowdate(), -2), cnr_number="KAKO010012342024")
		found = {"next_hearing_date": add_days(nowdate(), 20)}
		frappe.conf.ecourts_api_token = "test"
		try:
			with patch.object(hearings, "ecourts_case", return_value=found):
				hearings.refresh_hearings(pause=0)
		finally:
			frappe.conf.pop("ecourts_api_token")
		self.assertEqual(self.late(ASHA, case)["days"], 2)

	def test_alerts_carry_overdue_cases(self):
		self.case(next_hearing_date=add_days(nowdate(), -1))
		frappe.set_user(ASHA)
		alerts = pwa.alerts()
		self.assertTrue(alerts["overdue"])
		self.assertGreaterEqual(alerts["count"], alerts["overdue_total"])
