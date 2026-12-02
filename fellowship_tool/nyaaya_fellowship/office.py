"""The desktop screens for State Managers, Coordinators and the central team.

Counts go through get_list (via pwa._count), so each reader sees their own
scope: a State Manager their state, a Coordinator their fellows, the central
team everything. Per-fellow tables start from the fellows the reader looks
after (pwa._team_fellows) and only then read those fellows' records.
"""

import frappe
from frappe import _
from frappe.utils import add_days, get_first_day, get_last_day, getdate, now_datetime, nowdate

from fellowship_tool.nyaaya_fellowship.pwa import (
	INACTIVE_DAYS,
	LAYER_DOCTYPES,
	QUESTION_OPEN,
	_app_role,
	_count,
	_count_pending,
	_hearings_week,
	_pending_validations,
	_team_fellows,
)
from fellowship_tool.nyaaya_fellowship.setup import (
	CENTRAL_ROLE,
	COORDINATOR_ROLE,
	FELLOW_ROLE,
	IT_ROLE,
	MANAGER_ROLE,
	PM_ROLE,
)

NATIONAL = (CENTRAL_ROLE, PM_ROLE, IT_ROLE)
OFFICE = NATIONAL + (MANAGER_ROLE, COORDINATOR_ROLE)
REVIEWERS = (PM_ROLE, CENTRAL_ROLE, IT_ROLE, MANAGER_ROLE)
DATE_FIELD = {
	"LLP Session": "session_date",
	"Client Counselling": "date_of_counselling",
	"Pre Litigation Support": "date_of_request",
	"New Client Onboarding": "date_of_allotment",
}
# "With editor" is not a status of its own: a video in review that the team has
# sent to the editor (sent_to_editor_on is set) until the edited link comes back.
# Feedback to the fellow clears it (video_documentation.py), so a video waiting
# on the fellow is never in the editor's queue.
IN_REVIEW = ("Raw Uploaded", "Revised")
FEEDBACK_VIDEO = "Feedback video"
VIDEO_STAGES = (
	("Raw Uploaded", "Raw uploaded"),
	("Feedback Given", "Feedback given"),
	("Revised", "Revised"),
	("With editor", "With editor"),
	("Final Uploaded", "Edited"),
	("Published", "Published"),
)


def _stage_filters(stage):
	if stage == "With editor":
		return [["status", "in", IN_REVIEW], ["sent_to_editor_on", "is", "set"]]
	if stage in IN_REVIEW:
		return [["status", "=", stage], ["sent_to_editor_on", "is", "not set"]]
	return [["status", "=", stage]]


def _stage(row):
	return "With editor" if row.status in IN_REVIEW and row.sent_to_editor_on else row.status


def _role():
	role = _app_role(frappe.get_roles())
	if role not in OFFICE:
		frappe.throw(_("These screens are for State Managers, Coordinators and the central team."), frappe.PermissionError)
	return role


def _month_stats(month_start):
	return {
		"sessions": _count("LLP Session", [["session_date", ">=", month_start]]),
		"counselling": _count("Client Counselling", [["date_of_counselling", ">=", month_start]]),
		"prelitigation": _count("Pre Litigation Support", [["date_of_request", ">=", month_start]]),
		"cases": _count("New Client Onboarding", []),
		"waiting": _count_pending(),
	}


@frappe.whitelist()
def home():
	role = _role()
	month_start = str(get_first_day(nowdate()))
	out = {"role": role, "national": role in NATIONAL, "month": month_start, "stats": _month_stats(month_start)}
	if role in NATIONAL:
		out["by_state"] = _by_state(month_start)
		out["fellows"] = sum(r["fellows"] for r in out["by_state"])
		out["questions"] = _open_questions(limit=5)
		out["stats"]["questions_open"] = _count("Ask Nyaaya Question", [["status", "in", list(QUESTION_OPEN) + ["Under Review"]]])
		out["videos"] = _videos_by_stage(month_start)
	else:
		out["queue"] = _queue_rows(limit=5)
		out["hearings"] = _hearings_week()
		rows = _fellow_rows(role, month_start)
		out["fellows"] = len(rows)
		out["fellow_rows"] = rows
	return out


