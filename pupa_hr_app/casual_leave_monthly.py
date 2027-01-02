import frappe
from frappe.utils import add_months, get_first_day, get_last_day, getdate, nowdate

LEAVE_TYPE = "Casual Leave"
WAIT_MONTHS = 3
COMPANY = "PUPA CERAMIC"


def eligible_from(joined):
	"""First day a joiner can receive the monthly credit: the month after 3 full months from joining."""
	return get_first_day(add_months(getdate(joined), WAIT_MONTHS + 1))


def credit_month(day=None):
	"""Creates this month's 1-day casual leave for every eligible employee. Runs on the 1st."""
	today = getdate(day or nowdate())
	start = get_first_day(today)
	end = get_last_day(today)
	period = frappe.db.get_value("Leave Period",
		{"from_date": ["<=", start], "to_date": [">=", end], "company": COMPANY}, "name")
	if not period:
		frappe.log_error(title="Casual leave: no leave period", message=f"No leave period for {start}")
		return

	for e in frappe.get_all("Employee", filters={"status": "Active", "company": COMPANY},
			fields=["name", "date_of_joining"]):
		if not e.date_of_joining or start < eligible_from(e.date_of_joining):
			continue
		if frappe.db.exists("Leave Allocation", {"employee": e.name, "leave_type": LEAVE_TYPE,
				"from_date": start, "docstatus": ["!=", 2]}):
			continue
		try:
			doc = frappe.get_doc({
				"doctype": "Leave Allocation",
				"employee": e.name,
				"leave_type": LEAVE_TYPE,
				"from_date": start,
				"to_date": end,
				"new_leaves_allocated": 1,
				"leave_period": period,
				"carry_forward": 0,
			})
			doc.insert(ignore_permissions=True)
			doc.submit()
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"Casual leave credit failed: {e.name}", message=frappe.get_traceback())
