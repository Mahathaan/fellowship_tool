"""SMS OTP login over MSG91.

MSG91 generates, stores and verifies the code; we only keep the counters that
cap abuse. The older Glific/WhatsApp flow in api.py is untouched and still
owns the `OTP Request` DocType — nothing here reads or writes it.

Two rules this module exists to keep:

1. An unknown number gets the same response as a known one. `send_otp` never
   tells a caller which numbers belong to users, so every check that could
   throw runs before the user lookup, not after it.
2. Nothing secret reaches a log. Not the auth key, not a code. This site is
   reachable from the public internet through a Cloudflare tunnel, and the
   Error Log is readable by any System Manager.
"""

import re
import secrets

import frappe
import requests
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint

MSG91_SEND = "https://control.msg91.com/api/v5/otp"
MSG91_VERIFY = "https://control.msg91.com/api/v5/otp/verify"
MSG91_TIMEOUT = 10

OTP_MINUTES = 5
RESEND_AFTER = 30

SEND_WINDOW = 15 * 60
MAX_SENDS = 3
ATTEMPT_WINDOW = 15 * 60
MAX_ATTEMPTS = 5

# The shapes a fellow may type their own number in. Anything else is a typo.
ALLOWED_PREFIXES = ("", "0", "91", "091", "0091")

ERR_NUMBER = "Enter a valid 10-digit mobile number."
ERR_WRONG = "That code is incorrect. Try again."
ERR_EXPIRED = "This code has expired. Request a new one."
ERR_LOCKED = "Too many attempts. Wait 15 minutes and try again."
ERR_SEND = "Couldn't send the code. Try again in a minute."
ERR_UNCONFIGURED = "OTP login is not set up yet."


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=12, seconds=60, methods=["POST"])
def send_otp(mobile):
	"""Send a login code to `mobile`, if it belongs to one enabled user.

	Returns the same payload either way: the response does not say whether
	the number is registered.
	"""
	number = _normalise(mobile)
	otp_length = _otp_length()
	dev = _dev_mode()

	if _bump("sends", number, SEND_WINDOW) > MAX_SENDS:
		frappe.throw(_(ERR_LOCKED))

	user = _find_user(number)
	if user:
		if dev:
			_dev_send(number, otp_length)
		else:
			_msg91_send(number, otp_length)

	return {"sent": True, "otp_length": otp_length, "resend_after": RESEND_AFTER}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60, methods=["POST"])
def verify_otp(mobile, otp):
	"""Check `otp` against `mobile` and, on a match, start the user's session."""
	number = _normalise(mobile)
	code = re.sub(r"\D", "", str(otp or ""))
	dev = _dev_mode()

	if _count("attempts", number) >= MAX_ATTEMPTS:
		frappe.throw(_(ERR_LOCKED))

	user = _find_user(number)
	if not user:
		# No such user, so no code can match. Fail like a wrong code rather
		# than saying the number is unknown, and charge an attempt so that
		# guessing at numbers hits the same lockout.
		_bump("attempts", number, ATTEMPT_WINDOW)
		frappe.throw(_(ERR_WRONG))

	if dev:
		_dev_verify(number, code)
	else:
		_msg91_verify(number, code)

	if not hasattr(frappe.local, "login_manager"):
		# login_as needs a real web request; these endpoints only have one.
		frappe.throw(_(ERR_SEND))

	_clear(number)
	frappe.local.login_manager.login_as(user.name)
	frappe.db.commit()

	return {"user": user.name, "full_name": user.full_name}


# ---------- numbers and users ----------


def _normalise(mobile):
	"""`+91 80153 20210`, `918015320210`, `08015320210` -> `8015320210`."""
	digits = re.sub(r"\D", "", str(mobile or ""))
	if len(digits) > 10 and digits[:-10] in ALLOWED_PREFIXES:
		digits = digits[-10:]
	if not re.fullmatch(r"[6-9]\d{9}", digits):
		frappe.throw(_(ERR_NUMBER))
	return digits


def _find_user(number):
	"""The one enabled user whose mobile_no is this number, or None.

	mobile_no is free text and has been filled in several shapes (bare ten
	digits, `91…`, with spaces), so match on the last ten digits rather than
	the stored string. Two users on one number is a data problem we will not
	guess our way through: neither of them logs in until it is fixed.
	"""
	# ponytail: scans every enabled user per call. Fine at the fellowship's
	# scale (~50 now, 150 planned); add a normalised indexed column if it grows.
	rows = frappe.get_all(
		"User",
		filters={"enabled": 1},
		fields=["name", "full_name", "mobile_no"],
		ignore_permissions=True,
	)
	matches = [
		r
		for r in rows
		if r.name not in ("Administrator", "Guest")
		and re.sub(r"\D", "", r.mobile_no or "")[-10:] == number
	]
	return matches[0] if len(matches) == 1 else None


