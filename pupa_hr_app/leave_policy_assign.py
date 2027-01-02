import frappe
from frappe import _
from frappe.utils import add_months, get_first_day, getdate

POLICY = "HR-LPOL-2025-00001"
# Financial year start. Earlier joiners are already on the policy and are not touched.
CUTOFF = "2026-04-01"


def effective_from(joined):
	"""Credit starts on the 1st of the 4th month after joining (June joiner -> 1 October)."""
	return get_first_day(add_months(getdate(joined), 4))


def pending():
	"""Active employees from the cutoff who do not yet have the policy."""
	rows = frappe.get_all(
		"Employee",
		filters={"status": "Active", "date_of_joining": [">=", CUTOFF]},
		fields=["name", "employee_name", "date_of_joining"],
		order_by="date_of_joining",
	)
	out = []
	for e in rows:
		if not frappe.db.exists("Leave Policy Assignment",
				{"employee": e.name, "leave_policy": POLICY, "docstatus": ["!=", 2]}):
			out.append(e)
	return out


def assign_new_joiners():
	"""Daily job: assigns the policy to new joiners. Safe to run repeatedly."""
	for e in pending():
		try:
			doc = frappe.get_doc({
				"doctype": "Leave Policy Assignment",
				"employee": e.name,
				"leave_policy": POLICY,
				"effective_from": effective_from(e.date_of_joining),
			})
			doc.insert(ignore_permissions=True)
			doc.submit()
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=_("Leave policy assignment failed: {0}").format(e.name),
				message=frappe.get_traceback())
