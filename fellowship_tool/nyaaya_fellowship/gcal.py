"""Dated work becomes calendar Events: court hearings, and planned LLP sessions.

Two calendars, deliberately separate:

* The **in-app calendar** (`pwa.calendar`) reads the records directly. It is
  always right, works offline-ish, and needs no third party.
* A **coordinator's own Google calendar**, opt-in and per person. There is no
  central Nyaaya calendar any more — a single site-wide `google_calendar_id`
  meant one shared account nobody owned, and put every fellow's hearings, with
  client-identifying case numbers, into it. Each supervisor now connects their
  own account and gets only the events for the fellows they actually supervise.

Nothing here can fail a fellow's save. A Google push that errors is logged and
dropped: a coordinator's calendar is a convenience, and a session record is not.
"""

import hashlib

import requests

import frappe
from frappe import _
from frappe.utils import get_url, now_datetime

from fellowship_tool.nyaaya_fellowship.setup import MANAGER_ROLE


def sync_hearing_event(doc, method=None):
	"""doc_events hook on New Client Onboarding: upsert an Event per hearing."""
	if not doc.next_hearing_date:
		return

	subject = _("Hearing: {0} — {1}").format(doc.name, doc.court_name or doc.district_block_location)
	# No client name, here or in the Google copy. A hearing entry that names the
	# woman bringing the case is exactly the leak the DPDP note in CLAUDE.md warns
	# about, and a personal Google calendar is the least controlled place it could
	# land. The case number is enough for a coordinator to find the record.
	description = _("Case {0}, stage: {1}. Fellow: {2}.").format(
		doc.case_number or doc.name, doc.case_stage or "-", doc.fellow
	)
	_upsert_event(doc, subject=subject, starts_on=doc.next_hearing_date, description=description)
	push_to_supervisors(doc, subject, doc.next_hearing_date, description)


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

	subject = _("LLP: {0} — {1}").format(doc.topic or doc.name, doc.venue or "")
	description = _("Fellow: {0}. Partner: {1}. Status: {2}.").format(
		doc.fellow, doc.partner_organisation or "-", doc.status or "-"
	)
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




# --- Per-user Google Calendar (opt-in, supervisors only) --------------------

# Write access to the user's own events, and nothing else. Not `calendar`, which
# would also let the app read every event in a coordinator's personal life.
SCOPE = "https://www.googleapis.com/auth/calendar.events"
TOKEN_URL = "https://oauth2.googleapis.com/token"
EVENTS_URL = "https://www.googleapis.com/calendar/v3/calendars/{calendar}/events"

# Who may connect a calendar. Not fellows: a fellow's own work is already the
# whole of their in-app calendar, and their hearings are nobody else's Google.
CONNECTABLE_ROLES = ("Coordinator", MANAGER_ROLE, "Central Team", "Central Team IT", "Project Manager")


def _redirect_uri():
	"""Google rejects `.localhost`, so this must resolve to the tunnel hostname.

	`get_url()` returns `host_name` from site_config when it is set — it is, to
	the Cloudflare Tunnel URL — and falls back to the site name otherwise. Add
	this exact URL to the OAuth client's authorised redirect URIs.
	"""
	return get_url("/api/method/fellowship_tool.nyaaya_fellowship.gcal.google_calendar_callback")


def _google_settings():
	settings = frappe.get_single("Google Settings")
	if not (settings.enable and settings.client_id):
		frappe.throw(
			_("Google is not configured yet. Ask your administrator to fill in Google Settings.")
		)
	return settings


@frappe.whitelist()
def connect_google_calendar():
	"""Start the OAuth consent flow. Returns the URL for the browser to open."""
	_check_may_connect()
	settings = _google_settings()
	params = {
		"client_id": settings.client_id,
		"redirect_uri": _redirect_uri(),
		"response_type": "code",
		"scope": SCOPE,
		# offline + consent is what makes Google hand back a refresh token. Without
		# both, a reconnect returns only an access token that dies in an hour.
		"access_type": "offline",
		"prompt": "consent",
		"state": frappe.session.user,
	}
	return {"url": "https://accounts.google.com/o/oauth2/v2/auth?" + frappe.utils.urlencode(params)}


@frappe.whitelist(methods=["GET"])
def google_calendar_callback(state=None, code=None, error=None):
	"""Where Google sends the browser back. Stores the refresh token and returns
	the coordinator to their profile screen."""
	if error or not code:
		return _back_to_profile("google=failed")
	# `state` is the user who started the flow; the session cookie is what is
	# actually trusted. They must agree, or this is somebody else's consent.
	if state and state != frappe.session.user:
		return _back_to_profile("google=failed")

	settings = _google_settings()
	response = requests.post(
		TOKEN_URL,
		data={
			"code": code,
			"client_id": settings.client_id,
			"client_secret": settings.get_password("client_secret", raise_exception=False),
			"redirect_uri": _redirect_uri(),
			"grant_type": "authorization_code",
		},
		timeout=20,
	)
	token = response.json() if response.ok else {}
	if not token.get("refresh_token"):
		frappe.log_error(
			"Google Calendar connect failed", f"status={response.status_code} body={response.text[:500]}"
		)
		return _back_to_profile("google=failed")

	_store_connection(frappe.session.user, token["refresh_token"], token.get("access_token"))
	frappe.db.commit()  # a GET redirect ends the request; nothing else will commit
	return _back_to_profile("google=connected")


