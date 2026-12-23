import frappe
from frappe.utils import nowdate


def _clock(td):
	"""Turns a Shift Type time (timedelta) into 9:00 AM."""
	if not td:
		return ""
	mins = int(td.total_seconds()) // 60
	h, m = divmod(mins, 60)
	return f"{h % 12 or 12}:{m:02d} {'AM' if h < 12 else 'PM'}"


@frappe.whitelist()
def header():
	"""Name, branch and today's shift for the logged-in user. Read-only."""
	user = frappe.session.user
	if user == "Guest":
		frappe.throw("Please log in", frappe.PermissionError)
	emp = frappe.db.get_value("Employee", {"user_id": user}, ["name", "employee_name", "branch"], as_dict=True)
	name = (emp.employee_name if emp else frappe.db.get_value("User", user, "first_name")) or user
	branch = emp.branch if emp else ""
	start = end = ""
	if emp:
		today = nowdate()
		row = frappe.db.sql(
			"""select st.start_time, st.end_time
			from `tabShift Assignment` sa
			join `tabShift Type` st on st.name = sa.shift_type
			where sa.employee = %s and sa.docstatus = 1 and sa.start_date <= %s
			and (sa.end_date is null or sa.end_date >= %s)
			order by sa.start_date desc limit 1""",
			(emp.name, today, today),
			as_dict=True,
		)
		if row:
			start, end = _clock(row[0].start_time), _clock(row[0].end_time)
	return {"name": name, "branch": branch, "start": start, "end": end}
