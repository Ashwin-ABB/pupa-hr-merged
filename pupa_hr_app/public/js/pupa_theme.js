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
	var on = false;

	function clean(text) {
		try { return decodeURIComponent(text).split("?")[0].replace(/\/+$/, ""); } catch (e) { return text; }
	}

	function markActive() {
		if (!on) { return; }
		var here = clean(window.location.pathname);
		document.querySelectorAll(".pupa-active").forEach(function (el) { el.classList.remove("pupa-active"); });
		document.querySelectorAll(".body-sidebar a").forEach(function (a) {
			var href = a.getAttribute("href");
			if (!href) { return; }
			var target = clean(href);
			if (target.split("/").length > 2 && (here === target || here.indexOf(target + "/") === 0)) {
				var row = a.closest(".standard-sidebar-item") || a.parentElement;
				if (row) { row.classList.add("pupa-active"); }
			}
		});
	}

	function apply() {
		var r = (window.frappe && frappe.get_route) ? (frappe.get_route() || []) : [];
		var name = r[1] || "";
		on = (r[0] === "Workspaces" && WORKSPACES.indexOf(name) !== -1) ||
			DOCTYPES.indexOf(name) !== -1 || REPORTS.indexOf(name) !== -1;
		document.body.classList.toggle("pupa-theme", on);
		markActive();
	}

	// The sidebar is drawn after the page changes, so re-check whenever it changes
	var pending = null;
	var observer = new MutationObserver(function () {
		clearTimeout(pending);
		pending = setTimeout(markActive, 50);
	});
	observer.observe(document.body, { childList: true, subtree: true });

	if (window.frappe && frappe.router && frappe.router.on) {
		frappe.router.on("change", function () { setTimeout(apply, 0); });
	}
	document.addEventListener("DOMContentLoaded", apply);
	setInterval(apply, 1000);
})();
