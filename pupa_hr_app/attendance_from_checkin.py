import frappe
from frappe.utils import getdate, nowdate


def build_for_day(day=None):
	"""Create or refresh the day's Attendance from the first IN and last OUT, ignoring shift times."""
	day = getdate(day or nowdate())
	rows = frappe.db.sql(
		"""select employee,
			min(case when log_type = 'IN' then time end) as first_in,
			max(case when log_type = 'OUT' then time end) as last_out
		from `tabEmployee Checkin`
		where date(time) = %s
		group by employee""",
		day, as_dict=True,
	)
	for r in rows:
		if not r.first_in:
			continue
		hours = 0
		if r.last_out and r.last_out > r.first_in:
			hours = round((r.last_out - r.first_in).total_seconds() / 3600, 2)
		existing = frappe.db.get_value("Attendance",
			{"employee": r.employee, "attendance_date": day, "docstatus": ["!=", 2]},
			["name", "docstatus"], as_dict=True)
		if existing and existing.docstatus == 1:
			continue  # already submitted; corrections go through Attendance Request
		if existing:
			att = frappe.get_doc("Attendance", existing.name)
		else:
			att = frappe.new_doc("Attendance")
			att.employee = r.employee
			att.attendance_date = day
			att.company = frappe.db.get_value("Employee", r.employee, "company")
		att.status = "Present"
		att.working_hours = hours
		att.save(ignore_permissions=True)
	frappe.db.commit()
