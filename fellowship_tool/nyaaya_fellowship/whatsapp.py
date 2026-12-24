"""WhatsApp: the one place that talks to Meta's Cloud API, and the alerts sent with it.

Meta only delivers wording it has approved, so every alert is one of TEMPLATES.
They say what happened and open the app; they never name a client. Someone gets
them only after saying yes in the app (User.whatsapp_alerts).

Nothing is sent until `whatsapp_alerts` is 1 in site config. The steps:
1. Set `whatsapp_business_account_id`, then run `create_templates` once.
2. When Meta has approved them, set `whatsapp_alerts` to 1.
"""

import frappe
import requests
from frappe import _
from frappe.utils import cint, get_url

GRAPH_URL = "https://graph.facebook.com"
GRAPH_VERSION = "v23.0"
TIMEOUT = 10
NO_SUCH_TEMPLATE = 132001
BAD_TOKEN = 190
FALLBACK = "en"

# Values in {{1}}, {{2}}; Meta refuses a text that starts or ends with one.
TEMPLATES = {
	"fellowship_day_ahead": {
		"en": "Your fellows' calendar for tomorrow is ready. Items: {{1}}. Fellows: {{2}}. Open the app to see who has what.",
		"hi": "आपके फ़ेलो का कल का कैलेंडर तैयार है। काम: {{1}}। फ़ेलो: {{2}}। किसका क्या है, देखने के लिए ऐप खोलें।",
		"kn": "ನಿಮ್ಮ ಫೆಲೋಗಳ ನಾಳೆಯ ಕ್ಯಾಲೆಂಡರ್ ಸಿದ್ಧವಾಗಿದೆ. ಕೆಲಸಗಳು: {{1}}. ಫೆಲೋಗಳು: {{2}}. ಯಾರಿಗೆ ಏನಿದೆ ಎಂದು ನೋಡಲು ಆ್ಯಪ್ ತೆರೆಯಿರಿ.",
		"mr": "तुमच्या फेलोंचे उद्याचे कॅलेंडर तयार आहे. कामे: {{1}}. फेलो: {{2}}. कोणाचे काय आहे ते पाहण्यासाठी अ‍ॅप उघडा.",
	},
	"fellowship_records_to_check": {
		"en": "Records from your fellows are waiting for you to check. Open the app to see them.",
		"hi": "आपके फ़ेलो के रिकॉर्ड आपकी जाँच का इंतज़ार कर रहे हैं। उन्हें देखने के लिए ऐप खोलें।",
		"kn": "ನಿಮ್ಮ ಫೆಲೋಗಳ ದಾಖಲೆಗಳು ನಿಮ್ಮ ಪರಿಶೀಲನೆಗಾಗಿ ಕಾಯುತ್ತಿವೆ. ಅವುಗಳನ್ನು ನೋಡಲು ಆ್ಯಪ್ ತೆರೆಯಿರಿ.",
		"mr": "तुमच्या फेलोंच्या नोंदी तुमच्या तपासणीची वाट पाहत आहेत. त्या पाहण्यासाठी अ‍ॅप उघडा.",
	},
	"fellowship_hearing_tomorrow": {
		"en": "You have a hearing tomorrow. Open the app to see the court and the case.",
		"hi": "कल आपकी एक सुनवाई है। अदालत और मामला देखने के लिए ऐप खोलें।",
		"kn": "ನಾಳೆ ನಿಮಗೆ ಒಂದು ವಿಚಾರಣೆ ಇದೆ. ನ್ಯಾಯಾಲಯ ಮತ್ತು ಪ್ರಕರಣವನ್ನು ನೋಡಲು ಆ್ಯಪ್ ತೆರೆಯಿರಿ.",
		"mr": "उद्या तुमची एक सुनावणी आहे. न्यायालय आणि प्रकरण पाहण्यासाठी अ‍ॅप उघडा.",
	},
	"fellowship_case_update_due": {
		"en": "A hearing date in one of your cases has passed and there is no update yet. Open the app to say what happened and add the next date.",
		"hi": "आपके एक मामले की सुनवाई की तारीख निकल चुकी है और अभी तक कोई अपडेट नहीं है। क्या हुआ, यह बताने और अगली तारीख जोड़ने के लिए ऐप खोलें।",
		"kn": "ನಿಮ್ಮ ಒಂದು ಪ್ರಕರಣದ ವಿಚಾರಣೆಯ ದಿನಾಂಕ ಕಳೆದಿದೆ ಮತ್ತು ಇನ್ನೂ ಅಪ್‌ಡೇಟ್ ಬಂದಿಲ್ಲ. ಏನಾಯಿತು ಎಂದು ತಿಳಿಸಲು ಮತ್ತು ಮುಂದಿನ ದಿನಾಂಕವನ್ನು ಸೇರಿಸಲು ಆ್ಯಪ್ ತೆರೆಯಿರಿ.",
		"mr": "तुमच्या एका प्रकरणाची सुनावणीची तारीख होऊन गेली आहे आणि अजून माहिती भरलेली नाही. काय झाले ते सांगण्यासाठी आणि पुढील तारीख जोडण्यासाठी अ‍ॅप उघडा.",
	},
	"fellowship_record_sent_back": {
		"en": "Your State Manager sent one of your records back with something to fix. Open the app to see what to change.",
		"hi": "आपके स्टेट मैनेजर ने आपका एक रिकॉर्ड सुधार के लिए वापस भेजा है। क्या बदलना है, देखने के लिए ऐप खोलें।",
		"kn": "ನಿಮ್ಮ ರಾಜ್ಯ ವ್ಯವಸ್ಥಾಪಕರು ನಿಮ್ಮ ಒಂದು ದಾಖಲೆಯನ್ನು ಸರಿಪಡಿಸಲು ಹಿಂದೆ ಕಳುಹಿಸಿದ್ದಾರೆ. ಏನನ್ನು ಬದಲಾಯಿಸಬೇಕು ಎಂದು ನೋಡಲು ಆ್ಯಪ್ ತೆರೆಯಿರಿ.",
		"mr": "तुमच्या राज्य व्यवस्थापकांनी तुमची एक नोंद दुरुस्तीसाठी परत पाठवली आहे. काय बदलायचे ते पाहण्यासाठी अ‍ॅप उघडा.",
	},
}
FOOTER = {
	"en": "Turn these off in My account in the app.",
	"hi": "इन्हें ऐप के मेरा खाता में बंद करें।",
	"kn": "ಆ್ಯಪ್‌ನ ನನ್ನ ಖಾತೆಯಲ್ಲಿ ಇವುಗಳನ್ನು ಆಫ್ ಮಾಡಿ.",
	"mr": "अ‍ॅपमधील माझे खाते येथे हे बंद करा.",
}
BUTTON = {"en": "Open the app", "hi": "ऐप खोलें", "kn": "ಆ್ಯಪ್ ತೆರೆಯಿರಿ", "mr": "अ‍ॅप उघडा"}


