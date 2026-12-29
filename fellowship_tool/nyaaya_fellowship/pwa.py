"""REST endpoints for the Vue app at /fellowship.

Everything here goes through frappe.get_list, so the row-level scoping in
permissions.py applies automatically: a Fellow's dashboard counts only their own
records, a State Manager's only their state, and so on. One round trip per
screen — fellows load this on 2G.
"""

import hashlib
import json

import requests

import frappe
from frappe import _
from frappe.utils import add_days, get_first_day, get_last_day, nowdate

from fellowship_tool.nyaaya_fellowship import whatsapp
from fellowship_tool.nyaaya_fellowship.permissions import is_unrestricted
from fellowship_tool.nyaaya_fellowship.setup import (
	CENTRAL_ROLE,
	COORDINATOR_ROLE,
	FELLOW_ROLE,
	FINANCE_ROLE,
	IT_ROLE,
	MANAGER_ROLE,
	PM_ROLE,
	VIDEO_EDITOR_ROLE,
)

LAYER_DOCTYPES = (
	"LLP Session",
	"Client Counselling",
	"New Client Onboarding",
	"Pre Litigation Support",
)

DATE_FIELD = {
	"LLP Session": "session_date",
	"Client Counselling": "date_of_counselling",
	"New Client Onboarding": "date_of_allotment",
	"Pre Litigation Support": "date_of_request",
	"Video Documentation": "deadline",
	"Ask Nyaaya Question": "due_date",
}

# What a record row is called on screen: the person it is about, or for a
# session, where it was held.
TITLE_FIELD = {
	"LLP Session": "venue",
	"Client Counselling": "client_name",
	"New Client Onboarding": "client_name",
	"Pre Litigation Support": "client_name",
	"Video Documentation": "video_title",
	"Ask Nyaaya Question": "question",
}

# Work a fellow owns that is not a client layer: it has no validation queue and no
# client attached, but it does belong in "recent work" and in the record list.
SIDE_DOCTYPES = ("Video Documentation", "Ask Nyaaya Question")

# A video is still the fellow's problem until it is out the door.
VIDEO_OPEN = ("Planned", "Raw Uploaded", "Feedback Given", "Revised")

# A question is the fellow's to move; "Under Review" is the manager's.
QUESTION_OPEN = ("Assigned", "Draft Answer", "Needs Revision")

# Who gets a validation queue at all. The central team is deliberately absent —
# from the 4 September review, they read the data and do not sign it off. IT is
# here because IT can do everything by definition.
VALIDATOR_ROLES_UI = (MANAGER_ROLE, COORDINATOR_ROLE, IT_ROLE)


@frappe.whitelist()
def bootstrap(have=None):
	"""Who am I: the app decides its landing page from `role`.

	The translations are the bulk of this answer, so a phone says which ones it
	`have`s and gets None for `messages` when they are still the same."""
	user = frappe.session.user
	roles = frappe.get_roles(user)
	# English needs none.
	messages = {} if frappe.local.lang == "en" else frappe.translate.get_all_translations(frappe.local.lang)
	version = hashlib.md5(json.dumps(messages, sort_keys=True).encode(), usedforsecurity=False).hexdigest()
	return {
		"user": user,
		"full_name": frappe.utils.get_fullname(user),
		"role": _app_role(roles),
		"roles": roles,
		"state": frappe.db.get_value("User", user, "assigned_state") or "",
		"lang": frappe.local.lang,
		# Asked once, on the home screen.
		"ask_whatsapp": whatsapp.choice(user) == "",
		"messages": None if have == version else messages,
		"version": version,
		# The page may come from the phone's own store, with an old token in it.
		"csrf_token": frappe.sessions.get_csrf_token(),
	}


@frappe.whitelist()
def form_options():
	"""Choice lists for the forms (awareness, onboarding), as Nyaaya keeps them in the desk.

	Only enabled options, and only those offered in the user's state, so a
	state-specific group (Musahar: Bihar) never reaches a fellow elsewhere.
	"""
	state = frappe.db.get_value("User", frappe.session.user, "assigned_state")
	return {
		"kind_of_engagement": _options("Engagement Kind", state),
		"participants_profile": _options("Participant Profile", state),
		"case_type": _options("Case Type", state),
		"video_topic": _options("Video Topic", state),
	}


def _options(doctype, state):
	rows = frappe.get_all(
		doctype,
		filters={"enabled": 1},
		fields=["name", "label"],
		order_by="display_order asc, name asc",
	)
	limited, hidden = {}, {}
	for r in frappe.get_all(
		"Option State", filters={"parenttype": doctype}, fields=["parent", "parentfield", "state"]
	):
		(hidden if r.parentfield == "hidden_in" else limited).setdefault(r.parent, set()).add(r.state)
	return [
		{"value": r.name, "label": _(r.label or r.name)}
		for r in rows
		if (r.name not in limited or state in limited[r.name]) and state not in hidden.get(r.name, ())
	]


