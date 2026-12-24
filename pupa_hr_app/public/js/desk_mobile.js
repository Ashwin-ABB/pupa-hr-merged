// Mobile: keep the Desk sidebar hidden on every page, so a broken sidebar can't cover the content.
(function () {
	var SELECTORS = [".layout-side-section", ".body-sidebar-container", ".body-sidebar", ".body-sidebar-placeholder"];

	function hideSidebar() {
		if (window.innerWidth > 768) { return; }
		SELECTORS.forEach(function (sel) {
			document.querySelectorAll(sel).forEach(function (el) {
				el.style.setProperty("display", "none", "important");
			});
		});
	}

	var pending = null;
	var observer = new MutationObserver(function () {
		clearTimeout(pending);
		pending = setTimeout(hideSidebar, 30);
	});
	observer.observe(document.body, { childList: true, subtree: true });

	window.addEventListener("resize", hideSidebar);
	document.addEventListener("DOMContentLoaded", hideSidebar);
	setInterval(hideSidebar, 800);
	hideSidebar();
})();
