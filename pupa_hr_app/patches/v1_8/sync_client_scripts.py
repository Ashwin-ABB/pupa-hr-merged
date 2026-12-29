import json
import os

import frappe

SOURCE = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "client_scripts_all.json"))

# Stay in the Desk only, not managed by git
KEEP_IN_DESK = {
        "12 hour format", "12 hour format list", "Sales order item",
        "Employee Checin Autofill", "Employee Rating Autofill", "Face Checkin",
}


def execute():
        """Creates or updates every Pupa-owned Client Script listed in client_scripts_all.json."""
        with open(SOURCE, encoding="utf-8") as f:
                rows = json.load(f)
        for r in rows:
                if r["name"] in KEEP_IN_DESK:
                        continue
                values = {
                        "dt": r["dt"],
                        "view": r["view"],
                        "enabled": 1 if r["enabled"] else 0,
                        "script": r["script"],
                }
                if frappe.db.exists("Client Script", r["name"]):
                        doc = frappe.get_doc("Client Script", r["name"])
                        doc.update(values)
                        doc.save(ignore_permissions=True)
                else:
                        doc = frappe.get_doc(dict(doctype="Client Script", **values))
                        doc.flags.name_set = True
                        doc.name = r["name"]
                        doc.insert(ignore_permissions=True)
        frappe.db.commit()
