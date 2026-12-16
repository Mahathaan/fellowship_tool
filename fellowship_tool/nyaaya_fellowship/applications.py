"""People apply to become fellows; the State Manager of their state decides.

The form is open to anyone, so three rules keep it honest:

1. The WhatsApp number is proven with a code before the form is accepted.
   Nothing about who is already registered is said before that proof.
2. Only the State Manager of the applicant's state approves or rejects. The
   central team sees every application, read-only.
3. Approving creates the login; until then the number cannot sign in. The
   decision is emailed when the applicant gave an email, and shown to them
   when they next try to log in either way.
"""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import escape_html, get_url, now_datetime, validate_email_address

from fellowship_tool.nyaaya_fellowship import notify, otp, push
from fellowship_tool.nyaaya_fellowship.account import LANGUAGES
from fellowship_tool.nyaaya_fellowship.permissions import NATIONAL_ROLES, assigned_state, is_unrestricted
from fellowship_tool.nyaaya_fellowship.roster import email_for
from fellowship_tool.nyaaya_fellowship.setup import FELLOW_ROLE, MANAGER_ROLE

DOCTYPE = "Fellow Application"
WAITING, APPROVED, REJECTED = "Waiting", "Approved", "Rejected"

# How long a proven number stays good for sending the form.
VERIFIED_MINUTES = 30


# ---------- the public form ----------


@frappe.whitelist(allow_guest=True)
def options():
	"""States with their districts, and the app's languages, for the form's dropdowns."""
	districts = {}
	for row in frappe.get_all("District", fields=["state", "district_name"], order_by="district_name",
			ignore_permissions=True):
		districts.setdefault(row.state, []).append(row.district_name)
	states = frappe.get_all("State", pluck="name", order_by="name", ignore_permissions=True)
	return {
		"states": [{"name": s, "districts": districts.get(s, [])} for s in states],
		"languages": [{"code": code, "label": label} for code, label in LANGUAGES],
	}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=12, seconds=60, methods=["POST"])
def send_code(mobile):
	_number, sent = otp.send_code(mobile)
	return sent


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60, methods=["POST"])
def verify_code(mobile, otp_code):
	"""Prove the number. Only now may we say whether it is already in use."""
	number = otp.check_code(mobile, otp_code)
	frappe.cache.set_value(_verified_key(number), 1, expires_in_sec=VERIFIED_MINUTES * 60)
	return {"verified": True, "taken": _taken(number)}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=60, methods=["POST"])
def submit(full_name, mobile, state, district, bar_council_id=None, email=None, language=None):
	number = otp._normalise(mobile)
	if not frappe.cache.get_value(_verified_key(number)):
		frappe.throw(_("Verify your WhatsApp number first."))

	full_name = " ".join(str(full_name or "").split())
	email = str(email or "").strip().lower()
	if not full_name:
		frappe.throw(_("Enter your full name."))
	if not frappe.db.exists("State", state):
		frappe.throw(_("Choose your state."))
	if not frappe.db.exists("District", {"state": state, "district_name": district}):
		frappe.throw(_("Choose your district."))
	if email and not validate_email_address(email):
		frappe.throw(_("That email address is not valid."))
	if language and language not in dict(LANGUAGES):
		language = None

	taken = _taken(number)
	if taken == "account":
		frappe.throw(_("This number already has an account. Log in instead."))
	if taken == "waiting":
		frappe.throw(_("An application from this number is already waiting."))

	doc = frappe.get_doc({
		"doctype": DOCTYPE,
		"full_name": full_name,
		"mobile": f"91{number}",
		"email": email,
		"bar_council_id": str(bar_council_id or "").strip(),
		"state": state,
		"district": district,
		"language": language,
		"status": WAITING,
	}).insert(ignore_permissions=True)
	frappe.cache.delete_value(_verified_key(number))
	push.notify(
		notify.managers_of(state), "New fellow application", "Someone asked to join as a fellow.", "/fellowship/office/fellows/applications"
	)
	return {"name": doc.name, "state": state}


def latest_for(number):
	"""Where the latest application from this number stands, for the login screen.

	Approved applications are left out: an approved person has an account and
	logs in normally.
	"""
	rows = frappe.get_all(DOCTYPE, filters={"mobile": f"91{number}", "status": ("in", (WAITING, REJECTED))},
		fields=["status", "reason", "creation"], order_by="creation desc", limit=1, ignore_permissions=True)
	if not rows:
		return None
	row = rows[0]
	return {"status": row.status, "reason": row.reason or "", "applied_on": str(row.creation)[:10]}


# ---------- the office ----------


