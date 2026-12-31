import json

import frappe
from frappe import _
from frappe.utils import nowdate, now_datetime

WORKER_DEPARTMENT = "Worker -%"
KIOSK_ROLES = {"System Manager", "HR Manager", "HR User", "Worker Kiosk"}
AMBIGUOUS_GAP = 0.02


def _threshold():
	return float(frappe.conf.get("face_checkin_threshold", 0.363))


def _check_role():
	if not (KIOSK_ROLES & set(frappe.get_roles())):
		frappe.throw(_("You do not have access to the Worker Check-in screen."), frappe.PermissionError)


def _location(latitude, longitude):
	if latitude in (None, "") or longitude in (None, ""):
		frappe.throw(_("Location is required. Allow location access in the browser and try again."))
	return float(latitude), float(longitude)


def _geojson(lat, lon):
	"""Map pin for the Employee Checkin form, in the same format the Desk check-in uses."""
	return json.dumps({
		"type": "FeatureCollection",
		"features": [{
			"type": "Feature",
			"properties": {},
			"geometry": {"type": "Point", "coordinates": [lon, lat]},
		}],
	})


def _today_logs(employee):
	today = nowdate()
	return frappe.get_all(
		"Employee Checkin",
		filters={"employee": employee, "time": ["between", [today + " 00:00:00", today + " 23:59:59"]]},
		fields=["log_type", "time", "latitude", "longitude"],
		order_by="time desc",
		limit_page_length=1,
	)


def _resolve(file_url, action, latitude, longitude):
	"""Matches the selfie to one active Worker employee and checks the action is allowed."""
	_check_role()
	if action not in ("IN", "OUT"):
		frappe.throw(_("Choose Check In or Check Out."))
	lat, lon = _location(latitude, longitude)

	from pupa_hr_app.face_checkin.verify import match_many

	workers = frappe.get_all(
		"Employee",
		filters={"department": ["like", WORKER_DEPARTMENT], "status": "Active", "image": ["is", "set"]},
		fields=["name", "employee_name", "department", "image"],
	)
	if not workers:
		frappe.throw(_("No active Worker employee has a photo in the Employee master."))

	scores, reason = match_many(file_url, [(w.name, w.image) for w in workers])
	if scores is None:
		frappe.throw(reason)

	threshold = _threshold()
	if not scores or scores[0][1] < threshold:
		frappe.throw(_("No matching Worker found. Please retake the selfie facing the camera."))

	best_name, best_score = scores[0]
	if len(scores) > 1 and scores[1][1] >= threshold and best_score - scores[1][1] < AMBIGUOUS_GAP:
		frappe.throw(_("More than one Worker matches this selfie. Please retake it in better light."))

	worker = next(w for w in workers if w.name == best_name)
	logs = _today_logs(worker.name)
	last_log = logs[0] if logs else None

	result = {
		"employee": worker.name,
		"employee_name": worker.employee_name,
		"department": worker.department,
		"score": round(best_score, 3),
		"latitude": lat,
		"longitude": lon,
		"checked_in_at": None,
		"checkin_latitude": None,
		"checkin_longitude": None,
	}

	if action == "OUT":
		if not last_log or last_log.log_type != "IN":
			frappe.throw(_("No check-in done for {0} today.").format(worker.employee_name))
		result["checked_in_at"] = str(last_log.time)
		result["checkin_latitude"] = last_log.latitude
		result["checkin_longitude"] = last_log.longitude
	elif last_log and last_log.log_type == "IN":
		frappe.throw(_("{0} is already checked in today.").format(worker.employee_name))

	return result


@frappe.whitelist(methods=["POST"])
def match_worker(file_url, action, latitude=None, longitude=None):
	"""Step 1: identify the worker from the selfie and return the location. Nothing is saved."""
	return _resolve(file_url, action, latitude, longitude)


@frappe.whitelist(methods=["POST"])
def submit_worker(file_url, action, latitude=None, longitude=None):
	"""Step 2: save the check-in or check-out. The match and location are checked again on the server."""
	worker = _resolve(file_url, action, latitude, longitude)

	doc = frappe.new_doc("Employee Checkin")
	doc.employee = worker["employee"]
	doc.employee_name = worker["employee_name"]
	doc.log_type = action
	doc.time = now_datetime()
	doc.fc_photo = file_url
	doc.fc_match_status = "Matched"
	doc.fc_match_score = worker["score"]
	doc.latitude = worker["latitude"]
	doc.longitude = worker["longitude"]
	doc.geolocation = _geojson(worker["latitude"], worker["longitude"])
	doc.skip_auto_attendance = 1
	doc.custom_employee_image = frappe.db.get_value("Employee", worker["employee"], "image")

	frappe.flags.worker_kiosk = True
	try:
		doc.insert(ignore_permissions=True)
	finally:
		frappe.flags.worker_kiosk = False

	return {
		"employee_name": worker["employee_name"],
		"log_type": action,
		"time": str(doc.time),
		"match_score": worker["score"],
		"latitude": worker["latitude"],
		"longitude": worker["longitude"],
		"checked_in_at": worker["checked_in_at"],
		"checkin_latitude": worker["checkin_latitude"],
		"checkin_longitude": worker["checkin_longitude"],
	}


@frappe.whitelist(methods=["POST"])
def save_selfie(image_b64):
	"""Saves the selfie on the server. Used instead of the generic upload endpoint, which rejects this page."""
	import base64
	from frappe.utils.file_manager import save_file

	_check_role()
	if "," in (image_b64 or ""):
		image_b64 = image_b64.split(",", 1)[1]
	try:
		content = base64.b64decode(image_b64 or "")
	except Exception:
		frappe.throw(_("The selfie could not be read. Please retake it."))
	if not content:
		frappe.throw(_("The selfie is empty. Please retake it."))
	if len(content) > 5_000_000:
		frappe.throw(_("The selfie is too large. Please retake it."))

	f = save_file("worker-selfie.jpg", content, None, None, folder="Home", is_private=1)
	return f.file_url


@frappe.whitelist(allow_guest=True)
def get_csrf_token():
	"""Returns the logged-in session's CSRF token. Empty for guests, so the page can ask the user to log in."""
	if frappe.session.user == "Guest":
		return ""
	from frappe.sessions import get_csrf_token as _token
	return _token()