@frappe.whitelist()
def dashboard():
	"""Stats, recent work, pending validations and upcoming hearings in one call."""
	role = _app_role(frappe.get_roles())
	today = nowdate()
	month_start = get_first_day(today)

	out = {
		"role": role,
		"stats": {
			"sessions_this_month": _count("LLP Session", [["session_date", ">=", month_start]]),
			"attendees_this_month": _sum_attendees(month_start),
			"cases_open": _count("New Client Onboarding", []),
			# Both sources, same as the calendar — counting only the onboarding column
			# reported zero hearings on a site with 210 monitoring dates in it.
			"hearings_this_week": len(_hearing_rows(today, add_days(today, 7))),
			"counsellings_this_month": _count(
				"Client Counselling", [["date_of_counselling", ">=", month_start]]
			),
			"prelitigation_open": _count("Pre Litigation Support", [["outcome", "=", "Ongoing"]]),
			"prelitigation_this_month": _count(
				"Pre Litigation Support", [["date_of_request", ">=", month_start]]
			),
		},
		"recent": _recent_records(),
		"upcoming_hearings": _upcoming_hearings(),
		"upcoming": _upcoming(),
		"videos_due": _videos_due(),
		"questions_open": _questions_open(role),
		"prelitigation_to_act": _prelitigation_to_act() if role == FELLOW_ROLE else [],
	}
	out["stats"]["videos_this_month"] = _count(
		"Video Documentation", [["deadline", ">=", month_start]]
	)
	out["stats"]["questions_to_answer"] = _count(
		"Ask Nyaaya Question", [["status", "in", QUESTION_OPEN]]
	)
	if role in VALIDATOR_ROLES_UI:
		out["pending_validations"] = _pending_validations()
		out["stats"]["validations_waiting"] = _count_pending()
		out["hearings_week"] = _hearings_week()
		out["team"] = _team(role)
	if role in (CENTRAL_ROLE, MANAGER_ROLE, IT_ROLE):
		out["by_state"] = _sessions_by_state()
	return out


@frappe.whitelist()
def report(name, state=None, month=None, year=None, search=None):
	"""Named reports for the Reports tab. All scoped through get_list.

	`month` ("2026-08") and `year` ("2026") narrow every report to that period —
	asked for on 4 September, and the reason it is one pair of arguments rather
	than four report-specific ones: a period means the same thing to all of them.
	Neither given means everything on record.
	"""
	period = _period(month, year)
	reports = {
		"engagement_by_state": lambda: _report_engagement(period),
		"follow_up_conversion": lambda: _report_follow_up(period),
		"systemic_issues": lambda: _report_systemic_issues(period, state, search),
		"hearing_schedule": lambda: _report_hearings(period),
	}
	if name not in reports:
		frappe.throw(_("Unknown report: {0}").format(name))
	return reports[name]()


def _period(month=None, year=None):
	"""(start, end) for a "YYYY-MM" month or a "YYYY" year, or None for all time.

	A month wins over a year when both arrive — it is the narrower answer, and a
	UI that offers both should not have to remember to clear one.
	"""
	if month:
		return (f"{month}-01", str(get_last_day(f"{month}-01")))
	if year:
		return (f"{year}-01-01", f"{year}-12-31")
	return None


def _within(date_field, period):
	"""The period as `get_list` filters. Empty when no period was asked for."""
	if not period:
		return []
	return [[date_field, ">=", period[0]], [date_field, "<=", period[1]]]


@frappe.whitelist()
def fetch_ecourts_case(cnr):
	"""Pull case details for a CNR. Manual entry stays first-class: the caller
	fills form fields with whatever comes back and leaves everything editable."""
	return ecourts_case(cnr)


def ecourts_case(cnr):
	"""The lookup itself, shared by the form's button and the daily refresh in
	hearings.py. Raises (frappe.throw) with a message a fellow can act on."""
	token = frappe.conf.get("ecourts_api_token")
	if not token:
		frappe.throw(_("eCourts lookup is not configured. Enter the case details manually."))

	try:
		r = requests.get(
			f"https://webapi.ecourtsindia.com/api/partner/case/{cnr}",
			headers={"Authorization": f"Bearer {token}"},
			timeout=20,
		)
	except requests.RequestException:
		frappe.throw(_("Court lookup is not working right now. Type the case details yourself."))

	# The API distinguishes "no such case" from every other failure, and so must
	# the message: telling a fellow the network is down when they mistyped a digit
	# sends them looking in the wrong place.
	if r.status_code == 404:
		frappe.throw(_("No case found for CNR {0}. Check the number, or enter the case manually.").format(cnr))
	if not r.ok:
		# 401 and 402 are ours to fix (the key, the plan): say so in the log, not to the fellow.
		frappe.logger("ecourts").error(f"eCourts lookup failed: HTTP {r.status_code}")
		frappe.throw(_("Court lookup is not working right now. Type the case details yourself."))
	return map_ecourts_case(r.json())


def map_ecourts_case(payload):
	"""Response payload → the DocType's court fields.

	Shape confirmed against the live partner API, not guessed: the case sits at
	`data.courtCaseData`, names are camelCase, parties are lists, and coded values
	(court, case type, status) carry their display text in `data.descriptions.
	enumLookup` keyed by the code. The API returns a great deal more — hearing
	history, orders, advocates, judgments — that this DocType has no fields for.
	"""
	data = payload.get("data") or {}
	case = data.get("courtCaseData")
	if not case:
		# Better to say we didn't understand than to hand back seven blank fields
		# and let the fellow think the case doesn't exist.
		frappe.throw(_("eCourts replied in an unexpected format. Enter the case details manually."))

	lookup = (data.get("descriptions") or {}).get("enumLookup") or {}
	# `courtCode` in the lookup is keyed by the CNR's court code ("KACD22"), which
	# is `cnrCourtCode` — `case["courtCode"]` is a different, numeric field.
	full_court_name = (lookup.get("courtCode") or {}).get(case.get("cnrCourtCode") or "")
	entity = data.get("entityInfo") or {}

	return {
		"court_name": full_court_name or case.get("courtName") or "",
		# registrationNumber is the number the court and the client use ("179/2026");
		# caseNumber is the API's internal long form.
		"case_number": case.get("registrationNumber") or case.get("filingNumber") or case.get("caseNumber") or "",
		"date_of_filing": _as_date(case.get("filingDate")),
		# `purpose` is the specific stage the case is listed for ("EVIDENCE",
		# "ORDERS"); caseStatus is the coarser Pending/Disposed.
		"case_stage": case.get("purpose") or _labelled(lookup, "caseStatus", case.get("caseStatus")),
		"next_hearing_date": _as_date(case.get("nextHearingDate") or entity.get("nextDateOfHearing")),
		"petitioner": _join(case.get("petitioners")),
		"respondent": _join(case.get("respondents")),
	}


