"""Invoices and reimbursements, from sending one in to getting paid.

A fellow's claim is approved by their State Manager, a State Manager's by the
Central Team. Only then does the finance team see it, pay it outside the app and
mark it paid. Each step tells the people waiting on it.

Full account numbers leave the server only for the finance team (and the desk's
admins); everyone else, approvers included, sees the last four digits. The
finance team in turn never sees which client a claim was about.
"""

import io
import re
import zipfile

import frappe
from frappe import _
from frappe.utils import cint, flt, get_last_day, now_datetime

from fellowship_tool.nyaaya_fellowship import notify, push
from fellowship_tool.nyaaya_fellowship.doctype.finance_claim.finance_claim import RECORD_OF
from fellowship_tool.nyaaya_fellowship.permissions import NATIONAL_ROLES, assigned_state, is_unrestricted
from fellowship_tool.nyaaya_fellowship.records import DATE_FIELD, SLUG, TITLE_FIELD
from fellowship_tool.nyaaya_fellowship.setup import CENTRAL_ROLE, FELLOW_ROLE, FINANCE_ROLE, MANAGER_ROLE

CLAIM, ACCOUNT = "Finance Claim", "Bank Account Detail"
SUBMITTED, SENT_BACK, APPROVED, PAID = "Submitted", "Sent back", "Approved", "Paid"
# One download at most: enough for a month of 150 fellows, small enough to build in a request.
MAX_DOWNLOAD = 300
FIELDS = (
	"name", "claim_type", "person", "state", "from_manager", "invoice_date", "category", "record_doctype",
	"record_name", "amount", "account", "status", "reason", "submitted_on", "decided_by", "decided_on",
	"paid_by", "paid_on", "modified",
)


def _roles():
	return set(frappe.get_roles())


def _pays():
	return FINANCE_ROLE in _roles() or is_unrestricted(frappe.session.user)


def _national():
	return bool(_roles() & set(NATIONAL_ROLES)) or is_unrestricted(frappe.session.user)


def _may_decide(claim):
	if claim.person == frappe.session.user:
		return False
	if is_unrestricted(frappe.session.user):
		return True
	if claim.from_manager:
		return _national()
	return MANAGER_ROLE in _roles() and claim.state == assigned_state(frappe.session.user)


# ---------- a person's own claims and accounts ----------


@frappe.whitelist()
def mine():
	user = frappe.session.user
	rows = frappe.get_all(CLAIM, filters={"person": user}, fields=FIELDS, order_by="submitted_on desc", limit=200)
	return {"accounts": _accounts(user), "claims": _described(rows)}


def _accounts(user):
	return frappe.get_all(
		ACCOUNT, filters={"user": user, "retired": 0},
		fields=["name", "account_name", "last_four", "ifsc", "is_default"], order_by="is_default desc, creation asc",
	)


@frappe.whitelist(methods=["POST"])
def save_account(account_name, account_number, ifsc, name=None, is_default=0):
	"""Add an account, or correct one. A correction makes a new entry and retires
	the old: paid claims must keep saying where the money really went."""
	user = frappe.session.user
	if not _roles() & {FELLOW_ROLE, MANAGER_ROLE}:
		frappe.throw(_("Only fellows and State Managers are paid through the app."), frappe.PermissionError)
	old = frappe.get_doc(ACCOUNT, name) if name else None
	if old and (old.user != user or old.retired):
		frappe.throw(_("This is not your account."), frappe.PermissionError)
	first = not frappe.db.exists(ACCOUNT, {"user": user, "retired": 0})
	default = cint(is_default) or first or (old and old.is_default)
	if default:
		frappe.db.set_value(ACCOUNT, {"user": user}, "is_default", 0)
	new = frappe.get_doc({
		"doctype": ACCOUNT, "user": user, "account_name": account_name, "account_number": account_number,
		"ifsc": ifsc, "is_default": int(bool(default)),
	}).insert(ignore_permissions=True)
	if old:
		old.db_set({"retired": 1, "is_default": 0})
		for claim in frappe.get_all(CLAIM, filters={"account": old.name, "status": ("!=", PAID)}, pluck="name"):
			frappe.db.set_value(CLAIM, claim, "account", new.name)
	# Sent before there was an account: these can now be paid.
	for claim in frappe.get_all(CLAIM, filters={"person": user, "account": ("is", "not set"), "status": ("!=", PAID)}, pluck="name"):
		frappe.db.set_value(CLAIM, claim, "account", new.name)
	return _accounts(user)


