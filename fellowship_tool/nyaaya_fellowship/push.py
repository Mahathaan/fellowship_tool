"""Web Push: tell people on their phone that something needs them.

A phone subscribes once from My account. Everything else is a call to `notify`,
which queues the send so a slow push service never holds up a fellow's save.

Payloads are deliberately plain: what happened and where to tap, never a client's
name or a case detail. The lock screen of a shared phone is not a safe place for them.
"""

import hashlib
import json

import frappe
from frappe import _
from frappe.utils import add_days, get_url, nowdate

# pywebpush and py_vapid load inside the functions that send: they bring in a whole
# HTTP client, and nearly every request imports this module without sending anything.

TTL = 24 * 3600
SUBJECT = "mailto:friends@mahathaan.com"
# Push services accept an endpoint only from the browser vendors' own hosts, over https.
MAX_ENDPOINT = 1000


def _encode(key):
	from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
	from py_vapid.utils import b64urlencode

	return b64urlencode(key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint))


def _settings():
	"""The signing keys. Created on first use so no one ever handles the private half."""
	settings = frappe.get_single("Push Settings")
	if not settings.public_key:
		from py_vapid import Vapid02
		from py_vapid.utils import b64urlencode

		vapid = Vapid02()
		vapid.generate_keys()
		settings.public_key = _encode(vapid.public_key)
		settings.private_key = b64urlencode(vapid.private_key.private_numbers().private_value.to_bytes(32, "big"))
		settings.save(ignore_permissions=True)
		frappe.db.commit()
	return settings


@frappe.whitelist()
def public_key():
	return _settings().public_key


@frappe.whitelist(methods=["POST"])
def subscribe(endpoint, p256dh, auth, user_agent=None):
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in first."), frappe.PermissionError)
	endpoint = str(endpoint or "")
	if not endpoint.startswith("https://") or len(endpoint) > MAX_ENDPOINT or not p256dh or not auth:
		frappe.throw(_("This browser sent an invalid subscription."))
	key = hashlib.sha256(endpoint.encode()).hexdigest()
	values = {
		"user": frappe.session.user,
		"endpoint": endpoint,
		"p256dh": p256dh,
		"auth": auth,
		"user_agent": (user_agent or "")[:140],
	}
	name = frappe.db.get_value("Push Subscription", {"endpoint_hash": key})
	if name:
		# Same phone, possibly a different person now: it follows the latest login.
		frappe.db.set_value("Push Subscription", name, values)
	else:
		frappe.get_doc({"doctype": "Push Subscription", "endpoint_hash": key, **values}).insert(ignore_permissions=True)


@frappe.whitelist(methods=["POST"])
def unsubscribe(endpoint):
	key = hashlib.sha256(str(endpoint or "").encode()).hexdigest()
	frappe.db.delete("Push Subscription", {"endpoint_hash": key, "user": frappe.session.user})


def notify(users, title, body, path="/fellowship/alerts", args=()):
	"""Queue a push to `users`. `title` and `body` are English message ids; each
	person gets them in their own language, with `args` in the gaps of `body`. Never raises: a notification is never
	a reason to fail the save that caused it."""
	users = sorted({u for u in users if u and u != frappe.session.user})
	if not users or frappe.flags.in_import or frappe.flags.in_test:
		return
	try:
		frappe.enqueue(
			"fellowship_tool.nyaaya_fellowship.push.send",
			queue="short",
			enqueue_after_commit=True,
			users=users,
			title=title,
			body=body,
			path=path,
			args=args,
		)
	except Exception:
		frappe.log_error(title="Push enqueue failed", message=frappe.get_traceback())


def send(users, title, body, path, args=()):
	private_key = _settings().get_password("private_key")
	for user in users:
		subs = frappe.get_all("Push Subscription", filters={"user": user}, fields=["name", "endpoint", "p256dh", "auth"])
		if not subs:
			continue
		lang = frappe.db.get_value("User", user, "language") or None
		payload = json.dumps({"title": _(title, lang=lang), "body": _(body, lang=lang).format(*args), "url": get_url(path)})
		for sub in subs:
			_push(sub, payload, private_key)


def _push(sub, payload, private_key):
	from pywebpush import WebPushException, webpush

	try:
		webpush(
			{"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
			data=payload,
			vapid_private_key=private_key,
			vapid_claims={"sub": SUBJECT},
			ttl=TTL,
			timeout=10,
		)
	except WebPushException as e:
		status = e.response.status_code if e.response is not None else None
		if status in (404, 410):
			# The phone uninstalled the app or turned notifications off.
			frappe.delete_doc("Push Subscription", sub.name, ignore_permissions=True, force=True)
			frappe.db.commit()
		else:
			frappe.log_error(title="Push failed", message=f"HTTP {status} from {sub.endpoint.split('/')[2]}")


def daily():
	"""Every evening: tomorrow's hearings and follow-ups to the fellow who owns each,
	and the day as a whole to those who look after them."""
	from fellowship_tool.nyaaya_fellowship import case_updates, whatsapp
	from fellowship_tool.nyaaya_fellowship import tomorrow as day_ahead
	from fellowship_tool.nyaaya_fellowship.pwa import _follow_ups, _hearing_rows

	tomorrow = add_days(nowdate(), 1)
	hearings = {r["fellow"] for r in _hearing_rows(tomorrow, tomorrow)}
	follow_ups = {e["fellow"] for e in _follow_ups(tomorrow, tomorrow)}
	case_updates.remind()
	notify(hearings, "Hearing tomorrow", "You have a hearing tomorrow. Open the calendar.", "/fellowship/calendar")
	whatsapp.notify(hearings, "fellowship_hearing_tomorrow", f"/fellowship/calendar?day={tomorrow}")
	notify(follow_ups - hearings, "Follow-up due tomorrow", "Someone is waiting to hear from you tomorrow.", "/fellowship/calendar")
	day_ahead.tell_managers()
