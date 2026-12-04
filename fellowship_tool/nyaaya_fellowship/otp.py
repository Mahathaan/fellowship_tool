"""Phone-number login with a one-time code.

The code reaches the fellow by one of three channels, picked by `otp_channel`
in site config (or by which credentials are set):

- whatsapp: we generate the code and send it through Meta's WhatsApp Cloud API.
- msg91: MSG91 generates, sends (SMS) and verifies the code itself.
- dev: we generate the code and print it to the bench console (developer_mode only).

Either way we keep the counters that cap abuse.

Two rules this module exists to keep:

1. An unknown number gets the same response as a known one. `send_otp` never
   tells a caller which numbers belong to users, so every check that could
   throw runs before the user lookup, not after it.
2. Nothing secret reaches a log. Not the auth key, not a code. This site is
   reachable from the public internet through a Cloudflare tunnel, and the
   Error Log is readable by any System Manager.
"""

import hashlib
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

GRAPH_URL = "https://graph.facebook.com"
GRAPH_VERSION = "v23.0"
WHATSAPP_TIMEOUT = 10
# Meta's "re-engagement" error: free-form text only reaches someone who has
# messaged the business number in the last 24 hours. Templates are exempt.
WA_OUTSIDE_WINDOW = 131047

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
	channel = _channel()

	if _bump("sends", number, SEND_WINDOW) > MAX_SENDS:
		frappe.throw(_(ERR_LOCKED))

	# Someone who applied but is not a user yet still gets a code: proving the
	# number is what lets verify_otp tell them where their application stands.
	if _find_user(number) or _application(number):
		_deliver(number, channel, otp_length)

	return _sent(channel, otp_length)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60, methods=["POST"])
def verify_otp(mobile, otp):
	"""Check `otp` against `mobile` and, on a match, start the user's session."""
	number = _normalise(mobile)
	code = re.sub(r"\D", "", str(otp or ""))
	channel = _channel()

	if _count("attempts", number) >= MAX_ATTEMPTS:
		frappe.throw(_(ERR_LOCKED))

	user = _find_user(number)
	application = None if user else _application(number)
	if not user and not application:
		# No such user, so no code can match. Fail like a wrong code rather
		# than saying the number is unknown, and charge an attempt so that
		# guessing at numbers hits the same lockout.
		_bump("attempts", number, ATTEMPT_WINDOW)
		frappe.throw(_(ERR_WRONG))

	_confirm(number, code, channel)

	if application:
		# The number is proven, so its owner may hear the decision. No session.
		_clear(number)
		return {"application": application}

	if not hasattr(frappe.local, "login_manager"):
		# login_as needs a real web request; these endpoints only have one.
		frappe.throw(_(ERR_SEND))

	_clear(number)
	frappe.local.login_manager.login_as(user.name)
	frappe.db.commit()

	return {"user": user.name, "full_name": user.full_name}


# ---------- codes for any number (used by applications.py too) ----------


def send_code(mobile):
	"""Send a code to any number, to prove the person typing it holds it.

	The same counters as login apply, so this cannot be used to flood a number.
	"""
	number = _normalise(mobile)
	otp_length, channel = _otp_length(), _channel()
	if _bump("sends", number, SEND_WINDOW) > MAX_SENDS:
		frappe.throw(_(ERR_LOCKED))
	_deliver(number, channel, otp_length)
	return number, _sent(channel, otp_length)


def check_code(mobile, otp):
	"""Throw unless `otp` is the code sent to `mobile`. Returns the ten digits."""
	number = _normalise(mobile)
	if _count("attempts", number) >= MAX_ATTEMPTS:
		frappe.throw(_(ERR_LOCKED))
	_confirm(number, re.sub(r"\D", "", str(otp or "")), _channel())
	_clear(number)
	return number


def _deliver(number, channel, otp_length):
	if channel == "msg91":
		_msg91_send(number, otp_length)
		return
	code = _new_code(number, otp_length)
	if channel == "whatsapp":
		_whatsapp_send(number, code)
	else:
		print(f"\n[dev OTP] ...{number[-4:]} -> {code}  (valid {OTP_MINUTES} min)\n", flush=True)


def _confirm(number, code, channel):
	if channel == "msg91":
		_msg91_verify(number, code)
	else:
		_check_code(number, code)


def _sent(channel, otp_length):
	return {
		"sent": True,
		"channel": "sms" if channel == "msg91" else channel,
		"otp_length": otp_length,
		"resend_after": RESEND_AFTER,
	}


