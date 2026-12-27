"""Pupa HR Desk scripts, kept in code.

Each script has a fixed name, so running this again updates the existing copy
instead of creating a duplicate.
"""
import frappe

RED = "background:#E31E24 !important;border-color:#E31E24 !important;color:#fff !important;"

HOME_DOCTYPES = [
    "Leave Application", "Attendance Request", "Expense Claim", "Holiday List",
    "Employee Checkin", "Compensatory Leave Request", "Employee",
    "Salary Slip", "Salary Structure", "Payroll Entry",
    "Job Opening", "Job Applicant", "Job Offer",
    "Customer Service Request Form", "MAKKAL KURAL Details",
    "Uniform and Identity Card Request", "Manpower Referral Incentive Details",
    "IT Or Internal Service Request",
    "Monthly KPI Entry", "HO PTS Entry", "Internal Feedback",
    "Manager Rating Employee", "Employee Rating Manager",
    "KPI Master", "HO PTS Master", "Rating Score Master",
    "BDE Traffic Light", "ASM Traffic Light", "Home Care Traffic Light",
    "Inshop Traffic Light", "Gallery Traffic Light", "Traffic Light Rules",
]

# doctype: (employee link field, employee name field or None)
AUTO_EMPLOYEE = {
    "Uniform and Identity Card Request": ("employee", "employee_name"),
    "Manpower Referral Incentive Details": ("employee", "employee_name"),
    "IT Or Internal Service Request": ("employee", "employee_name"),
    "Customer Service Request Form": ("pupa_employee_name", None),
}

FORM_JS = """frappe.ui.form.on('__DT__', {
    refresh: function (frm) {
        if (frm.__pupa_home) { return; }
        frm.__pupa_home = true;
        var b = frm.add_custom_button(__('Home'), function () { window.location.href = '/pupa-hr'; });
        if (b && b.attr) { b.attr('style', '__STYLE__'); }
    }
});
"""

LIST_JS = """frappe.listview_settings['__DT__'] = frappe.listview_settings['__DT__'] || {};
(function () {
    var prev = frappe.listview_settings['__DT__'].onload;
    frappe.listview_settings['__DT__'].onload = function (lv) {
        if (prev) { prev(lv); }
        var b = lv.page.add_inner_button(__('Home'), function () { window.location.href = '/pupa-hr'; });
        if (b && b.attr) { b.attr('style', '__STYLE__'); }
    };
})();
"""

AUTO_JS = """frappe.ui.form.on('__DT__', {
    onload: function (frm) { auto_fill_emp(frm); },
    refresh: function (frm) { auto_fill_emp(frm); }
});
function auto_fill_emp(frm) {
    if (!frm.is_new() || frm.doc['__EMP__']) { return; }
    frappe.db.get_value('Employee', {user_id: frappe.session.user}, ['name', 'employee_name']).then(function (r) {
        var m = r.message;
        if (!m || !m.name || frm.doc['__EMP__']) { return; }
        frm.set_value('__EMP__', m.name);
__NAMESET__
    });
}
"""

AUTO_PY = """if not doc.get('__EMP__'):
    emp = frappe.db.get_value('Employee', {'user_id': frappe.session.user}, ['name', 'employee_name'], as_dict=True)
    if emp:
        doc.__EMP__ = emp.name
__NAMEPY__
"""


def _save(doctype, name, values):
    if frappe.db.exists(doctype, name):
        doc = frappe.get_doc(doctype, name)
        doc.update(values)
        doc.save(ignore_permissions=True)
    else:
        doc = frappe.get_doc(dict(doctype=doctype, name=name, **values))
        doc.flags.name_set = True
        doc.insert(ignore_permissions=True)


def ensure_client_scripts():
    for dt in HOME_DOCTYPES:
        if not frappe.db.exists("DocType", dt):
            continue
        _save("Client Script", dt + " - Pupa Home Form", {
            "dt": dt, "view": "Form", "enabled": 1,
            "script": FORM_JS.replace("__DT__", dt).replace("__STYLE__", RED),
        })
        _save("Client Script", dt + " - Pupa Home List", {
            "dt": dt, "view": "List", "enabled": 1,
            "script": LIST_JS.replace("__DT__", dt).replace("__STYLE__", RED),
        })

    for dt, (emp, name) in AUTO_EMPLOYEE.items():
        if not frappe.db.exists("DocType", dt):
            continue
        name_set = ("        frm.set_value('%s', m.employee_name);" % name) if name else ""
        name_py = ("        doc.%s = emp.employee_name" % name) if name else ""
        _save("Client Script", dt + " - Auto Employee", {
            "dt": dt, "view": "Form", "enabled": 1,
            "script": AUTO_JS.replace("__DT__", dt).replace("__EMP__", emp).replace("__NAMESET__", name_set),
        })
        _save("Server Script", "Auto Employee " + dt, {
            "script_type": "DocType Event", "reference_doctype": dt,
            "doctype_event": "Before Insert", "enabled": 1,
            "script": AUTO_PY.replace("__EMP__", emp).replace("__NAMEPY__", name_py),
        })
    frappe.db.commit()