@frappe.whitelist()
def queue(status=WAITING):
	can_decide = _manager_state() is not None
	if not can_decide and not _national():
		frappe.throw(_("Only State Managers and the central team see applications."), frappe.PermissionError)
	rows = frappe.get_list(DOCTYPE, filters={"status": status} if status else {},
		fields=["name", "full_name", "mobile", "email", "bar_council_id", "state", "district", "status",
			"reason", "creation", "decided_on"],
		order_by="creation desc", limit_page_length=500)
	counts = {s: frappe.db.count(DOCTYPE, filters) for s, filters in _count_filters()}
	return {"rows": rows, "can_decide": can_decide, "counts": counts}


@frappe.whitelist(methods=["POST"])
def approve(name):
	doc = _decidable(name)
	number = doc.mobile[-10:]
	if _taken(number) == "account":
		frappe.throw(_("This number already has an account."))
	doc.user = _create_fellow(doc)
	_decide(doc, APPROVED)
	return {"name": doc.name, "status": doc.status, "user": doc.user}


@frappe.whitelist(methods=["POST"])
def reject(name, reason):
	reason = str(reason or "").strip()
	if not reason:
		frappe.throw(_("Tell them why. They see this when they try to log in."))
	doc = _decidable(name)
	doc.reason = reason
	_decide(doc, REJECTED)
	return {"name": doc.name, "status": doc.status}


def waiting_count():
	"""For the sidebar badge and the home banner: applications this manager can decide."""
	state = _manager_state()
	return frappe.db.count(DOCTYPE, {"state": state, "status": WAITING}) if state else 0


def _decidable(name):
	doc = frappe.get_doc(DOCTYPE, name)
	user = frappe.session.user
	manager = _manager_state() == doc.state
	if not (manager or user == "Administrator" or "System Manager" in frappe.get_roles(user)):
		frappe.throw(_("Only the State Manager for {0} can decide this application.").format(doc.state),
			frappe.PermissionError)
	if doc.status != WAITING:
		frappe.throw(_("This application was already decided."))
	return doc


def _decide(doc, status):
	doc.status = status
	doc.decided_by = frappe.session.user
	doc.decided_on = now_datetime()
	doc.save(ignore_permissions=True)
	_email(doc)


def _create_fellow(doc):
	email = doc.email or email_for(doc.full_name, None)
	if frappe.db.exists("User", email):
		if doc.email:
			frappe.throw(_("An account with this email already exists."))
		# Two applicants with the same name and no email: keep the placeholders apart.
		email = email_for(f"{doc.full_name} {doc.mobile[-4:]}", None)
	user = frappe.get_doc({
		"doctype": "User",
		"email": email,
		"first_name": doc.full_name,
		"mobile_no": doc.mobile,
		"bar_council_id": doc.bar_council_id,
		"assigned_state": doc.state,
		"location": doc.district,
		"send_welcome_email": 0,
		"user_type": "System User",
		**({"language": doc.language} if doc.language else {}),
	})
	user.append("roles", {"role": FELLOW_ROLE})
	user.insert(ignore_permissions=True)
	return user.name


def _email(doc):
	"""Tell the applicant, in their own language, if they gave an email.

	Goes through Frappe's outgoing Email Account (Brevo SMTP), queued, so a mail
	problem never undoes the decision. The log records the application, never
	the person's details.
	"""
	if not doc.email:
		return
	before = frappe.local.lang
	frappe.local.lang = doc.language or "en"
	try:
		name = escape_html(doc.full_name)
		if doc.status == APPROVED:
			subject = _("Your Samvidhaan Fellowship application is approved")
			body = _("Hello {0},<br><br>Your application to join the Samvidhaan Fellowship is approved. "
				"Log in at {1} with your mobile number ending {2}.").format(
				name, get_url("/fellowship/login"), doc.mobile[-4:])
		else:
			subject = _("Your Samvidhaan Fellowship application")
			body = _("Hello {0},<br><br>Your application to join the Samvidhaan Fellowship was not approved. "
				"Reason from your State Manager: {1}<br><br>You can apply again at {2}.").format(
				name, escape_html(doc.reason), get_url("/fellowship/apply"))
		frappe.sendmail(recipients=[doc.email], subject=subject, message=body, reference_doctype=DOCTYPE,
			reference_name=doc.name)
	except Exception:
		frappe.log_error(title=f"Decision email not queued for {doc.name}")
	finally:
		frappe.local.lang = before


def _taken(number):
	if otp._find_user(number):
		return "account"
	if frappe.db.exists(DOCTYPE, {"mobile": f"91{number}", "status": WAITING}):
		return "waiting"
	return ""


def _manager_state():
	if MANAGER_ROLE not in frappe.get_roles():
		return None
	return assigned_state(frappe.session.user) or None


def _national():
	user = frappe.session.user
	return is_unrestricted(user) or bool(set(NATIONAL_ROLES) & set(frappe.get_roles(user)))


def _count_filters():
	state = _manager_state()
	base = {"state": state} if state else {}
	return [(s, {**base, "status": s}) for s in (WAITING, APPROVED, REJECTED)]


def _verified_key(number):
	return f"apply:verified:{number}"
