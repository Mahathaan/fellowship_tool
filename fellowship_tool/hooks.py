app_name = "fellowship_tool"
app_title = "Nyaaya Fellowship"
app_publisher = "Mahathaan Groups"
app_description = "This is a Nyaaya Fellowship Management Tool"
app_email = "friends@mahathaan.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "fellowship_tool",
# 		"logo": "/assets/fellowship_tool/logo.png",
# 		"title": "Nyaaya Fellowship",
# 		"route": "/fellowship_tool",
# 		"has_permission": "fellowship_tool.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/fellowship_tool/css/fellowship_tool.css"
# app_include_js = "/assets/fellowship_tool/js/fellowship_tool.js"

# include js, css files in header of web template
# web_include_css = "/assets/fellowship_tool/css/fellowship_tool.css"
# web_include_js = "/assets/fellowship_tool/js/fellowship_tool.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "fellowship_tool/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "fellowship_tool/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "fellowship_tool.utils.jinja_methods",
# 	"filters": "fellowship_tool.utils.jinja_filters"
# }

# Installation
# ------------

# Roles and User.assigned_state must exist before DocType permissions sync.
before_migrate = "fellowship_tool.nyaaya_fellowship.setup.setup_roles_and_fields"

# The State/District masters can only be seeded once their DocTypes exist, so the
# seed (and the free-text → link migration it carries) runs after schema sync.
# The client backfill runs after the location seed: it copies a record's state
# onto the Client it creates, and that state has to be a valid link first.
after_migrate = [
	"fellowship_tool.nyaaya_fellowship.setup.seed_location_masters",
	"fellowship_tool.nyaaya_fellowship.setup.backfill_clients",
	"fellowship_tool.nyaaya_fellowship.setup.migrate_partner_organisations",
	"fellowship_tool.nyaaya_fellowship.account.ensure_languages",
]
after_install = [
	"fellowship_tool.nyaaya_fellowship.setup.setup_roles_and_fields",
	"fellowship_tool.nyaaya_fellowship.setup.seed_location_masters",
	# After the State masters: some participant profiles are limited to a state.
	"fellowship_tool.nyaaya_fellowship.patches.seed_form_options.execute",
	"fellowship_tool.nyaaya_fellowship.patches.seed_case_types.execute",
	"fellowship_tool.nyaaya_fellowship.patches.seed_video_topics.execute",
	"fellowship_tool.nyaaya_fellowship.account.ensure_languages",
]

# Uninstallation
# ------------

# before_uninstall = "fellowship_tool.uninstall.before_uninstall"
# after_uninstall = "fellowship_tool.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "fellowship_tool.utils.before_app_install"
# after_app_install = "fellowship_tool.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "fellowship_tool.utils.before_app_uninstall"
# after_app_uninstall = "fellowship_tool.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "fellowship_tool.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

_PERMISSIONS = "fellowship_tool.nyaaya_fellowship.permissions"

# Filters lists and reports.
permission_query_conditions = {
	"LLP Session": f"{_PERMISSIONS}.llp_session_query_conditions",
	"Partner Organisation": f"{_PERMISSIONS}.partner_organisation_query_conditions",
	"Client Counselling": f"{_PERMISSIONS}.fellow_owned_query_conditions",
	"New Client Onboarding": f"{_PERMISSIONS}.fellow_owned_query_conditions",
	"Pre Litigation Support": f"{_PERMISSIONS}.fellow_owned_query_conditions",
	"Case Status Update": f"{_PERMISSIONS}.case_update_query_conditions",
	"Video Documentation": f"{_PERMISSIONS}.video_query_conditions",
	"Ask Nyaaya Question": f"{_PERMISSIONS}.fellow_owned_query_conditions",
	"Client": f"{_PERMISSIONS}.fellow_owned_query_conditions",
	"Record Comment": f"{_PERMISSIONS}.record_comment_query_conditions",
	"Record Flag": f"{_PERMISSIONS}.record_flag_query_conditions",
	"Fellow Application": f"{_PERMISSIONS}.fellow_application_query_conditions",
	"Finance Claim": f"{_PERMISSIONS}.finance_claim_query_conditions",
}

# Guards a single document opened directly by name.
has_permission = {
	"LLP Session": f"{_PERMISSIONS}.llp_session_has_permission",
	"Partner Organisation": f"{_PERMISSIONS}.partner_organisation_has_permission",
	"Client Counselling": f"{_PERMISSIONS}.fellow_owned_has_permission",
	"New Client Onboarding": f"{_PERMISSIONS}.fellow_owned_has_permission",
	"Pre Litigation Support": f"{_PERMISSIONS}.fellow_owned_has_permission",
	"Case Status Update": f"{_PERMISSIONS}.case_update_has_permission",
	"Video Documentation": f"{_PERMISSIONS}.video_has_permission",
	"Ask Nyaaya Question": f"{_PERMISSIONS}.fellow_owned_has_permission",
	"Client": f"{_PERMISSIONS}.fellow_owned_has_permission",
	"Record Comment": f"{_PERMISSIONS}.record_comment_has_permission",
	"Record Flag": f"{_PERMISSIONS}.record_flag_has_permission",
	"Fellow Application": f"{_PERMISSIONS}.fellow_application_has_permission",
	"Finance Claim": f"{_PERMISSIONS}.finance_claim_has_permission",
}

