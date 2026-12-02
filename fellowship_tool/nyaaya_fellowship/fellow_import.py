"""Bulk-add fellows from a spreadsheet.

Three steps, and the server keeps nothing between them: `template` hands out the
file, `check` reads an upload and reports every row without creating anything,
`add` takes back the rows the check called ready, checks them again, and creates
the accounts. The upload is read from memory and dropped — it holds mobile
numbers and Bar Council IDs, so it is never written to disk or attached.

Who may use it is decided here, not by hiding a button: Project Managers and IT
add anyone to any state; a State Manager adds fellows to their own state only.
"""

import csv
import io
from difflib import get_close_matches

import frappe
from frappe import _
from frappe.utils import validate_email_address

from fellowship_tool.nyaaya_fellowship.onboarding import _normalise_mobile
from fellowship_tool.nyaaya_fellowship.permissions import assigned_state
from fellowship_tool.nyaaya_fellowship.roster import email_for
from fellowship_tool.nyaaya_fellowship.setup import (
	ADMIN_ROLES,
	COORDINATOR_ROLE,
	FELLOW_ROLE,
	MANAGER_ROLE,
)

MAX_ROWS = 500

# Header text is the contract with the person filling the sheet; `FIELD` maps it
# to the key used everywhere after the read.
COLUMNS = (
	("Full name", "full_name"),
	("Mobile number", "mobile"),
	("Email", "email"),
	("Bar Council ID", "bar_council_id"),
	("Role", "role"),
	("State", "state"),
	("District", "district"),
	("Language", "language"),
	("Coordinator email", "coordinator"),
)
FIELD = dict(COLUMNS)

ADMIN_CAN_ADD = (FELLOW_ROLE, COORDINATOR_ROLE, MANAGER_ROLE)


@frappe.whitelist()
def template(fmt="xlsx"):
	allowed, state = _who()
	states, districts = _places(state)
	if fmt == "csv":
		out = io.StringIO()
		writer = csv.writer(out)
		writer.writerow([name for name, _field in COLUMNS])
		writer.writerow(_example(allowed, states, districts))
		_send("fellows-template.csv", ("﻿" + out.getvalue()).encode("utf-8"))
		return
	_send("fellows-template.xlsx", _workbook(allowed, states, districts))


@frappe.whitelist(methods=["POST"])
def check():
	"""Read the upload and report every row. Creates nothing."""
	allowed, state = _who()
	upload = frappe.request.files.get("file")
	if not upload:
		frappe.throw(_("Choose a file to upload."))
	rows = read_rows(upload.filename, upload.read())
	return _report(check_rows(rows, _reference(allowed, state)))


@frappe.whitelist(methods=["POST"])
def recheck(rows):
	"""The same report for rows the person has corrected on screen."""
	allowed, state = _who()
	rows = _rows_param(rows)
	return _report(check_rows(rows, _reference(allowed, state)))


@frappe.whitelist(methods=["POST"])
def add(rows):
	"""Create the accounts for the rows the check called ready; skip the rest."""
	allowed, state = _who()
	rows = _rows_param(rows)
	ref = _reference(allowed, state)
	checked = check_rows(rows, ref)
	added, skipped = [], []
	for row in checked:
		if row["errors"]:
			skipped.append(_skipped(row, row["errors"][0]))
			continue
		frappe.db.savepoint("fellow_row")
		try:
			_create_user(row, ref["languages"])
		except frappe.ValidationError as e:
			frappe.db.rollback(save_point="fellow_row")
			skipped.append(_skipped(row, str(e)))
			continue
		added.append({"full_name": row["full_name"], "mobile": row["mobile"], "district": row["district"],
			"state": row["state"]})
	return {"added": added, "skipped": skipped}


def _rows_param(rows):
	rows = frappe.parse_json(rows)
	if not isinstance(rows, list) or len(rows) > MAX_ROWS:
		frappe.throw(_("Send at most {0} rows.").format(MAX_ROWS))
	return rows


