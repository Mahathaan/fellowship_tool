"""The app's My account screen: who the user is, and their language.

A fellow corrects their own name and Bar Council ID, and everyone picks the
language the app speaks. Number, role and place are set for them: the number is
how they log in, and the state decides what they can see.
"""

import frappe
from frappe import _

from fellowship_tool.nyaaya_fellowship import whatsapp
from fellowship_tool.nyaaya_fellowship.pwa import _app_role
from fellowship_tool.nyaaya_fellowship.setup import FELLOW_ROLE

# The languages the fellowship works in, each named in its own script so a
# fellow can find theirs whatever the app is showing. Codes are Frappe's
# language codes; the strings live in fellowship_tool/translations/<code>.csv.
# Urdu is left out until the layout can run right to left.
LANGUAGES = (
	("en", "English"),
	("hi", "हिन्दी"),
	("bn", "বাংলা"),
	("mr", "मराठी"),
	("te", "తెలుగు"),
	("ta", "தமிழ்"),
	("gu", "ગુજરાતી"),
	("kn", "ಕನ್ನಡ"),
	("ml", "മലയാളം"),
	("or", "ଓଡ଼ିଆ"),
	("pa", "ਪੰਜਾਬੀ"),
	("as", "অসমীয়া"),
)


def ensure_languages():
	"""Make sure every language above exists as a Language record and is
	enabled, so it can be set on a User and the desk offers it too. Runs on
	install and after every migrate; it only adds what is missing."""
	for code, label in LANGUAGES:
		if not frappe.db.exists("Language", code):
			frappe.get_doc(
				{"doctype": "Language", "language_code": code, "language_name": label, "enabled": 1}
			).insert(ignore_permissions=True)
		elif frappe.get_meta("Language").has_field("enabled") and not frappe.db.get_value("Language", code, "enabled"):
			frappe.db.set_value("Language", code, "enabled", 1)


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
		"whatsapp": whatsapp.choice(user),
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


@frappe.whitelist(methods=["POST"])
def set_details(full_name, bar_council_id=None):
	"""A fellow corrects their own name and enrolment number. Nothing else can be set here."""
	if _app_role(frappe.get_roles()) != FELLOW_ROLE:
		frappe.throw(_("Ask Nyaaya’s IT team to change this"), frappe.PermissionError)
	name = " ".join(str(full_name or "").split())
	if not name:
		frappe.throw(_("Enter your name."))
	user = frappe.get_doc("User", frappe.session.user)
	# Frappe builds full_name from the parts; the app keeps the whole name in the first.
	user.update({"first_name": name, "middle_name": "", "last_name": "", "bar_council_id": str(bar_council_id or "").strip()})
	user.save(ignore_permissions=True)
	return {"full_name": user.full_name, "bar_council_id": user.bar_council_id}


def _pretty(mobile):
	"""+91 98765 43210, however the number was typed into the desk."""
	digits = "".join(c for c in str(mobile or "") if c.isdigit())
	if len(digits) < 10:
		return mobile or ""
	last = digits[-10:]
	return f"+91 {last[:5]} {last[5:]}"
