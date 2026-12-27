def execute():
	from pupa_hr_app.fixtures.excel_import_scripts import ensure_excel_import_scripts
	from pupa_hr_app.employee_fields import ensure_employee_fields, ensure_personal_fields
	ensure_excel_import_scripts()
	ensure_employee_fields()
	ensure_personal_fields()