def read_rows(filename, content):
	"""Spreadsheet rows as dicts keyed by `FIELD`, each with its row number in the file."""
	name = (filename or "").lower()
	if name.endswith(".xlsx"):
		table = _xlsx_table(content)
	elif name.endswith(".csv"):
		table = list(csv.reader(io.StringIO(content.decode("utf-8-sig"))))
	else:
		frappe.throw(_("That is not an Excel or CSV file. Upload the Excel template or a CSV file."))

	if not table:
		frappe.throw(_("The file is empty."))
	header = [str(cell or "").strip() for cell in table[0]]
	missing = [name for name, _field in COLUMNS if name not in header]
	if missing:
		frappe.throw(_("These columns are missing: {0}. Download the template again and copy your rows into it.").format(
			", ".join(missing)))
	where = {FIELD[name]: header.index(name) for name, _field in COLUMNS}

	rows = []
	for number, cells in enumerate(table[1:], start=2):
		row = {field: _cell(cells, at) for field, at in where.items()}
		if any(row.values()):
			rows.append({"row": number, **row})
	if len(rows) > MAX_ROWS:
		frappe.throw(_("The file has {0} rows. Upload at most {1} at a time.").format(len(rows), MAX_ROWS))
	return rows


def check_rows(rows, ref):
	"""Attach `errors` (and a district `suggestion`) to every row. Pure: all lookups arrive in `ref`."""
	seen_mobile, seen_email = set(), set()
	out = []
	for row in rows:
		row = {field: _clean(row.get(field)) for field in FIELD.values()} | {"row": row.get("row")}
		row["role"] = row["role"] or FELLOW_ROLE
		errors = []

		if not row["full_name"]:
			errors.append(_("Full name is missing"))
		errors += _check_mobile(row, ref, seen_mobile)
		if _valid_mobile(row["mobile"]):
			row["mobile"] = _normalise_mobile(row["mobile"])
		errors += _check_email(row, ref, seen_email)
		if row["role"] not in ref["roles"]:
			errors.append(_("Role must be one of: {0}").format(", ".join(ref["roles"])))
		elif row["role"] == FELLOW_ROLE and not row["bar_council_id"]:
			errors.append(_("Bar Council ID is missing"))
		suggestion = _check_place(row, ref, errors)
		if row["language"] and row["language"] not in ref["languages"]:
			errors.append(_("Language not found"))
		if row["coordinator"] and row["coordinator"].lower() not in ref["coordinators"]:
			errors.append(_("Coordinator email is not a Coordinator account"))

		out.append(row | {"errors": errors, "suggestion": suggestion})
	return out


def _check_mobile(row, ref, seen):
	if not _valid_mobile(row["mobile"]):
		return [_("Mobile needs 10 digits")]
	last10 = _digits(row["mobile"])[-10:]
	if last10 in seen:
		return [_("Mobile number appears twice in this file")]
	seen.add(last10)
	if last10 in ref["mobiles"]:
		return [_("Mobile number already has an account")]
	return []


def _check_email(row, ref, seen):
	email = (row["email"] or email_for(row["full_name"], None)).lower()
	if row["email"] and not validate_email_address(row["email"]):
		return [_("Email is not valid")]
	if email in seen:
		return [_("Email appears twice in this file")]
	seen.add(email)
	if email in ref["emails"]:
		return [_("An account with this email already exists") if row["email"]
			else _("An account with this name already exists. Add an email to tell them apart")]
	return []


def _check_place(row, ref, errors):
	"""State, then district within it. Returns the closest district name when one is near."""
	state, district = row["state"], row["district"]
	if state not in ref["states"]:
		errors.append(_("State must be one of: {0}").format(", ".join(ref["states"])))
		return None
	if district in ref["states"][state]:
		return None
	errors.append(_("District not found"))
	close = get_close_matches(district, ref["states"][state], n=1, cutoff=0.6) if district else []
	return close[0] if close else None


def _report(rows):
	ready = [r for r in rows if not r["errors"]]
	return {"rows": rows, "ready": len(ready), "problems": len(rows) - len(ready)}


def _skipped(row, reason):
	return {"row": row["row"], "full_name": row["full_name"], "reason": reason}


def _create_user(row, languages):
	extra = {}
	if row["language"]:
		extra["language"] = languages[row["language"]]
	if row["coordinator"]:
		extra["assigned_coordinator"] = frappe.db.get_value("User", {"email": row["coordinator"]}, "name")
	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": row["email"] or email_for(row["full_name"], None),
			"first_name": row["full_name"],
			"mobile_no": row["mobile"],
			"bar_council_id": row["bar_council_id"],
			"assigned_state": row["state"],
			"location": row["district"],
			"send_welcome_email": 0,
			"user_type": "System User",
			**extra,
		}
	)
	user.append("roles", {"role": row["role"]})
	user.insert(ignore_permissions=True)


