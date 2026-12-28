import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate, now_datetime

MONTHS = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
]
PRIVILEGED_ROLES = {"System Manager", "HR Manager"}


def _current_employee():
        return frappe.db.get_value("Employee", {"user_id": frappe.session.user}, "name")


def _check_access(employee):
        """HR/System Manager can use any employee; others only their own record."""
        if PRIVILEGED_ROLES & set(frappe.get_roles()):
                return
        if employee != _current_employee():
                frappe.throw(_("You can only enter KPIs for your own employee record."))


def _master_rows(employee):
        if not frappe.db.exists("KPI Master", employee):
                frappe.throw(_("No KPI Master found for {0}. Please ask HR to create it.").format(employee))
        master = frappe.get_doc("KPI Master", employee)
        if not master.is_active:
                frappe.throw(_("The KPI Master for {0} is not active.").format(employee))
        return master.items


@frappe.whitelist()
def get_kpi_rows(employee):
        _check_access(employee)
        return [
                {"kra": r.kra, "goal_name": r.goal_name, "target": r.target, "weightage": r.weightage}
                for r in _master_rows(employee)
        ]


class MonthlyKPIEntry(Document):
        def onload(self):
                """Manager Value is sent only to the reviewer. Everyone else gets it blank."""
                if not self.is_reviewer():
                        for row in self.items:
                                row.manager_value = None

        def is_reviewer(self):
                """HR/System Manager, or the employee's Reporting Manager."""
                if PRIVILEGED_ROLES & set(frappe.get_roles()):
                        return True
                manager = self.get("reporting_manager")
                return bool(manager) and manager == _current_employee()

        def validate(self):
                self.set_reporting_manager()
                reviewer = self.is_reviewer()
                if not reviewer:
                        _check_access(self.employee)
                self.set_period()
                self.check_duplicate()
                self.sync_with_master()
                if reviewer:
                        self.approve_if_reviewed()
                else:
                        self.restore_manager_values()
                self.calculate_score()
                self.guard_approval()

        def set_period(self):
                d = getdate(self.entry_date)
                self.month = MONTHS[d.month - 1]
                self.year = d.year

        def set_reporting_manager(self):
                self.reporting_manager = frappe.db.get_value("Employee", self.employee, "reports_to")

        def restore_manager_values(self):
                """Employees cannot change Manager Value. Keep what is saved in the database."""
                saved = {}
                if not self.is_new():
                        rows = frappe.get_all(
                                "Monthly KPI Entry Item",
                                filters={"parent": self.name, "parentfield": "items"},
                                fields=["name", "manager_value"],
                        )
                        saved = {r.name: r.manager_value for r in rows}
                for row in self.items:
                        row.manager_value = saved.get(row.name)

        def approve_if_reviewed(self):
                """Approved once every KPI row has a Manager Value."""
                rows = self.items
                if not rows or any(r.manager_value is None for r in rows):
                        return
                if self.approval_status == "Approved":
                        return
                self.flags.approving = True
                self.approval_status = "Approved"
                self.approved_by = frappe.session.user
                self.approved_on = now_datetime()

        def guard_approval(self):
                """Approval fields can only be set by the approval step above."""
                if self.flags.approving:
                        return
                if self.is_new():
                        self.approval_status = "Pending"
                        self.approved_by = None
                        self.approved_on = None
                        return
                prev = frappe.db.get_value(
                        "Monthly KPI Entry", self.name,
                        ["approval_status", "approved_by", "approved_on"], as_dict=True,
                )
                if prev and (
                        self.approval_status != prev.approval_status
                        or self.approved_by != prev.approved_by
                        or self.approved_on != prev.approved_on
                ):
                        frappe.throw(_("Approval fields can only be changed by entering the Manager Value."))

        def check_duplicate(self):
                existing = frappe.db.exists(
                        "Monthly KPI Entry",
                        {
                                "employee": self.employee,
                                "month": self.month,
                                "year": self.year,
                                "name": ["!=", self.name or ""],
                        },
                )
                if existing:
                        frappe.throw(
                                _("{0} already has an entry for {1} {2}: {3}").format(
                                        self.employee, self.month, self.year, existing
                                )
                        )

        def sync_with_master(self):
                """Target and weightage always come from the KPI Master, never from the form."""
                master = {(r.kra, r.goal_name): r for r in _master_rows(self.employee)}
                seen = set()
                for row in self.items:
                        key = (row.kra, row.goal_name)
                        if key not in master:
                                frappe.throw(_("Row {0}: '{1}' is not in the KPI Master.").format(row.idx, row.kra))
                        row.target = master[key].target
                        row.weightage = master[key].weightage
                        seen.add(key)
                for key, m in master.items():
                        if key not in seen:
                                self.append(
                                        "items",
                                        {"kra": m.kra, "goal_name": m.goal_name, "target": m.target, "weightage": m.weightage},
                                )

        def calculate_score(self):
                """Score per KPI = min(manager value / target, 1) x weightage. Employee Value is not scored."""
                total_score = total_weightage = 0
                for row in self.items:
                        if flt(row.actual_value) < 0:
                                frappe.throw(_("Row {0}: Employee Value cannot be negative.").format(row.idx))
                        if row.manager_value is not None and flt(row.manager_value) < 0:
                                frappe.throw(_("Row {0}: Manager Value cannot be negative.").format(row.idx))
                        has_manager = row.manager_value is not None and flt(row.target) > 0
                        ratio = min(flt(row.manager_value) / flt(row.target), 1) if has_manager else 0
                        row.achievement = ratio * 100
                        row.score = round(ratio * flt(row.weightage), 2)
                        total_score += row.score
                        total_weightage += flt(row.weightage)
                self.total_score = round(total_score, 2)
                self.total_weightage = total_weightage
