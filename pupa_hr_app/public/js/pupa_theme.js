// Pupa red theme: turns on for Pupa HR pages and marks the current sidebar item.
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

	function currentPath() {
		try { return decodeURIComponent(window.location.pathname).replace(/\/+$/, ""); } catch (e) { return window.location.pathname; }
	}

	function markActive() {
		var here = currentPath();
		var anchors = document.querySelectorAll(".body-sidebar a");
		document.querySelectorAll(".pupa-active").forEach(function (el) { el.classList.remove("pupa-active"); });
		Array.prototype.forEach.call(anchors, function (a) {
			var href = a.getAttribute("href") || "";
			var target;
			try { target = decodeURIComponent(href.split("?")[0]).replace(/\/+$/, ""); } catch (e) { return; }
			if (target && target === here) {
				var row = a.closest(".standard-sidebar-item") || a.parentElement;
				if (row) { row.classList.add("pupa-active"); }
			}
		});
	}

	function apply() {
		var on = false;
		if (window.frappe && frappe.get_route) {
			var r = frappe.get_route() || [];
			var name = r[1] || "";
			on = (r[0] === "Workspaces" && WORKSPACES.indexOf(name) !== -1) ||
				DOCTYPES.indexOf(name) !== -1 || REPORTS.indexOf(name) !== -1;
		}
		document.body.classList.toggle("pupa-theme", on);
		if (on) {
			markActive();
			setTimeout(markActive, 300);
			setTimeout(markActive, 1000);
		}
	}

	if (window.frappe && frappe.router && frappe.router.on) {
		frappe.router.on("change", apply);
	}
	document.addEventListener("DOMContentLoaded", apply);
	setTimeout(apply, 500);
})();
