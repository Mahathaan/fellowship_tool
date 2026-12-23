"""Row-level scoping for the Awareness layer.

A Fellow sees only sessions they conducted. A State Manager sees only their own
state. Nobody below Central Team IT can delete anything. This is a legal-records
system holding data on vulnerable people, so every rule here is enforced
server-side and fails closed: an unrecognised role, or a manager with no state
assigned, sees nothing rather than everything.

`permission_query_conditions` filters lists and reports; `has_permission` guards
a single document opened directly by name. Both are needed.
"""

import frappe
from frappe import _

from fellowship_tool.nyaaya_fellowship.setup import (
	CENTRAL_ROLE,
	COORDINATOR_ROLE,
	FELLOW_ROLE,
	FINANCE_ROLE,
	IT_ROLE,
	MANAGER_ROLE,
	PARTNER_ROLE,
	PM_ROLE,
	VIDEO_EDITOR_ROLE,
)

# A Project Manager sees the national picture like the Central Team; deletion
# still belongs to IT alone, so PM is not in `is_unrestricted`.
NATIONAL_ROLES = (CENTRAL_ROLE, PM_ROLE)

# The records a State Manager may delete, in their own state. Frappe keeps a copy
# of every deleted document (Deleted Document), so IT can restore a mistake.
MANAGER_DELETABLE = (
	"LLP Session",
	"Client",
	"Client Counselling",
	"New Client Onboarding",
	"Case Status Update",
	"Pre Litigation Support",
)

# A condition string, not False — Frappe joins these with " and ".
DENY_ALL = "1 = 0"

# The column naming the fellow who owns the row. Every layer DocType calls it
# `fellow`; Client calls it `first_fellow`, because a client can be picked up by
# a second fellow later and the scoping must still point at the one who met them.
FELLOW_FIELD = {"Client": "first_fellow"}


def case_update_query_conditions(user=None, doctype=None):
	"""A fellow also sees what a colleague wrote about one of their cases."""
	user = user or frappe.session.user
	condition = fellow_owned_query_conditions(user, "Case Status Update")
	if not condition.startswith("`tabCase Status Update`.`fellow` ="):
		return condition
	return (
		f"({condition} or `tabCase Status Update`.`onboarding` in "
		f"(select `name` from `tabNew Client Onboarding` where `fellow` = {frappe.db.escape(user)}))"
	)


def case_update_has_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if fellow_owned_has_permission(doc, ptype, user):
		return True
	return (
		ptype not in ("create", "write", "delete")
		and bool(doc.get("onboarding"))
		and frappe.db.get_value("New Client Onboarding", doc.onboarding, "fellow") == user
	)


def llp_session_query_conditions(user=None, doctype=None):
	return fellow_owned_query_conditions(user, "LLP Session")


def fellow_owned_query_conditions(user=None, doctype=None):
	"""One rule for every DocType carrying `fellow` and `state`.

	Frappe passes the doctype in, so one function covers all four layer DocTypes
	without a copy each. Central Team sees the national picture (DocPerm keeps
	them read-only); Coordinators see their assigned fellows' records.
	"""
	user = user or frappe.session.user
	if is_unrestricted(user):
		return ""

	roles = frappe.get_roles(user)
	if set(NATIONAL_ROLES) & set(roles):
		return ""
	if MANAGER_ROLE in roles:
		return _state_condition(doctype, user)
	if COORDINATOR_ROLE in roles:
		return _coordinator_condition(doctype, user)
	if FELLOW_ROLE in roles:
		field = FELLOW_FIELD.get(doctype, "fellow")
		return f"`tab{doctype}`.`{field}` = {frappe.db.escape(user)}"
	return DENY_ALL


def fellow_owned_has_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if is_unrestricted(user):
		return True

	roles = frappe.get_roles(user)
	if ptype == "delete":
		return _manager_may_delete(doc, user, roles)
	if set(NATIONAL_ROLES) & set(roles):
		return True
	if MANAGER_ROLE in roles:
		return _matches_assigned_state(doc, user)
	if COORDINATOR_ROLE in roles:
		return frappe.db.get_value("User", _owner_of(doc), "assigned_coordinator") == user
	if FELLOW_ROLE in roles:
		return _owner_of(doc) == user
	return False


