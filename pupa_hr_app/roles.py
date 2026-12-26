import frappe

HO, SALES = "HO PMS User", "Sales PMS User"


def _ensure(role):
	if not frappe.db.exists("Role", role):
		frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)


def sync_pms_roles(doc, method=None):
	"""Give HO / Sales PMS roles from the Employee's branch and department."""
	if not doc.user_id or not frappe.db.exists("User", doc.user_id):
		return
	_ensure(HO)
	_ensure(SALES)
	user = frappe.get_doc("User", doc.user_id)
	want_ho = (doc.branch or "").strip().lower() == "head office"
	want_sales = (doc.department or "").strip().lower().startswith("sales")
	for role, on in ((HO, want_ho), (SALES, want_sales)):
		has = role in [r.role for r in user.roles]
		if on and not has:
			user.add_roles(role)
		elif not on and has:
			user.remove_roles(role)


def backfill():
	for e in frappe.get_all("Employee", filters={"status": "Active"}, fields=["name"]):
		sync_pms_roles(frappe.get_doc("Employee", e.name))
	frappe.db.commit()
	print("roles synced")
