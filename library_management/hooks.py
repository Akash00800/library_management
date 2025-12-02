# apps/library_management/library_management/hooks.py

app_name = "library_management"
app_title = "Library Management"
app_publisher = "Akash"
app_description = "App For Managing Library"
app_email = "akashper008@gmail.com"
app_license = "MIT"

# -----------------------
# Includes
# -----------------------

doctype_js = {
    "Library Member": "public/js/library_member.js",
    "Library Transaction": "public/js/library_transaction.js",
    # If this was intended as a list view script, keep it; otherwise you can remove/adjust
    "Library Member List": "public/js/library_member_list.js",
    # Salary Slip client script (custom preview/populate UI)
    "Salary Slip": "public/js/salary_slip_actual_structure.js"
}

page_js = {
    "my-library-page": "public/js/my_library_page.js"
}

# -----------------------
# Fixtures / after_migrate
# -----------------------

fixtures = ["Custom Field"]

def patch_items():
    import library_management.patches.item_patch

after_migrate = [
    "library_management.custom.item_custom_fields.create_custom_fields",
    "library_management.custom.create_sales_fields.create_custom_fields",
    "library_management.hooks.patch_items",
]

# -----------------------
# Doc Events
# -----------------------

doc_events = {
    "Sales Invoice": {
        "before_insert": "library_management.api.copy_purity_stone_weight"
    },
    "Salary Slip": {
        "validate": "library_management.salary_helpers.populate_actual_structure_from_salary_structure"
    }
    #  "Salary Slip": {
    #     "validate": "library_management.salary_helpers.sync_actual_deductions_to_builtin"
    # }
    # "Salary Slip": {
    # "validate": [
    #     "library_management.salary_helpers.populate_actual_structure_from_salary_structure",
    #     "library_management.salary_helpers.sync_actual_deductions_to_builtin"
    # ],
    # we intentionally do NOT overwrite ERPNext earnings on before_submit
# }

}

# -----------------------
# Override / Custom mappings (none by default)
# -----------------------

override_whitelisted_methods = {}

# -----------------------
# Monkey patches (load carefully)
# -----------------------

try:
    # import optional monkey patch modules here, but avoid running heavy code at import time
    # import library_management.patches.item_patch
    # import library_management.patches.purchase_invoice_patch
    pass
except Exception:
    import frappe
    frappe.log("library_management: failed to import optional monkey patches", "library_management")

# -----------------------
# Other defaults (kept commented for reference)
# -----------------------
# (omitted for brevity)

# -----------------------
# Other sample / commented configs kept below for reference (no-op)
# -----------------------

# app_include_css = "/assets/library_management/css/library_management.css"
# app_include_js = "/assets/library_management/js/library_management.js"
# web_include_css = "/assets/library_management/css/library_management.css"
# web_include_js = "/assets/library_management/js/library_management.js"
# ... (other defaults omitted)

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "library_management/public/scss/website"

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
# app_include_icons = "library_management/public/icons.svg"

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

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "library_management.utils.jinja_methods",
# 	"filters": "library_management.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "library_management.install.before_install"
# after_install = "library_management.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "library_management.uninstall.before_uninstall"
# after_uninstall = "library_management.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "library_management.utils.before_app_install"
# after_app_install = "library_management.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "library_management.utils.before_app_uninstall"
# after_app_uninstall = "library_management.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "library_management.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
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

# scheduler_events = {
# 	"all": [
# 		"library_management.tasks.all"
# 	],
# 	"daily": [
# 		"library_management.tasks.daily"
# 	],
# 	"hourly": [
# 		"library_management.tasks.hourly"
# 	],
# 	"weekly": [
# 		"library_management.tasks.weekly"
# 	],
# 	"monthly": [
# 		"library_management.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "library_management.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "library_management.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "library_management.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["library_management.utils.before_request"]
# after_request = ["library_management.utils.after_request"]

# Job Events
# ----------
# before_job = ["library_management.utils.before_job"]
# after_job = ["library_management.utils.after_job"]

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
# 	"library_management.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