def _manager_may_delete(doc, user, roles):
	return MANAGER_ROLE in roles and doc.doctype in MANAGER_DELETABLE and _matches_assigned_state(doc, user)


def _owner_of(doc):
	return doc.get(FELLOW_FIELD.get(doc.doctype, "fellow"))


def video_query_conditions(user=None, doctype=None):
	"""Videos are fellow-owned, plus the Video Editor sees every one of them.

	The editor is one person cutting videos for all three states — scoping them to
	a state would hide most of their own queue.
	"""
	user = user or frappe.session.user
	if VIDEO_EDITOR_ROLE in frappe.get_roles(user):
		return ""
	return fellow_owned_query_conditions(user, doctype)


def video_has_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if VIDEO_EDITOR_ROLE in frappe.get_roles(user):
		return ptype != "delete"
	return fellow_owned_has_permission(doc, ptype, user)


def partner_organisation_query_conditions(user=None, doctype=None):
	"""Partners are shared reference data, so both roles are scoped by state.

	Partner Organisation has no `fellow` column to match a Fellow against, and a
	Fellow needs to see every partner in their own state to link one to a session.
	"""
	user = user or frappe.session.user
	if is_unrestricted(user):
		return ""

	roles = frappe.get_roles(user)
	if set(NATIONAL_ROLES) & set(roles):
		return ""
	if MANAGER_ROLE in roles or FELLOW_ROLE in roles or COORDINATOR_ROLE in roles:
		return _state_condition("Partner Organisation", user)
	if PARTNER_ROLE in roles:
		return _own_partner_condition(user)
	return DENY_ALL


def llp_session_has_permission(doc, ptype=None, user=None):
	return fellow_owned_has_permission(doc, ptype, user)


def partner_organisation_has_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if is_unrestricted(user):
		return True
	if ptype == "delete":
		return False

	roles = frappe.get_roles(user)
	if set(NATIONAL_ROLES) & set(roles):
		return True
	if MANAGER_ROLE in roles or FELLOW_ROLE in roles or COORDINATOR_ROLE in roles:
		return _matches_assigned_state(doc, user)
	if PARTNER_ROLE in roles:
		return doc.name == frappe.db.get_value("User", user, "partner_organisation")
	return False


def block_delete(doctype, doc=None):
	"""Last line of defence, called from `on_trash`.

	DocPerm already sets delete=0 for fellows, but permission config can drift and
	these records are evidence. Deletion stays structurally unavailable, except to
	a State Manager removing a record in their own state (pass the doc for that).
	"""
	user = frappe.session.user
	if is_unrestricted(user):
		return
	if doc and _manager_may_delete(doc, user, frappe.get_roles(user)):
		return
	frappe.throw(
		_("{0} records cannot be deleted. Mark them corrected instead.").format(_(doctype)),
		frappe.PermissionError,
	)


def fellow_application_query_conditions(user=None, doctype=None):
	"""A State Manager sees applications to their own state; the central team sees all, read-only."""
	user = user or frappe.session.user
	if is_unrestricted(user):
		return ""
	roles = frappe.get_roles(user)
	if set(NATIONAL_ROLES) & set(roles):
		return ""
	if MANAGER_ROLE in roles:
		return _state_condition("Fellow Application", user)
	return DENY_ALL


def fellow_application_has_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if is_unrestricted(user):
		return True
	if ptype not in ("read", "print", "report"):
		# Decisions go through applications.approve/reject, which check the state.
		return False
	roles = frappe.get_roles(user)
	if set(NATIONAL_ROLES) & set(roles):
		return True
	if MANAGER_ROLE in roles:
		return _matches_assigned_state(doc, user)
	return False