@frappe.whitelist()
def my_records():
	"""The caller's own records each category can be claimed for, newest first."""
	out = {}
	for category, doctype in RECORD_OF.items():
		if not doctype:
			continue
		filters = {"fellow": frappe.session.user}
		if doctype == "LLP Session":
			filters["status"] = ("!=", "Planned")
		out[category] = [
			{"value": r.name, "title": r.title or r.name, "date": str(r.date or "")}
			for r in frappe.get_all(
				doctype, filters=filters, limit=200, order_by=f"`{DATE_FIELD[doctype]}` desc",
				fields=["name", f"`{TITLE_FIELD[doctype]}` as title", f"`{DATE_FIELD[doctype]}` as date"],
			)
		]
	return out


@frappe.whitelist(methods=["POST"])
def send_again(name, amount=None, invoice_date=None, account=None):
	"""The owner corrected a claim: one that was sent back, or one nobody has approved yet.
	New files are already uploaded."""
	doc = frappe.get_doc(CLAIM, name, for_update=True)
	if doc.person != frappe.session.user:
		frappe.throw(_("Only the person who sent this can change it."), frappe.PermissionError)
	if doc.status not in (SUBMITTED, SENT_BACK):
		frappe.throw(_("This is already approved, so it cannot be changed."))
	if amount is not None:
		doc.amount = flt(amount)
	if invoice_date:
		doc.invoice_date = invoice_date
	if account:
		doc.account = account
	doc.save()
	if doc.status == SENT_BACK:
		_move(doc, SUBMITTED, reason=None, submitted_on=now_datetime(), decided_by=None, decided_on=None)
		tell_approvers(doc)
	return {"status": doc.status}


# ---------- approving and paying ----------


def _view(view):
	"""What each tab of the office list holds."""
	user = frappe.session.user
	if view == "pay" and _pays():
		return {"status": APPROVED}
	if view == "paid" and _pays():
		return {"status": PAID}
	if view == "approve":
		if _national():
			return {"from_manager": 1, "status": SUBMITTED, "person": ("!=", user)}
		if MANAGER_ROLE in _roles():
			return {"from_manager": 0, "status": SUBMITTED, "person": ("!=", user)}
	if view == "all" and (_national() or MANAGER_ROLE in _roles()):
		return {"person": ("!=", user)}
	frappe.throw(_("You cannot open this list."), frappe.PermissionError)


def _filters(view, state=None, person=None, claim_type=None, category=None, status=None, month=None):
	out = [[k, *v] if isinstance(v, tuple) else [k, "=", v] for k, v in _view(view).items()]
	for field, value in (("state", state), ("person", person), ("claim_type", claim_type), ("category", category), ("status", status)):
		if value:
			out.append([field, "=", value])
	if month:
		# The finance team works by when it was approved, everyone else by when it was sent.
		if not re.fullmatch(r"\d{4}-\d{2}", month):
			frappe.throw(_("Choose a month."))
		field = "decided_on" if view in ("pay", "paid") else "submitted_on"
		out.append([field, "between", [f"{month}-01", str(get_last_day(f"{month}-01"))]])
	return out