def _labelled(lookup, field, code):
	"""Display text for a coded value, falling back to the code itself."""
	if not code:
		return ""
	return (lookup.get(field) or {}).get(code) or code


def _join(parties):
	"""Parties come back as lists; the DocType holds one Data field per side."""
	if not parties:
		return ""
	return ", ".join(p for p in parties if p)


def _as_date(value):
	"""Both plain dates and ISO timestamps appear; the fields are Date."""
	return str(value)[:10] if value else ""


def _app_role(roles):
	# Highest app role wins when a user carries several.
	for role in (IT_ROLE, PM_ROLE, CENTRAL_ROLE, MANAGER_ROLE, COORDINATOR_ROLE,
		VIDEO_EDITOR_ROLE, FINANCE_ROLE, FELLOW_ROLE):
		if role in roles:
			return role
	if "System Manager" in roles:
		return IT_ROLE
	return FELLOW_ROLE


def _count(doctype, filters):
	return frappe.get_list(doctype, filters=filters, fields=["count(name) as n"])[0].n or 0


def _sum_attendees(month_start):
	rows = frappe.get_list(
		"LLP Session",
		filters=[["session_date", ">=", month_start]],
		fields=["sum(number_of_attendees) as total"],
	)
	return rows[0].total or 0


def _recent_records(limit=8):
	rows = []
	for doctype in LAYER_DOCTYPES + SIDE_DOCTYPES:
		date_field = DATE_FIELD[doctype]
		# Ask Nyaaya questions carry their own status instead of a validation queue.
		fields = ["name", f"`{date_field}` as date", f"`{TITLE_FIELD[doctype]}` as title", "fellow", "state"]
		if doctype != "Ask Nyaaya Question":
			fields.append("validation_status")
		if doctype == "Pre Litigation Support":
			fields.append("approval_status")
		# Panel discussions and stakeholder meetings are sessions too; the app labels
		# them "Additional activity" by their kind.
		if doctype == "LLP Session":
			fields.append("kind_of_engagement")
		for r in frappe.get_list(
			doctype,
			fields=fields,
			order_by="modified desc",
			limit=limit,
		):
			r["doctype"] = doctype
			rows.append(r)
	rows.sort(key=lambda r: str(r.get("date") or ""), reverse=True)
	return rows[:limit]


def _videos_due(limit=10):
	"""Videos still owed, soonest deadline first — the fellow's monthly quota of 4."""
	return frappe.get_list(
		"Video Documentation",
		filters=[["status", "in", VIDEO_OPEN]],
		fields=["name", "video_title", "topic", "deadline", "status", "fellow"],
		order_by="deadline asc",
		limit=limit,
	)


def _questions_open(role, limit=10):
	"""A fellow sees what they owe an answer on; a reviewer sees what awaits review."""
	statuses = ["Under Review"] if role in (PM_ROLE, CENTRAL_ROLE, IT_ROLE) else list(QUESTION_OPEN)
	return frappe.get_list(
		"Ask Nyaaya Question",
		filters=[["status", "in", statuses]],
		fields=["name", "question", "status", "due_date", "tags", "fellow"],
		order_by="due_date asc",
		limit=limit,
	)


# Far enough ahead to cover an adjourned case; a hearing list is useless if it
# stops at the end of the week.
HEARING_HORIZON_DAYS = 180


def _upcoming_hearings(limit=20):
	"""The hearings cards on every dashboard. Same two sources as the calendar."""
	rows = _hearing_rows(nowdate(), add_days(nowdate(), HEARING_HORIZON_DAYS), limit=limit)
	return [
		{
			"name": r["name"],
			"fellow": r["fellow"],
			"state": r["state"],
			"district": r["district"],
			"court_name": r["court"] or r["case_title"],
			"case_number": r["case_number"],
			"next_hearing_date": r["date"],
			"case_stage": r["stage"],
		}
		for r in rows[:limit]
	]


def _prelitigation_to_act(limit=20):
	"""Approved requests the fellow has not yet said what they did about."""
	return frappe.get_list(
		"Pre Litigation Support",
		filters=[["approval_status", "=", "Approved"], ["action_taken", "is", "not set"]],
		fields=["name", "client_name", "support_requested", "date_of_request", "approval_decided_on"],
		order_by="approval_decided_on asc",
		limit=limit,
	)


def waiting_filters(doctype):
	"""Records with something to check: a request once its action is in, a session once held."""
	filters = [["validation_status", "=", "Pending"]]
	if doctype == "Pre Litigation Support":
		filters.append(["action_taken", "is", "set"])
	if doctype == "LLP Session":
		filters.append(["status", "!=", "Planned"])
	return filters


def _to_check(doctype):
	"""The waiting records this person is the one to check: the Central Team's are
	those State Managers filed themselves, everyone else's are the fellows'."""
	filters = waiting_filters(doctype)
	if is_unrestricted(frappe.session.user):
		return filters
	managers = frappe.get_all("Has Role", filters={"role": MANAGER_ROLE, "parenttype": "User"}, pluck="parent")
	central = CENTRAL_ROLE in frappe.get_roles()
	return [*filters, ["fellow", "in" if central else "not in", managers or ["-"]]]


