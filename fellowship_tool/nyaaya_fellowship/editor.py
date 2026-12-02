"""The Video Editor's screens: the videos the team has sent for editing, and
handing back the edited cut as a link.

The editor is one person working for all states (permissions.video_query_conditions
lets them read every video), so nothing here is scoped by state.
"""

import frappe
from frappe import _
from frappe.utils import now_datetime

from fellowship_tool.nyaaya_fellowship.office import IN_REVIEW
from fellowship_tool.nyaaya_fellowship.pwa import _app_role
from fellowship_tool.nyaaya_fellowship.setup import IT_ROLE, VIDEO_EDITOR_ROLE

FIELDS = ["name", "video_title", "kind", "fellow", "state", "topic", "deadline", "status", "sent_to_editor_on", "modified", "published_on"]
TABS = {
	"todo": ([["status", "in", IN_REVIEW], ["sent_to_editor_on", "is", "set"]], "sent_to_editor_on asc"),
	"edited": ([["status", "=", "Final Uploaded"]], "modified desc"),
	"published": ([["status", "=", "Published"]], "published_on desc"),
}


def _editor():
	if _app_role(frappe.get_roles()) not in (VIDEO_EDITOR_ROLE, IT_ROLE):
		frappe.throw(_("This screen is for the video editor."), frappe.PermissionError)


def _row(r):
	return {
		"name": r.name,
		"title": r.video_title,
		"kind": r.kind or "Explainer video",
		"fellow_name": frappe.utils.get_fullname(r.fellow) if r.fellow else "",
		"state": r.state or "",
		"topic": r.topic or "",
		"deadline": str(r.deadline or ""),
		"sent_on": str(r.sent_to_editor_on or ""),
		"updated": str(r.modified),
		"published_on": str(r.published_on or ""),
	}


@frappe.whitelist()
def queue(tab="todo"):
	_editor()
	if tab not in TABS:
		frappe.throw(_("Unknown list."))
	filters, order = TABS[tab]
	rows = frappe.get_list("Video Documentation", filters=filters, fields=FIELDS, order_by=order, limit=200)
	counts = {k: len(frappe.get_list("Video Documentation", filters=f, pluck="name", limit=500)) for k, (f, _o) in TABS.items()}
	return {"tab": tab, "videos": [_row(r) for r in rows], "counts": counts}


@frappe.whitelist()
def video(name):
	_editor()
	doc = frappe.get_doc("Video Documentation", name)
	doc.check_permission("read")
	return {
		**_row(doc),
		"status": doc.status,
		"district": doc.district or "",
		"raw_url": doc.raw_video_url or (frappe.utils.get_url(doc.raw_video) if doc.raw_video else ""),
		"captions": doc.caption_suggestions or "",
		"edited_url": doc.final_video_url or "",
		"published_url": doc.published_url or "",
		"can_submit": doc.status in IN_REVIEW + ("Final Uploaded",) and bool(doc.sent_to_editor_on or doc.status == "Final Uploaded"),
		"feedback": [
			{
				"comment": f.comment,
				"by": frappe.utils.get_fullname(f.reviewer) if f.reviewer else "",
				"on": str(f.given_on or ""),
			}
			for f in sorted(doc.feedback, key=lambda f: str(f.given_on or ""), reverse=True)
		],
	}


@frappe.whitelist(methods=["POST"])
def submit(name, url, note=None):
	"""The edited cut, as a Drive link. A second submission replaces the first,
	until the team publishes the video."""
	_editor()
	doc = frappe.get_doc("Video Documentation", name)
	doc.check_permission("write")
	if not (doc.status == "Final Uploaded" or (doc.status in IN_REVIEW and doc.sent_to_editor_on)):
		frappe.throw(_("This video is not waiting for an edit."))

	url = (url or "").strip()
	if not url.lower().startswith(("http://", "https://")):
		url = f"https://{url}"
	if "." not in url.split("//", 1)[-1].split("/", 1)[0]:
		frappe.throw(_("Paste the full link, starting with https://"))

	doc.final_video_url = url
	doc.status = "Final Uploaded"
	note = (note or "").strip()
	if note:
		doc.append("feedback", {"comment": note, "reviewer": frappe.session.user, "given_on": now_datetime(), "addressed": "Yes"})
	doc.save()
	return {"status": doc.status}