@frappe.whitelist()
def claims(view, state=None, person=None, claim_type=None, category=None, status=None, month=None):
	filters = _filters(view, state, person, claim_type, category, status, month)
	rows = frappe.get_list(CLAIM, filters=filters, fields=FIELDS, order_by="submitted_on desc", limit=500)
	everyone = frappe.get_list(CLAIM, filters=_filters(view), fields=["person"], group_by="person", limit=0)
	names = _names([r.person for r in everyone])
	tab = "pay" if _pays() and not _national() else "approve"
	return {
		"rows": _described(rows, full_account=_pays() and view in ("pay", "paid")),
		"people": sorted(({"value": u, "label": n} for u, n in names.items()), key=lambda p: p["label"].lower()),
		"states": frappe.get_all("State", pluck="name", order_by="name"),
		"waiting": frappe.get_list(CLAIM, filters=_filters(tab), fields=["count(name) as n"])[0].n,
		"total": frappe.get_list(CLAIM, filters=filters, fields=["count(name) as n"])[0].n,
	}


@frappe.whitelist()
def claim(name):
	doc = frappe.get_doc(CLAIM, name)
	doc.check_permission("read")
	own = doc.person == frappe.session.user
	row = _described([frappe._dict({f: doc.get(f) for f in FIELDS})], full_account=_pays())[0]
	row.update({
		"files": _files(name),
		"own": own,
		"can_decide": doc.status == SUBMITTED and _may_decide(doc),
		"can_pay": doc.status == APPROVED and _pays() and not own,
		"can_fix": own and doc.status == SENT_BACK,
		"can_change": own and doc.status == SUBMITTED,
	})
	if doc.record_name and (own or _may_decide(doc)) and frappe.db.exists(doc.record_doctype, doc.record_name):
		row["record_link"] = f"/records/{SLUG[doc.record_doctype]}/{doc.record_name}"
	return row


@frappe.whitelist(methods=["POST"])
def approve(names, seen=None):
	"""`seen` is {claim: modified} as the approver had it: a claim changed since must be looked at again."""
	seen = frappe.parse_json(seen) if isinstance(seen, str) else (seen or {})

	def step(doc):
		if doc.name in seen and str(doc.modified) != str(seen[doc.name]):
			frappe.throw(_("This changed after you opened it. Open it again, then approve."))
		_approve(doc)

	return _each(names, step)


def _approve(doc):
	if not _may_decide(doc):
		frappe.throw(_("You cannot approve this one."), frappe.PermissionError)
	if doc.status != SUBMITTED:
		frappe.throw(_("Only something waiting for approval can be approved."))
	if not _files(doc.name):
		frappe.throw(_("{0} has no file yet. Its upload may still be on the way.").format(frappe.utils.get_fullname(doc.person)))
	_move(doc, APPROVED, reason=None, decided_by=frappe.session.user, decided_on=now_datetime())
	push.notify([doc.person], "Approved for payment", "Your claim is approved. The finance team will pay it.", f"/fellowship/finance/{doc.name}")
	push.notify(_with_role(FINANCE_ROLE), "New payment to make", "A claim was approved for payment.", "/fellowship/office/payments")


@frappe.whitelist(methods=["POST"])
def send_back(name, reason):
	reason = str(reason or "").strip()
	if not reason:
		frappe.throw(_("Say what needs fixing."))
	doc = frappe.get_doc(CLAIM, name, for_update=True)
	if not _may_decide(doc):
		frappe.throw(_("You cannot send this one back."), frappe.PermissionError)
	if doc.status != SUBMITTED:
		frappe.throw(_("Only something waiting for approval can be sent back."))
	_move(doc, SENT_BACK, reason=reason, decided_by=frappe.session.user, decided_on=now_datetime())
	push.notify([doc.person], "Claim sent back", "Your claim needs a fix before it can be paid.", f"/fellowship/finance/{doc.name}")
	return {"status": doc.status}


@frappe.whitelist(methods=["POST"])
def mark_paid(names):
	return _each(names, _pay)