def _pending_validations(limit=20):
	rows = []
	for doctype in LAYER_DOCTYPES:
		filters = _to_check(doctype)
		for r in frappe.get_list(
			doctype,
			filters=filters,
			fields=[
				"name", "fellow", "state", f"`{DATE_FIELD[doctype]}` as date",
				f"`{TITLE_FIELD[doctype]}` as title", "creation", "modified",
			],
			# Oldest first: the queue is a backlog, and the record that has waited
			# longest is the one somebody is still waiting on.
			order_by=f"`{DATE_FIELD[doctype]}` asc",
			limit=limit,
		):
			r["doctype"] = doctype
			r["fellow_name"] = frappe.utils.get_fullname(r.fellow) if r.fellow else ""
			# Waiting since it was filed, or since it was last resubmitted.
			r["waiting_since"] = str(r.modified)
			r["creation"] = str(r.creation)
			r["modified"] = str(r.modified)
			rows.append(r)
	rows.sort(key=lambda r: str(r.get("date") or ""))
	return rows[:limit]


def _count_pending(anyone=False):
	"""How many records wait for this person's check — the true number, not the
	queue's page. `anyone`: all that wait, whoever checks them."""
	return sum(_count(d, waiting_filters(d) if anyone else _to_check(d)) for d in LAYER_DOCTYPES)


def _hearings_week():
	"""Hearings in the next seven days, with whose case each one is."""
	today = nowdate()
	rows = _hearing_rows(today, add_days(today, 7), limit=50)
	for r in rows:
		r["fellow_name"] = frappe.utils.get_fullname(r["fellow"]) if r.get("fellow") else ""
	return rows


# A fellow with nothing new for this long is someone the manager should call.
INACTIVE_DAYS = 10


def _team(role):
	"""The fellows this manager looks after, and which of them have gone quiet."""
	fellows = _team_fellows(role)
	if not fellows:
		return {"fellows": 0, "inactive": []}
	names = tuple(f.name for f in fellows)
	last = {}
	for doctype in LAYER_DOCTYPES:
		for fellow, latest in frappe.db.sql(
			f"select `fellow`, max(`creation`) from `tab{doctype}` where `fellow` in %(names)s group by `fellow`",
			{"names": names},
		):
			if latest and (fellow not in last or latest > last[fellow]):
				last[fellow] = latest
	now = frappe.utils.now_datetime()
	inactive = []
	for f in fellows:
		latest = last.get(f.name)
		days = (now - latest).days if latest else None
		if days is None or days >= INACTIVE_DAYS:
			inactive.append(
				{
					"user": f.name,
					"full_name": f.full_name or f.name,
					"mobile_no": f.mobile_no or "",
					"days": days,
				}
			)
	# Never filed anything first, then the longest quiet.
	inactive.sort(key=lambda r: -1 if r["days"] is None else r["days"], reverse=True)
	inactive.sort(key=lambda r: r["days"] is not None)
	return {"fellows": len(fellows), "inactive": inactive[:20]}


def _team_fellows(role):
	user = frappe.session.user
	filters = {"enabled": 1}
	if role == MANAGER_ROLE:
		filters["assigned_state"] = frappe.db.get_value("User", user, "assigned_state") or "-"
	elif role == COORDINATOR_ROLE:
		filters["assigned_coordinator"] = user
	elif role != IT_ROLE:
		return []
	fellow_users = set(
		frappe.get_all("Has Role", filters={"role": FELLOW_ROLE, "parenttype": "User"}, pluck="parent")
	)
	users = frappe.get_all("User", filters=filters, fields=["name", "full_name", "mobile_no"])
	return [u for u in users if u.name in fellow_users]


def _sessions_by_state(period=None):
	return frappe.get_list(
		"LLP Session",
		filters=_within("session_date", period) or None,
		fields=["state", "count(name) as sessions", "sum(number_of_attendees) as attendees"],
		group_by="state",
		order_by="sessions desc",
	)


def _report_engagement(period=None):
	return {
		"columns": ["State", "Sessions", "Attendees", "Counsellings", "Cases"],
		"rows": [
			[
				s.state,
				s.sessions,
				s.attendees or 0,
				_count("Client Counselling", [["state", "=", s.state]] + _within("date_of_counselling", period)),
				_count("New Client Onboarding", [["state", "=", s.state]] + _within("date_of_allotment", period)),
			]
			for s in _sessions_by_state(period)
		],
	}


def _report_follow_up(period=None):
	"""How much awareness work converts into counselling and cases, per state."""
	rows = []
	for s in _sessions_by_state(period):
		flagged = _count(
			"LLP Session",
			[["state", "=", s.state], ["follow_up_required", "=", "Yes"]] + _within("session_date", period),
		)
		rows.append(
			[
				s.state,
				s.sessions,
				flagged,
				_count("Client Counselling", [["state", "=", s.state]] + _within("date_of_counselling", period)),
				_count("New Client Onboarding", [["state", "=", s.state]] + _within("date_of_allotment", period)),
			]
		)
	return {"columns": ["State", "Sessions", "Follow-up flagged", "Counsellings", "Cases"], "rows": rows}