def conf(key):
	return str(frappe.conf.get(key) or "").strip()


def ready():
	return bool(cint(conf("whatsapp_alerts")) and conf("whatsapp_token") and conf("whatsapp_phone_number_id"))


# ---------- Meta ----------


def _graph(path, payload):
	"""Meta's answer, or the shape of its errors when there was none."""
	try:
		return requests.post(
			f"{GRAPH_URL}/{conf('whatsapp_api_version') or GRAPH_VERSION}/{path}",
			json=payload,
			headers={"Authorization": f"Bearer {conf('whatsapp_token')}"},
			timeout=TIMEOUT,
		).json()
	except (requests.RequestException, ValueError) as e:
		return {"error": {"message": type(e).__name__}}


def post(number, message):
	"""Send one message to a ten-digit number. None when Meta took it, else its error."""
	body = _graph(
		f"{conf('whatsapp_phone_number_id')}/messages",
		{"messaging_product": "whatsapp", "to": f"91{number}", **message},
	)
	return None if body.get("messages") else body.get("error") or {"message": "no answer"}


def describe(error):
	"""For the log: never the token, a number or a code."""
	return f"{error.get('code', '')} {error.get('message', '')}".strip()[:500]


# ---------- alerts ----------


def notify(users, template, path, args=(), quiet_hours=0):
	"""Queue `template` to those of `users` who asked for alerts. `path` is what the
	button opens. With `quiet_hours`, a person gets this one at most that often.
	Never raises: an alert is never a reason to fail the save that caused it."""
	users = sorted({u for u in users if u and u != frappe.session.user})
	if not users or not ready() or frappe.flags.in_import or frappe.flags.in_test:
		return
	try:
		frappe.enqueue(
			"fellowship_tool.nyaaya_fellowship.whatsapp.send",
			queue="short", enqueue_after_commit=True,
			users=users, template=template, path=path, args=args, quiet_hours=quiet_hours,
		)
	except Exception:
		frappe.log_error(title="WhatsApp enqueue failed", message=frappe.get_traceback())