def _pay(doc):
	if not _pays() or doc.person == frappe.session.user:
		frappe.throw(_("Only the finance team marks payments."), frappe.PermissionError)
	if doc.status != APPROVED:
		frappe.throw(_("Only an approved claim can be marked as paid."))
	_move(doc, PAID, paid_by=frappe.session.user, paid_on=now_datetime())
	push.notify([doc.person], "Payment made", "The finance team marked your claim as paid.", f"/fellowship/finance/{doc.name}")
	push.notify({doc.decided_by} | _with_role(CENTRAL_ROLE), "Payment made", "The finance team marked a claim as paid.", f"/fellowship/office/finance/{doc.name}")


def _each(names, step):
	"""All or nothing: one refusal rolls the request back, so a bulk action never half happens."""
	names = frappe.parse_json(names) if isinstance(names, str) else names
	if not isinstance(names, list) or not names:
		frappe.throw(_("Choose at least one."))
	for name in sorted(set(names)):
		step(frappe.get_doc(CLAIM, name, for_update=True))
	return {"done": len(set(names))}


def _move(doc, status, **values):
	doc.flags.finance_move = True
	doc.update({"status": status, **values})
	doc.save(ignore_permissions=True)
	doc.flags.finance_move = False


def _with_role(role):
	return set(frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent")) & set(
		frappe.get_all("User", filters={"enabled": 1}, pluck="name")
	)


def tell_approvers(doc, method=None):
	"""`after_insert`, and again when a claim that was sent back returns."""
	to = _with_role(CENTRAL_ROLE) if doc.from_manager else notify.managers_of(doc.state)
	push.notify(to, "New claim to approve", "An invoice or a reimbursement is waiting for you.", f"/fellowship/office/finance/{doc.name}")


def waiting():
	"""For the badge: claims to approve, and the caller's own that came back."""
	roles = _roles()
	out = {"to_approve": 0, "sent_back": 0}
	if MANAGER_ROLE in roles or _national():
		out["to_approve"] = frappe.get_list(CLAIM, filters=_filters("approve"), fields=["count(name) as n"])[0].n
	if roles & {FELLOW_ROLE, MANAGER_ROLE}:
		out["sent_back"] = frappe.db.count(CLAIM, {"person": frappe.session.user, "status": SENT_BACK})
	return out


# ---------- downloads ----------


@frappe.whitelist()
def download(view, names=None, **filters):
	"""A zip: one sheet listing the claims, and a folder of files for each."""
	filters = _filters(view, **{k: v for k, v in filters.items() if k in ("state", "person", "claim_type", "category", "status", "month")})
	names = frappe.parse_json(names) if names else None
	if names:
		filters.append(["name", "in", names])
	rows = frappe.get_list(CLAIM, filters=filters, fields=FIELDS, order_by="submitted_on asc", limit=MAX_DOWNLOAD + 1)
	if not rows:
		frappe.throw(_("Nothing to download."))
	if len(rows) > MAX_DOWNLOAD:
		frappe.throw(_("That is more than {0}. Filter by month or state first.").format(MAX_DOWNLOAD))
	full = _pays()
	out = io.BytesIO()
	with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
		described = _described(rows, full_account=full)
		z.writestr("claims.xlsx", _sheet(described).getvalue())
		for row in described:
			folder = _safe(f"{row['name']} {row['person_name']}")
			for i, f in enumerate(_files(row["name"]), 1):
				content = frappe.get_doc("File", f["id"]).get_content()
				z.writestr(f"{folder}/{i} {_safe(f['name'])}", content if isinstance(content, bytes) else content.encode())
	frappe.response.update({"type": "download", "filename": "claims.zip", "filecontent": out.getvalue(), "content_type": "application/zip"})