def _report_systemic_issues(period=None, state=None, search=None):
	"""The systemic-issues log, filterable by state, period and free text.

	There is no *category* filter, and this deliberately does not invent one: the
	issue is a free-text paragraph a fellow wrote, and no taxonomy for it exists in
	the architecture. `search` is the honest stand-in until Nyaaya gives us one.
	"""
	filters = [["systemic_issues", "!=", ""]] + _within("session_date", period)
	if state:
		filters.append(["state", "=", state])
	if search:
		filters.append(["systemic_issues", "like", f"%{search}%"])
	rows = frappe.get_list(
		"LLP Session",
		filters=filters,
		fields=["name", "session_date", "state", "district", "fellow", "systemic_issues"],
		order_by="session_date desc",
		limit=200,
	)
	return {
		"columns": ["Session", "Date", "State", "District", "Fellow", "Systemic issue"],
		"rows": [
			[r.name, str(r.session_date), r.state, r.district or "", r.fellow, r.systemic_issues]
			for r in rows
		],
	}


def _report_hearings(period=None):
	"""Hearings in the chosen period; with no period, everything still ahead."""
	if period:
		rows = _hearing_rows(period[0], period[1], limit=100)
		rows = [
			{
				"name": r["name"],
				"fellow": r["fellow"],
				"state": r["state"],
				"court_name": r["court"] or r["case_title"],
				"case_number": r["case_number"],
				"next_hearing_date": r["date"],
			}
			for r in rows
		]
	else:
		rows = _upcoming_hearings(limit=100)
	return {
		"columns": ["Case", "Hearing date", "Court", "Case number", "Fellow", "State"],
		"rows": [
			[r["name"], r["next_hearing_date"], r["court_name"], r["case_number"], r["fellow"], r["state"]]
			for r in rows
		],
	}


# --- Validation comment thread ---------------------------------------------


@frappe.whitelist()
def add_comment(parent_doctype, parent_name, comment_text, parent_comment=None):
	"""Post a comment on a record. The DocType's own validate() checks that the
	caller may see the record — commenting is a permission on the parent."""
	comment = frappe.get_doc(
		{
			"doctype": "Record Comment",
			"parent_doctype": parent_doctype,
			"parent_name": parent_name,
			"comment_text": comment_text,
			"parent_comment": parent_comment or None,
			"author": frappe.session.user,
			"posted_at": frappe.utils.now_datetime(),
			# The author has read their own comment; the other side has not.
			"read_by_fellow": 1 if FELLOW_ROLE in frappe.get_roles() else 0,
			"read_by_coordinator": 1 if _is_reviewer() else 0,
		}
	)
	comment.insert()
	return _comment_row(comment.as_dict())


@frappe.whitelist()
def get_comments(parent_doctype, parent_name):
	"""The thread on one record, oldest first, and marks it read for this reader.

	Opening the record is what "read" means, so the receipt is stamped here rather
	than in a separate call the PWA could forget to make.
	"""
	frappe.has_permission(parent_doctype, doc=parent_name, throw=True)
	rows = frappe.get_all(
		"Record Comment",
		filters={"parent_doctype": parent_doctype, "parent_name": parent_name},
		fields=[
			"name", "author", "comment_text", "posted_at", "parent_comment",
			"read_by_fellow", "read_by_coordinator",
		],
		order_by="posted_at asc",
		limit=200,
	)
	_mark_read(rows)
	return [_comment_row(r) for r in rows]


def _comment_row(row):
	row = dict(row)
	row["author_name"] = frappe.utils.get_fullname(row.get("author"))
	return {k: row.get(k) for k in (
		"name", "author", "author_name", "comment_text", "posted_at", "parent_comment",
		"read_by_fellow", "read_by_coordinator",
	)}


def _mark_read(rows):
	"""Stamp the receipt for whichever side is reading. Comments the reader wrote
	themselves are already marked, so this only ever touches the other side's."""
	field = "read_by_fellow" if FELLOW_ROLE in frappe.get_roles() else (
		"read_by_coordinator" if _is_reviewer() else None
	)
	if not field:
		return
	unread = [r["name"] for r in rows if not r.get(field)]
	if not unread:
		return
	frappe.db.set_value("Record Comment", {"name": ("in", unread)}, field, 1, update_modified=False)
	for r in rows:
		r[field] = 1


def _is_reviewer():
	"""Everyone above a fellow reads the same receipt — one flag, not one per role."""
	return bool({COORDINATOR_ROLE, MANAGER_ROLE, CENTRAL_ROLE, PM_ROLE, IT_ROLE} & set(frappe.get_roles()))


@frappe.whitelist()
def unread_comments(parent_doctype=None):
	"""Unread comment counts per record, for the badge on a list row.

	The receipt a reader owns depends on their role — a fellow's unread is the
	coordinator's already-read — so the filter is chosen here, not by the caller.
	Scoping comes from Record Comment's own permission query: a fellow is counting
	comments on their own records because those are the only ones they can see.
	"""
	field = "read_by_fellow" if FELLOW_ROLE in frappe.get_roles() else (
		"read_by_coordinator" if _is_reviewer() else None
	)
	if not field:
		return []
	filters = {field: 0, "author": ("!=", frappe.session.user)}
	if parent_doctype:
		filters["parent_doctype"] = parent_doctype
	return frappe.get_list(
		"Record Comment",
		filters=filters,
		fields=["parent_doctype", "parent_name", "count(name) as unread"],
		group_by="parent_doctype, parent_name",
		limit=500,
	)


# --- Planning and the calendar ---------------------------------------------

# What a fellow needs to see before it happens, and where each one comes from.
# Colour and label live in the PWA; the shape is the same for all three so the
# calendar and the home screen read one list.
UPCOMING_WINDOW_DAYS = 7