# --- Fellows ---------------------------------------------------------------------


@frappe.whitelist()
def fellows(district=None):
	role = _role()
	rows = _fellow_rows(role, str(get_first_day(nowdate())))
	if district:
		rows = [r for r in rows if r["district"] == district]
	return {"fellows": rows, "districts": sorted({r["district"] for r in rows if r["district"]})}


def _fellow_rows(role, month_start):
	fellows = _team_fellows(role if role in (MANAGER_ROLE, COORDINATOR_ROLE) else IT_ROLE)
	if not fellows:
		return []
	names = tuple(f.name for f in fellows)
	per = {f.name: {"sessions": 0, "counselling": 0, "prelitigation": 0, "cases": 0, "videos": 0, "flagged": 0} for f in fellows}
	last = {}
	keys = {"LLP Session": "sessions", "Client Counselling": "counselling", "Pre Litigation Support": "prelitigation", "New Client Onboarding": "cases"}
	for doctype, date_field in DATE_FIELD.items():
		for fellow, n in frappe.db.sql(
			f"select fellow, count(*) from `tab{doctype}` where fellow in %(n)s and `{date_field}` >= %(m)s group by fellow",
			{"n": names, "m": month_start},
		):
			per[fellow][keys[doctype]] = n
		for fellow, n in frappe.db.sql(
			f"select fellow, count(*) from `tab{doctype}` where fellow in %(n)s and validation_status = 'Flagged' group by fellow",
			{"n": names},
		):
			per[fellow]["flagged"] += n
		for fellow, latest in frappe.db.sql(
			f"select fellow, max(creation) from `tab{doctype}` where fellow in %(n)s group by fellow", {"n": names}
		):
			if latest and (fellow not in last or latest > last[fellow]):
				last[fellow] = latest
	for fellow, n in frappe.db.sql(
		"select fellow, count(*) from `tabVideo Documentation` where fellow in %(n)s and status != 'Planned'"
		" and deadline between %(a)s and %(b)s group by fellow",
		{"n": names, "a": month_start, "b": str(get_last_day(month_start))},
	):
		per[fellow]["videos"] = n
	partners = {}
	for fellow, partner in frappe.db.sql(
		"select distinct fellow, partner_organisation from `tabLLP Session`"
		" where fellow in %(n)s and ifnull(partner_organisation, '') != ''",
		{"n": names},
	):
		partners.setdefault(fellow, []).append(partner)

	now = now_datetime()
	rows = []
	for f in fellows:
		latest = last.get(f.name)
		days = (now - latest).days if latest else None
		district = frappe.defaults.get_user_default("district", f.name)
		counts = per[f.name]
		rows.append(
			{
				"user": f.name,
				"full_name": f.full_name or f.name,
				"state": frappe.db.get_value("User", f.name, "assigned_state") or "",
				"district": (frappe.db.get_value("District", district, "district_name") if district else "") or "",
				"partners": partners.get(f.name, [])[:3],
				**counts,
				"records": counts["sessions"] + counts["counselling"] + counts["prelitigation"],
				"last_active": str(latest) if latest else None,
				"days_quiet": days,
				"inactive": days is None or days >= INACTIVE_DAYS,
			}
		)
	rows.sort(key=lambda r: r["full_name"])
	return rows


# --- The queue ------------------------------------------------------------------


@frappe.whitelist()
def queue():
	_role()
	return {"records": _queue_rows(limit=200), "total": _count_pending()}


def _queue_rows(limit):
	rows = _pending_validations(limit=limit)
	for r in rows:
		district = frappe.defaults.get_user_default("district", r.fellow) if r.fellow else None
		r["district"] = (frappe.db.get_value("District", district, "district_name") if district else "") or ""
		r["kind"] = _kind(r.doctype, r.name)
	return rows


