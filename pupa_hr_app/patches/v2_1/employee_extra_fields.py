import frappe

FIELDS = [
	{"fieldname": "reports_to_email", "fieldtype": "Link", "options": "User",
	 "label": "Reports to Email", "insert_after": "designation"},
	{"fieldname": "l1_manager_email", "fieldtype": "Link", "options": "User",
	 "label": "L1 Manager Email", "insert_after": "reports_to"},
	{"fieldname": "custom_aadhar_number", "fieldtype": "Data",
	 "label": "Aadhar Number", "insert_after": "health_details"},
	{"fieldname": "custom_father_name", "fieldtype": "Data",
	 "label": "Father Name", "insert_after": "custom_aadhar_number"},
	{"fieldname": "custom_religion", "fieldtype": "Data",
	 "label": "Religion", "insert_after": "custom_father_name"},
]


def execute():
	"""Adds the Pupa Employee fields that exist on stage but were missing on live."""
	for f in FIELDS:
		name = "Employee-" + f["fieldname"]
		if frappe.db.exists("Custom Field", name):
			continue
		if frappe.get_meta("Employee").has_field(f["fieldname"]):
			continue
		frappe.get_doc(dict(doctype="Custom Field", dt="Employee", **f)).insert(ignore_permissions=True)
	frappe.db.commit()
