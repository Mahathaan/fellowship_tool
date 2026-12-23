"""The choice lists a State Manager keeps for their own state.

Options live in their own DocTypes (Engagement Kind and friends). One with no
`states` rows is shared by every state; one whose only state is this one belongs
to this state. A state turns a shared option off for itself through `hidden_in`,
so other states never notice. Renaming a shared option would rename it for
everyone, so it makes a copy for this state instead and hides the original here.

Every call checks the role and state server-side and then writes with
ignore_permissions: fellows and managers have no direct write on these DocTypes.
"""

import frappe
from frappe import _
from frappe.model.rename_doc import rename_doc

from fellowship_tool.nyaaya_fellowship.pwa import _app_role
from fellowship_tool.nyaaya_fellowship.setup import IT_ROLE, MANAGER_ROLE, PM_ROLE

# key: (DocType, title, where it is used as (DocType, field))
OPTION_LISTS = {
	"session_types": ("Engagement Kind", "Session types", [("LLP Session", "kind_of_engagement")]),
	"participant_profiles": (
		"Participant Profile",
		"Who attended",
		[("LLP Session", "participants_profile")],
	),
	"case_types": ("Case Type", "Case types", [("New Client Onboarding", "case_type")]),
	"video_topics": ("Video Topic", "Video topics", [("Video Documentation", "topic")]),
}
DISTRICT_FIELDS = [
	("LLP Session", "district"),
	("Client", "district"),
	("Client Counselling", "district"),
	("New Client Onboarding", "district_block_location"),
	("Pre Litigation Support", "district"),
	("Case Status Update", "district"),
	("Partner Organisation", "district"),
	("Video Documentation", "district"),
	("Ask Nyaaya Question", "district"),
]
LIST_KEYS = ("session_types", "participant_profiles", "districts", "case_types", "video_topics")


def _state(state=None):
	"""The state this user may edit. Managers get their own; IT and PM name one."""
	role = _app_role(frappe.get_roles())
	if role == MANAGER_ROLE:
		own = frappe.db.get_value("User", frappe.session.user, "assigned_state")
		if not own:
			frappe.throw(
				_("You have no state assigned yet. Ask the central team to set it."), frappe.PermissionError
			)
		return own
	if role in (IT_ROLE, PM_ROLE):
		if not state or not frappe.db.exists("State", state):
			frappe.throw(_("Choose a state."))
		return state
	frappe.throw(_("Only State Managers can change these lists."), frappe.PermissionError)


def _label(value):
	value = " ".join(str(value or "").split())
	if not value:
		frappe.throw(_("Write a name first."))
	if len(value) > 140:
		frappe.throw(_("Keep the name under 140 characters."))
	return value


@frappe.whitelist()
def lists(state=None):
	state = _state(state)
	out = []
	for key in LIST_KEYS:
		items = _district_items(state) if key == "districts" else _option_items(key, state)
		title = "Districts" if key == "districts" else OPTION_LISTS[key][1]
		out.append({"key": key, "title": _(title), "items": items})
	return {"state": state, "lists": out}


def _rows_by_parent(doctype, field):
	rows = {}
	for r in frappe.get_all(
		"Option State", filters={"parenttype": doctype, "parentfield": field}, fields=["parent", "state"]
	):
		rows.setdefault(r.parent, set()).add(r.state)
	return rows


def _option_items(key, state):
	doctype, _title, used_in = OPTION_LISTS[key]
	limited = _rows_by_parent(doctype, "states")
	hidden = _rows_by_parent(doctype, "hidden_in")
	usage = _usage(used_in, state)
	items = []
	for r in frappe.get_all(
		doctype, fields=["name", "label", "enabled", "display_order"], order_by="display_order asc, name asc"
	):
		states = limited.get(r.name)
		if states and state not in states:
			continue
		own = states == {state}
		items.append(
			{
				"name": r.name,
				"label": r.label or r.name,
				"own": own,
				"shown": bool(r.enabled) and state not in hidden.get(r.name, ()),
				"used": usage.get(r.name, 0),
			}
		)
	# A state's own additions come after the shared ones, in the order they were added.
	items.sort(key=lambda i: i["own"])
	return items


def _usage(used_in, state):
	counts = {}
	for doctype, field in used_in:
		for value, n in frappe.db.sql(
			f"select `{field}`, count(*) from `tab{doctype}` where state = %s and ifnull(`{field}`, '') != '' group by `{field}`",
			state,
		):
			counts[value] = counts.get(value, 0) + n
	return counts


def _district_items(state):
	usage = {}
	for doctype, field in DISTRICT_FIELDS:
		for value, n in frappe.db.sql(
			f"select `{field}`, count(*) from `tab{doctype}` where ifnull(`{field}`, '') != '' group by `{field}`"
		):
			usage[value] = usage.get(value, 0) + n
	return [
		{"name": r.name, "label": r.district_name, "own": True, "shown": True, "used": usage.get(r.name, 0)}
		for r in frappe.get_all(
			"District",
			filters={"state": state},
			fields=["name", "district_name"],
			order_by="district_name asc",
		)
	]


