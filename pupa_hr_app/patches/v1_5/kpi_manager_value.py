import frappe

CHILD = "Monthly KPI Entry Item"


def execute():
        if not frappe.db.exists("Custom Field", CHILD + "-manager_value"):
                frappe.get_doc({
                        "doctype": "Custom Field",
                        "dt": CHILD,
                        "fieldname": "manager_value",
                        "fieldtype": "Float",
                        "label": "Manager Value",
                        "precision": "3",
                        "insert_after": "actual_value",
                }).insert(ignore_permissions=True)

        name = CHILD + "-actual_value-label-Data"
        if frappe.db.exists("Property Setter", name):
                ps = frappe.get_doc("Property Setter", name)
                ps.value = "Employee Value"
                ps.save(ignore_permissions=True)
        else:
                ps = frappe.get_doc({
                        "doctype": "Property Setter",
                        "doc_type": CHILD,
                        "doctype_or_field": "DocField",
                        "field_name": "actual_value",
                        "property": "label",
                        "property_type": "Data",
                        "value": "Employee Value",
                })
                ps.flags.name_set = True
                ps.name = name
                ps.insert(ignore_permissions=True)

        frappe.clear_cache(doctype="Monthly KPI Entry")
        frappe.db.commit()
