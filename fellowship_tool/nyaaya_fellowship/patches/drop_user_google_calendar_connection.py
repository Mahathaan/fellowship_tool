"""Calendars are now written by a service account, so per-user OAuth tokens are
not needed. Delete the DocType, and with it every stored refresh token."""

import frappe


def execute():
	frappe.delete_doc("DocType", "User Google Calendar Connection", force=1, ignore_missing=True)
