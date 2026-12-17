"""Dated work becomes calendar Events: court hearings, and planned LLP sessions.

Two calendars, deliberately separate:

* The **in-app calendar** (`pwa.calendar`) reads the records directly. It is
  always right, works offline-ish, and needs no third party.
* **One Google calendar per supervisor** (each State Manager, each fellow's
  coordinator), owned by a service account and shared read-only with that
  person's Google email. Nobody connects anything or consents to anything: the
  app writes the events, Google shows them. A supervisor's calendar holds only
  the fellows they supervise, never the whole programme, and is never public.

Nothing here can fail a fellow's save. A Google push that errors is logged and
dropped: a coordinator's calendar is a convenience, and a session record is not.
"""

import hashlib
import json
import time

import jwt
import requests

import frappe
from frappe import _
from frappe.utils import add_days, getdate, now_datetime, nowdate

from fellowship_tool.nyaaya_fellowship.setup import MANAGER_ROLE


def sync_hearing_event(doc, method=None):
	"""doc_events hook on New Client Onboarding: upsert an Event per hearing."""
	if not doc.next_hearing_date:
		return

	subject, description = _hearing_text(doc)
	_upsert_event(doc, subject=subject, starts_on=doc.next_hearing_date, description=description)
	push_to_supervisors(doc, subject, doc.next_hearing_date, description)


def _hearing_text(doc):
	# No client name, here or in the Google copy. A hearing entry that names the
	# woman bringing the case is exactly the leak the DPDP note in CLAUDE.md warns
	# about. The case number is enough for a supervisor to find the record.
	subject = _("Hearing: {0} — {1}").format(doc.name, doc.court_name or doc.district_block_location)
	description = _("Case {0}, stage: {1}. Fellow: {2}.").format(
		doc.case_number or doc.name, doc.case_stage or "-", doc.fellow
	)
	return subject, description


def _llp_text(doc):
	subject = _("LLP: {0} — {1}").format(doc.topic or doc.name, doc.venue or "")
	description = _("Fellow: {0}. Partner: {1}. Status: {2}.").format(
		doc.fellow, doc.partner_organisation or "-", doc.status or "-"
	)
	return subject, description


def sync_llp_event(doc, method=None):
	"""doc_events hook on LLP Session: the planned session on the shared calendar.

	This is the pre-event half of Task 1 — a coordinator or partner organisation
	has to be able to see what is scheduled, which means the Event exists from the
	moment the session is planned, not after it is reported.
	"""
	# A planned session is on the calendar from the moment it is planned, and moves
	# to the day it was actually held once the fellow reports it.
	starts_on = doc.session_date or doc.scheduled_date
	if not starts_on:
		return

	subject, description = _llp_text(doc)
	_upsert_event(doc, subject=subject, starts_on=starts_on, description=description)
	push_to_supervisors(doc, subject, starts_on, description)


def _upsert_event(doc, subject, starts_on, description):
	"""One Event per source document, tracked by its `calendar_event` link.

	Editing the date moves the existing Event rather than leaving a stale one
	behind — a fellow rescheduling a session must not double-book the calendar.
	"""
	if doc.get("calendar_event") and frappe.db.exists("Event", doc.calendar_event):
		event = frappe.get_doc("Event", doc.calendar_event)
	else:
		event = frappe.new_doc("Event")

	event.update(
		{
			"subject": subject,
			"starts_on": starts_on,
			"all_day": 1,
			"event_type": "Private",
			"description": description,
		}
	)
	event.save(ignore_permissions=True)

	if event.name != doc.get("calendar_event"):
		# db_set, not save: we are inside this doc's own save cycle.
		doc.db_set("calendar_event", event.name, update_modified=False)


# --- Supervisors' Google calendars (service account) -----------------------

SCOPE = "https://www.googleapis.com/auth/calendar"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://www.googleapis.com/calendar/v3"
TIMEZONE = "Asia/Kolkata"


def push_to_supervisors(doc, subject, date, description):
	"""Write one dated record into the calendar of everyone supervising the
	fellow who owns it. A no-op until `google_service_account` is configured."""
	if not _credentials():
		return
	for user in _supervisors(doc.fellow, doc.get("state")):
		try:
			_push_event(_calendar_id(user), doc, subject, date, description)
		except Exception:
			# A calendar is a convenience. A fellow's record is not, and must never
			# fail to save because Google was unreachable. The daily sync retries.
			frappe.log_error("Google Calendar push failed", f"{doc.doctype} {doc.name} → {user}")


def remove_event(doc, method=None):
	"""doc_events hook on trash: take a deleted record off the calendars."""
	if not _credentials():
		return
	for user in _supervisors(doc.fellow, doc.get("state")):
		calendar = frappe.db.get_value("Supervisor Calendar", user, "google_calendar_id")
		if not calendar:
			continue
		try:
			r = requests.delete(
				f"{API}/calendars/{calendar}/events/{_event_id(doc)}", headers=_headers(), timeout=20
			)
			if not r.ok and r.status_code not in (404, 410):
				r.raise_for_status()
		except Exception:
			frappe.log_error("Google Calendar delete failed", f"{doc.doctype} {doc.name} → {user}")