def _by(fellow):
	return [["fellow", "=", fellow]] if fellow else []


def _session_rows(start, end, limit=200, fellow=None):
	"""Sessions falling in a date range, from either date they can carry.

	`scheduled_date` is the planned one and `session_date` the day it was held, and
	a session in the future is upcoming whichever field holds the date — a fellow
	who put next Tuesday in `session_date` and left the status alone still has a
	session next Tuesday. Filtering on `status = "Planned"` and `scheduled_date`
	alone showed nothing at all: `scheduled_date` is a new field, so it is empty on
	all 197 existing sessions.
	"""
	rows = {}
	for date_field, upper in (("scheduled_date", f"{end} 23:59:59"), ("session_date", end)):
		for r in frappe.get_list(
			"LLP Session",
			filters=[[date_field, ">=", start], [date_field, "<=", upper], *_by(fellow)],
			fields=["name", "fellow", "state", "topic", "venue", "status", f"`{date_field}` as date"],
			order_by=f"`{date_field}` asc",
			limit=limit,
		):
			# scheduled_date wins where both exist: it is the one the fellow set on
			# purpose, and the loop visits it first.
			rows.setdefault(r.name, r)
	return sorted(rows.values(), key=lambda r: str(r.date))


def _planned_sessions(start, end, fellow=None):
	return [
		{
			"kind": "session",
			"doctype": "LLP Session",
			"name": r.name,
			"date": str(r.date)[:10],
			"time": _time_of(r.date),
			"title": r.topic or r.name,
			"detail": r.venue or "",
			"fellow": r.fellow,
		}
		for r in _session_rows(start, end, fellow=fellow)
	]


def _time_of(value):
	""""11:00" for a planned session's scheduled time; nothing for a bare date or midnight,
	which is what the app stores when the fellow chose only a day."""
	text = str(value or "")
	return text[11:16] if len(text) > 10 and text[11:16] != "00:00" else ""


def _hearing_rows(start, end, limit=200):
	"""Next hearing dates, from both places a fellow puts one.

	The **case-monitoring form** is where the date is actually kept current: Case
	Status Update carries a `next_date` on 210 of its 211 rows, against a
	`next_hearing_date` on **1 of 103** New Client Onboarding records. Onboarding's
	own field is the date typed when the case was first taken on and then never
	touched again, so it is the fallback here, not the source. Reading only that
	one is why the calendar, the hearings cards and the hearing report were all
	empty.

	One row per case: a case with a monitoring update does not also appear under
	the stale date on its onboarding record.
	"""
	# One row per case, keyed by what the row opens. Two monitoring updates on the
	# same case must not become two hearings; the earliest future date is the next
	# one, so the first row through wins (both queries are ordered by date).
	rows = {}
	covered = set()
	for r in frappe.get_list(
		"Case Status Update",
		filters=[["next_date", ">=", start], ["next_date", "<=", end]],
		fields=[
			"name", "fellow", "state", "district", "onboarding", "forum",
			"case_number", "case_title", "next_date",
		],
		order_by="next_date asc",
		limit=limit,
	):
		if r.onboarding:
			# A colleague may have filed the update; the hearing belongs to the case's fellow.
			owner = frappe.db.get_value("New Client Onboarding", r.onboarding, "fellow")
			if owner != r.fellow and not frappe.has_permission("New Client Onboarding", doc=r.onboarding):
				continue
			r.fellow = owner
			covered.add(r.onboarding)
		# Open the case itself where the update names one; the update is only a note
		# about a case, and the case is what the fellow needs in court.
		key = ("New Client Onboarding", r.onboarding) if r.onboarding else ("Case Status Update", r.name)
		rows.setdefault(
			key,
			{
				"doctype": key[0],
				"name": key[1],
				"date": str(r.next_date),
				"fellow": r.fellow,
				"state": r.state,
				"district": r.district or "",
				"court": r.forum or "",
				"client_name": "",
				"case_number": r.case_number or "",
				"case_title": r.case_title or "",
				"stage": "",
			},
		)

	for r in frappe.get_list(
		"New Client Onboarding",
		filters=[["next_hearing_date", ">=", start], ["next_hearing_date", "<=", end]],
		fields=[
			"name", "fellow", "state", "district_block_location as district",
			"client_name", "court_name", "case_number", "case_stage", "next_hearing_date",
		],
		order_by="next_hearing_date asc",
		limit=limit,
	):
		if r.name in covered:
			continue
		rows.setdefault(
			("New Client Onboarding", r.name),
			{
				"doctype": "New Client Onboarding",
				"name": r.name,
				"date": str(r.next_hearing_date),
				"fellow": r.fellow,
				"state": r.state,
				"district": r.district or "",
				"court": r.court_name or "",
				"client_name": r.client_name or "",
				"case_number": r.case_number or "",
				"case_title": "",
				"stage": r.case_stage or "",
			},
		)
	return sorted(rows.values(), key=lambda r: r["date"])


def _hearing_events(start, end, fellow=None):
	return [
		{
			"kind": "hearing",
			"doctype": r["doctype"],
			"name": r["name"],
			"date": r["date"],
			"title": r["court"] or r["case_title"] or r["client_name"] or r["name"],
			"detail": r["case_number"],
			"fellow": r["fellow"],
		}
		# Whose hearing it is comes from the case, so one fellow's are picked out here.
		for r in _hearing_rows(start, end, limit=0 if fellow else 200)
		if not fellow or r["fellow"] == fellow
	]


# Counselling and pre-litigation both carry a `follow_up_date`, and both mean the
# same thing by it: come back to this person on that day.
FOLLOW_UP_DOCTYPES = ("Client Counselling", "Pre Litigation Support")


