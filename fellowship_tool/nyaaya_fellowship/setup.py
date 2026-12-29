"""Environment the module's DocTypes depend on: roles, location masters, and the
User field state scoping reads.

`setup_roles_and_fields` runs on `before_migrate` because DocType permissions
reference these roles, and schema sync happens after that hook.
`seed_location_masters` runs on `after_migrate` — it needs the State and District
DocTypes to exist first.
"""

import frappe
from frappe import _
from frappe.custom.doctype.custom_field.custom_field import create_custom_field

FELLOW_ROLE = "Samvidhaan Fellow"
MANAGER_ROLE = "State Manager"
COORDINATOR_ROLE = "Coordinator"
CENTRAL_ROLE = "Central Team"
IT_ROLE = "Central Team IT"
PM_ROLE = "Project Manager"
VIDEO_EDITOR_ROLE = "Video Editor"
PARTNER_ROLE = "Partner Organisation POC"
FINANCE_ROLE = "Finance Team"

# Roles a Project Manager may hand out through `onboarding.onboard_user`. The
# admin roles are deliberately absent — those are granted in the desk by IT.
ONBOARDABLE_ROLES = (FELLOW_ROLE, MANAGER_ROLE, COORDINATOR_ROLE, CENTRAL_ROLE, VIDEO_EDITOR_ROLE, PARTNER_ROLE,
	FINANCE_ROLE)

# Who may onboard others and assign roles.
ADMIN_ROLES = (PM_ROLE, IT_ROLE, "System Manager")

# All 31 districts of Karnataka. For the other two states, the districts the fellows
# work in (from the fellow roster) plus those already present in the reporting forms,
# so no imported record is orphaned; a State Manager adds more in Lists.
DISTRICTS = {
	"Karnataka": (
		"Bengaluru Urban", "Belagavi", "Chikkaballapur", "Chitradurga", "Davanagere",
		"Dharwad", "Dakshina Kannada", "Hassan", "Kalaburagi", "Uttara Kannada",
		"Koppal", "Raichur", "Mysuru", "Ballari", "Vijayanagara", "Shivamogga",
		"Tumakuru", "Bagalkote", "Haveri", "Gadag", "Yadgir", "Bidar", "Vijayapura",
		"Bengaluru Rural", "Bengaluru South (Ramanagara)", "Chamarajanagar", "Chikkamagaluru",
		"Kodagu", "Kolar", "Mandya", "Udupi",
	),
	"Bihar": (
		"Patna", "Aurangabad", "Buxar", "Rohtas", "Bhojpur", "Nalanda", "Gaya",
		"Muzaffarpur", "Sitamarhi", "Jehanabad", "East Champaran", "Saran", "Siwan",
	),
	"Maharashtra": ("Mumbai", "Pune", "Nagpur"),
}

# The state field and the district-ish field on each layer DocType.
LOCATION_FIELDS = {
	"LLP Session": ("state", "district"),
	"Client Counselling": ("state", "district"),
	"New Client Onboarding": ("state", "district_block_location"),
	"Pre Litigation Support": ("state", "district"),
	"Case Status Update": ("state", "district"),
}


def setup_roles_and_fields():
	_ensure_roles()
	_ensure_assigned_state_field()
	_ensure_assigned_coordinator_field()
	ensure_whatsapp_field()
	_ensure_onboarding_fields()


def _ensure_roles():
	for role in (FELLOW_ROLE, MANAGER_ROLE, COORDINATOR_ROLE, CENTRAL_ROLE, IT_ROLE,
		PM_ROLE, VIDEO_EDITOR_ROLE, PARTNER_ROLE, FINANCE_ROLE):
		if frappe.db.exists("Role", role):
			continue
		frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(
			ignore_permissions=True
		)


def _ensure_assigned_state_field():
	"""A State Manager sees only their state; this is where that state is stored."""
	create_custom_field(
		"User",
		{
			"fieldname": "assigned_state",
			"label": "Assigned State",
			# Stays Data: Frappe refuses a Data → Link change on an existing Custom
			# Field, and recreating it would drop the column. It holds a State's name
			# (State is named by state_name), which is what the permission query
			# compares against; `_flag_unmapped_user_states` reports any that drift.
			"fieldtype": "Data",
			"insert_after": "mobile_no",
			"description": "State this fellow or manager works in. Must match a State record. Scopes what they can see.",
		},
		ignore_validate=True,
	)


