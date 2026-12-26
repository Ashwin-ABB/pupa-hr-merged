import frappe
from frappe.permissions import add_permission, update_permission_property

ESS, HRM, HRU, MIS = "Employee Self Service", "HR Manager", "HR User", "MIS"
HO, SALES = "HO PMS User", "Sales PMS User"

# Doctype lists are best guesses. Missing names are printed on the dry run.
PLAN = {
	"HR": {"roles": [ESS], "doctypes": ["Leave Application", "Attendance Request", "Expense Claim",
		"Holiday List", "Employee Checkin", "Compensatory Leave Request"], "reports": []},
	"Payroll": {"roles": [HRM, HRU], "doctypes": ["Salary Slip", "Salary Structure", "Payroll Entry"], "reports": []},
	"Hire": {"roles": [HRM, HRU], "doctypes": ["Job Opening", "Job Applicant", "Job Offer"], "reports": []},
	"Service Request": {"roles": [ESS], "doctypes": ["Customer Service Request Form", "MAKKAL KURAL Details"], "reports": []},
	"HO PMS Entry": {"roles": [HO], "doctypes": ["Monthly KPI Entry", "HO PTS Entry", "Internal Feedback",
		"Manager Rating Employee", "Employee Rating Manager"], "reports": []},
	"HO PMS Dashboard": {"roles": [HRM, HRU], "doctypes": [], "reports": ["HO Traffic Light"]},
	"HO PMS Masters": {"roles": [HRM, HRU], "doctypes": ["KPI Master", "HO PTS Master", "Rating Score Master"], "reports": []},
	"Sales PMS Entry": {"roles": [SALES], "doctypes": ["BDE Traffic Light", "ASM Traffic Light",
		"Home Care Traffic Light", "Inshop Traffic Light", "Gallery Traffic Light"], "reports": []},
	"Sales PMS Dashboard": {"roles": [HRM, MIS], "doctypes": [], "reports": ["Sales Traffic Light Report"]},
	"Sales PMS Masters": {"roles": [HRM, MIS], "doctypes": ["Traffic Light Rules"], "reports": []},
}

def run(dry_run=True):
	for role in (HO, SALES, MIS):
		if not frappe.db.exists("Role", role):
			print("create role:", role)
			if not dry_run:
				frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)
	for sec, cfg in PLAN.items():
		for dt in cfg["doctypes"]:
			if not frappe.db.exists("DocType", dt):
				print("MISSING doctype:", sec, "->", dt)
				continue
			for role in cfg["roles"]:
				print(sec, "|", dt, "->", role)
				if not dry_run:
					add_permission(dt, role, 0)
					if role == ESS: frappe.db.set_value("Custom DocPerm", {"parent": dt, "role": role, "permlevel": 0}, "if_owner", 1)
					for p in (("read",) if dt == "Holiday List" and role == ESS else ("read", "write", "create")):
						update_permission_property(dt, role, 0, p, 1)
		for rp in cfg["reports"]:
			if not frappe.db.exists("Report", rp):
				print("MISSING report:", sec, "->", rp)
				continue
			for role in cfg["roles"]:
				print(sec, "| report", rp, "->", role)
				if not dry_run:
					doc = frappe.get_doc("Report", rp)
					if role not in [r.role for r in doc.roles]:
						doc.append("roles", {"role": role})
						doc.save(ignore_permissions=True)
	if not dry_run:
		frappe.db.commit()
	print("done", "(dry run)" if dry_run else "")
