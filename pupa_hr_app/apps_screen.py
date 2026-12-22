import frappe

ALLOWED = ("Pupa HR Access", "HR Manager", "System Manager")


def has_access():
	"""Shows the Pupa HR tile only to HR, admins and the Pupa HR Access role."""
	return bool(set(ALLOWED) & set(frappe.get_roles()))
