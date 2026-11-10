"""The app's My account screen: who the user is, and their language.

Name, number, role, place and enrolment are set by a manager in the desk, so
they are read-only here; the only thing a user changes for themselves is the
language the app speaks.
"""

import frappe
from frappe import _

from fellowship_tool.nyaaya_fellowship.pwa import _app_role
from fellowship_tool.nyaaya_fellowship.setup import FELLOW_ROLE

# The languages the fellowship works in. Codes are Frappe's language codes.
LANGUAGES = (("en", "English"), ("hi", "हिन्दी"))


@frappe.whitelist()
def me():
	user = frappe.session.user
	row = frappe.db.get_value(
		"User",
		user,
		["full_name", "mobile_no", "assigned_state", "bar_council_id", "language"],
		as_dict=True,
	) or {}
	role = _app_role(frappe.get_roles(user))
	district = frappe.defaults.get_user_default("district", user)
	out = {
		"full_name": row.get("full_name") or user,
		"mobile_no": _pretty(row.get("mobile_no")),
		"role": _(role),
		"is_fellow": role == FELLOW_ROLE,
		"state": row.get("assigned_state") or "",
		"district": frappe.db.get_value("District", district, "district_name") if district else "",
		"bar_council_id": row.get("bar_council_id") or "",
		"language": row.get("language") or "en",
		"languages": [{"value": code, "label": label} for code, label in LANGUAGES],
	}
	if not out["is_fellow"]:
		from fellowship_tool.nyaaya_fellowship.gcal import google_calendar_status

		out["calendar"] = google_calendar_status()
	return out


@frappe.whitelist(methods=["POST"])
def set_language(lang):
	"""The one account setting a user owns. Read by the app on its next load."""
	if lang not in dict(LANGUAGES):
		frappe.throw(_("That language is not available."))
	frappe.db.set_value("User", frappe.session.user, "language", lang, update_modified=False)
	frappe.clear_cache(user=frappe.session.user)
	return {"language": lang}


def _pretty(mobile):
	"""+91 98765 43210, however the number was typed into the desk."""
	digits = "".join(c for c in str(mobile or "") if c.isdigit())
	if len(digits) < 10:
		return mobile or ""
	last = digits[-10:]
	return f"+91 {last[:5]} {last[5:]}"