def _follow_ups(start, end, fellow=None):
	events = []
	for doctype in FOLLOW_UP_DOCTYPES:
		for r in frappe.get_list(
			doctype,
			filters=[["follow_up_date", ">=", start], ["follow_up_date", "<=", end], *_by(fellow)],
			fields=["name", "fellow", "client", "follow_up_date"],
			order_by="follow_up_date asc",
			limit=200,
		):
			events.append(
				{
					"kind": "follow_up",
					"doctype": doctype,
					"name": r.name,
					"date": str(r.follow_up_date),
					"title": _client_name(r.client) or r.name,
					"detail": _(doctype),
					"fellow": r.fellow,
				}
			)
	return events


def _client_name(client):
	return frappe.db.get_value("Client", client, "client_name") if client else None


# Everything else a fellow's day can hold, one row per DocType: the kind (which
# is what the calendar colours by), the date column, and the two fields that make
# the row readable. Hearings, sessions and follow-ups are not here — each of those
# reads from more than one column, so each has its own function above.
CALENDAR_SOURCES = (
	("counselling", "Client Counselling", "date_of_counselling", "client", "venue_location"),
	("prelitigation", "Pre Litigation Support", "date_of_request", "client", "support_requested"),
	("onboarding", "New Client Onboarding", "date_of_allotment", "client", "court_name"),
	("video", "Video Documentation", "deadline", "video_title", "status"),
	("question", "Ask Nyaaya Question", "due_date", "question", "status"),
)


def _dated_records(start, end, fellow=None):
	"""The plain one-date-per-record work: counselling, pre-litigation, new cases, and the
	deadlines a fellow owes on videos and questions."""
	events = []
	for kind, doctype, date_field, title_field, detail_field in CALENDAR_SOURCES:
		for r in frappe.get_list(
			doctype,
			filters=[[date_field, ">=", start], [date_field, "<=", end], *_by(fellow)],
			fields=["name", "fellow", f"`{date_field}` as date", f"`{title_field}` as title",
				f"`{detail_field}` as detail"],
			order_by=f"`{date_field}` asc",
			limit=200,
		):
			title = r.title
			if title_field == "client":
				title = _client_name(r.title)
			events.append(
				{
					"kind": kind,
					"doctype": doctype,
					"name": r.name,
					"date": str(r.date),
					"title": (title or r.name)[:120],
					"detail": (r.detail or "")[:80],
					"fellow": r.fellow,
				}
			)
	return events


@frappe.whitelist()
def calendar(from_date, to_date, fellow=None):
	"""Every dated thing in a range, for the calendar screen: everyone's the reader
	may see, or one `fellow`'s.

	Not only hearings: an awareness session, a counselling, a pre-litigation
	request, a follow-up due, a video deadline and a question deadline are all
	things a fellow has to turn up for, and the calendar is where a fellow looks
	to find out what a day holds. `kind` is what the screen colours by.

	Scoping is the usual row-level scoping — a fellow gets their own month, a
	coordinator their fellows', a manager their state — because every source goes
	through `frappe.get_list`.
	"""
	events = (
		_planned_sessions(from_date, to_date, fellow)
		+ _hearing_events(from_date, to_date, fellow)
		+ _follow_ups(from_date, to_date, fellow)
		+ _dated_records(from_date, to_date, fellow)
	)
	people = {
		u.name: u
		for u in frappe.get_all(
			"User", filters={"name": ["in", list({e["fellow"] for e in events if e["fellow"]}) or ["-"]]},
			fields=["name", "full_name", "assigned_state"],
		)
	}
	for e in events:
		who = people.get(e["fellow"]) or {}
		e["fellow_name"], e["state"] = who.get("full_name") or "", who.get("assigned_state") or ""
	events.sort(key=lambda e: (e["date"], e["fellow_name"]))
	return events


def _upcoming(days=UPCOMING_WINDOW_DAYS):
	today = nowdate()
	end = add_days(today, days)
	events = _planned_sessions(today, end) + _hearing_events(today, end) + _follow_ups(today, end)
	events.sort(key=lambda e: e["date"])
	return events


# --- Alerts -----------------------------------------------------------------


def _waiting_applications():
	from fellowship_tool.nyaaya_fellowship.applications import waiting_count

	return waiting_count()


@frappe.whitelist()
def alerts():
	"""Everything asking for this user's attention, in one call.

	Three sources, one badge: comments nobody on this side has read, records this
	user is the one who has to validate, and a hearing that is tomorrow. Scoping is
	the usual row-level scoping, so a fellow's list is about their own work.
	"""
	from fellowship_tool.nyaaya_fellowship import case_updates, finance

	role = _app_role(frappe.get_roles())
	comments = _unread_comment_alerts()
	validations = _pending_validations(limit=50) if role in (*VALIDATOR_ROLES_UI, CENTRAL_ROLE) else []
	today = nowdate()
	hearings = _hearing_events(today, add_days(today, 1))
	approvals = _approval_decisions() if role == FELLOW_ROLE else []
	validated = _recently_validated() if role == FELLOW_ROLE else []
	flagged = _flagged_records() if role == FELLOW_ROLE else []
	questions = _questions_waiting() if role == FELLOW_ROLE else []
	money = finance.waiting()
	overdue = case_updates.overdue()
	return {
		# Cases whose hearing passed with no update: the fellow's to file, the office's to see.
		"overdue": overdue[:20],
		"overdue_total": len(overdue),
		# Ask Nyaaya questions waiting on the fellow: new, or sent back with changes.
		"questions": questions,
		# Sent back for fixing: the fellow's job, so it counts in the badge.
		"flagged": flagged,
		"comments": comments,
		"validations": validations,
		# New partner names waiting for a manager's decision: shown on the desktop sidebar only.
		"partners": _count("Partner Organisation", [["approval", "=", "Pending"]]) if role in (MANAGER_ROLE, IT_ROLE) else 0,
		# People asking to join as fellows in this manager's state: sidebar badge and home banner.
		"applications": _waiting_applications() if role == MANAGER_ROLE else 0,
		"hearings": hearings,
		"approvals": approvals,
		# News, not a task: shown in the list but never counted in the badge.
		"validated": validated,
		# What the tab badge shows. Hearings are not counted: a hearing tomorrow is
		# not something you clear, and a badge that never goes to zero stops meaning
		# anything.
		"count": len(comments) + len(validations) + len(approvals) + len(flagged) + len(questions)
		+ (len(overdue) if role == FELLOW_ROLE else 0)
		+ sum(money.values()),
		"finance": money,
	}


