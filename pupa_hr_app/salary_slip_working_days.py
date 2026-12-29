import frappe

# Standard working days for every month, regardless of calendar.
FIXED_WORKING_DAYS = 26


def fix_working_days(doc, method=None):
	"""Use a fixed 26 working days and recalculate payment days from it."""
	doc.total_working_days = FIXED_WORKING_DAYS
	absent = frappe.utils.flt(doc.get("absent_days"))
	lwp = frappe.utils.flt(doc.get("leave_without_pay"))
	doc.payment_days = max(FIXED_WORKING_DAYS - absent - lwp, 0)
