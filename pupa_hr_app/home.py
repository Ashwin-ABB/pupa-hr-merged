import frappe
from frappe.utils import add_days, flt, getdate, now_datetime, nowdate


def _clock(td):
	"""Turns a Shift Type time (timedelta) into 9:00 AM."""
	if not td:
		return ""
	mins = int(td.total_seconds()) // 60
	h, m = divmod(mins, 60)
	return f"{h % 12 or 12}:{m:02d} {'AM' if h < 12 else 'PM'}"


@frappe.whitelist()
def header():
	"""Name, branch and today's shift for the logged-in user. Read-only."""
	user = frappe.session.user
	if user == "Guest":
		frappe.throw("Please log in", frappe.PermissionError)
	emp = frappe.db.get_value("Employee", {"user_id": user}, ["name", "employee_name", "branch"], as_dict=True)
	name = (emp.employee_name if emp else frappe.db.get_value("User", user, "first_name")) or user
	branch = emp.branch if emp else ""
	start = end = ""
	if emp:
		today = nowdate()
		row = frappe.db.sql(
			"""select st.start_time, st.end_time
			from `tabShift Assignment` sa
			join `tabShift Type` st on st.name = sa.shift_type
			where sa.employee = %s and sa.docstatus = 1 and sa.start_date <= %s
			and (sa.end_date is null or sa.end_date >= %s)
			order by sa.start_date desc limit 1""",
			(emp.name, today, today),
			as_dict=True,
		)
		if row:
			start, end = _clock(row[0].start_time), _clock(row[0].end_time)
	return {"name": name, "branch": branch, "start": start, "end": end}


def _safe(fn):
	try:
		return fn()
	except Exception:
		frappe.log_error(title="Pupa HR stats")
		return None