def finance_claim_query_conditions(user=None, doctype=None):
	"""Your own claims; plus, for a State Manager, the fellows of their state; for
	the central team, everyone's; for the finance team, only what is approved."""
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	if is_unrestricted(user) or roles & set(NATIONAL_ROLES):
		return ""
	if FINANCE_ROLE in roles:
		return "`tabFinance Claim`.`status` in ('Approved', 'Paid')"
	own = f"`tabFinance Claim`.`person` = {frappe.db.escape(user)}"
	state = assigned_state(user) if MANAGER_ROLE in roles else None
	if state:
		return f"({own} or (`tabFinance Claim`.`from_manager` = 0 and `tabFinance Claim`.`state` = {frappe.db.escape(state)}))"
	return own if roles & {FELLOW_ROLE, MANAGER_ROLE} else DENY_ALL


def finance_claim_has_permission(doc, ptype=None, user=None):
	"""Reading follows the list above. Only its owner changes a claim, and only
	until it is approved; decisions go through finance.py."""
	user = user or frappe.session.user
	if is_unrestricted(user):
		return True
	roles = set(frappe.get_roles(user))
	if ptype == "create":
		return bool(roles & {FELLOW_ROLE, MANAGER_ROLE})
	if ptype in ("write", "delete", "submit", "cancel"):
		return ptype == "write" and doc.person == user and doc.status in ("Submitted", "Sent back")
	if doc.person == user or roles & set(NATIONAL_ROLES):
		return True
	if FINANCE_ROLE in roles:
		return doc.status in ("Approved", "Paid")
	return MANAGER_ROLE in roles and not doc.from_manager and _matches_assigned_state(doc, user)


def is_unrestricted(user):
	roles = frappe.get_roles(user)
	return user == "Administrator" or "System Manager" in roles or IT_ROLE in roles


def _state_condition(doctype, user):
	# `state` is a Link to State and State is named by `state_name`, so the column
	# holds the state's name and `User.assigned_state` (also a Link to State) holds
	# the same value. The comparison stays a plain string match — no join needed.
	state = assigned_state(user)
	if not state:
		return DENY_ALL
	return f"`tab{doctype}`.`state` = {frappe.db.escape(state)}"


def _coordinator_condition(doctype, user):
	# ponytail: correlated subquery per list load; fine at 150 fellows.
	field = FELLOW_FIELD.get(doctype, "fellow")
	return (
		f"`tab{doctype}`.`{field}` in "
		f"(select `name` from `tabUser` where `assigned_coordinator` = {frappe.db.escape(user)})"
	)


def _own_partner_condition(user):
	"""A partner point of contact sees one row: their own organisation."""
	org = frappe.db.get_value("User", user, "partner_organisation")
	if not org:
		return DENY_ALL
	return f"`tabPartner Organisation`.`name` = {frappe.db.escape(org)}"


def _matches_assigned_state(doc, user):
	state = assigned_state(user)
	return bool(state) and _state_of(doc) == state


def _state_of(doc):
	"""The record's state. A new record has none yet: Frappe checks create
	permission before the controller fills it in from the fellow, so read it
	from the fellow here too, or a manager could never add a record."""
	if doc.get("state"):
		return doc.state
	owner = _owner_of(doc)
	return assigned_state(owner) if owner else None


def assigned_state(user):
	return frappe.db.get_value("User", user, "assigned_state")


# Records that carry a validation comment thread. Client is in the list: a
# coordinator questioning a client's details needs somewhere to say so.
COMMENTABLE = (
	"LLP Session",
	"Client Counselling",
	"New Client Onboarding",
	"Pre Litigation Support",
	"Client",
	"Video Documentation",
	"Ask Nyaaya Question",
)


def record_comment_query_conditions(user=None, doctype=None):
	return _parent_scoped("Record Comment", user)


def record_flag_query_conditions(user=None, doctype=None):
	"""A field flag is visible to whoever can see the record, like a comment."""
	return _parent_scoped("Record Flag", user)


def record_flag_has_permission(doc, ptype=None, user=None):
	return record_comment_has_permission(doc, ptype, user)