def _application(number):
	"""Where this number's latest application stands, or None."""
	from fellowship_tool.nyaaya_fellowship.applications import latest_for

	return latest_for(number)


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


def _conf(key):
	return str(frappe.conf.get(key) or "").strip()


def _whatsapp_ready():
	return bool(_conf("whatsapp_token") and _conf("whatsapp_phone_number_id"))


def _msg91_ready():
	return bool(_auth_key() and _template_id())


def _channel():
	"""'whatsapp', 'msg91' or 'dev'.

	`otp_channel` in site config picks one; without it, the first channel with
	credentials wins. Throws when the picked channel is not set up, or when
	nothing is and this is not a dev site, so an unconfigured site says so
	instead of silently claiming to have sent a code.
	"""
	chosen = _conf("otp_channel").lower()
	if chosen == "whatsapp" or (not chosen and _whatsapp_ready()):
		if not _whatsapp_ready():
			frappe.throw(_(ERR_UNCONFIGURED))
		return "whatsapp"
	if chosen == "msg91" or (not chosen and _auth_key()):
		if not _msg91_ready():
			frappe.throw(_(ERR_UNCONFIGURED))
		return "msg91"
	if chosen not in ("", "dev") or not frappe.conf.get("developer_mode"):
		frappe.throw(_(ERR_UNCONFIGURED))
	return "dev"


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


# ---------- WhatsApp (Meta Cloud API) ----------


def _whatsapp_send(number, code):
	"""Send `code` on WhatsApp.

	With `whatsapp_template_name` set this sends an approved Authentication
	template (the code fills its body and its copy-code button). Without one it
	sends plain text, which Meta only delivers to someone who messaged the
	business number in the last 24 hours: enough for the test number, not for
	real fellows.
	"""
	template = _conf("whatsapp_template_name")
	if template:
		message = {
			"type": "template",
			"template": {
				"name": template,
				"language": {"code": _conf("whatsapp_template_lang") or "en"},
				"components": [
					{"type": "body", "parameters": [{"type": "text", "text": code}]},
					{
						"type": "button",
						"sub_type": "url",
						"index": "0",
						"parameters": [{"type": "text", "text": code}],
					},
				],
			},
		}
	else:
		message = {
			"type": "text",
			"text": {
				"body": f"{code} is your Nyaaya Samvidhaan login code. "
				f"It expires in {OTP_MINUTES} minutes. Do not share it with anyone."
			},
		}

	url = f"{GRAPH_URL}/{_conf('whatsapp_api_version') or GRAPH_VERSION}/{_conf('whatsapp_phone_number_id')}/messages"
	try:
		res = requests.post(
			url,
			json={"messaging_product": "whatsapp", "to": f"91{number}", **message},
			headers={"Authorization": f"Bearer {_conf('whatsapp_token')}"},
			timeout=WHATSAPP_TIMEOUT,
		)
		body = res.json()
	except (requests.RequestException, ValueError) as e:
		_log_whatsapp({"error": {"message": type(e).__name__}})
		frappe.throw(_(ERR_SEND))

	if res.ok and body.get("messages"):
		return
	_log_whatsapp(body)
	frappe.throw(_(ERR_SEND))


def _log_whatsapp(body):
	"""Record why Meta refused. Never the token, never a code."""
	err = body.get("error") or {}
	said = f"{err.get('code', '')} {err.get('message', '')}".strip()[:500]
	if err.get("code") == WA_OUTSIDE_WINDOW:
		said += " (the person must message the business number first, or set whatsapp_template_name)"
	frappe.log_error(title="WhatsApp OTP send failed", message=f"Meta said: {said}")


# ---------- codes we generate (WhatsApp and dev) ----------


def _new_code(number, otp_length):
	"""Make a code and keep only its hash, for OTP_MINUTES."""
	code = "".join(secrets.choice("0123456789") for _i in range(otp_length))
	frappe.cache.set_value(_name("code", number), _hash(number, code), expires_in_sec=OTP_MINUTES * 60)
	return code


def _check_code(number, code):
	expected = frappe.cache.get_value(_name("code", number))
	if not expected:
		frappe.throw(_(ERR_EXPIRED))
	if not secrets.compare_digest(_hash(number, code), expected):
		_bump("attempts", number, ATTEMPT_WINDOW)
		frappe.throw(_(ERR_WRONG))


def _hash(number, code):
	return hashlib.sha256(f"{number}:{code}".encode()).hexdigest()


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
	frappe.cache.delete_value(_name("code", number))
