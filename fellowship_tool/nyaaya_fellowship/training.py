"""Resources for the app: what Nyaaya has published, and what fellows and
managers have shared with the fellows of their state."""

import frappe
from frappe import _

from fellowship_tool.nyaaya_fellowship.permissions import assigned_state, is_unrestricted
from fellowship_tool.nyaaya_fellowship.setup import FELLOW_ROLE, MANAGER_ROLE

TYPES = ("Toolkit", "Opinion piece", "Session material", "Other")
FIELDS = [
	"name", "title", "section", "kind", "file", "url", "language", "duration_minutes",
	"description", "display_order", "shared_by", "state",
]


@frappe.whitelist()
def materials():
	user = frappe.session.user
	state = assigned_state(user)
	rows = frappe.get_all("Training Material", filters={"enabled": 1}, fields=FIELDS, order_by="display_order asc, creation asc")
	limited = {}
	for r in frappe.get_all("Option State", filters={"parenttype": "Training Material"}, fields=["parent", "state"]):
		limited.setdefault(r.parent, set()).add(r.state)
	sizes = {
		f.file_url: f.file_size
		for f in frappe.get_all("File", filters={"attached_to_doctype": "Training Material"}, fields=["file_url", "file_size"])
	}
	national = is_unrestricted(user) or "Central Team" in frappe.get_roles(user)
	nyaaya, shared = [], []
	for r in rows:
		if r.shared_by:
			if not (national or r.state == state):
				continue
			_add(shared, r, sizes, mine=r.shared_by == user)
		elif r.name not in limited or state in limited[r.name]:
			_add(nyaaya, r, sizes)
	return {"sections": nyaaya, "shared": shared, "can_share": bool(state) and _may_share(user)}


def _add(sections, r, sizes, mine=False):
	link = r.file or r.url
	item = {
		"name": r.name,
		"title": r.title,
		"kind": r.kind or "Document",
		"url": link,
		"is_file": bool(r.file),
		"format": _format(r),
		"size": sizes.get(r.file) if r.file else None,
		"language": r.language or "",
		"minutes": r.duration_minutes or None,
		"description": r.description or "",
		"shared_by": frappe.utils.get_fullname(r.shared_by) if r.shared_by else "",
		"mine": mine,
	}
	section = next((s for s in sections if s["title"] == r.section), None)
	if not section:
		section = {"title": r.section, "items": []}
		sections.append(section)
	section["items"].append(item)


def _may_share(user):
	return bool({FELLOW_ROLE, MANAGER_ROLE} & set(frappe.get_roles(user)))


@frappe.whitelist(methods=["POST"])
def share(title, type, url, description=None, language=None):
	"""A fellow or manager shares a link with the fellows of their state."""
	user = frappe.session.user
	state = assigned_state(user)
	if not (state and _may_share(user)):
		frappe.throw(_("Only fellows and State Managers can share a resource."), frappe.PermissionError)
	title, url = (title or "").strip(), (url or "").strip()
	if not title:
		frappe.throw(_("Give the resource a title."))
	if type not in TYPES:
		frappe.throw(_("Choose what kind of resource it is."))
	if not url.lower().startswith(("http://", "https://")):
		url = f"https://{url}"
	if "." not in url.split("//", 1)[-1].split("/", 1)[0]:
		frappe.throw(_("Paste the full link, starting with https://"))
	doc = frappe.get_doc(
		{
			"doctype": "Training Material",
			"title": title,
			"section": type,
			"kind": "Link",
			"url": url,
			"description": (description or "").strip(),
			"language": (language or "").strip(),
			"enabled": 1,
			"shared_by": user,
			"state": state,
		}
	).insert(ignore_permissions=True)
	return {"name": doc.name}


@frappe.whitelist(methods=["POST"])
def unshare(name):
	"""Take a shared resource down: its sharer, or the State Manager of its state."""
	user = frappe.session.user
	row = frappe.db.get_value("Training Material", name, ["shared_by", "state"], as_dict=True)
	if not row or not row.shared_by:
		frappe.throw(_("Only resources shared from the app can be removed here."), frappe.PermissionError)
	manager = MANAGER_ROLE in frappe.get_roles(user) and assigned_state(user) == row.state
	if not (row.shared_by == user or manager or is_unrestricted(user)):
		frappe.throw(_("Only the person who shared it can remove it."), frappe.PermissionError)
	frappe.db.set_value("Training Material", name, "enabled", 0)


def _format(r):
	if r.kind == "Video":
		return _("Video")
	if r.file:
		ext = r.file.rsplit(".", 1)[-1].lower() if "." in r.file else ""
		return {"pdf": "PDF", "doc": "Word", "docx": "Word", "xls": "Excel", "xlsx": "Excel", "ppt": "Slides", "pptx": "Slides"}.get(ext, ext.upper() or _("File"))
	return _("Link")
