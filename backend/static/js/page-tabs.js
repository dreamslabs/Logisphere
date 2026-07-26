(function () {
  document.querySelectorAll("[data-page-tabs]").forEach(function (root) {
    var tabs = root.querySelectorAll("[data-page-tab]");
    var panels = document.querySelectorAll("[data-page-tab-panel]");

    function activate(id) {
      tabs.forEach(function (t) {
        var on = t.getAttribute("data-page-tab") === id;
        t.classList.toggle("active", on);
        t.setAttribute("aria-selected", on ? "true" : "false");
      });
      panels.forEach(function (p) {
        var on = p.getAttribute("data-page-tab-panel") === id;
        p.hidden = !on;
      });
      try {
        sessionStorage.setItem("page-tab:" + root.id, id);
      } catch (e) {}
    }

    tabs.forEach(function (tab) {
      tab.addEventListener("click", function (e) {
        if (tab.tagName === "A") return;
        e.preventDefault();
        activate(tab.getAttribute("data-page-tab"));
      });
    });

    var initial = root.getAttribute("data-page-tabs-active");
    if (!initial) {
      try {
        initial = sessionStorage.getItem("page-tab:" + root.id);
      } catch (e) {}
    }
    if (initial) activate(initial);
  });
})();