def _kind(doctype, name):
	if doctype != "LLP Session":
		return {"Client Counselling": "counselling", "Pre Litigation Support": "prelitigation", "New Client Onboarding": "onboarding"}[doctype]
	kind = frappe.db.get_value("LLP Session", name, "kind_of_engagement") or ""
	return "awareness" if "awareness session" in kind.lower() else "activity"


# --- National picture ----------------------------------------------------------


def _by_state(month_start):
	fellow_users = set(frappe.get_all("Has Role", filters={"role": FELLOW_ROLE, "parenttype": "User"}, pluck="parent"))
	managers = set(frappe.get_all("Has Role", filters={"role": MANAGER_ROLE, "parenttype": "User"}, pluck="parent"))
	users = frappe.get_all("User", filters={"enabled": 1}, fields=["name", "full_name", "assigned_state"])
	rows = []
	for state in frappe.get_all("State", pluck="name", order_by="name asc"):
		fellows = [u for u in users if u.assigned_state == state and u.name in fellow_users]
		in_state = [["state", "=", state]]
		row = {
			"state": state,
			"fellows": len(fellows),
			"sessions": _count("LLP Session", in_state + [["session_date", ">=", month_start]]),
			"counselling": _count("Client Counselling", in_state + [["date_of_counselling", ">=", month_start]]),
			"prelitigation": _count("Pre Litigation Support", in_state + [["date_of_request", ">=", month_start]]),
			"cases": _count("New Client Onboarding", in_state),
			"waiting": sum(
				_count(dt, in_state + [["validation_status", "=", "Pending"]]) for dt in LAYER_DOCTYPES
			),
			"managers": [u.full_name or u.name for u in users if u.assigned_state == state and u.name in managers],
		}
		if row["fellows"] or row["sessions"] or row["cases"]:
			rows.append(row)
	return rows


def _videos_by_stage(month_start):
	month_end = str(get_last_day(month_start))
	return [
		{"status": status, "label": _(label), "count": _count(
			"Video Documentation", _stage_filters(status) + [["deadline", ">=", month_start], ["deadline", "<=", month_end]]
		)}
		for status, label in VIDEO_STAGES
	]


# --- Systemic issues ----------------------------------------------------------


@frappe.whitelist()
def issues(month=None, district=None, search=None):
	_role()
	filters = [["systemic_issues", "is", "set"]]
	if month:
		filters += [["session_date", ">=", f"{month}-01"], ["session_date", "<=", str(get_last_day(f"{month}-01"))]]
	if district:
		filters.append(["district", "=", district])
	if search:
		filters.append(["systemic_issues", "like", f"%{search}%"])
	rows = frappe.get_list(
		"LLP Session",
		filters=filters,
		fields=["name", "session_date", "state", "district", "fellow", "systemic_issues", "venue"],
		order_by="session_date desc",
		limit=300,
	)
	return {
		"issues": [
			{
				"name": r.name,
				"issue": r.systemic_issues,
				"venue": r.venue or "",
				"state": r.state,
				"district": (frappe.db.get_value("District", r.district, "district_name") if r.district else "") or "",
				"district_key": r.district or "",
				"fellow_name": frappe.utils.get_fullname(r.fellow) if r.fellow else "",
				"date": str(r.session_date or ""),
			}
			for r in rows
		]
	}


# --- Reports ----------------------------------------------------------------------

# Targets are Nyaaya's to set: `fellowship_targets` in site config, e.g.
# {"sessions": 150, "attendees": 6000, "counselling": 400, "prelitigation": 60,
#  "cases": 50, "videos": 48}. A measure without one shows its count alone.
MEASURES = (
	("sessions", "Awareness sessions"),
	("attendees", "People reached at sessions"),
	("counselling", "Clients counselled"),
	("prelitigation", "Pre-litigation cases"),
	("cases", "Cases taken to court"),
	("videos", "Videos published"),
)


