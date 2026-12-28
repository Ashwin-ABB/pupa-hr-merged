import frappe
from frappe.utils import add_days, getdate

COMP_OFF_DAYS = 30


def _leave_type_is_comp_off(leave_type):
	return leave_type and "comp" in leave_type.lower()


def set_validity(doc, method=None):
	"""On approval of a Compensatory Leave Request, limit the granted comp off to 30 days from the work date."""
	if doc.docstatus != 1:
		return
	alloc = frappe.db.get_value("Leave Allocation",
		{"employee": doc.employee, "docstatus": 1, "leave_type": ["like", "%Comp%"],
		 "from_date": ["<=", doc.work_from_date or doc.work_end_date]},
		["name", "leave_type"], as_dict=True, order_by="creation desc")
	if alloc and _leave_type_is_comp_off(alloc.leave_type):
		end = add_days(getdate(doc.work_end_date or doc.work_from_date), COMP_OFF_DAYS)
		frappe.db.set_value("Leave Allocation", alloc.name, "to_date", end)


def apply_to_existing():
	"""One-time: cap existing comp off allocations at 30 days from their work date."""
	for r in frappe.get_all("Leave Allocation",
			filters={"leave_type": ["like", "%Comp%"], "docstatus": 1},
			fields=["name", "from_date", "to_date"]):
		end = add_days(getdate(r.from_date), COMP_OFF_DAYS)
		if not r.to_date or getdate(r.to_date) > end:
			frappe.db.set_value("Leave Allocation", r.name, "to_date", end)
	frappe.db.commit()