def _store_connection(user, refresh_token, access_token):
	name = frappe.db.exists("User Google Calendar Connection", user)
	doc = (
		frappe.get_doc("User Google Calendar Connection", name)
		if name
		else frappe.new_doc("User Google Calendar Connection")
	)
	doc.user = user
	doc.oauth_refresh_token = refresh_token
	doc.connected_at = now_datetime()
	# The primary calendar's id is the account's own address, which is also what
	# the profile screen shows as "connected as".
	doc.google_calendar_id = _primary_calendar_id(access_token) or "primary"
	doc.save(ignore_permissions=True)


def _primary_calendar_id(access_token):
	if not access_token:
		return None
	try:
		r = requests.get(
			"https://www.googleapis.com/calendar/v3/calendars/primary",
			headers={"Authorization": f"Bearer {access_token}"},
			timeout=15,
		)
		return r.json().get("id") if r.ok else None
	except requests.RequestException:
		return None


def _back_to_profile(query):
	frappe.local.response["type"] = "redirect"
	frappe.local.response["location"] = f"/fellowship/profile?{query}"


@frappe.whitelist()
def google_calendar_status():
	"""What the Profile screen shows. Never returns the token."""
	row = frappe.db.get_value(
		"User Google Calendar Connection",
		frappe.session.user,
		["google_calendar_id", "connected_at"],
		as_dict=True,
	)
	return {
		"can_connect": _may_connect(frappe.session.user),
		"connected": bool(row),
		"calendar": row.google_calendar_id if row else "",
		"connected_at": str(row.connected_at) if row else "",
	}


@frappe.whitelist()
def disconnect_google_calendar():
	"""Forget the token. Events already pushed stay in the coordinator's calendar —
	deleting someone's calendar entries on disconnect is not ours to do."""
	if frappe.db.exists("User Google Calendar Connection", frappe.session.user):
		frappe.delete_doc(
			"User Google Calendar Connection", frappe.session.user, ignore_permissions=True
		)
	return {"connected": False}


def _may_connect(user):
	return bool(set(CONNECTABLE_ROLES) & set(frappe.get_roles(user)))


def _check_may_connect():
	if not _may_connect(frappe.session.user):
		frappe.throw(
			_("Only coordinators and managers connect a Google calendar."), frappe.PermissionError
		)


# --- Pushing an event to the supervisors' calendars -------------------------


def push_to_supervisors(doc, subject, date, description):
	"""Mirror one dated record into the Google calendar of everyone supervising
	the fellow who owns it. Silent on failure, by design."""
	for connection in _supervisor_connections(doc.fellow, doc.get("state")):
		try:
			_push_event(connection, doc, subject, date, description)
		except Exception:
			# A coordinator's calendar is a convenience. A fellow's record is not,
			# and must never fail to save because Google was unreachable.
			frappe.log_error(
				"Google Calendar push failed", f"{doc.doctype} {doc.name} → {connection.user}"
			)


def _supervisor_connections(fellow, state):
	"""The fellow's own coordinator, plus every State Manager for their state.

	Both are supervisors of the same work; the spec gives them the same button, so
	they get the same feed. Only those who actually connected a calendar are here.
	"""
	users = set()
	coordinator = frappe.db.get_value("User", fellow, "assigned_coordinator")
	if coordinator:
		users.add(coordinator)
	if state:
		users.update(
			frappe.db.get_all(
				"Has Role",
				filters={"role": MANAGER_ROLE, "parenttype": "User"},
				pluck="parent",
			)
		)
	rows = frappe.db.get_all(
		"User Google Calendar Connection",
		filters={"user": ("in", list(users))} if users else {"user": ("in", [""])},
		fields=["name", "user", "google_calendar_id"],
	)
	# A State Manager only supervises their own state.
	return [
		r
		for r in rows
		if r.user == coordinator or frappe.db.get_value("User", r.user, "assigned_state") == state
	]


def _access_token(user):
	settings = _google_settings()
	refresh_token = frappe.utils.password.get_decrypted_password(
		"User Google Calendar Connection", user, "oauth_refresh_token", raise_exception=False
	)
	if not refresh_token:
		return None
	r = requests.post(
		TOKEN_URL,
		data={
			"client_id": settings.client_id,
			"client_secret": settings.get_password("client_secret", raise_exception=False),
			"refresh_token": refresh_token,
			"grant_type": "refresh_token",
		},
		timeout=20,
	)
	return r.json().get("access_token") if r.ok else None


def _event_id(doc):
	"""A deterministic id per record, so the same hearing is one entry however many
	times it is saved. Google accepts a client-supplied id of base32hex characters;
	a hex digest is a subset of those, so no encoding step is needed."""
	return hashlib.sha1(f"{doc.doctype}:{doc.name}".encode()).hexdigest()


def _push_event(connection, doc, subject, date, description):
	token = _access_token(connection.user)
	if not token:
		return
	calendar = connection.google_calendar_id or "primary"
	day = str(date)[:10]
	body = {
		"id": _event_id(doc),
		"summary": subject,
		"description": description,
		"start": {"date": day},
		"end": {"date": day},
	}
	url = EVENTS_URL.format(calendar=calendar)
	headers = {"Authorization": f"Bearer {token}"}
	r = requests.post(url, json=body, headers=headers, timeout=20)
	if r.status_code == 409:
		# Already there under the same id — a rescheduled hearing, so move it.
		requests.put(f"{url}/{body['id']}", json=body, headers=headers, timeout=20).raise_for_status()
	elif not r.ok:
		r.raise_for_status()