# Hearing dates become calendar Events (and Google Calendar entries once OAuth
# creds exist in site_config).
# Every record with a validation queue records who signed it off, and refuses the
# change to anyone who may not make it.
_VALIDATED_DOCTYPES = (
	"LLP Session",
	"Client Counselling",
	"New Client Onboarding",
	"Pre Litigation Support",
	"Case Status Update",
)

doc_events = {
	doctype: {"before_save": f"{_PERMISSIONS}.stamp_validation"} for doctype in _VALIDATED_DOCTYPES
}

doc_events.update({
	"User": {
		"validate": "fellowship_tool.nyaaya_fellowship.onboarding.validate_user",
	},
	"Finance Claim": {
		"after_insert": "fellowship_tool.nyaaya_fellowship.finance.tell_approvers",
	},
	"New Client Onboarding": {
		"before_save": f"{_PERMISSIONS}.stamp_validation",
		"on_update": "fellowship_tool.nyaaya_fellowship.gcal.sync_hearing_event",
	},
	"LLP Session": {
		"before_save": f"{_PERMISSIONS}.stamp_validation",
		"on_update": "fellowship_tool.nyaaya_fellowship.gcal.sync_llp_event",
	},
})

# A client moves to the deepest stage their work has reached (and a pre-litigation
# request that ends "Moved to Litigation" takes them to court).
for _doctype in ("Client Counselling", "Pre Litigation Support", "New Client Onboarding"):
	_events = doc_events.setdefault(_doctype, {})
	_existing = _events.get("on_update")
	_existing = [_existing] if isinstance(_existing, str) else list(_existing or [])
	_events["on_update"] = _existing + ["fellowship_tool.nyaaya_fellowship.clients.advance_layer"]

# State Managers and the Coordinator hear by email when a record waits for them.
for _doctype in ("LLP Session", "Client Counselling", "Pre Litigation Support", "New Client Onboarding"):
	_events = doc_events.setdefault(_doctype, {})
	_existing = _events.get("on_update")
	_existing = [_existing] if isinstance(_existing, str) else list(_existing or [])
	_events["on_update"] = _existing + ["fellowship_tool.nyaaya_fellowship.notify.record_waiting"]
# A partner a fellow typed that is not in the list yet is saved as a pending partner.
# Pre Litigation Support holds the name as Data; the Link doctypes adopt in their
# controllers (partners.LinkAdopter), because Frappe checks Links before this hook.
doc_events["Pre Litigation Support"]["before_validate"] = ["fellowship_tool.nyaaya_fellowship.partners.adopt"]
# A client shown by initials is never named on a record about them.
for _doctype in ("Client Counselling", "Pre Litigation Support", "New Client Onboarding"):
	doc_events[_doctype].setdefault("before_validate", []).append(
		"fellowship_tool.nyaaya_fellowship.client_names.copy_shown_name"
	)
# The next date a fellow reports moves the case and its calendar entry.
doc_events["Case Status Update"]["after_insert"] = "fellowship_tool.nyaaya_fellowship.case_updates.carry_next_date"
del _doctype, _events, _existing  # not hooks themselves

# The Vue app lives at /fellowship; client-side routes fall through to it.
website_route_rules = [
	{"from_route": "/fellowship/<path:app_path>", "to_route": "fellowship"},
]

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# Next hearings from eCourts, so the calendar does not wait for a fellow to retype them.
scheduler_events = {
	"daily": [
		"fellowship_tool.nyaaya_fellowship.hearings.refresh_hearings",
	],
	# Site time. The evening before, not midnight: that is when tomorrow is planned.
	"cron": {"0 18 * * *": ["fellowship_tool.nyaaya_fellowship.push.daily"]},
}

# scheduler_events = {
# 	"all": [
# 		"fellowship_tool.tasks.all"
# 	],
# 	"daily": [
# 		"fellowship_tool.tasks.daily"
# 	],
# 	"hourly": [
# 		"fellowship_tool.tasks.hourly"
# 	],
# 	"weekly": [
# 		"fellowship_tool.tasks.weekly"
# 	],
# 	"monthly": [
# 		"fellowship_tool.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "fellowship_tool.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "fellowship_tool.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "fellowship_tool.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["fellowship_tool.utils.before_request"]
# after_request = ["fellowship_tool.utils.after_request"]

# Job Events
# ----------
# before_job = ["fellowship_tool.utils.before_job"]
# after_job = ["fellowship_tool.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"fellowship_tool.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