# ---------- config ----------


def _auth_key():
	return (frappe.conf.get("msg91_auth_key") or "").strip()


def _template_id():
	return (frappe.conf.get("msg91_template_id") or "").strip()


def _otp_length():
	return cint(frappe.conf.get("msg91_otp_length")) or 6


def _dev_mode():
	"""True when there is no MSG91 account but this is a dev site.

	Throws when neither path is available, so an unconfigured site says so
	instead of silently claiming to have sent a code.
	"""
	if _auth_key():
		if not _template_id():
			frappe.throw(_(ERR_UNCONFIGURED))
		return False
	if not frappe.conf.get("developer_mode"):
		frappe.throw(_(ERR_UNCONFIGURED))
	return True


# ---------- MSG91 ----------


def _msg91_send(number, otp_length):
	body = _msg91_call(
		"POST",
		MSG91_SEND,
		{
			"template_id": _template_id(),
			"mobile": f"91{number}",
			"otp_length": otp_length,
			"otp_expiry": OTP_MINUTES,
		},
	)
	if body.get("type") != "success":
		_log_msg91("send", body)
		frappe.throw(_(ERR_SEND))


def _msg91_verify(number, code):
	body = _msg91_call("GET", MSG91_VERIFY, {"mobile": f"91{number}", "otp": code})
	if body.get("type") == "success":
		return

	if "expire" in str(body.get("message") or "").lower():
		frappe.throw(_(ERR_EXPIRED))
	# Everything else is read as a mistyped code, which is what MSG91 returns
	# it as. A genuine API fault lands here too; the log says which it was.
	_log_msg91("verify", body)
	_bump("attempts", number, ATTEMPT_WINDOW)
	frappe.throw(_(ERR_WRONG))


def _msg91_call(method, url, params):
	"""Call MSG91 and return the parsed body.

	MSG91 answers HTTP 200 for both outcomes, so callers read body["type"]
	rather than the status code. The auth key travels in a header, never in
	the URL, where it would end up in access logs.
	"""
	try:
		res = requests.request(
			method,
			url,
			params=params,
			headers={"authkey": _auth_key(), "accept": "application/json"},
			timeout=MSG91_TIMEOUT,
		)
		return res.json()
	except (requests.RequestException, ValueError) as e:
		_log_msg91(method, {"message": f"{type(e).__name__}: {e}"})
		frappe.throw(_(ERR_SEND))


def _log_msg91(stage, body):
	"""Record why MSG91 refused. Never the auth key, never a code."""
	said = str(body.get("message") or body.get("type") or "")[:500]
	frappe.log_error(title=f"MSG91 OTP {stage} failed", message=f"MSG91 said: {said}")


# ---------- dev fallback ----------


def _dev_send(number, otp_length):
	"""Print a code to the bench console instead of sending an SMS.

	Deliberately not returned by the API and not written to the Error Log:
	this site answers on a public tunnel, so a code in either place is a code
	an outsider can read.
	"""
	code = "".join(secrets.choice("0123456789") for _i in range(otp_length))
	frappe.cache.set_value(_name("dev", number), code, expires_in_sec=OTP_MINUTES * 60)
	print(f"\n[dev OTP] ...{number[-4:]} -> {code}  (valid {OTP_MINUTES} min)\n", flush=True)


def _dev_verify(number, code):
	expected = frappe.cache.get_value(_name("dev", number))
	if not expected:
		frappe.throw(_(ERR_EXPIRED))
	if not secrets.compare_digest(code, expected):
		_bump("attempts", number, ATTEMPT_WINDOW)
		frappe.throw(_(ERR_WRONG))


# ---------- counters ----------
# Counters live in the cache, not the database, so that frappe.throw rolling
# the transaction back cannot undo a recorded attempt.


def _name(kind, number):
	return f"otp:{kind}:{number}"


def _raw(kind, number):
	"""Raw redis ops skip the site prefix that set_value/get_value add."""
	return frappe.cache.make_key(_name(kind, number))


def _count(kind, number):
	return cint(frappe.cache.get(_raw(kind, number)))


def _bump(kind, number, window):
	"""Increment a counter, timed out `window` seconds after the first bump."""
	value = frappe.cache.incrby(_raw(kind, number), 1)
	if value == 1:
		frappe.cache.expire(_raw(kind, number), window)
	return value


def _clear(number):
	frappe.cache.delete_value([_raw("attempts", number), _raw("sends", number)], make_keys=False)
	frappe.cache.delete_value(_name("dev", number))