def _who():
	"""(roles the caller may add, the one state they are limited to, or None)."""
	roles = set(frappe.get_roles())
	if frappe.session.user == "Administrator" or roles & set(ADMIN_ROLES):
		return ADMIN_CAN_ADD, None
	if MANAGER_ROLE in roles:
		state = assigned_state(frappe.session.user)
		if state:
			return (FELLOW_ROLE,), state
	frappe.throw(_("Only a Project Manager or a State Manager can add fellows."), frappe.PermissionError)


def _places(state):
	"""{state: [districts]} the caller may use."""
	filters = {"state": state} if state else {}
	places = {}
	for row in frappe.get_all("District", filters=filters, fields=["state", "district_name"],
			order_by="state, district_name"):
		places.setdefault(row.state, []).append(row.district_name)
	for name in frappe.get_all("State", filters={"name": state} if state else {}, pluck="name"):
		places.setdefault(name, [])
	return sorted(places), places


def _reference(allowed, state):
	_names, places = _places(state)
	users = frappe.get_all("User", fields=["email", "mobile_no"], filters={"user_type": "System User"})
	return {
		"roles": allowed,
		"states": places,
		"languages": _languages(),
		"mobiles": {_digits(u.mobile_no)[-10:] for u in users if u.mobile_no},
		"emails": {u.email.lower() for u in users},
		"coordinators": {u.lower() for u in frappe.get_all(
			"Has Role", filters={"role": COORDINATOR_ROLE, "parenttype": "User"}, pluck="parent")},
	}


def _languages():
	"""Language name as written in the template → the code User.language stores."""
	return {row.language_name: row.name for row in frappe.get_all(
		"Language", filters={"enabled": 1}, fields=["name", "language_name"])}


def _example(allowed, states, districts):
	state = states[0] if states else ""
	return ["Example Name", "9876543210", "example@email.com", "KAR/1234/2020", allowed[0], state,
		(districts.get(state) or [""])[0], "", ""]


def _workbook(allowed, states, places):
	from openpyxl import Workbook
	from openpyxl.styles import Font
	from openpyxl.worksheet.datavalidation import DataValidation

	book = Workbook()
	sheet = book.active
	sheet.title = "Fellows"
	sheet.append([name for name, _field in COLUMNS])
	sheet.append(_example(allowed, states, places))
	for cell in sheet[1]:
		cell.font = Font(bold=True)
	for letter in "ABCDEFGHI":
		sheet.column_dimensions[letter].width = 22

	lists = book.create_sheet("Lists")
	districts = [d for s in states for d in places[s]]
	for column, values in enumerate((allowed, states, districts, sorted(_languages())), start=1):
		lists.cell(row=1, column=column, value=("Role", "State", "District", "Language")[column - 1]).font = Font(bold=True)
		for at, value in enumerate(values, start=2):
			lists.cell(row=at, column=column, value=value)

	for target, column, count in (("E", "A", len(allowed)), ("F", "B", len(states)),
			("G", "C", len(districts)), ("H", "D", len(_languages()))):
		if not count:
			continue
		rule = DataValidation(type="list", formula1=f"=Lists!${column}$2:${column}${count + 1}", allow_blank=True)
		sheet.add_data_validation(rule)
		rule.add(f"{target}2:{target}{MAX_ROWS + 1}")

	out = io.BytesIO()
	book.save(out)
	return out.getvalue()


def _send(filename, content):
	frappe.response["filename"] = filename
	frappe.response["filecontent"] = content
	frappe.response["type"] = "download"


def _xlsx_table(content):
	from openpyxl import load_workbook

	try:
		book = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
	except Exception:
		frappe.throw(_("That is not an Excel or CSV file. Upload the Excel template or a CSV file."))
	sheet = book["Fellows"] if "Fellows" in book.sheetnames else book.worksheets[0]
	return [list(r) for r in sheet.iter_rows(values_only=True)]


def _cell(cells, at):
	value = cells[at] if at < len(cells) else None
	# Excel stores a typed phone number as a float: 9876543210.0, not "9876543210".
	if isinstance(value, float) and value.is_integer():
		value = int(value)
	return "" if value is None else str(value).strip()


def _clean(value):
	return "" if value is None else str(value).strip()


def _valid_mobile(value):
	digits = _digits(value)
	return len(digits) == 10 or (len(digits) == 12 and digits.startswith("91"))


def _digits(value):
	return "".join(ch for ch in str(value or "") if ch.isdigit())
