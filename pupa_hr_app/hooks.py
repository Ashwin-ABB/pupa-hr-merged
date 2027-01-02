app_name = "pupa_hr_app"
app_title = "Pupa HR"
app_publisher = "Pupa"
app_description = "HR, Payroll, Hire, HO PMS, Sales PMS and face check-in in one Pupa HR app"
app_email = "admin@example.com"
app_license = "mit"
app_include_css = ["/assets/pupa_hr_app/css/pupa_theme.css", "/assets/pupa_hr_app/css/desk_collapse.css"]
app_include_js = ["/assets/pupa_hr_app/js/pupa_theme.js", "/assets/pupa_hr_app/js/home_button.js", "/assets/pupa_hr_app/js/desk_mobile.js"]
required_apps = ["frappe", "hrms"]

# Face check-in front end on the Employee Checkin form and list
doctype_js = {"Employee Checkin": "public/js/employee_checkin.js"}
doctype_list_js = {
    "Employee Checkin": "public/js/employee_checkin_list.js",
    "KPI Master": "public/js/kpi_master_list.js",
    "HO PTS Master": "public/js/ho_pts_master_list.js",
}

before_migrate = ["pupa_hr_app.install.setup_modules"]
after_install = "pupa_hr_app.install.after_install"
after_migrate = ["pupa_hr_app.install.after_migrate"]

# makes get_print_data() available to the coloured Sales Traffic Light print formats
jinja = {"methods": ["pupa_hr_app.sales_traffic_light.traffic_light.get_print_data"]}

# Employee Checkin: no check-in until policies are accepted, and the face must match
doc_events = {
	"Employee Checkin": {
		"validate": [
			"pupa_hr_app.policies.checkin.validate_policies_accepted",
			"pupa_hr_app.face_checkin.verify.validate_checkin_face",
		],
	},
}

# Employee Checkin: each employee sees only their own; System Manager and HR Manager see all
permission_query_conditions = {
	"Employee Checkin": "pupa_hr_app.permissions.employee_checkin_condition",
}

# One home-grid tile for everything. Shown to HR and the Pupa HR Access role.
add_to_apps_screen = [
	{
		"name": "pupa_hr_app",
		"logo": "/assets/pupa_hr_app/images/hr-app.png",
		"title": "Pupa HR",
		"route": "/pupa-hr",
		"has_permission": "pupa_hr_app.apps_screen.has_access",
	},
]

doc_events = {
	"Employee": {
		"on_update": "pupa_hr_app.roles.sync_pms_roles",
	}
}

# Employee personal fields, kept in code (created or updated on migrate)
fixtures = [
	{
		"dt": "Custom Field",
		"filters": [["name", "in", [
			"Employee-custom_aadhar_number",
			"Employee-custom_father_name",
			"Employee-custom_religion",
		]]],
	},
]

# Employee: fill Reports to / L1 Manager from the selected manager emails
doc_events.setdefault("Employee", {})["before_validate"] = "pupa_hr_app.employee_fields.fill_managers"

# Attendance from check-ins, ignoring shift times (runs every 30 minutes)
scheduler_events = {
    "cron": {
        "0 1 1 * *": ["pupa_hr_app.casual_leave_monthly.credit_month"],
        "0 * * * *": ["pupa_hr_app.kra.doctype.ho_pts_entry.ho_pts_entry.freeze_overdue"],
        "*/30 * * * *": [
            "pupa_hr_app.attendance_from_checkin.build_for_day",
        ],
    },
}

# Comp off: 30-day validity from the work date
doc_events.setdefault("Compensatory Leave Request", {})["on_update_after_submit"] = "pupa_hr_app.comp_off_validity.set_validity"

# Salary Slip: fixed 26 working days every month
doc_events.setdefault("Salary Slip", {})["validate"] = "pupa_hr_app.salary_slip_working_days.fix_working_days"

# Makkal Kural: mail on registration and on closing
doc_events.setdefault("MAKKAL KURAL Details", {}).update({
    "after_insert": "pupa_hr_app.kra.makkal_kural_notify.on_registered",
    "on_update": "pupa_hr_app.kra.makkal_kural_notify.on_status_change",
})

# Attendance Request: Permission needs From Time and To Time on one day
doc_events.setdefault("Attendance Request", {})["validate"] = "pupa_hr_app.attendance_permission.validate"
