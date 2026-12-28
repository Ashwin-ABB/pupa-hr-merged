import frappe
from frappe.utils import add_days, getdate, nowdate


def _is_holiday(employee, day):
        holiday_list = frappe.db.get_value("Employee", employee, "holiday_list")
        return bool(holiday_list) and bool(
                frappe.db.exists("Holiday", {"parent": holiday_list, "parenttype": "Holiday List", "holiday_date": day})
        )


def _is_off_day(employee, day):
        """Sundays and holidays from the employee's Holiday List."""
        return day.weekday() == 6 or _is_holiday(employee, day)


def _comp_off_filed(employee, day):
        """True if a non-cancelled Compensatory Leave Request covers this date."""
        return bool(frappe.db.sql(
                """select name from `tabCompensatory Leave Request`
                where employee = %s and docstatus != 2
                and %s between work_from_date and coalesce(work_end_date, work_from_date)
                limit 1""",
                (employee, day),
        ))


def build_for_day(day=None):
        """Create or refresh the day's Attendance from the first IN and last OUT, ignoring shift times.

        A day that has ended with a check-in but no check-out becomes Absent.
        Sundays and holidays are skipped, unless the employee worked that day and no comp off was filed for it.
        Absent days are left alone, and days HR has decided (hr_override) are never touched.
        """
        day = getdate(day or nowdate())
        ended = day < getdate(nowdate())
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
                        ["name", "docstatus", "status", "hr_override"], as_dict=True)
                if existing and existing.docstatus == 1:
                        continue  # already submitted; corrections go through Attendance Request
                if existing and (existing.hr_override or existing.status == "Absent"):
                        continue  # HR has decided this day, or it is already Absent
                if existing:
                        att = frappe.get_doc("Attendance", existing.name)
                else:
                        att = frappe.new_doc("Attendance")
                        att.employee = r.employee
                        att.attendance_date = day
                        att.company = frappe.db.get_value("Employee", r.employee, "company")

                missing_checkout = not r.last_out and ended
                if missing_checkout and _is_off_day(r.employee, day):
                        if _comp_off_filed(r.employee, day):
                                att.status = "Present"
                                att.working_hours = hours
                        else:
                                att.status = "Absent"
                                att.working_hours = 0
                elif missing_checkout:
                        att.status = "Absent"
                        att.working_hours = 0
                else:
                        att.status = "Present"
                        att.working_hours = hours
                att.save(ignore_permissions=True)
        frappe.db.commit()


def mark_yesterday():
        """Daily job at 00:05: finalise the day that has just ended."""
        build_for_day(add_days(nowdate(), -1))
