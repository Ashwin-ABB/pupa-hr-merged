import frappe

FIELDS = [
	{"fieldname": "permission_from_time", "fieldtype": "Time", "label": "From Time",
	 "insert_after": "reason",
	 "depends_on": "eval:doc.reason=='Permission'",
	 "mandatory_depends_on": "eval:doc.reason=='Permission'"},
	{"fieldname": "permission_to_time", "fieldtype": "Time", "label": "To Time",
	 "insert_after": "permission_from_time",
	 "depends_on": "eval:doc.reason=='Permission'",
	 "mandatory_depends_on": "eval:doc.reason=='Permission'"},
]


def execute():
	"""Adds From Time and To Time to Attendance Request, shown only for the Permission reason."""
	for f in FIELDS:
		name = "Attendance Request-" + f["fieldname"]
		if frappe.db.exists("Custom Field", name):
			continue
		if frappe.get_meta("Attendance Request").has_field(f["fieldname"]):
			continue
		frappe.get_doc(dict(doctype="Custom Field", dt="Attendance Request", **f)).insert(ignore_permissions=True)
	frappe.db.commit()
