"""Sign-up and profile for every role that logs in.

Onboarding has to fit in half a minute on a phone, so it stays on the User
DocType — Frappe already carries name, email, mobile, and language, and a
parallel "Fellow Profile" DocType would only duplicate them and drift. What
Frappe lacks (Bar Council ID, preferred channel, the partner org a point of
contact speaks for) is added as Custom Fields in `setup.py`.

Two entry points: `onboard_user` for a Project Manager creating an account, and
`update_my_profile` for the signed-in user completing their own. Role assignment
lives only in the first — a user must never be able to widen their own access.
"""

import frappe
from frappe import _

from fellowship_tool.nyaaya_fellowship.setup import (
	ADMIN_ROLES,
	FELLOW_ROLE,
	ONBOARDABLE_ROLES,
	PARTNER_ROLE,
)

# Fields a user may set on themselves. Anything not listed here — roles,
# assigned_state, assigned_coordinator — is set by a Project Manager only.
SELF_EDITABLE = ("full_name", "mobile_no", "location", "language", "preferred_channel", "bar_council_id")


def validate_user(doc, method=None):
	"""Fails closed at the DocType, so the desk and the API get the same rule.

	The roster import is the one exception (`frappe.flags.in_import`): Nyaaya's
	fellow roster carries no enrolment numbers and no mobile numbers yet, and a
	fellow with no account at all is worse than one whose login details are still
	to be filled in. `import_forms` prints exactly who is missing what.
	"""
	if frappe.flags.in_import:
		return
	roles = {row.role for row in doc.get("roles", [])}
	if FELLOW_ROLE in roles and not (doc.get("bar_council_id") or "").strip():
		frappe.throw(_("Bar Council ID is required for a Samvidhaan Fellow."))
	if PARTNER_ROLE in roles and not doc.get("partner_organisation"):
		frappe.throw(_("A partner point of contact must be linked to a Partner Organisation."))
	if (FELLOW_ROLE in roles or PARTNER_ROLE in roles) and not (doc.get("mobile_no") or "").strip():
		frappe.throw(_("Mobile number is required — it is the OTP login identity."))


@frappe.whitelist()
def onboard_user(email, full_name, role, mobile_no=None, **extra):
	"""Create an account and give it exactly one fellowship role.

	Project Managers and IT only. `role` is checked against a fixed list rather
	than passed through, so this endpoint can never mint a System Manager.
	"""
	_require_admin()
	if role not in ONBOARDABLE_ROLES:
		frappe.throw(_("{0} is not a role this tool assigns.").format(role))

	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": full_name,
			"mobile_no": _normalise_mobile(mobile_no),
			"send_welcome_email": 0,
			"user_type": "System User",
			**{key: extra.get(key) for key in ("location", "language", "preferred_channel",
				"bar_council_id", "partner_organisation", "assigned_state",
				"assigned_coordinator") if extra.get(key)},
		}
	)
	user.append("roles", {"role": role})
	user.insert(ignore_permissions=True)
	return {"user": user.name, "role": role}


@frappe.whitelist()
def my_profile():
	user = frappe.get_doc("User", frappe.session.user)
	return {
		"user": user.name,
		"roles": [row.role for row in user.roles],
		"assigned_state": user.get("assigned_state") or "",
		**{field: user.get(field) or "" for field in SELF_EDITABLE},
	}


@frappe.whitelist()
def update_my_profile(**values):
	user = frappe.get_doc("User", frappe.session.user)
	for field in SELF_EDITABLE:
		if field in values:
			user.set(field, _normalise_mobile(values[field]) if field == "mobile_no" else values[field])
	user.save(ignore_permissions=True)
	return my_profile()


def _normalise_mobile(value):
	"""Fellows type 10 digits; OTP login looks the number up as 91XXXXXXXXXX."""
	if not value:
		return value
	digits = "".join(ch for ch in str(value) if ch.isdigit())
	return digits if digits.startswith("91") and len(digits) == 12 else f"91{digits[-10:]}"


def _require_admin():
	if frappe.session.user == "Administrator":
		return
	if not set(frappe.get_roles()) & set(ADMIN_ROLES):
		frappe.throw(_("Only a Project Manager can onboard users."), frappe.PermissionError)