def ensure_whatsapp_field():
	"""Whether this person said yes to WhatsApp alerts; blank until they are asked."""
	create_custom_field(
		"User",
		{
			"fieldname": "whatsapp_alerts",
			"label": "WhatsApp Alerts",
			"fieldtype": "Select",
			"options": "\nOn\nOff",
			"insert_after": "assigned_state",
			"description": "Set by the person in the app. Do not turn it on for them.",
		},
		ignore_validate=True,
	)


def seed_location_masters():
	"""Seed State/District, point `User.assigned_state` at State, and convert the
	free-text state/district values already in the layer DocTypes into links.

	Idempotent: rows already holding a valid link name are left alone, so this is
	safe on every migrate. Anything that cannot be mapped is returned (and printed)
	rather than blanked — an orphaned record must be visible, not silently lost.
	"""
	_seed_masters()
	unmapped = _migrate_location_values() + _flag_unmapped_user_states()
	for line in unmapped:
		print(f"[fellowship_tool] unmapped location: {line}")
	frappe.db.commit()
	return unmapped


def _seed_masters():
	for state, districts in DISTRICTS.items():
		if not frappe.db.exists("State", state):
			frappe.get_doc({"doctype": "State", "state_name": state}).insert(ignore_permissions=True)
		for district in districts:
			if frappe.db.exists("District", f"{state}-{district}"):
				continue
			frappe.get_doc(
				{"doctype": "District", "district_name": district, "state": state}
			).insert(ignore_permissions=True)


def _migrate_location_values():
	unmapped = []
	for doctype, (state_field, district_field) in LOCATION_FIELDS.items():
		rows = frappe.db.get_all(doctype, fields=["name", state_field, district_field])
		for row in rows:
			state = _resolve_state(row.get(state_field))
			if state and state != row.get(state_field):
				frappe.db.set_value(doctype, row.name, state_field, state, update_modified=False)
			elif not state and row.get(state_field):
				unmapped.append(f"{doctype} {row.name}: {state_field}={row.get(state_field)!r}")

			raw = row.get(district_field)
			if not raw:
				continue
			district = _resolve_district(raw, state)
			if district:
				if district != raw:
					frappe.db.set_value(doctype, row.name, district_field, district, update_modified=False)
			else:
				unmapped.append(f"{doctype} {row.name}: {district_field}={raw!r}")
	return unmapped


def _resolve_state(value):
	if not value:
		return None
	return value if frappe.db.exists("State", value) else None


def _resolve_district(value, state):
	"""Free text → District name, best effort.

	Exact link name first, then the district name within the record's state, then
	a substring (the old `district_block_location` held things like
	"Kittur block, Belagavi").
	"""
	if frappe.db.exists("District", value):
		return value
	if not state:
		return None
	exact = frappe.db.exists("District", {"state": state, "district_name": value})
	if exact:
		return exact
	# ponytail: substring scan over one state's districts — a few dozen rows, once.
	haystack = value.lower()
	for name, district_name in frappe.db.get_all(
		"District", filters={"state": state}, fields=["name", "district_name"], as_list=True
	):
		if district_name.lower() in haystack:
			return name
	return None


def _flag_unmapped_user_states():
	return [
		f"User {user}: assigned_state={state!r}"
		for user, state in frappe.db.get_all(
			"User", filters={"assigned_state": ("!=", "")}, fields=["name", "assigned_state"], as_list=True
		)
		if not frappe.db.exists("State", state)
	]


def _ensure_assigned_coordinator_field():
	"""A Coordinator sees only the fellows assigned to them; the link lives here."""
	create_custom_field(
		"User",
		{
			"fieldname": "assigned_coordinator",
			"label": "Assigned Coordinator",
			"fieldtype": "Link",
			"options": "User",
			"insert_after": "assigned_state",
			"description": "Coordinator responsible for this fellow. Scopes the coordinator's view.",
		},
		ignore_validate=True,
	)


