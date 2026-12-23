import frappe

from fellowship_tool.nyaaya_fellowship import client_names


def execute():
	"""Clients aged 18 or below already on record: initials from now on. Saved
	field by field, because imported clients miss answers a full save asks for."""
	for name in frappe.get_all("Client", filters=[["age", ">", 0], ["age", "<=", client_names.ADULT_ABOVE]], pluck="name"):
		doc = frappe.get_doc("Client", name)
		if doc.full_name:
			continue
		doc.load_doc_before_save()
		client_names.set_shown_name(doc)
		doc.db_set({"full_name": doc.full_name, "client_name": doc.client_name}, update_modified=False)
		client_names.update_copies(doc)
