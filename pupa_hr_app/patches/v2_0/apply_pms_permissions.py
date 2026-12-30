import frappe


def execute():
	"""Applies the HO PMS / Sales PMS docperms and report roles, then syncs PMS roles for all active employees."""
	from pupa_hr_app.permissions_setup import run
	from pupa_hr_app.roles import backfill

	run(dry_run=False)
	backfill()
	frappe.db.commit()
