// Adds a red "Home" button (opens /pupa-hr) on the form and list of each Pupa doctype.
(function () {
	var DOCTYPES = [
		"Employee Rating 360 Degree", "Traffic Light Rules", "Gallery Traffic Light",
		"Inshop Traffic Light", "Home Care Traffic Light", "ASM Traffic Light",
		"BDE Traffic Light", "Rating Score Master", "HO PTS Master", "KPI Master",
		"Employee Rating Manager", "Manager Rating Employee", "Internal Feedback",
		"HO PTS Entry", "Monthly KPI Entry", "IT Or Internal Service Request",
		"Manpower Referral Incentive Details", "Uniform and Identity Card Request",
		"MAKKAL KURAL Details", "Customer Service Request Form", "Job Offer",
		"Job Applicant", "Job Opening", "Payroll Entry", "Salary Structure",
		"Salary Slip", "Employee", "Compensatory Leave Request", "Employee Checkin",
		"Holiday List", "Expense Claim", "Attendance Request", "Leave Application",
	];
	var FLAG = "pupa_home_button";

	function goHome() {
		window.location.href = "/pupa-hr";
	}

	function addHome(page) {
		if (!page || page[FLAG]) return;
		page[FLAG] = true;
		var btn = page.add_inner_button(__("Home"), goHome);
		if (btn && btn.removeClass) {
			btn.removeClass("btn-default").addClass("btn-danger");
		}
	}

	function apply() {
		if (!frappe.get_route) return;
		var route = frappe.get_route() || [];
		if (route.length < 2) return;
		var kind = route[0];
		var dt = decodeURIComponent(route[1]);
		if (DOCTYPES.indexOf(dt) === -1) return;

		if (kind === "Form" && typeof cur_frm !== "undefined" && cur_frm && cur_frm.doctype === dt) {
			addHome(cur_frm.page);
		}
		if (kind === "List" && typeof cur_list !== "undefined" && cur_list && cur_list.doctype === dt) {
			addHome(cur_list.page);
		}
	}

	function schedule() {
		setTimeout(apply, 400);
	}

	$(document).on("page-change", schedule);
	if (frappe.router && frappe.router.on) {
		frappe.router.on("change", schedule);
	}
})();
