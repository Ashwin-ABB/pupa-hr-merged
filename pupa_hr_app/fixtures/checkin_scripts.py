import frappe

LIST_JS = """frappe.listview_settings['Employee Checkin'] = frappe.listview_settings['Employee Checkin'] || {};
(function () {
    var prev = frappe.listview_settings['Employee Checkin'].onload;
    frappe.listview_settings['Employee Checkin'].onload = function (lv) {
        if (prev) { prev(lv); }
        if (window.location.search.indexOf('pupa_checkin=1') === -1) { return; }
        var tries = 0;
        var timer = setInterval(function () {
            tries += 1;
            var btn = $('.page-actions button').filter(function () {
                return /^check (in|out)$/i.test($(this).text().trim());
            });
            if (btn.length) { clearInterval(timer); btn.first().trigger('click'); }
            if (tries > 40) { clearInterval(timer); }
        }, 250);
    };
})();
"""

NAME = "Employee Checkin - Pupa Open Popup"


def ensure_checkin_scripts():
	"""Open the check-in popup when arriving from My Workspace. Safe to run more than once."""
	if frappe.db.exists("Client Script", NAME):
		cs = frappe.get_doc("Client Script", NAME)
		cs.script = LIST_JS
		cs.enabled = 1
		cs.save(ignore_permissions=True)
	else:
		cs = frappe.get_doc({"doctype": "Client Script", "name": NAME, "dt": "Employee Checkin",
			"view": "List", "enabled": 1, "script": LIST_JS})
		cs.flags.name_set = True
		cs.insert(ignore_permissions=True)
