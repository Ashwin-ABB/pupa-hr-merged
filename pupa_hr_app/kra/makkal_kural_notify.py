import frappe
from frappe.utils import escape_html, get_url_to_form

DOCTYPE = "MAKKAL KURAL Details"
REGISTERED_TO = [
    "vimal.audit@pupahomecare.com",
    "prakash.hrm@pupahomecare.com",
    "md@pupahomecare.com",
    "pushparajan.md@pupahomecare.com",
]


def _employee_email(name):
    """Email of the active Employee whose name matches the Name field. Blank if there is no match."""
    if not name or not name.strip():
        return None
    emp = frappe.db.get_value(
        "Employee",
        {"employee_name": name.strip(), "status": "Active"},
        ["company_email", "personal_email", "user_id"],
        as_dict=True,
    )
    if not emp:
        return None
    return emp.company_email or emp.personal_email or emp.user_id


def _body(doc, headline):
    rows = [
        ("ID", doc.name),
        ("Name", doc.name1 or "-"),
        ("Date", str(doc.date or "")),
        ("Status", doc.status),
        ("Needs", doc.needs or "-"),
        ("Suggestions", doc.suggestions or "-"),
    ]
    table = "".join(
        "<tr><td><b>{0}</b></td><td>{1}</td></tr>".format(k, escape_html(str(v))) for k, v in rows
    )
    link = get_url_to_form(DOCTYPE, doc.name)
    return (
        "<p>{0}</p>"
        "<table border='1' cellpadding='6' style='border-collapse:collapse'>{1}</table>"
        "<p><a href='{2}'>Open {3}</a></p>"
    ).format(headline, table, link, doc.name)


def _send(doc, recipients, subject, body):
    recipients = sorted({r.strip() for r in recipients if r and r.strip()})
    if not recipients:
        return
    try:
        frappe.sendmail(
            recipients=recipients,
            subject=subject,
            message=body,
            reference_doctype=DOCTYPE,
            reference_name=doc.name,
        )
    except Exception:
        # A mail problem must never stop the entry from saving
        frappe.log_error(title="Makkal Kural mail failed", message=frappe.get_traceback())


def on_registered(doc, method=None):
    """After a new entry is saved."""
    _send(
        doc,
        REGISTERED_TO,
        "Makkal Kural registered: {0}".format(doc.name),
        _body(doc, "Makkal Kural {0} has been registered.".format(doc.name)),
    )


def on_status_change(doc, method=None):
    """When the status changes from OPEN to CLOSED."""
    before = doc.get_doc_before_save()
    if not before or before.status == doc.status or doc.status != "CLOSED":
        return
    recipients = list(REGISTERED_TO) + [_employee_email(doc.name1)]
    _send(
        doc,
        recipients,
        "Makkal Kural closed: {0}".format(doc.name),
        _body(doc, "Makkal Kural {0} has been closed.".format(doc.name)),
    )
