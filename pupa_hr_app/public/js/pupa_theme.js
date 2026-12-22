// Turns on the Pupa red theme for the Pupa HR workspaces and their DocTypes.
(function () {
	var WORKSPACES = ["Pupa HR", "HO PMS", "Sales PMS"];
	var DOCTYPES = [
		"Employee Checkin", "Leave Application", "Attendance Request", "Holiday List", "Expense Claim",
		"Payroll Entry", "Salary Slip", "Salary Structure Assignment", "Additional Salary", "Salary Withholding",
		"Job Opening", "Job Applicant", "Interview", "Job Offer", "Appointment Letter",
		"Monthly KPI Entry", "HO PTS Entry", "Internal Feedback", "Manager Rating Employee", "Employee Rating Manager",
		"KPI Master", "HO PTS Master", "Rating Score Master", "Internal Feedback Settings", "HO Traffic Light Settings",
		"BDE Traffic Light", "ASM Traffic Light", "Home Care Traffic Light", "Inshop Traffic Light",
		"Gallery Traffic Light", "Traffic Light Rules"
	];
	var REPORTS = ["HO Traffic Light", "Team Rating", "Sales Traffic Light Report", "Salary Register", "Employee CTC Break-up"];

	function apply() {
		if (!window.frappe || !frappe.get_route) { return; }
		var r = frappe.get_route() || [];
		var name = r[1] || "";
		var on = (r[0] === "Workspaces" && WORKSPACES.indexOf(name) !== -1) ||
			DOCTYPES.indexOf(name) !== -1 || REPORTS.indexOf(name) !== -1;
		document.body.classList.toggle("pupa-theme", on);
	}

	if (window.frappe && frappe.router && frappe.router.on) {
		frappe.router.on("change", apply);
	}
	document.addEventListener("DOMContentLoaded", apply);
	setTimeout(apply, 500);
})();
