import frappe


def execute():
	"""Adds Permission to the Attendance Request Reason options (idempotent)."""
	dt = "Attendance Request"
	field = next((f for f in frappe.get_meta(dt).fields
		if f.fieldtype == "Select" and f.label == "Reason"), None)
	if not field:
		frappe.log_error(title="Attendance Request: Reason field not found")
		return
	current = [o.strip() for o in (field.options or "").split("\n") if o.strip()]
	if "Permission" in current:
		return
	new_opts = current + ["Permission"]
	name = f"{dt}-{field.fieldname}-options-Text"
	if frappe.db.exists("Property Setter", name):
		ps = frappe.get_doc("Property Setter", name)
		ps.value = "\n".join(new_opts)
		ps.save(ignore_permissions=True)
	else:
		ps = frappe.get_doc({
			"doctype": "Property Setter",
			"doc_type": dt,
			"doctype_or_field": "DocField",
			"field_name": field.fieldname,
			"property": "options",
			"property_type": "Text",
			"value": "\n".join(new_opts),
		})
		ps.flags.name_set = True
		ps.name = name
		ps.insert(ignore_permissions=True)
	frappe.clear_cache(doctype=dt)