def _option_doctype(key):
	if key not in OPTION_LISTS:
		frappe.throw(_("Unknown list."))
	return OPTION_LISTS[key][0]


def _item(doctype, name, state):
	if not frappe.db.exists(doctype, name):
		frappe.throw(_("That item no longer exists. Reload the page."))
	doc = frappe.get_doc(doctype, name)
	states = {r.state for r in doc.states}
	if states and state not in states:
		frappe.throw(_("That item is not in your state's list."), frappe.PermissionError)
	return doc, states == {state}


@frappe.whitelist(methods=["POST"])
def add_item(list_key, label, state=None):
	state = _state(state)
	label = _label(label)
	if list_key == "districts":
		name = f"{state}-{label}"
		if frappe.db.exists("District", name):
			frappe.throw(_("{0} is already in the list.").format(label))
		frappe.get_doc({"doctype": "District", "district_name": label, "state": state}).insert(
			ignore_permissions=True
		)
		return lists(state)

	doctype = _option_doctype(list_key)
	if frappe.db.exists(doctype, label):
		# Same name already exists: bring it into this state's list rather than fail.
		doc = frappe.get_doc(doctype, label)
		states = {r.state for r in doc.states}
		if states and state not in states:
			doc.append("states", {"state": state})
		doc.set("hidden_in", [r for r in doc.hidden_in if r.state != state])
		doc.enabled = 1
		doc.save(ignore_permissions=True)
		return lists(state)

	last = frappe.db.sql(f"select max(display_order) from `tab{doctype}`")[0][0] or 0
	frappe.get_doc(
		{
			"doctype": doctype,
			"option": label,
			"label": label,
			"enabled": 1,
			"display_order": last + 1,
			"states": [{"state": state}],
		}
	).insert(ignore_permissions=True)
	return lists(state)


@frappe.whitelist(methods=["POST"])
def rename_item(list_key, name, label, state=None):
	state = _state(state)
	label = _label(label)
	if list_key == "districts":
		if frappe.db.get_value("District", name, "state") != state:
			frappe.throw(_("That district is not in your state."), frappe.PermissionError)
		new = f"{state}-{label}"
		if new != name:
			if frappe.db.exists("District", new):
				frappe.throw(_("{0} is already in the list.").format(label))
			# rename_doc rewrites every record that links to it.
			rename_doc("District", name, new, ignore_permissions=True)
		frappe.db.set_value("District", new, "district_name", label)
		return lists(state)

	doctype = _option_doctype(list_key)
	doc, own = _item(doctype, name, state)
	if label == (doc.label or doc.name):
		return lists(state)
	if frappe.db.exists(doctype, label):
		frappe.throw(_("{0} is already in the list.").format(label))
	if own:
		# Only this state uses it, so its records can follow the new name.
		rename_doc(doctype, name, label, ignore_permissions=True)
		frappe.db.set_value(doctype, label, {"option": label, "label": label})
		return lists(state)
	# Shared: a copy for this state; the original stays as it is everywhere else.
	frappe.get_doc(
		{
			"doctype": doctype,
			"option": label,
			"label": label,
			"enabled": 1,
			"display_order": doc.display_order,
			"states": [{"state": state}],
		}
	).insert(ignore_permissions=True)
	_set_hidden(doc, state, True)
	return lists(state)


@frappe.whitelist(methods=["POST"])
def set_shown(list_key, name, shown, state=None):
	state = _state(state)
	doc, own = _item(_option_doctype(list_key), name, state)
	shown = frappe.utils.cint(shown)
	if own:
		doc.enabled = shown
		doc.save(ignore_permissions=True)
	else:
		_set_hidden(doc, state, not shown)
	return lists(state)


def _set_hidden(doc, state, hide):
	rows = [r for r in doc.hidden_in if r.state != state]
	doc.set("hidden_in", rows)
	if hide:
		doc.append("hidden_in", {"state": state})
	doc.save(ignore_permissions=True)


@frappe.whitelist(methods=["POST"])
def delete_item(list_key, name, state=None):
	state = _state(state)
	if list_key == "districts":
		if frappe.db.get_value("District", name, "state") != state:
			frappe.throw(_("That district is not in your state."), frappe.PermissionError)
		doctype = "District"
	else:
		doctype = _option_doctype(list_key)
		_doc, own = _item(doctype, name, state)
		if not own:
			frappe.throw(_("Other states use this one. Turn it off for your state instead."))
		# Video topics are stored as text, so delete_doc's link check can't see them.
		if _usage(OPTION_LISTS[list_key][2], state).get(name):
			frappe.throw(_("Records already use this, so it can't be removed. Turn it off instead."))
	# delete_doc refuses when records link to it, which is the rule we want:
	# a used item stays so old records still read right.
	try:
		frappe.delete_doc(doctype, name, ignore_permissions=True)
	except frappe.LinkExistsError:
		frappe.throw(_("Records already use this, so it can't be removed. Turn it off instead."))
	return lists(state)
