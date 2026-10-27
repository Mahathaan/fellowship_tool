import frappe, random, requests
from datetime import timedelta
from frappe.utils import now_datetime, get_datetime
from frappe import _


@frappe.whitelist(allow_guest=True)
def send_otp(mobile_no):
    if not frappe.db.exists("User", {"mobile_no": mobile_no}):
        frappe.throw(_("Number not registered"))
    code = str(random.randint(100000, 999999))
    doc = frappe.get_doc({
        "doctype": "OTP Request",
        "mobile_number": mobile_no,
        "otp_code": code,
        "expires_at": now_datetime() + timedelta(minutes=5),
        "verified": 0, "attempts": 0
    })
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    _send_via_glific(mobile_no, code)
    return {"status": "sent"}


@frappe.whitelist(allow_guest=True)
def verify_otp(mobile_no, otp_code):
    row = frappe.get_all("OTP Request",
        filters={"mobile_number": mobile_no, "verified": 0},
        order_by="creation desc", limit=1)
    if not row:
        frappe.throw(_("No OTP found"))
    doc = frappe.get_doc("OTP Request", row[0].name)
    if now_datetime() > get_datetime(doc.expires_at):
        frappe.throw(_("OTP expired"))
    if doc.otp_code != otp_code:
        doc.attempts += 1
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        frappe.throw(_("Invalid OTP"))
    doc.verified = 1
    doc.save(ignore_permissions=True)
    user = frappe.db.get_value("User", {"mobile_no": mobile_no}, "name")
    frappe.local.login_manager.login_as(user)
    frappe.db.commit()
    return {"status": "verified", "user": user}


# ---------- Awareness form ----------

@frappe.whitelist()
def awareness_form_options():
    """Everything the Awareness form needs to render, in one request.

    One call rather than four: fellows load this on 2G, and every round trip
    costs them. Dropdown values are read off the DocType meta so they can never
    drift from the schema. `state` is not on the form — it rides along so the
    saved session lands in the right state's scope.
    """
    meta = frappe.get_meta("LLP Session")

    def select_options(fieldname):
        raw = meta.get_field(fieldname).options or ""
        return [line for line in raw.split("\n") if line]

    user = frappe.session.user
    return {
        "fellow": user,
        "fellow_name": frappe.utils.get_fullname(user),
        "state": frappe.db.get_value("User", user, "assigned_state") or "",
        "kind_of_engagement": select_options("kind_of_engagement"),
        "participants_profile": select_options("participants_profile"),
        "follow_up_required": select_options("follow_up_required"),
        "follow_up_steps": select_options("follow_up_steps"),
    }


# ---------- Glific ----------

def _glific_conf():
    return (frappe.conf.get("glific_url"), frappe.conf.get("glific_phone"),
            frappe.conf.get("glific_password"), frappe.conf.get("glific_template_id"))

def _get_glific_token():
    url, phone, password, _tid = _glific_conf()
    r = requests.post(f"{url}/api/v1/session",
        json={"user": {"phone": phone, "password": password}}, timeout=15)
    r.raise_for_status()
    return r.json()["data"]["access_token"]

def _gql(url, token, query, variables):
    r = requests.post(f"{url}/api",
        headers={"authorization": token, "Content-Type": "application/json"},
        json={"query": query, "variables": variables}, timeout=15)
    r.raise_for_status()
    return r.json()

def _send_via_glific(mobile_no, code):
    frappe.log_error(f"OTP for {mobile_no}: {code}", "OTP Debug")  # dev fallback
    try:
        url, _phone, _pw, template_id = _glific_conf()
        token = _get_glific_token()

        opt_q = """mutation optinContact($phone: String!) {
          optinContact(phone: $phone) { contact { id phone } errors { message } }
        }"""
        cres = _gql(url, token, opt_q, {"phone": mobile_no})
        cid = cres["data"]["optinContact"]["contact"]["id"]

        send_q = """mutation sendHsm($cid: ID!, $tid: ID!, $params: [String]!) {
          sendHsmMessage(templateId: $tid, receiverId: $cid, parameters: $params) {
            message { id } errors { message }
          }
        }"""
        sres = _gql(url, token, send_q, {"cid": cid, "tid": str(template_id), "params": [code]})
        if sres["data"]["sendHsmMessage"]["errors"]:
            raise Exception(sres["data"]["sendHsmMessage"]["errors"])
        return True
    except Exception as e:
        frappe.log_error(f"Glific send failed: {e}", "OTP Debug")
        return False