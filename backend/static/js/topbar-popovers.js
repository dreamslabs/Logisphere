(function () {
  function closeSwitcherMenus(exceptMenu) {
    document.querySelectorAll("[data-tenant-switcher], [data-warehouse-switcher]").forEach(function (form) {
      var menu = form.querySelector(".tenant-switcher-menu");
      var trigger = form.querySelector(".tenant-switcher-trigger");
      if (!menu || menu === exceptMenu) return;
      menu.hidden = true;
      if (trigger) trigger.setAttribute("aria-expanded", "false");
    });
  }

  function closeNotifMenus(exceptDropdown) {
    document.querySelectorAll("[data-notif-menu]").forEach(function (menu) {
      var dropdown = menu.querySelector(".notif-dropdown");
      var trigger = menu.querySelector(".notif-trigger");
      if (!dropdown || dropdown === exceptDropdown) return;
      dropdown.hidden = true;
      if (trigger) trigger.setAttribute("aria-expanded", "false");
    });
  }

  function closeProfileMenus(exceptDropdown) {
    document.querySelectorAll("[data-profile-menu]").forEach(function (menu) {
      var dropdown = menu.querySelector(".profile-dropdown");
      var trigger = menu.querySelector(".profile-trigger, .sidebar-foot-trigger");
      if (!dropdown || dropdown === exceptDropdown) return;
      dropdown.hidden = true;
      if (trigger) trigger.setAttribute("aria-expanded", "false");
    });
  }

  function closeAll(except) {
    except = except || {};
    closeSwitcherMenus(except.switcherMenu);
    closeNotifMenus(except.notifDropdown);
    if (!except.profileDropdown) closeProfileMenus(except.profileDropdown);
  }

  window.LogisphereTopbar = { closeAll: closeAll };

  document.querySelectorAll("[data-tenant-switcher]").forEach(function (form) {
    var trigger = form.querySelector(".tenant-switcher-trigger");
    var menu = form.querySelector(".tenant-switcher-menu");
    var input = form.querySelector("[data-tenant-switcher-input]");
    if (!trigger || !menu || !input) return;

    trigger.addEventListener("click", function (e) {
      e.stopPropagation();
      var willOpen = menu.hidden;
      closeAll({ switcherMenu: willOpen ? menu : null });
      if (willOpen) {
        menu.hidden = false;
        trigger.setAttribute("aria-expanded", "true");
      } else {
        menu.hidden = true;
        trigger.setAttribute("aria-expanded", "false");
      }
    });

    menu.querySelectorAll("[data-tenant-id]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        input.value = btn.getAttribute("data-tenant-id");
        form.submit();
      });
    });
  });

  document.querySelectorAll("[data-warehouse-switcher]").forEach(function (form) {
    var trigger = form.querySelector(".tenant-switcher-trigger");
    var menu = form.querySelector(".tenant-switcher-menu");
    var input = form.querySelector("[data-warehouse-switcher-input]");
    if (!trigger || !menu || !input) return;

    trigger.addEventListener("click", function (e) {
      e.stopPropagation();
      var willOpen = menu.hidden;
      closeAll({ switcherMenu: willOpen ? menu : null });
      if (willOpen) {
        menu.hidden = false;
        trigger.setAttribute("aria-expanded", "true");
      } else {
        menu.hidden = true;
        trigger.setAttribute("aria-expanded", "false");
      }
    });

    menu.querySelectorAll("[data-warehouse-id]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        input.value = btn.getAttribute("data-warehouse-id") || "";
        form.submit();
      });
    });
  });

  document.querySelectorAll("[data-notif-menu]").forEach(function (menu) {
    var trigger = menu.querySelector(".notif-trigger");
    var dropdown = menu.querySelector(".notif-dropdown");
    if (!trigger || !dropdown) return;

    trigger.addEventListener("click", function (e) {
      e.stopPropagation();
      var willOpen = dropdown.hidden;
      closeAll({ notifDropdown: willOpen ? dropdown : null });
      if (willOpen) {
        dropdown.hidden = false;
        trigger.setAttribute("aria-expanded", "true");
      } else {
        dropdown.hidden = true;
        trigger.setAttribute("aria-expanded", "false");
      }
    });
  });

  document.addEventListener("click", function (e) {
    if (
      e.target.closest("[data-tenant-switcher]") ||
      e.target.closest("[data-warehouse-switcher]") ||
      e.target.closest("[data-notif-menu]") ||
      e.target.closest(".topbar [data-profile-menu]")
    ) {
      return;
    }
    closeAll();
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") closeAll();
  });
})();