# Onboarding fields. Name, email, mobile, and language already exist on User, and
# `location` holds the address — only these four are missing.
ONBOARDING_FIELDS = (
	{
		"fieldname": "bar_council_id",
		"label": "Bar Council ID",
		"fieldtype": "Data",
		"insert_after": "assigned_coordinator",
		"description": "Enrolment number. Optional; a fellow can add it later.",
	},
	{
		"fieldname": "preferred_channel",
		"label": "Preferred Channel",
		"fieldtype": "Select",
		"options": "WhatsApp\nEmail",
		"default": "WhatsApp",
		"insert_after": "bar_council_id",
		"description": "How this user wants to be contacted.",
	},
	{
		"fieldname": "partner_organisation",
		"label": "Partner Organisation",
		"fieldtype": "Link",
		"options": "Partner Organisation",
		"insert_after": "preferred_channel",
		"description": "The organisation a partner point of contact speaks for.",
	},
)


def _ensure_onboarding_fields():
	for field in ONBOARDING_FIELDS:
		create_custom_field("User", dict(field), ignore_validate=True)


# --- Client backfill -------------------------------------------------------
#
# Counselling, Pre-Litigation and Onboarding each carried their own copy of the
# client's demographics, typed by a fellow into three different forms. Client is
# now the spine those three hang off, so every existing row needs one.
#
# The demographic fields stay on the layer DocTypes for now — they hold the real
# imported answers, and putting `fetch_from` on a populated field would rewrite a
# fellow's own words the next time the record is saved. They are duplicates of
# Client's fields from here on and should be read from Client, not from the layer
# record. Retiring them needs its own patch.

# Which layer a record puts its client in, and the fields to read them from.
CLIENT_SOURCES = {
	"Client Counselling": {
		"layer": "Counselling",
		"district": "district",
		"age": None,
		"gender": "gender",
	},
	"Pre Litigation Support": {
		"layer": "Pre-Litigation",
		"district": "district",
		"age": "client_age",
		"gender": "client_gender",
	},
	"New Client Onboarding": {
		"layer": "Litigation",
		"district": "district_block_location",
		"age": "age_or_dob",
		"gender": "gender",
	},
}

# Deepest layer wins when one person appears in several records.
LAYER_DEPTH = ("Awareness", "Counselling", "Pre-Litigation", "Litigation", "Closed")

# The layer forms ask "is this person literate?"; Client asks how far they got in
# school. Only one answer carries across without inventing a level.
LITERACY = {"No": "Illiterate"}

# Client offers "Other" where the layer forms offer "Transgender".
GENDER = {"Female": "Female", "Male": "Male", "Transgender": "Other", "Prefer not to say": "Prefer not to say"}


def backfill_clients():
	"""Give every layer record a Client. Idempotent — rows already linked are skipped.

	Runs on `after_migrate`, so it also catches records created before the Client
	DocType existed on a site that migrates later.
	"""
	created = skipped = 0
	for doctype, spec in CLIENT_SOURCES.items():
		if not frappe.db.table_exists(doctype):
			continue
		rows = frappe.db.get_all(doctype, filters={"client": ("in", ("", None))}, pluck="name")
		for name in rows:
			doc = frappe.get_doc(doctype, name)
			client = _client_for(doc, spec)
			if not client:
				skipped += 1
				print(f"[fellowship_tool] no client backfilled for {doctype} {name}: no state on the record or its fellow")
				continue
			frappe.db.set_value(doctype, name, "client", client, update_modified=False)
			created += 1
	if created or skipped:
		frappe.db.commit()
		print(f"[fellowship_tool] client backfill: {created} linked, {skipped} skipped")
	return created, skipped


def _client_for(doc, spec):
	"""An existing Client for this person, or a new one. None if it cannot be placed."""
	state = doc.get("state") or frappe.db.get_value("User", doc.get("fellow"), "assigned_state")
	if not state:
		# Client.state is mandatory and drives every permission query. A client with
		# no state is invisible to the manager who has to validate it, so it is not
		# created at all — the row is reported instead of being quietly half-made.
		return None

	from fellowship_tool.nyaaya_fellowship.client_names import initials

	name = (doc.get("client_name") or "").strip()
	phone = (doc.get("client_phone") or "").strip()
	# Two records naming the same person, with the same phone, in the same state are
	# the same person — that shared database across layers is the point of Client.
	# Without a phone the name alone is not enough: "Sunita Devi" is many people.
	if name and phone:
		existing = frappe.db.get_value(
			"Client", {"client_name": ("in", (name, initials(name))), "contact_number": phone, "state": state}, "name"
		)
		if existing:
			_deepen_layer(existing, spec["layer"])
			return existing

	client = frappe.get_doc(
		{
			"doctype": "Client",
			"client_name": name or _("Name not recorded"),
			"contact_number": phone,
			"age": _as_age(doc.get(spec["age"])) if spec["age"] else 0,
			"gender": GENDER.get(doc.get(spec["gender"]) or "", ""),
			"occupation": doc.get("occupation") or "",
			"literacy_level": LITERACY.get(doc.get("literacy") or "", ""),
			"disability": 1 if doc.get("disability") == "Yes" else 0,
			"disability_notes": doc.get("disability_type") or "",
			"state": state,
			"district": doc.get(spec["district"]) or "",
			"location_notes": doc.get("client_address") or "",
			"first_fellow": doc.get("fellow"),
			"current_layer": spec["layer"],
		}
	)
	client.insert(ignore_permissions=True)
	return client.name