@frappe.whitelist()
def report(state=None, fellow=None, from_date=None, to_date=None):
	_role()
	from_date = from_date or f"{getdate(nowdate()).year}-01-01"
	to_date = to_date or nowdate()
	where = []
	if state:
		where.append(["state", "=", state])
	if fellow:
		where.append(["fellow", "=", fellow])
	span = lambda f: [[f, ">=", from_date], [f, "<=", to_date]]  # noqa: E731
	attendees = frappe.get_list(
		"LLP Session", filters=where + span("session_date"), fields=["sum(number_of_attendees) as n"]
	)[0].n or 0
	done = {
		"sessions": _count("LLP Session", where + span("session_date")),
		"attendees": int(attendees),
		"counselling": _count("Client Counselling", where + span("date_of_counselling")),
		"prelitigation": _count("Pre Litigation Support", where + span("date_of_request")),
		"cases": _count("New Client Onboarding", where + span("date_of_allotment")),
		"videos": _count("Video Documentation", where + [["status", "=", "Published"]] + span("published_on")),
	}
	targets = frappe.conf.get("fellowship_targets") or {}
	return {
		"from_date": from_date,
		"to_date": to_date,
		"measures": [
			{"key": key, "label": _(label), "done": done[key], "target": targets.get(key)}
			for key, label in MEASURES
		],
		"targets_set": bool(targets),
		"states": frappe.get_all("State", pluck="name", order_by="name asc"),
	}


# --- Ask Nyaaya review -----------------------------------------------------------


def _open_questions(limit=50):
	rows = frappe.get_list(
		"Ask Nyaaya Question",
		filters=[["status", "not in", ("Approved", "Sent to Asker", "Closed")]],
		fields=["name", "question", "status", "due_date", "fellow"],
		order_by="due_date asc",
		limit=limit,
	)
	for r in rows:
		r["fellow_name"] = frappe.utils.get_fullname(r.fellow) if r.fellow else ""
		r["due_date"] = str(r.due_date or "")
	return rows


@frappe.whitelist()
def questions():
	_role()
	rows = frappe.get_list(
		"Ask Nyaaya Question",
		fields=["name", "question", "status", "due_date", "fellow", "source", "tags", "answer_language",
			"answer", "review_comment", "received_on", "asker_name"],
		order_by="modified desc",
		limit=200,
	)
	# The ones waiting on a reviewer first, then by how soon they are due.
	order = {"Under Review": 0, "Needs Revision": 1, "Draft Answer": 2, "Assigned": 3}
	rows.sort(key=lambda r: (order.get(r.status, 9), str(r.due_date or "9999")))
	for r in rows:
		r["fellow_name"] = frappe.utils.get_fullname(r.fellow) if r.fellow else ""
		r["due_date"] = str(r.due_date or "")
		r["received_on"] = str(r.received_on or "")
	return {"questions": rows, "can_review": _app_role(frappe.get_roles()) in REVIEWERS}


@frappe.whitelist(methods=["POST"])
def review_question(name, decision, comment=None):
	"""Approve an answer, or send it back to the fellow with a comment."""
	if _app_role(frappe.get_roles()) not in REVIEWERS:
		frappe.throw(_("Only the programme team can review answers."), frappe.PermissionError)
	if decision not in ("Approved", "Needs Revision"):
		frappe.throw(_("Approve the answer or ask for changes."))
	doc = frappe.get_doc("Ask Nyaaya Question", name)
	doc.check_permission("write")
	if doc.status != "Under Review":
		frappe.throw(_("This answer is not waiting for review."))
	if decision == "Needs Revision" and not (comment or "").strip():
		frappe.throw(_("Say what the fellow should change."))
	doc.status = decision
	doc.review_comment = (comment or "").strip()
	doc.save()
	return {"status": doc.status}


