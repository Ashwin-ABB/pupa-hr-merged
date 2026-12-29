import os

import frappe

NAME = "Pupa Salary Slip"
HTML_FILE = os.path.join(os.path.dirname(__file__), "pupa_salary_slip.html")


def execute():
        """Creates or refreshes the Pupa Salary Slip print format from the template in the repo."""
        with open(HTML_FILE, encoding="utf-8") as f:
                html = f.read()
        if frappe.db.exists("Print Format", NAME):
                pf = frappe.get_doc("Print Format", NAME)
                pf.html = html
                pf.save(ignore_permissions=True)
        else:
                frappe.get_doc({
                        "doctype": "Print Format",
                        "name": NAME,
                        "doc_type": "Salary Slip",
                        "module": "HR",
                        "print_format_type": "Jinja",
                        "custom_format": 1,
                        "standard": "No",
                        "html": html,
                }).insert(ignore_permissions=True)
        frappe.db.commit()
