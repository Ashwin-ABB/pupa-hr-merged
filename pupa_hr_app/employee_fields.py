import frappe

# (new field, label, existing field it fills)
EMAIL_FIELDS = [
    ("reports_to_email", "Reports to Email", "Reports to"),
    ("l1_manager_email", "L1 Manager Email", "L1 Manager"),
]

# (fieldname, label, fieldtype, options). Created only if no field with that label exists.
PERSONAL_FIELDS = [
    ("custom_aadhar_number", "Aadhar Number", "Data", None),
    ("custom_father_name", "Father Name", "Data", None),
    ("custom_religion", "Religion", "Link", "Religion"),
]

SCRIPT_NAME = "Employee - Manager Email Autofill"


def _fieldname(label):
    for f in frappe.get_meta("Employee").fields:
        if (f.label or "").strip().lower() == label.lower():
            return f.fieldname
    return None


def fill_managers(doc, method=None):
    """On save, set Reports to / L1 Manager from the manager email chosen on the Employee."""
    for email_field, _label, target_label in EMAIL_FIELDS:
        email = doc.get(email_field)
        target = _fieldname(target_label)
        if not email or not target:
            continue
        emp = frappe.db.get_value("Employee", {"user_id": email, "status": "Active"}, "name")
        if emp and emp != doc.name:
            doc.set(target, emp)


def _insert_before(target_label):
    """Field just before the target in the Employee layout, so the email sits right above it."""
    target = _fieldname(target_label)
    prev = None
    for f in frappe.get_meta("Employee").fields:
        if f.fieldname == target:
            break
        if f.fieldtype not in ("Column Break", "Section Break", "Tab Break"):
            prev = f.fieldname
    return prev or "designation"


def ensure_employee_fields():
    """Create the email fields, place them before their manager fields, and set the form autofill."""
    for fieldname, label, target_label in EMAIL_FIELDS:
        position = _insert_before(target_label)
        name = "Employee-" + fieldname
        if frappe.db.exists("Custom Field", name):
            cf = frappe.get_doc("Custom Field", name)
            if cf.insert_after != position:
                cf.insert_after = position
                cf.save(ignore_permissions=True)
            continue
        frappe.get_doc({
            "doctype": "Custom Field",
            "dt": "Employee",
            "fieldname": fieldname,
            "label": label,
            "fieldtype": "Link",
            "options": "User",
            "insert_after": position,
        }).insert(ignore_permissions=True)

    reports_target = _fieldname("Reports to") or ""
    l1_target = _fieldname("L1 Manager") or ""
    script = (
        "frappe.ui.form.on('Employee', {\n"
        "    reports_to_email: function (frm) { pupaFillManager(frm, 'reports_to_email', '" + reports_target + "'); },\n"
        "    l1_manager_email: function (frm) { pupaFillManager(frm, 'l1_manager_email', '" + l1_target + "'); }\n"
        "});\n"
        "function pupaFillManager(frm, emailField, targetField) {\n"
        "    var email = frm.doc[emailField];\n"
        "    if (!email || !targetField) { return; }\n"
        "    frappe.db.get_value('Employee', {user_id: email, status: 'Active'}, 'name').then(function (r) {\n"
        "        if (r.message && r.message.name) {\n"
        "            frm.set_value(targetField, r.message.name);\n"
        "        } else {\n"
        "            frappe.show_alert({message: __('No active employee has this login email'), indicator: 'orange'});\n"
        "        }\n"
        "    });\n"
        "}\n"
    )
    if frappe.db.exists("Client Script", SCRIPT_NAME):
        cs = frappe.get_doc("Client Script", SCRIPT_NAME)
        cs.script = script
        cs.enabled = 1
        cs.save(ignore_permissions=True)
    else:
        cs = frappe.get_doc({"doctype": "Client Script", "name": SCRIPT_NAME, "dt": "Employee",
            "view": "Form", "enabled": 1, "script": script})
        cs.flags.name_set = True
        cs.insert(ignore_permissions=True)


def ensure_personal_fields():
    """Create Aadhar Number, Father Name and Religion on Employee only if the site doesn't have them."""
    for fieldname, label, ftype, options in PERSONAL_FIELDS:
        if _fieldname(label):
            continue
        if frappe.db.exists("Custom Field", "Employee-" + fieldname):
            continue
        cf = {
            "doctype": "Custom Field",
            "dt": "Employee",
            "fieldname": fieldname,
            "label": label,
            "fieldtype": ftype,
            "insert_after": "blood_group",
        }
        if options:
            cf["options"] = options
        frappe.get_doc(cf).insert(ignore_permissions=True)