def _sheet(rows):
	from frappe.utils.xlsxutils import make_xlsx  # slow to load, and only a download needs it

	head = [_("Number"), _("From"), _("State"), _("Type"), _("What it was for"), _("Invoice date"), _("Amount"),
		_("Status"), _("Submitted on"), _("Approved by"), _("Paid on"), _("Name on the account"), _("Account number"), _("IFSC code")]
	body = [
		[r["name"], r["person_name"], r["state"], _(r["claim_type"]), _(r["category"] or ""), r["invoice_date"], r["amount"] or "",
			_(r["status"]), r["submitted_on"][:10], r["decided_by_name"] if r["status"] in (APPROVED, PAID) else "", r["paid_on"][:10],
			*_bank_cells(r["account"])]
		for r in rows
	]
	# Text a person typed must not run as a formula when the sheet is opened.
	body = [[f"'{c}" if isinstance(c, str) and c[:1] in "=+-@" and c else c for c in row] for row in body]
	return make_xlsx([head, *body], "Claims")


def _bank_cells(a):
	if not a["name"]:
		return ["", "", ""]
	return [a["account_name"], a.get("account_number") or f"···· {a['last_four']}", a["ifsc"]]


def _safe(name):
	return re.sub(r"[^\w .()-]+", "_", name).strip(" .")[:100] or "file"


# ---------- describing a claim ----------


def _files(name):
	return [
		{"id": f.name, "name": f.file_name, "url": f.file_url, "size": f.file_size}
		for f in frappe.get_all(
			"File", filters={"attached_to_doctype": CLAIM, "attached_to_name": name, "is_folder": 0},
			fields=["name", "file_name", "file_url", "file_size"], order_by="creation asc",
		)
	]


def _names(users):
	users = {u for u in users if u}
	return dict(frappe.get_all("User", filters={"name": ("in", users or [""])}, fields=["name", "full_name"], as_list=True))


def _described(rows, full_account=False):
	names = _names([r[k] for r in rows for k in ("person", "decided_by", "paid_by")])
	accounts = {a.name: a for a in frappe.get_all(
		ACCOUNT, filters={"name": ("in", {r.account for r in rows} or [""])},
		fields=["name", "account_name", "last_four", "ifsc", "creation"],
	)}
	files = dict(frappe.get_all("File", filters={"attached_to_doctype": CLAIM, "attached_to_name": ("in", [r.name for r in rows] or [""])},
		fields=["attached_to_name", "count(name) as n"], group_by="attached_to_name", as_list=True))
	# A counselling record is titled with the client's name: not for the people who only pay.
	titles = {} if _pays() and not _national() else _record_titles(rows)
	out = []
	for r in rows:
		a = accounts.get(r.account) or frappe._dict()
		account = {"name": a.name, "account_name": a.account_name, "last_four": a.last_four, "ifsc": a.ifsc}
		if full_account and a.name:
			account["account_number"] = frappe.get_doc(ACCOUNT, a.name).get_password("account_number")
			account["changed"] = bool(r.decided_on and r.status == APPROVED and a.creation > r.decided_on)
		out.append({
			**{k: r[k] for k in ("name", "claim_type", "person", "state", "from_manager", "category", "status", "reason")},
			"amount": flt(r.amount),
			"invoice_date": str(r.invoice_date or ""),
			"modified": str(r.modified),
			**{k: str(r[k] or "")[:19] for k in ("submitted_on", "decided_on", "paid_on")},
			"person_name": names.get(r.person) or r.person,
			"decided_by_name": names.get(r.decided_by) or "",
			"paid_by_name": names.get(r.paid_by) or "",
			"about": titles.get((r.record_doctype, r.record_name)) or "",
			"file_count": files.get(r.name, 0),
			"account": account,
		})
	return out


def _record_titles(rows):
	wanted = {}
	for r in rows:
		if r.record_name:
			wanted.setdefault(r.record_doctype, set()).add(r.record_name)
	return {
		(doctype, d.name): d.title
		for doctype, found in wanted.items()
		for d in frappe.get_all(doctype, filters={"name": ("in", found)}, fields=["name", f"`{TITLE_FIELD[doctype]}` as title"])
	}
