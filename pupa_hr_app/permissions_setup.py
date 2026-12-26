import frappe
from frappe.permissions import add_permission, update_permission_property

ESS, HRM, HRU, MIS = "Employee Self Service", "HR Manager", "HR User", "MIS"
HO, SALES = "HO PMS User", "Sales PMS User"

# Roles that see only the records they created
OWNER_ONLY_ROLES = {ESS, HO, SALES}
# Company-wide reference data, so the owner rule must not apply
NO_OWNER_RULE = {"Holiday List"}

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


def _add_report_role(report, role):
    exists = frappe.db.exists("Has Role", {"parent": report, "parenttype": "Report", "role": role})
    if exists:
        return
    frappe.db.sql(
        """insert into `tabHas Role`
        (name, creation, modified, modified_by, owner, docstatus, parent, parenttype, parentfield, idx, role)
        values (%s, now(), now(), 'Administrator', 'Administrator', 0, %s, 'Report', 'roles', 0, %s)""",
        (frappe.generate_hash(length=10), report, role),
    )


def run(dry_run=True):
    for role in (HO, SALES):
        if not frappe.db.exists("Role", role):
            print("create role:", role)
            if not dry_run:
                frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)
    print("roles containing MIS:", frappe.get_all("Role", filters={"name": ["like", "%MIS%"]}, pluck="name"))

    for sec, cfg in PLAN.items():
        for dt in cfg["doctypes"]:
            if not frappe.db.exists("DocType", dt):
                print("MISSING doctype:", sec, "->", dt)
                continue
            for role in cfg["roles"]:
                if not frappe.db.exists("Role", role):
                    print("MISSING role:", sec, "->", role)
                    continue
                print(sec, "|", dt, "->", role)
                if dry_run:
                    continue
                add_permission(dt, role, 0)
                perms = ("read",) if (dt == "Holiday List" and role == ESS) else ("read", "write", "create")
                for p in perms:
                    update_permission_property(dt, role, 0, p, 1)
                if role in OWNER_ONLY_ROLES and dt not in NO_OWNER_RULE:
                    update_permission_property(dt, role, 0, "if_owner", 1)

        for rp in cfg["reports"]:
            if not frappe.db.exists("Report", rp):
                print("MISSING report:", sec, "->", rp)
                continue
            for role in cfg["roles"]:
                if not frappe.db.exists("Role", role):
                    print("MISSING role:", sec, "->", role)
                    continue
                print(sec, "| report", rp, "->", role)
                if not dry_run:
                    _add_report_role(rp, role)

    if not dry_run:
        frappe.db.commit()
        frappe.clear_cache()
    print("done", "(dry run)" if dry_run else "")
