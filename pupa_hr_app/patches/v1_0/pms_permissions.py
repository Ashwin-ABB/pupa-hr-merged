def execute():
	from pupa_hr_app.permissions_setup import run
	from pupa_hr_app.roles import backfill
	run(dry_run=False)
	backfill()
