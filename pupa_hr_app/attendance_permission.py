import frappe
from frappe import _
from frappe.utils import get_time


def validate(doc, method=None):
	"""A Permission request needs a From Time and To Time on the same day, with To Time after From Time."""
	if doc.get("reason") != "Permission":
		return
	if not doc.get("permission_from_time") or not doc.get("permission_to_time"):
		frappe.throw(_("Enter From Time and To Time for a Permission request."))
	if get_time(doc.permission_to_time) <= get_time(doc.permission_from_time):
		frappe.throw(_("To Time must be after From Time."))
	if doc.from_date != doc.to_date:
		frappe.throw(_("A Permission request must be for one day. Set To Date equal to From Date."))
