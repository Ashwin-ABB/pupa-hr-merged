import frappe

POLICY_TITLE = "New Joiner Casual Leave FY 2026-27"


def execute():
        """Creates the policy record only. Nobody is assigned to it by this patch."""
        if frappe.db.exists("Leave Policy", {"title": POLICY_TITLE}):
                return
        pol = frappe.get_doc({
                "doctype": "Leave Policy",
                "title": POLICY_TITLE,
                "leave_policy_details": [
                        {"leave_type": "Casual Leave", "annual_allocation": 6},
                ],
        })
        pol.insert(ignore_permissions=True)
