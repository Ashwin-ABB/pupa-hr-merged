import calendar
import math
from datetime import date, datetime, time, timedelta

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate, now_datetime

MONTHS = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
]
PRIVILEGED_ROLES = {"System Manager", "HR Manager"}
# Y = completed; H (holiday) and NA (on duty) are also counted. N, L (leave) and blank are not.
COUNTED = {"Y", "H", "NA"}
# Written into any blank cell once its deadline has passed
LOCK_VALUE = "N"
# (entry table, master table, key)
SECTIONS = (
        ("daily_entries", "daily_tasks", "daily"),
        ("weekly_entries", "weekly_tasks", "weekly"),
        ("monthly_entries", "monthly_tasks", "monthly"),
)


def mondays(year, month):
        """Day numbers of every Monday in the month. Each one starts a weekly column."""
        return [d for d in range(1, calendar.monthrange(year, month)[1] + 1) if date(year, month, d).weekday() == 0]


def period_fields(key, entry):
        """The columns that exist for this entry's month."""
        if key == "daily":
                return ["d%d" % i for i in range(1, entry.days_in_month + 1)]
        if key == "weekly":
                return ["w%d" % i for i in range(1, len(mondays(entry.year, entry.month_no)) + 1)]
        return ["status"]


def all_fields(key):
        if key == "daily":
                return ["d%d" % i for i in range(1, 32)]
        if key == "weekly":
                return ["w%d" % i for i in range(1, 6)]
        return ["status"]


def cell_index(fieldname):
        """d12 -> 12, w3 -> 3, status -> 0"""
        return int(fieldname[1:]) if fieldname[0] in "dw" else 0


def cell_deadline(key, year, month, index):
        """The moment a cell stops accepting changes, in site time."""
        if key == "daily":
                # day N can be entered until 1:30 PM on day N+1
                return datetime.combine(date(year, month, index) + timedelta(days=1), time(13, 30))
        if key == "weekly":
                # week N (starting Monday) can be entered until 11:59 PM on the Tuesday
                monday = date(year, month, mondays(year, month)[index - 1])
                return datetime.combine(monday + timedelta(days=1), time(23, 59))
        # monthly status can be entered until 11:59 PM on the 5th of the next month
        next_year, next_month = (year + 1, 1) if month == 12 else (year, month + 1)
        return datetime.combine(date(next_year, next_month, 5), time(23, 59))


def _check_access(employee):
        """HR/System Manager can use any employee; everyone else only their own record."""
        if PRIVILEGED_ROLES & set(frappe.get_roles()):
                return
        own = frappe.db.get_value("Employee", {"user_id": frappe.session.user}, "name")
        if employee != own:
                frappe.throw(_("You can only fill in your own checklist."))


def _master(employee):
        if not frappe.db.exists("HO PTS Master", employee):
                frappe.throw(_("No HO PTS Master found for {0}. Please ask HR to create it.").format(employee))
        master = frappe.get_doc("HO PTS Master", employee)
        if not master.is_active:
                frappe.throw(_("The HO PTS Master for {0} is not active.").format(employee))
        return master


def _task_row(t):
        return {
                "master_row": t.name,
                "main_task": t.main_task,
                "expected_outcome": t.expected_outcome,
                "time_line": t.time_line,
                "data": t.data,
        }


@frappe.whitelist()
def get_checklist(employee):
        """The logged-in employee's own checklist, from their HO PTS Master."""
        _check_access(employee)
        master = _master(employee)
        return {
                "daily": [_task_row(t) for t in master.daily_tasks],
                "weekly": [_task_row(t) for t in master.weekly_tasks],
                "monthly": [_task_row(t) for t in master.monthly_tasks],
                "weightage": {
                        "daily": master.daily_weightage,
                        "weekly": master.weekly_weightage,
                        "monthly": master.monthly_weightage,
                },
        }


@frappe.whitelist(methods=["POST"])
def freeze_overdue():
        """Hourly job: fill N into blank cells whose deadline has passed, and keep the scores in step."""
        now = now_datetime()
        for name in frappe.get_all("HO PTS Entry", filters={"docstatus": ["<", 2]}, pluck="name"):
                doc = frappe.get_doc("HO PTS Entry", name)
                doc.set_period()
                if not doc.freeze_overdue_cells(now):
                        continue
                doc.calculate_score()
                doc.db_update()
                for table, _source, _key in SECTIONS:
                        for row in doc.get(table):
                                row.db_update()
        frappe.db.commit()