@frappe.whitelist()
def stats():
	"""Four tiles for My Workspace, for the logged-in employee. Read-only."""
	emp = frappe.db.get_value("Employee", {"user_id": frappe.session.user}, "name")
	if not emp:
		return {"days_present": None, "pending": None, "avg_workday": None, "leave_balance": None}
	today = getdate(nowdate())
	month_start = today.replace(day=1)

	def days_present():
		return frappe.db.count("Attendance", {
			"employee": emp, "docstatus": 1,
			"status": ["in", ["Present", "Half Day", "Work From Home"]],
			"attendance_date": ["between", [month_start, today]],
		})

	def awaiting():
		"""Requests this employee must act on: submitted leave and expense claims
		waiting on them as approver, plus unsubmitted attendance from their direct reports."""
		u = frappe.db.get_value("Employee", emp, "user_id")
		n = 0
		if u:
			n += frappe.db.count("Leave Application", {"leave_approver": u, "docstatus": 1, "status": "Open"})
			n += frappe.db.count("Expense Claim", {"expense_approver": u, "docstatus": 1, "status": "Submitted"})
		reports = frappe.get_all("Employee", filters={"reports_to": emp}, pluck="name")
		if reports:
			n += frappe.db.count("Attendance Request", {"employee": ["in", reports], "docstatus": 0})
		return n

	def pending():
		return (frappe.db.count("Leave Application", {"employee": emp, "docstatus": 0})
			+ frappe.db.count("Attendance Request", {"employee": emp, "docstatus": 0})
			+ frappe.db.count("Expense Claim", {"employee": emp, "docstatus": 0}))

	def avg_workday():
		rows = frappe.get_all("Employee Checkin",
			filters={"employee": emp, "time": ["between", [month_start, add_days(today, 1)]]},
			fields=["time", "log_type"], order_by="time asc", limit_page_length=1000)
		days = {}
		for r in rows:
			days.setdefault(getdate(r.time), []).append(r)
		spans = []
		for items in days.values():
			ins = [i.time for i in items if i.log_type == "IN"]
			outs = [i.time for i in items if i.log_type == "OUT"]
			if ins and outs and max(outs) > min(ins):
				spans.append((max(outs) - min(ins)).total_seconds())
		if not spans:
			return None
		avg = int(sum(spans) / len(spans))
		return "%dh %02dm" % (avg // 3600, (avg % 3600) // 60)

	def leave_balance():
		val = frappe.db.sql(
			"select sum(leaves) from `tabLeave Ledger Entry` where employee=%s and docstatus=1 and ifnull(is_expired,0)=0",
			emp)[0][0]
		return flt(val, 1)

	return {
		"days_present": _safe(days_present),
		"pending": _safe(pending),
		"awaiting": _safe(awaiting),
		"avg_workday": _safe(avg_workday),
		"leave_balance": _safe(leave_balance),
	}


# Which roles can see each sidebar section (matches the permissions script)
SECTION_ROLES = {
	"hr": {"Employee Self Service", "HR Manager", "HR User"},
	"payroll": {"HR Manager", "HR User"},
	"hire": {"HR Manager", "HR User"},
	"service": {"Employee Self Service", "HR Manager", "HR User"},
	"ho": {"HO PMS User", "HR Manager", "HR User"},
	"sales": {"Sales PMS User", "HR Manager", "MIS"},
}


@frappe.whitelist()
def sections():
	"""Sidebar sections the logged-in user may see. Display only; data access is set by the permissions."""
	all_ids = list(SECTION_ROLES.keys())
	try:
		roles = set(frappe.get_roles())
		return [sid for sid in all_ids if roles & SECTION_ROLES[sid]]
	except Exception:
		frappe.log_error(title="Pupa HR sections")
		return all_ids


@frappe.whitelist()
def checkin_state():
	"""Today's last check-in log for the logged-in employee: 'IN', 'OUT' or None."""
	emp = frappe.db.get_value("Employee", {"user_id": frappe.session.user}, "name")
	if not emp:
		return None
	today = nowdate()
	rows = frappe.get_all("Employee Checkin",
		filters={"employee": emp, "time": ["between", [today + " 00:00:00", today + " 23:59:59"]]},
		fields=["log_type"], order_by="time desc", limit_page_length=1)
	return rows[0].log_type if rows else None


@frappe.whitelist(methods=["POST"])
def checkin_submit(latitude=None, longitude=None, file_url=None):
	"""Create today's check-in or check-out for the logged-in employee. Runs the same face match as the Desk form."""
	from pupa_hr_app.face_checkin.verify import validate_checkin_face

	emp = frappe.db.get_value("Employee", {"user_id": frappe.session.user, "status": "Active"},
		["name", "employee_name"], as_dict=True)
	if not emp:
		frappe.throw("No active employee record is linked to your login.")
	if not file_url:
		frappe.throw("Please take a selfie before checking in.")

	log_type = "OUT" if checkin_state() == "IN" else "IN"
	doc = frappe.new_doc("Employee Checkin")
	doc.employee = emp.name
	doc.employee_name = emp.employee_name
	doc.log_type = log_type
	doc.time = now_datetime()
	doc.fc_photo = file_url
	doc.latitude = float(latitude) if latitude else None
	doc.longitude = float(longitude) if longitude else None
	doc.skip_auto_attendance = 1
	doc.custom_employee_image = frappe.db.get_value("Employee", emp.name, "image")

	# Run the face match now, so Match Status and Match Score are always filled
	validate_checkin_face(doc)
	doc.insert(ignore_permissions=True)
	return {"log_type": log_type, "time": str(doc.time), "match_status": doc.fc_match_status,
		"match_score": doc.fc_match_score}


@frappe.whitelist()
def excel_template(doctype):
	"""Blank Excel import template: parent columns on the first sheet, each child table on its own sheet."""
	import io
	from openpyxl import Workbook
	from openpyxl.styles import Font

	if not frappe.has_permission(doctype, "create"):
		frappe.throw("You do not have permission to import into this doctype.", frappe.PermissionError)

	skip = {"Section Break", "Column Break", "Tab Break", "HTML", "Button", "Image", "Fold", "Heading"}

	def columns(fields):
		return [f for f in fields if f.fieldtype not in skip and f.fieldname and f.label]

	meta = frappe.get_meta(doctype)
	wb = Workbook()
	ws = wb.active
	ws.title = doctype[:31]
	ws.append([f.label for f in columns(meta.fields)])
	for cell in ws[1]:
		cell.font = Font(bold=True)

	for f in meta.fields:
		if f.fieldtype == "Table" and f.options:
			child = frappe.get_meta(f.options)
			sheet = wb.create_sheet(title=(f.label or f.options)[:31])
			sheet.append([c.label for c in columns(child.fields)])
			for cell in sheet[1]:
				cell.font = Font(bold=True)

	buf = io.BytesIO()
	wb.save(buf)
	frappe.response["type"] = "download"
	frappe.response["filename"] = doctype.replace(" ", "_") + "_template.xlsx"
	frappe.response["filecontent"] = buf.getvalue()


@frappe.whitelist()
def awaiting_breakdown():
	"""Same items as the Waiting for approval card, grouped by doctype, each with a list link."""
	import json
	from urllib.parse import urlencode
	user = frappe.session.user
	emp = frappe.db.get_value("Employee", {"user_id": user}, "name")
	if not emp:
		return []

	def link(doctype, filters):
		qs = urlencode({k: json.dumps(v) if isinstance(v, list) else v for k, v in filters.items()})
		return "/app/" + doctype.lower().replace(" ", "-") + "?" + qs

	out = []
	f = {"leave_approver": user, "docstatus": 1, "status": "Open"}
	n = frappe.db.count("Leave Application", f)
	if n:
		out.append({"label": "Leave Applications", "count": n, "url": link("Leave Application", f)})
	f = {"expense_approver": user, "docstatus": 1, "status": "Submitted"}
	n = frappe.db.count("Expense Claim", f)
	if n:
		out.append({"label": "Expense Claims", "count": n, "url": link("Expense Claim", f)})
	reports = frappe.get_all("Employee", filters={"reports_to": emp}, pluck="name")
	if reports:
		f = {"employee": ["in", reports], "docstatus": 0}
		n = frappe.db.count("Attendance Request", f)
		if n:
			out.append({"label": "Attendance Requests (team, not submitted)", "count": n,
				"url": link("Attendance Request", f)})
	return out