def _questions_waiting(limit=20):
	rows = frappe.get_list(
		"Ask Nyaaya Question",
		filters=[["fellow", "=", frappe.session.user], ["status", "in", ("Assigned", "Needs Revision")]],
		fields=["name", "question", "status", "due_date", "assigned_by", "reviewer", "modified"],
		order_by="modified desc",
		limit=limit,
	)
	for r in rows:
		who = r.reviewer if r.status == "Needs Revision" else r.assigned_by
		r["by_name"] = frappe.utils.get_fullname(who) if who else ""
		r["due_date"] = str(r.due_date or "")
		r["modified"] = str(r.modified)
	return rows


def _flagged_records(limit=20):
	"""The fellow's records sent back with fields to fix, newest first."""
	rows = []
	for doctype in LAYER_DOCTYPES:
		for r in frappe.get_list(
			doctype,
			filters=[["validation_status", "=", "Flagged"]],
			fields=["name", f"`{TITLE_FIELD[doctype]}` as title", "modified"],
			order_by="modified desc",
			limit=limit,
		):
			flags = frappe.get_all(
				"Record Flag",
				filters={"parent_doctype": doctype, "parent_name": r.name, "resolved": 0},
				fields=["flagged_by", "flagged_on"],
				order_by="flagged_on desc",
			)
			rows.append(
				{
					"doctype": doctype,
					"name": r.name,
					"title": r.title or r.name,
					"fields": len(flags),
					"flagged_by_name": frappe.utils.get_fullname(flags[0].flagged_by) if flags and flags[0].flagged_by else "",
					"flagged_on": str(flags[0].flagged_on if flags else r.modified),
				}
			)
	rows.sort(key=lambda r: r["flagged_on"], reverse=True)
	return rows[:limit]


VALIDATED_WINDOW_DAYS = 14


def _recently_validated(limit=20):
	"""The fellow's records a manager signed off in the last two weeks."""
	since = add_days(nowdate(), -VALIDATED_WINDOW_DAYS)
	rows = []
	for doctype in LAYER_DOCTYPES:
		for r in frappe.get_list(
			doctype,
			filters=[["validation_status", "=", "Validated"], ["validated_on", ">=", since]],
			fields=["name", f"`{TITLE_FIELD[doctype]}` as title", "validated_by", "validated_on"],
			order_by="validated_on desc",
			limit=limit,
		):
			rows.append(
				{
					"doctype": doctype,
					"name": r.name,
					"title": r.title or r.name,
					"validated_by_name": frappe.utils.get_fullname(r.validated_by) if r.validated_by else "",
					"validated_on": str(r.validated_on),
				}
			)
	rows.sort(key=lambda r: r["validated_on"], reverse=True)
	return rows[:limit]


def _approval_decisions(limit=20):
	"""Pre-litigation requests a manager has approved or rejected that the fellow
	has not seen yet. Row-level scoping keeps it to the fellow's own requests."""
	rows = frappe.get_list(
		"Pre Litigation Support",
		filters={"approval_status": ("in", ("Approved", "Rejected")), "approval_seen": 0},
		fields=["name", "client_name", "support_requested", "approval_status", "approval_decided_by", "approval_decided_on"],
		order_by="approval_decided_on desc",
		limit=limit,
	)
	for r in rows:
		r["decided_by_name"] = frappe.utils.get_fullname(r.approval_decided_by) if r.approval_decided_by else ""
	return rows


@frappe.whitelist()
def mark_approval_seen(name):
	"""The fellow has read the decision on their request; it leaves their alerts."""
	doc = frappe.get_doc("Pre Litigation Support", name)
	if doc.fellow != frappe.session.user:
		frappe.throw(_("Only the fellow who made the request can mark it as seen."), frappe.PermissionError)
	# A flag, not an edit: skip the save hooks and leave `modified` alone.
	frappe.db.set_value("Pre Litigation Support", name, "approval_seen", 1, update_modified=False)


def _unread_comment_alerts(limit=50):
	field = "read_by_fellow" if FELLOW_ROLE in frappe.get_roles() else (
		"read_by_coordinator" if _is_reviewer() else None
	)
	if not field:
		return []
	rows = frappe.get_list(
		"Record Comment",
		filters={field: 0, "author": ("!=", frappe.session.user)},
		fields=["name", "parent_doctype", "parent_name", "author", "comment_text", "posted_at"],
		order_by="posted_at desc",
		limit=limit,
	)
	for r in rows:
		r["author_name"] = frappe.utils.get_fullname(r.author)
	return rows
