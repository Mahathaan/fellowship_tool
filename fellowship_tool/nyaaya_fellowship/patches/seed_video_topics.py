"""Fill Video Topic with a starting list of legal topics for explainer videos.

A starting point for Nyaaya to edit in the desk. Video Documentation.topic stays
free text, so topics already typed on old videos are left as they are.
"""

import frappe

VIDEO_TOPICS = [
	"Labour rights",
	"Women's rights",
	"Domestic violence",
	"Marriage and divorce",
	"Maintenance",
	"Children's rights",
	"Property and land",
	"Government schemes and entitlements",
	"Consumer rights",
	"Police and arrest",
	"Caste discrimination",
	"Senior citizens",
	"Other",
]


def execute():
	for order, option in enumerate(VIDEO_TOPICS, start=1):
		if frappe.db.exists("Video Topic", option):
			continue
		frappe.get_doc(
			{
				"doctype": "Video Topic",
				"option": option,
				"display_order": 1000 if option == "Other" else order * 10,
				"enabled": 1,
			}
		).insert(ignore_permissions=True)