def sync_upcoming():
	"""scheduler_events daily: put every upcoming hearing and session on the
	calendars, so a push that failed, or a supervisor added later, catches up."""
	if not _credentials():
		return
	today = nowdate()
	for name in frappe.get_all("New Client Onboarding", filters={"next_hearing_date": (">=", today)}, pluck="name"):
		doc = frappe.get_doc("New Client Onboarding", name)
		subject, description = _hearing_text(doc)
		push_to_supervisors(doc, subject, doc.next_hearing_date, description)
	for name in frappe.get_all("LLP Session", pluck="name"):
		doc = frappe.get_doc("LLP Session", name)
		day = doc.session_date or doc.scheduled_date
		if day and getdate(day) >= getdate(today):
			subject, description = _llp_text(doc)
			push_to_supervisors(doc, subject, day, description)


def _supervisors(fellow, state):
	"""The fellow's own coordinator, plus every enabled State Manager of their state."""
	users = set()
	coordinator = frappe.db.get_value("User", fellow, "assigned_coordinator")
	if coordinator:
		users.add(coordinator)
	if state:
		managers = frappe.get_all("Has Role", filters={"role": MANAGER_ROLE, "parenttype": "User"}, pluck="parent")
		if managers:
			users.update(
				frappe.get_all(
					"User", filters={"name": ("in", managers), "assigned_state": state, "enabled": 1}, pluck="name"
				)
			)
	return users


def _credentials():
	info = frappe.conf.get("google_service_account")
	return json.loads(info) if isinstance(info, str) else info


def _headers():
	return {"Authorization": f"Bearer {_access_token()}"}


def _access_token():
	"""A short-lived token for the service account, signed with its private key."""
	cached = frappe.cache().get_value("gcal_service_token")
	if cached:
		return cached
	info = _credentials()
	now = int(time.time())
	assertion = jwt.encode(
		{"iss": info["client_email"], "scope": SCOPE, "aud": TOKEN_URL, "iat": now, "exp": now + 3600},
		info["private_key"],
		algorithm="RS256",
	)
	r = requests.post(
		TOKEN_URL,
		data={"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": assertion},
		timeout=20,
	)
	r.raise_for_status()
	token = r.json()
	frappe.cache().set_value("gcal_service_token", token["access_token"], expires_in_sec=token["expires_in"] - 60)
	return token["access_token"]


def _calendar_id(user):
	"""The user's calendar: created on first use, then shared with their email.

	The row is saved before sharing, so a share that fails is retried on the
	next push instead of leaving a second calendar behind.
	"""
	row = frappe.db.get_value(
		"Supervisor Calendar", user, ["google_calendar_id", "shared_at"], as_dict=True
	)
	if not row:
		person = frappe.db.get_value("User", user, ["full_name", "email"], as_dict=True)
		r = requests.post(
			f"{API}/calendars",
			json={"summary": _("Samvidhaan — {0}").format(person.full_name), "timeZone": TIMEZONE},
			headers=_headers(),
			timeout=20,
		)
		r.raise_for_status()
		doc = frappe.get_doc(
			{
				"doctype": "Supervisor Calendar",
				"user": user,
				"google_calendar_id": r.json()["id"],
				"shared_with": person.email,
			}
		).insert(ignore_permissions=True)
		row = frappe._dict(google_calendar_id=doc.google_calendar_id, shared_at=None)
	if not row.shared_at:
		_share(row.google_calendar_id, frappe.db.get_value("Supervisor Calendar", user, "shared_with"))
		frappe.db.set_value("Supervisor Calendar", user, "shared_at", now_datetime())
	return row.google_calendar_id


def _share(calendar, email):
	"""Read-only. A supervisor sees the calendar; only the app changes it."""
	r = requests.post(
		f"{API}/calendars/{calendar}/acl",
		json={"role": "reader", "scope": {"type": "user", "value": email}},
		headers=_headers(),
		timeout=20,
	)
	r.raise_for_status()


def _event_id(doc):
	"""A deterministic id per record, so the same hearing is one entry however many
	times it is saved. Google accepts a client-supplied id of base32hex characters;
	a hex digest is a subset of those, so no encoding step is needed."""
	return hashlib.sha1(f"{doc.doctype}:{doc.name}".encode()).hexdigest()


def _push_event(calendar, doc, subject, date, description):
	day = str(date)[:10]
	body = {
		"id": _event_id(doc),
		"status": "confirmed",  # a deleted-then-restored record revives its old id
		"summary": subject,
		"description": description,
		"start": {"date": day},
		"end": {"date": str(add_days(day, 1))},
	}
	url = f"{API}/calendars/{calendar}/events"
	r = requests.post(url, json=body, headers=_headers(), timeout=20)
	if r.status_code == 409:
		# Already there under the same id — a rescheduled hearing, so move it.
		r = requests.put(f"{url}/{body['id']}", json=body, headers=_headers(), timeout=20)
	r.raise_for_status()


def calendar_status():
	"""For the Profile screen: where this person's calendar was shared, if anywhere."""
	return {
		"shared_with": frappe.db.get_value("Supervisor Calendar", frappe.session.user, "shared_with") or ""
	}
