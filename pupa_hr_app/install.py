import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from pupa_hr_app.face_checkin.install import CUSTOM_FIELDS
from pupa_hr_app.kra.doctype.ho_traffic_light_settings.ho_traffic_light_settings import (
	ensure_defaults as ho_traffic_light_defaults,
)
from pupa_hr_app.kra.doctype.internal_feedback_settings.internal_feedback_settings import (
	ensure_defaults as internal_feedback_defaults,
)
from pupa_hr_app.kra.doctype.rating_score_master.rating_score_master import (
	ensure_defaults as rating_score_defaults,
)
from pupa_hr_app.sales_traffic_light.traffic_light import ensure_rule_sets as sales_rule_sets
from pupa_hr_app.worker_driver_security_tl.traffic_light import ensure_rule_sets as wds_rule_sets

APP = "pupa_hr_app"
ACCESS_ROLE = "Pupa HR Access"


def setup_modules():
	"""Before migrate: create every Module Def and the access role, so each module can be imported.
	Module Defs left over from the old apps are moved to this app."""
	with open(frappe.get_app_path(APP, "modules.txt")) as fh:
		modules = [line.strip() for line in fh if line.strip()]
	for module in modules:
		if frappe.db.exists("Module Def", module):
			frappe.db.set_value("Module Def", module, "app_name", APP)
		else:
			frappe.get_doc({"doctype": "Module Def", "module_name": module, "app_name": APP}).insert(
				ignore_permissions=True
			)
	if not frappe.db.exists("Role", ACCESS_ROLE):
		frappe.get_doc({"doctype": "Role", "role_name": ACCESS_ROLE, "desk_access": 1}).insert(ignore_permissions=True)


def seed_defaults():
	internal_feedback_defaults()
	ho_traffic_light_defaults()
	rating_score_defaults()
	sales_rule_sets()
	wds_rule_sets()


def add_checkin_fields():
	if frappe.db.exists("DocType", "Employee Checkin"):
		create_custom_fields(CUSTOM_FIELDS, update=True)


def after_install():
	setup_modules()
	seed_defaults()
	add_checkin_fields()


def after_migrate():
	seed_defaults()
	add_checkin_fields()
