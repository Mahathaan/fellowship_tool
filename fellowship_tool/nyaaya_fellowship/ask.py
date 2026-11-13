"""Ask Nyaaya for fellows: the questions assigned to them, and answering one.

A fellow drafts an answer, saves it, and sends it for review; the programme
team approves it or asks for changes from the desktop screen (office.py).
"""

import frappe
from frappe import _
from frappe.utils import getdate

TO_ANSWER = ("Assigned", "Draft Answer", "Needs Revision")
IN_REVIEW = ("Under Review",)
SENT = ("Approved", "Sent to Asker", "Closed")
FIELDS = [
	"name", "question", "status", "due_date", "tags", "source", "answer", "review_comment",
	"reviewer", "reviewed_on", "assigned_by", "creation", "answer_language", "received_on", "parent_question",
]


def _bucket(status):
	return "answer" if status in TO_ANSWER else "review" if status in IN_REVIEW else "sent"


def _row(r):
	return {
		"name": r.name,
		"question": r.question,
		"status": r.status,
		"bucket": _bucket(r.status),
		"due_date": str(r.due_date or ""),
		"topic": (r.tags or "").split(",")[0].strip(),
		"source": _(r.source) if r.source else "",
		"reviewer_name": frappe.utils.get_fullname(r.reviewer) if r.reviewer else "",
		"assigned_by_name": frappe.utils.get_fullname(r.assigned_by) if r.assigned_by else "",
		"assigned_on": str(getdate(r.creation)),
	}


@frappe.whitelist()
def my_questions():
	rows = frappe.get_list(
		"Ask Nyaaya Question",
		filters={"fellow": frappe.session.user},
		fields=FIELDS,
		order_by="due_date asc, creation desc",
		limit=300,
	)
	return {"questions": [_row(r) for r in rows if not r.parent_question]}


@frappe.whitelist()
def question(name):
	doc = frappe.get_doc("Ask Nyaaya Question", name)
	doc.check_permission("read")
	out = _row(doc)
	out.update(
		{
			"answer": doc.answer or "",
			"review_comment": doc.review_comment or "",
			"answer_language": doc.answer_language or "",
			"received_on": str(doc.received_on or ""),
			"can_edit": doc.fellow == frappe.session.user and doc.status in TO_ANSWER,
			"follow_ups": [
				{"name": f.name, "question": f.question, "asked_on": str(getdate(f.creation)), "answered": bool(f.answer)}
				for f in frappe.get_list(
					"Ask Nyaaya Question",
					filters={"parent_question": name},
					fields=["name", "question", "creation", "answer"],
					order_by="creation asc",
				)
			],
		}
	)
	return out


@frappe.whitelist(methods=["POST"])
def save_answer(name, answer, submit=0):
	"""Save the fellow's draft, or send it for review."""
	doc = frappe.get_doc("Ask Nyaaya Question", name)
	if doc.fellow != frappe.session.user:
		frappe.throw(_("Only the fellow this question is assigned to can answer it."), frappe.PermissionError)
	if doc.status not in TO_ANSWER:
		frappe.throw(_("This answer is already with the reviewer."))
	answer = (answer or "").strip()
	submit = frappe.utils.cint(submit)
	if submit and not answer:
		frappe.throw(_("Write the answer before sending it for review."))
	doc.answer = answer
	doc.status = "Under Review" if submit else ("Draft Answer" if answer and doc.status == "Assigned" else doc.status)
	doc.save()
	return {"status": doc.status}