class HOPTSEntry(Document):
        def validate(self):
                _check_access(self.employee)
                self.set_period()
                self.check_duplicate()
                self.sync_with_master()
                self.enforce_deadlines()
                self.calculate_score()

        def set_period(self):
                d = getdate(self.posting_date)
                self.month = MONTHS[d.month - 1]
                self.month_no = d.month
                self.year = d.year
                self.days_in_month = calendar.monthrange(d.year, d.month)[1]

        def check_duplicate(self):
                existing = frappe.db.exists(
                        "HO PTS Entry",
                        {"employee": self.employee, "month": self.month, "year": self.year, "name": ["!=", self.name or ""]},
                )
                if existing:
                        frappe.throw(
                                _("{0} already has an entry for {1} {2}: {3}").format(self.employee, self.month, self.year, existing)
                        )

        def sync_with_master(self):
                """Task text comes from the master; tasks added to the master later are appended."""
                master = _master(self.employee)
                self.daily_weightage = master.daily_weightage
                self.weekly_weightage = master.weekly_weightage
                self.monthly_weightage = master.monthly_weightage
                for table, source, _key in SECTIONS:
                        tasks = {t.name: t for t in master.get(source)}
                        seen = set()
                        for row in self.get(table):
                                task = tasks.get(row.master_row)
                                if task:
                                        row.update({k: v for k, v in _task_row(task).items() if k != "master_row"})
                                        seen.add(row.master_row)
                        for name, task in tasks.items():
                                if name not in seen:
                                        self.append(table, _task_row(task))

        def _previous_cells(self):
                """Cell values as saved in the database, keyed by table and child row name."""
                if self.is_new():
                        return {}
                previous = {}
                for table, _source, key in SECTIONS:
                        child = self.meta.get_field(table).options
                        rows = frappe.get_all(
                                child,
                                filters={"parent": self.name, "parentfield": table},
                                fields=["name"] + period_fields(key, self),
                        )
                        previous[table] = {r.name: r for r in rows}
                return previous

        def enforce_deadlines(self):
                """Saved cells can't change after their deadline. Blank cells past their deadline become N."""
                now = now_datetime()
                previous = self._previous_cells()
                for table, _source, key in SECTIONS:
                        for row in self.get(table):
                                before = previous.get(table, {}).get(row.name, {})
                                for fieldname in period_fields(key, self):
                                        deadline = cell_deadline(key, self.year, self.month_no, cell_index(fieldname))
                                        if now <= deadline:
                                                continue
                                        new_value = row.get(fieldname) or ""
                                        old_value = before.get(fieldname) or ""
                                        if new_value != old_value:
                                                frappe.throw(
                                                        _("Row {0} ({1}): this entry is locked. The deadline was {2}.").format(
                                                                row.idx, row.main_task, deadline.strftime("%d-%m-%Y %H:%M")
                                                        )
                                                )
                                        if not new_value:
                                                row.set(fieldname, LOCK_VALUE)

        def freeze_overdue_cells(self, now):
                """Used by the hourly job. Returns True if any cell changed."""
                changed = False
                for table, _source, key in SECTIONS:
                        for row in self.get(table):
                                for fieldname in period_fields(key, self):
                                        deadline = cell_deadline(key, self.year, self.month_no, cell_index(fieldname))
                                        if now > deadline and not row.get(fieldname):
                                                row.set(fieldname, LOCK_VALUE)
                                                changed = True
                return changed

        def calculate_score(self):
                """Score = achieved / target x weightage, rounded to a whole number, for daily, weekly and monthly."""
                total_score = total_weight = 0
                for table, _source, key in SECTIONS:
                        rows = self.get(table)
                        used = period_fields(key, self)
                        achieved = 0
                        for row in rows:
                                for fieldname in all_fields(key):
                                        if fieldname not in used:
                                                row.set(fieldname, None)
                                        elif row.get(fieldname) in COUNTED:
                                                achieved += 1
                        target = len(rows) * len(used)
                        weight = flt(self.get(key + "_weightage"))
                        score = int(math.floor(achieved / target * weight + 0.5)) if target else 0
                        self.set(key + "_target", target)
                        self.set(key + "_achieved", achieved)
                        self.set(key + "_score", score)
                        total_score += score
                        total_weight += weight
                self.total_weightage = total_weight
                self.total_score = total_score
