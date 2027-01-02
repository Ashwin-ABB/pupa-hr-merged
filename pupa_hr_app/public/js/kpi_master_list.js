frappe.listview_settings['KPI Master'] = frappe.listview_settings['KPI Master'] || {};
(function () {
    var prev = frappe.listview_settings['KPI Master'].onload;
    frappe.listview_settings['KPI Master'].onload = function (lv) {
        if (prev) { prev(lv); }
        lv.page.add_inner_button(__('Import Excel'), function () {
            frappe.new_doc('Data Import', { reference_doctype: 'KPI Master' });
        });
        lv.page.add_inner_button(__('Download Template'), function () {
            window.open('/api/method/pupa_hr_app.home.excel_template?doctype=' + encodeURIComponent('KPI Master'));
        });
    };
})();
