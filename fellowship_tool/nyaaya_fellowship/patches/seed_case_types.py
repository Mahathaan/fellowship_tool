"""Fill Case Type with the kinds of case the programme takes up, and keep every
existing onboarding record's free-text case type valid as a link.

Old values that are not in the list are added disabled: the record keeps its value,
and fellows only choose from the list Nyaaya maintains in the desk.
"""

import frappe

CASE_TYPES = [
	("Maintenance (Section 125 CrPC)", None),
	("Domestic violence (PWDVA)", None),
	("Divorce or separation", None),
	("Child custody", None),
	("Dowry harassment", None),
	("Property or land dispute", None),
	("Unpaid wages", None),
	("Bail", None),
	("Consumer complaint", None),
	("Other", None),
]


def execute():
	for order, (option, label) in enumerate(CASE_TYPES, start=1):
		_insert(option, label, order * 10)
	# Values typed into the old free-text field, kept so those records still save.
	used = frappe.db.sql_list(
		"select distinct case_type from `tabNew Client Onboarding` where ifnull(case_type, '') != ''"
	)
	for value in used:
		_insert(value, None, 900, enabled=0)


def _insert(option, label, order, enabled=1):
	option = option.strip()
	if not option or frappe.db.exists("Case Type", option):
		return
	doc = frappe.get_doc(
		{"doctype": "Case Type", "option": option, "label": label, "display_order": order, "enabled": enabled}
	)
	if option == "Other":
		doc.display_order = 1000
	doc.insert(ignore_permissions=True)