def _deepen_layer(client, layer):
	"""A client already in Litigation does not go back to Counselling."""
	current = frappe.db.get_value("Client", client, "current_layer") or "Awareness"
	if LAYER_DEPTH.index(layer) > LAYER_DEPTH.index(current):
		frappe.db.set_value("Client", client, "current_layer", layer, update_modified=False)


def _as_age(value):
	"""`age_or_dob` and `client_age` are Data: they hold "34", "34 years" or a date."""
	digits = "".join(c for c in str(value or "") if c.isdigit())
	age = int(digits) if digits else 0
	return age if 0 < age < 120 else 0


# --- Partner Organisation: free text → master ------------------------------

# `partner_organisation` was a free-text box on two forms. 214 distinct values came
# out of it, and a good number are not organisations at all — a fellow answering a
# mandatory-feeling box with "NA" or "Self" means "there was no partner". Those
# become blank rather than becoming a Partner Organisation record called "NA".
NOT_AN_ORGANISATION = {
	"na", "n/a", "n.a", "nil", "no", "none", "nan", "-", "--", "self", "none.",
	"independent", "indipendent", "individual", "own", "personal", "not applicable",
}

PARTNER_FIELD_DOCTYPES = ("LLP Session", "Client Counselling")


def migrate_partner_organisations():
	"""Turn every free-text partner value into a Partner Organisation link.

	Idempotent: a value that already names a Partner Organisation is left alone, so
	this is safe on every migrate. Runs on `after_migrate`.
	"""
	linked, cleared, skipped = 0, 0, []
	for doctype in PARTNER_FIELD_DOCTYPES:
		if not frappe.db.table_exists(doctype):
			continue
		rows = frappe.db.get_all(
			doctype,
			filters={"partner_organisation": ("!=", "")},
			fields=["name", "partner_organisation", "state", "district"],
		)
		for row in rows:
			raw = (row.partner_organisation or "").strip()
			if not raw or frappe.db.exists("Partner Organisation", raw):
				continue
			if raw.lower().strip(". ") in NOT_AN_ORGANISATION:
				frappe.db.set_value(doctype, row.name, "partner_organisation", "", update_modified=False)
				cleared += 1
				continue
			org = _ensure_partner(raw, row.state, row.district)
			if not org:
				skipped.append(f"{doctype} {row.name}: partner_organisation={raw!r}")
				continue
			if org != raw:
				frappe.db.set_value(doctype, row.name, "partner_organisation", org, update_modified=False)
			linked += 1
	total = frappe.db.count("Partner Organisation")
	for line in skipped:
		print(f"[fellowship_tool] unmapped partner: {line}")
	if linked or cleared:
		frappe.db.commit()
	print(
		f"[fellowship_tool] partner organisations: {total} in the master, "
		f"{linked} record links, {cleared} placeholders cleared"
	)
	return total, linked, cleared


def _ensure_partner(name, state, district):
	"""One Partner Organisation per distinct name. Returns its name, or None."""
	if not state:
		# `state` is mandatory on Partner Organisation and drives its permission
		# query — an organisation with no state is invisible to every fellow who
		# might link it. Reported, not half-created.
		return None
	if len(name) > 140:
		# Frappe truncates a name field at 140; a value this long is a sentence
		# somebody typed into the wrong box, not an organisation.
		return None
	if frappe.db.exists("Partner Organisation", name):
		return name
	frappe.get_doc(
		{
			"doctype": "Partner Organisation",
			"organisation_name": name,
			# Not guessed from the name. Everything migrated out of free text starts
			# as Other and needs one human pass to be classified honestly.
			"organisation_type": "Other",
			"state": state or "",
			"district": district or "",
		}
	).insert(ignore_permissions=True)
	return name
