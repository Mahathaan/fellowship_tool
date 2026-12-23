"""Initials for clients who must not be named: anyone aged 18 or below, and
anyone a fellow marks sensitive.

The initials are what is stored in `client_name`, on the client and on every
record about them, so no screen, export, calendar or email can show the name by
mistake. The name as given stays in `Client.full_name`, which only fellows,
State Managers and IT can read, and which search still looks in.
"""

import unicodedata

import frappe

ADULT_ABOVE = 18
# Records that carry a copy of the client's name.
COPIES = ("Client Counselling", "Pre Litigation Support", "New Client Onboarding")


def initials(name):
	"""“Sunita Kumari” → “S. K.”. In Indian scripts a letter keeps its vowel signs."""
	letters = []
	for word in (name or "").split():
		end = 1
		while end < len(word) and unicodedata.category(word[end]).startswith("M"):
			end += 1
		letters.append(f"{word[:end].upper()}.")
	return " ".join(letters)


def is_minor(client):
	return 0 < (client.age or 0) <= ADULT_ABOVE


def set_shown_name(client):
	"""In Client.validate. A newly typed name becomes the full name."""
	if client.is_new() or client.has_value_changed("client_name") or not client.full_name:
		client.full_name = client.client_name
	client.client_name = initials(client.full_name) if client.hide_name or is_minor(client) else client.full_name


def is_hidden(client):
	name, full_name = frappe.db.get_value("Client", client, ["client_name", "full_name"]) or (None, None)
	return bool(full_name) and name != full_name


def update_copies(client):
	"""In Client.on_update: records already filed follow a change of name."""
	if client.is_new() or not client.has_value_changed("client_name") or not client.get_doc_before_save():
		return
	for doctype in COPIES:
		frappe.db.set_value(doctype, {"client": client.name}, "client_name", client.client_name, update_modified=False)
	cases = frappe.get_all("New Client Onboarding", filters={"client": client.name}, pluck="name")
	if cases:
		# A case title is usually "Sunita Kumari vs ...": it names her too.
		frappe.db.set_value(
			"Case Status Update", {"onboarding": ["in", cases]},
			{"client_name": client.client_name, "case_title": client.client_name}, update_modified=False,
		)


def copy_shown_name(doc, method=None):
	"""`before_validate` on records about a client: never store a hidden name."""
	if doc.get("client") and is_hidden(doc.client):
		doc.client_name = frappe.db.get_value("Client", doc.client, "client_name")


def matching(search):
	"""Clients the caller may see whose full name matches, for the search boxes."""
	if "full_name" not in frappe.get_meta("Client").get_permitted_fieldnames(permission_type="read"):
		return []
	return frappe.get_list("Client", filters=[["full_name", "like", f"%{search}%"]], pluck="name", limit=200)
