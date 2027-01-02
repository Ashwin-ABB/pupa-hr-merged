import frappe


def execute():
	"""Leave period for 2027, so monthly casual leave has a period to sit in."""
	company = "PUPA CERAMIC"
	name = "HR-LPR-2027-" + company
	if frappe.db.exists("Leave Period", {"from_date": "2027-01-01", "company": company}):
		return
	frappe.get_doc({
		"doctype": "Leave Period",
		"from_date": "2027-01-01",
		"to_date": "2027-12-31",
		"is_active": 1,
		"company": company,
	}).insert(ignore_permissions=True)
	frappe.db.commit()