def _parent_scoped(table, user=None):
	"""A comment is visible to whoever can see the record it is on.

	Built from the same conditions the parent DocTypes use, so a fellow reading
	comments sees exactly the threads on their own records and a manager sees their
	state's. Falls closed: a role that can see no parent sees no comment.
	"""
	user = user or frappe.session.user
	if is_unrestricted(user):
		return ""

	roles = frappe.get_roles(user)
	if set(NATIONAL_ROLES) & set(roles):
		return ""

	clauses = []
	for parent in COMMENTABLE:
		condition = fellow_owned_query_conditions(user, parent)
		if condition == DENY_ALL:
			continue
		where = f" where {condition}" if condition else ""
		clauses.append(
			f"(`tab{table}`.`parent_doctype` = {frappe.db.escape(parent)}"
			f" and `tab{table}`.`parent_name` in (select `name` from `tab{parent}`{where}))"
		)
	return f"({' or '.join(clauses)})" if clauses else DENY_ALL


def record_comment_has_permission(doc, ptype=None, user=None):
	"""Read and create follow the parent record. Editing and deleting are IT's."""
	user = user or frappe.session.user
	if is_unrestricted(user):
		return True
	if ptype in ("write", "delete"):
		return False
	if not frappe.db.exists(doc.parent_doctype, doc.parent_name):
		return False
	return bool(frappe.has_permission(doc.parent_doctype, doc=doc.parent_name, user=user))


# --- Who may validate ------------------------------------------------------
#
# From the 4 September review: validation of fellows' records belongs to State
# Managers and the central team is out of it. From the 22 December review: a
# State Manager's own records are checked by the Central Team. Coordinators are left in because they were already validating and the
# review did not name them either way; see the open question in BUILD_LOG.
#
# This is a server-side rule, not a hidden button. Central Team has no `write`
# DocPerm on these records anyway, but a Project Manager does — for the Ask
# Nyaaya review — and that write must not become a validation.
VALIDATOR_ROLES = (MANAGER_ROLE, COORDINATOR_ROLE)

VALIDATED = "Validated"
FLAGGED = "Flagged"
PENDING = "Pending"


def checked_by_central(fellow):
	"""A State Manager's own work is checked by the Central Team, never by a manager."""
	return bool(fellow) and fellow != "Administrator" and MANAGER_ROLE in frappe.get_roles(fellow)


def may_check(doc, user=None):
	user = user or frappe.session.user
	if is_unrestricted(user):
		return True
	checkers = (CENTRAL_ROLE,) if checked_by_central(doc.get("fellow")) else VALIDATOR_ROLES
	return bool(set(checkers) & set(frappe.get_roles(user)))


def _is_resubmit(doc, user):
	"""The one change a fellow may make: their own flagged record, fixed, back to Pending."""
	before = doc.get_doc_before_save()
	return bool(
		before
		and before.validation_status == FLAGGED
		and doc.validation_status == PENDING
		and doc.get("fellow") == user
	)


def _is_own_edit(doc, user):
	"""A fellow corrected their own checked record, so it waits for a check again."""
	before = doc.get_doc_before_save()
	return bool(
		before
		and before.validation_status == VALIDATED
		and doc.validation_status == PENDING
		and doc.get("fellow") == user
	)


def stamp_validation(doc, method=None):
	"""`before_save` on every DocType carrying `validation_status`.

	Records who signed a record off and when, and refuses the change to anyone
	who is not entitled to make it.
	"""
	if doc.is_new() or not doc.has_value_changed("validation_status"):
		return

	user = frappe.session.user
	if not (_is_resubmit(doc, user) or _is_own_edit(doc, user) or may_check(doc, user)):
		frappe.throw(
			_("Only a State Manager or a Coordinator can validate a record."), frappe.PermissionError
		)

	if doc.validation_status == VALIDATED:
		doc.validated_by = user
		doc.validated_on = frappe.utils.now_datetime()
	else:
		# Sent back for correction: the old signature no longer stands.
		doc.validated_by = None
		doc.validated_on = None
