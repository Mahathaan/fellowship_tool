"""Training material for the app: what Nyaaya has published, grouped by section."""

import frappe
from frappe import _


@frappe.whitelist()
def materials():
	state = frappe.db.get_value("User", frappe.session.user, "assigned_state")
	rows = frappe.get_all(
		"Training Material",
		filters={"enabled": 1},
		fields=["name", "title", "section", "kind", "file", "url", "language", "duration_minutes", "description", "display_order"],
		order_by="display_order asc, creation asc",
	)
	limited = {}
	for r in frappe.get_all("Option State", filters={"parenttype": "Training Material"}, fields=["parent", "state"]):
		limited.setdefault(r.parent, set()).add(r.state)
	sizes = {
		f.file_url: f.file_size
		for f in frappe.get_all(
			"File", filters={"attached_to_doctype": "Training Material"}, fields=["file_url", "file_size"]
		)
	}
	sections = []
	for r in rows:
		if r.name in limited and state not in limited[r.name]:
			continue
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
		}
		section = next((s for s in sections if s["title"] == r.section), None)
		if not section:
			section = {"title": r.section, "items": []}
			sections.append(section)
		section["items"].append(item)
	return {"sections": sections}


def _format(r):
	if r.kind == "Video":
		return _("Video")
	if r.file:
		ext = r.file.rsplit(".", 1)[-1].lower() if "." in r.file else ""
		return {"pdf": "PDF", "doc": "Word", "docx": "Word", "xls": "Excel", "xlsx": "Excel", "ppt": "Slides", "pptx": "Slides"}.get(ext, ext.upper() or _("File"))
	return _("Link")