def send(users, template, path, args=(), quiet_hours=0):
	people = frappe.get_all(
		"User",
		filters={"name": ["in", users], "enabled": 1, "whatsapp_alerts": "On"},
		fields=["name", "mobile_no", "language"],
	)
	for p in people:
		number = number_of(p.mobile_no)
		recent = f"whatsapp:{template}:{p.name}"
		if not number or (quiet_hours and frappe.cache.get_value(recent, expires=True)):
			continue
		lang = p.language if p.language in TEMPLATES[template] else FALLBACK
		error = post(number, _message(template, lang, path, args))
		if error and error.get("code") == NO_SUCH_TEMPLATE and lang != FALLBACK:
			# Not approved in this language yet.
			error = post(number, _message(template, FALLBACK, path, args))
		if error:
			frappe.log_error(title="WhatsApp alert not sent", message=f"{template}: {describe(error)}")
			if error.get("code") == BAD_TOKEN:
				return
		elif quiet_hours:
			frappe.cache.set_value(recent, 1, expires_in_sec=quiet_hours * 3600)


def _message(template, lang, path, args):
	link = path.removeprefix("/fellowship/")
	button = {"type": "button", "sub_type": "url", "index": "0", "parameters": [{"type": "text", "text": link}]}
	body = [{"type": "body", "parameters": [{"type": "text", "text": str(a)} for a in args]}] if args else []
	return {
		"type": "template",
		"template": {"name": template, "language": {"code": lang}, "components": [*body, button]},
	}


def number_of(mobile):
	from fellowship_tool.nyaaya_fellowship.otp import normalised

	return normalised(mobile)


# ---------- the person's choice ----------


def choice(user):
	"""'On', 'Off', '' when never asked, or None when alerts cannot reach them."""
	row = frappe.db.get_value("User", user, ["mobile_no", "whatsapp_alerts"], as_dict=True)
	return (row.whatsapp_alerts or "") if ready() and row and number_of(row.mobile_no) else None


@frappe.whitelist(methods=["POST"])
def choose(on):
	if frappe.session.user == "Guest":
		frappe.throw(_("Log in first."), frappe.PermissionError)
	value = "On" if cint(on) else "Off"
	frappe.db.set_value("User", frappe.session.user, "whatsapp_alerts", value, update_modified=False)
	return value


# ---------- setting up ----------


@frappe.whitelist(methods=["POST"])
def create_templates():
	"""Send every template to Meta for approval. Safe to run again: Meta refuses
	the ones it already has, and the answer says so."""
	frappe.only_for("System Manager")
	account = conf("whatsapp_business_account_id")
	if not account or not conf("whatsapp_token"):
		frappe.throw(_("Set whatsapp_business_account_id and whatsapp_token in site config first."))
	out = {}
	for name, texts in TEMPLATES.items():
		for lang, text in texts.items():
			body = {"type": "BODY", "text": text}
			if "{{1}}" in text:
				body["example"] = {"body_text": [["5", "3"]]}
			answer = _graph(f"{account}/message_templates", {
				"name": name, "language": lang, "category": "UTILITY",
				"components": [
					body,
					{"type": "FOOTER", "text": FOOTER[lang]},
					{"type": "BUTTONS", "buttons": [{
						"type": "URL", "text": BUTTON[lang], "url": get_url("/fellowship/{{1}}"),
						"example": [get_url("/fellowship/calendar")],
					}]},
				],
			})
			error = answer.get("error")
			out[f"{name} ({lang})"] = error.get("error_user_msg") or describe(error) if error else answer.get("status")
	return out
