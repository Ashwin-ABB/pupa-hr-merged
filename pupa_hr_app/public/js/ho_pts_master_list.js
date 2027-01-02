frappe.listview_settings['HO PTS Master'] = frappe.listview_settings['HO PTS Master'] || {};
(function () {
    var prev = frappe.listview_settings['HO PTS Master'].onload;
    frappe.listview_settings['HO PTS Master'].onload = function (lv) {
        if (prev) { prev(lv); }
        lv.page.add_inner_button(__('Import Excel'), function () {
            frappe.new_doc('Data Import', { reference_doctype: 'HO PTS Master' });
        });
        lv.page.add_inner_button(__('Download Template'), function () {
            window.open('/api/method/pupa_hr_app.home.excel_template?doctype=' + encodeURIComponent('HO PTS Master'));
        });
    };
})();
