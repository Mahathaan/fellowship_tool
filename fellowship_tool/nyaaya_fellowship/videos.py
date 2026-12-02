"""A fellow's videos: where each one stands, the latest feedback, and handing in
a link — for a planned video, or a new version after changes were asked for."""

import frappe
from frappe import _
from frappe.utils import get_first_day, get_last_day, nowdate

# The monthly quota written into the programme ("four videos a month").
MONTHLY_TARGET = 4

# What a fellow reads for each stage, and the tone of its badge.
STAGE = {
	"Planned": ("Planned", "info"),
	"Raw Uploaded": ("In review", "neutral"),
	"Feedback Given": ("Changes requested", "bad"),
	"Revised": ("In review", "neutral"),
	"Final Uploaded": ("With editor", "info"),
	"Published": ("Published", "good"),
}


def _stage(r):
	# Sent to the editor while in review: the fellow's part is done.
	if r.sent_to_editor_on and r.status in ("Raw Uploaded", "Revised"):
		return STAGE["Final Uploaded"]
	return STAGE.get(r.status, (r.status, "neutral"))


@frappe.whitelist()
def my_videos():
	user = frappe.session.user
	rows = frappe.get_list(
		"Video Documentation",
		filters={"fellow": user},
		fields=["name", "video_title", "kind", "topic", "deadline", "status", "raw_video_url", "published_on", "modified", "sent_to_editor_on"],
		order_by="modified desc",
		limit=100,
	)
	start, end = str(get_first_day(nowdate())), str(get_last_day(nowdate()))
	uploaded = sum(
		1 for r in rows if r.status != "Planned" and r.deadline and start <= str(r.deadline) <= end
	)
	latest = None
	for r in rows:
		if r.status != "Feedback Given":
			continue
		fb = frappe.get_all(
			"Video Feedback",
			filters={"parent": r.name, "parenttype": "Video Documentation"},
			fields=["comment", "reviewer", "given_on"],
			order_by="given_on desc",
			limit=1,
		)
		if fb:
			latest = {
				"video": r.name,
				"video_title": r.video_title,
				"comment": fb[0].comment,
				"reviewer_name": frappe.utils.get_fullname(fb[0].reviewer) if fb[0].reviewer else "",
				"given_on": str(fb[0].given_on or ""),
			}
			break
	return {
		"target": MONTHLY_TARGET,
		"uploaded_this_month": uploaded,
		"videos": [
			{
				"name": r.name,
				"title": r.video_title,
				"kind": r.kind or "Explainer video",
				"status": r.status,
				"stage": _(_stage(r)[0]),
				"tone": _stage(r)[1],
				"deadline": str(r.deadline or ""),
				"published_on": str(r.published_on or ""),
				"updated": str(r.modified),
				"has_link": bool(r.raw_video_url),
			}
			for r in rows
		],
		"latest_feedback": latest,
	}


@frappe.whitelist(methods=["POST"])
def submit_link(name, url):
	"""The fellow's video link: the first for a planned video, or a new version
	after changes were asked for. The feedback it answers is marked addressed."""
	doc = frappe.get_doc("Video Documentation", name)
	if doc.fellow != frappe.session.user:
		frappe.throw(_("Only the fellow who owns this video can add its link."), frappe.PermissionError)
	url = (url or "").strip()
	if not url.lower().startswith(("http://", "https://")):
		url = f"https://{url}"
	if "." not in url.split("//", 1)[-1].split("/", 1)[0]:
		frappe.throw(_("Paste the full link, starting with https://"))
	if doc.status == "Planned":
		doc.status = "Raw Uploaded"
	elif doc.status == "Feedback Given":
		doc.status = "Revised"
		for row in doc.feedback:
			if row.addressed != "Yes":
				row.addressed = "Yes"
	else:
		frappe.throw(_("This video is not waiting for a link."))
	doc.raw_video_url = url
	doc.save()
	return {"status": doc.status}
