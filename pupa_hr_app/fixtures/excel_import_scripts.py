import frappe

DOCTYPES = ["KPI Master", "HO PTS Master"]

LIST_JS = """frappe.listview_settings['DT'] = frappe.listview_settings['DT'] || {};
(function () {
    var prev = frappe.listview_settings['DT'].onload;
    frappe.listview_settings['DT'].onload = function (lv) {
        if (prev) { prev(lv); }
        lv.page.add_inner_button(__('Import Excel'), function () {
            frappe.new_doc('Data Import', { reference_doctype: 'DT', import_type: 'Insert New Records' });
        });
        lv.page.add_inner_button(__('Download Template'), function () {
            window.open(frappe.urllib.get_full_url(
                '/api/method/frappe.core.doctype.data_import.data_import.download_template?doctype=' +
                encodeURIComponent('DT') + '&file_type=Excel&export_records=blank_template'));
        });
    };
})();
"""


def ensure_excel_import_scripts():
	for dt in DOCTYPES:
		if not frappe.db.exists("DocType", dt):
			continue
		name = dt + " - Pupa Excel List"
		code = LIST_JS.replace("DT", dt)
		if frappe.db.exists("Client Script", name):
			cs = frappe.get_doc("Client Script", name)
			cs.script = code
			cs.enabled = 1
			cs.save(ignore_permissions=True)
		else:
			cs = frappe.get_doc({"doctype": "Client Script", "name": name, "dt": dt,
				"view": "List", "enabled": 1, "script": code})
			cs.flags.name_set = True
			cs.insert(ignore_permissions=True)
	frappe.db.commit()
