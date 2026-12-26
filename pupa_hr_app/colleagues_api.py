import frappe
from frappe import _
from frappe.utils import cint

LIST_FIELDS = ["employee_name", "designation", "department", "branch", "image", "status"]
DETAIL_FIELDS = LIST_FIELDS + ["reports_to", "company_email", "cell_number", "employee_number"]


def _cols(fields):
	meta = frappe.get_meta("Employee")
	return ["name"] + [f for f in fields if meta.has_field(f)]


def _login():
	if frappe.session.user == "Guest":
		frappe.throw(_("Please log in to see colleagues"), frappe.PermissionError)


@frappe.whitelist()
def me():
	_login()
	return frappe.db.get_value("Employee", {"user_id": frappe.session.user}, _cols(LIST_FIELDS), as_dict=True) or {}


@frappe.whitelist()
def search(q="", department="", limit=60):
	_login()
	filters = {"status": "Active"}
	if department:
		filters["department"] = department
	q = (q or "").strip()
	or_filters = None
	if q:
		like = "%" + q + "%"
		or_filters = {"employee_name": ["like", like], "designation": ["like", like],
			"department": ["like", like], "name": ["like", like]}
	return frappe.get_all("Employee", filters=filters, or_filters=or_filters,
		fields=_cols(LIST_FIELDS), order_by="employee_name asc",
		limit_page_length=min(cint(limit) or 60, 200))


@frappe.whitelist()
def profile(employee):
	_login()
	doc = frappe.db.get_value("Employee", employee, _cols(DETAIL_FIELDS), as_dict=True)
	if not doc or doc.get("status") != "Active":
		frappe.throw(_("Employee not found"))
	manager = None
	if doc.get("reports_to"):
		manager = frappe.db.get_value("Employee", doc.reports_to,
			_cols(["employee_name", "designation", "image", "company_email", "cell_number"]), as_dict=True)
	peers = []
	if doc.get("department"):
		peers = frappe.get_all("Employee",
			filters={"department": doc.department, "status": "Active", "name": ["!=", doc.name]},
			fields=_cols(LIST_FIELDS), order_by="employee_name asc", limit_page_length=200)
	return {"employee": doc, "manager": manager, "peers": peers}


@frappe.whitelist()
def departments():
	_login()
	rows = frappe.db.sql(
		"select department from `tabEmployee` where status = 'Active' and ifnull(department, '') != ''",
		as_dict=True)
	counts = {}
	for r in rows:
		counts[r.department] = counts.get(r.department, 0) + 1
	return [{"department": k, "count": counts[k]} for k in sorted(counts)]