@frappe.whitelist(methods=["POST"])
def add_question(question, fellow, source=None, tags=None, due_date=None):
	"""The team adds a question that came in outside the app and gives it to a fellow."""
	role = _app_role(frappe.get_roles())
	if role not in REVIEWERS:
		frappe.throw(_("Only the programme team and State Managers can add a question."), frappe.PermissionError)
	question = (question or "").strip()
	if not question:
		frappe.throw(_("Write the question."))
	if not frappe.db.get_value("User", {"name": fellow, "enabled": 1}):
		frappe.throw(_("Choose the fellow who will answer it."))
	state = frappe.db.get_value("User", fellow, "assigned_state")
	if role == MANAGER_ROLE and state != frappe.db.get_value("User", frappe.session.user, "assigned_state"):
		frappe.throw(_("A State Manager gives questions to fellows of their own state."), frappe.PermissionError)
	if source and source not in frappe.get_meta("Ask Nyaaya Question").get_field("source").options.split("\n"):
		frappe.throw(_("Choose where the question came from."))
	if due_date and getdate(due_date) < getdate(nowdate()):
		frappe.throw(_("The due date cannot be in the past."))
	doc = frappe.get_doc(
		{
			"doctype": "Ask Nyaaya Question",
			"question": question,
			"fellow": fellow,
			"state": state,
			"source": source or "",
			"tags": (tags or "").strip(),
			"received_on": nowdate(),
			"due_date": due_date or None,
			"assigned_by": frappe.session.user,
			"status": "Assigned",
		}
	).insert(ignore_permissions=True)
	return {"name": doc.name}


# --- Video pipeline ------------------------------------------------------------


@frappe.whitelist()
def video_pipeline(state=None, month=None):
	_role()
	filters = [["status", "!=", "Planned"]]
	if state:
		filters.append(["state", "=", state])
	if month:
		filters += [["deadline", ">=", f"{month}-01"], ["deadline", "<=", str(get_last_day(f"{month}-01"))]]
	rows = frappe.get_list(
		"Video Documentation",
		filters=filters,
		fields=["name", "video_title", "kind", "status", "fellow", "deadline", "modified", "published_on", "sent_to_editor_on"],
		order_by="modified desc",
		limit=300,
	)
	columns = []
	for status, label in VIDEO_STAGES:
		cards = [
			{
				"name": r.name,
				"title": r.video_title,
				"kind": r.kind or "Explainer video",
				"fellow_name": frappe.utils.get_fullname(r.fellow) if r.fellow else "",
				"date": str(r.published_on or getdate(r.modified)),
			}
			for r in rows
			if _stage(r) == status
		]
		columns.append({"status": status, "label": _(label), "cards": cards})
	return {
		"columns": columns,
		"states": frappe.get_all("State", pluck="name", order_by="name asc"),
		"can_send": _app_role(frappe.get_roles()) in REVIEWERS,
	}


@frappe.whitelist(methods=["POST"])
def send_to_editor(name):
	"""The team approves a video in review for editing; it joins the editor's queue."""
	if _role() not in REVIEWERS:
		frappe.throw(_("Only the programme team and State Managers send videos to the editor."), frappe.PermissionError)
	doc = frappe.get_doc("Video Documentation", name)
	doc.check_permission("read")
	if doc.status not in IN_REVIEW:
		frappe.throw(_("Only a video in review can go to the editor."))
	if doc.kind == FEEDBACK_VIDEO:
		frappe.throw(_("A feedback video from participants is kept as it is. It does not go to the editor."))
	if not (doc.raw_video_url or doc.raw_video):
		frappe.throw(_("Add the raw video link before sending it to the editor."))
	# Central Team reads videos but does not edit them in the desk, so this one
	# field is written directly once the checks above have passed.
	frappe.db.set_value("Video Documentation", name, "sent_to_editor_on", now_datetime())
	return {"ok": True}
