(function () {
  var profileMenus = document.querySelectorAll("[data-profile-menu]");
  var mobileProfile = document.getElementById("mobile-topbar-profile");

  function getMenuTrigger(menu) {
    return menu.querySelector(".profile-trigger, .sidebar-foot-trigger");
  }

  function closeProfileMenu(menu) {
    var trigger = getMenuTrigger(menu);
    var dropdown = menu.querySelector(".profile-dropdown");
    if (!dropdown) return;
    dropdown.hidden = true;
    if (trigger) trigger.setAttribute("aria-expanded", "false");
  }

  function openProfileMenu(menu) {
    profileMenus.forEach(closeProfileMenu);
    if (window.LogisphereTopbar) {
      window.LogisphereTopbar.closeAll();
    }
    var trigger = getMenuTrigger(menu);
    var dropdown = menu.querySelector(".profile-dropdown");
    if (!dropdown) return;
    dropdown.hidden = false;
    if (trigger) trigger.setAttribute("aria-expanded", "true");
  }

  function toggleProfileMenu(menu, e) {
    if (e) e.stopPropagation();
    var dropdown = menu.querySelector(".profile-dropdown");
    if (!dropdown) return;
    if (dropdown.hidden) openProfileMenu(menu);
    else closeProfileMenu(menu);
  }

  profileMenus.forEach(function (menu) {
    var trigger = getMenuTrigger(menu);
    if (trigger) {
      trigger.addEventListener("click", function (e) {
        toggleProfileMenu(menu, e);
      });
    }
  });

  if (mobileProfile) {
    mobileProfile.addEventListener("click", function (e) {
      e.stopPropagation();
      var sidebarMenu = document.querySelector(".sidebar-foot-menu[data-profile-menu]");
      var topbarMenu = document.querySelector(".topbar .profile-menu[data-profile-menu]");
      var target = sidebarMenu || topbarMenu || profileMenus[0];
      if (target) toggleProfileMenu(target, e);
    });
  }

  document.addEventListener("click", function (e) {
    profileMenus.forEach(function (menu) {
      if (!menu.contains(e.target)) closeProfileMenu(menu);
    });
    if (mobileProfile && mobileProfile.contains(e.target)) return;
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      profileMenus.forEach(closeProfileMenu);
    }
  });
})();

(function () {
  var sections = document.querySelectorAll("[data-nav-section]");
  var shell = document.getElementById("app-shell");

  function isCollapsed() {
    return shell && shell.classList.contains("sidebar-collapsed");
  }

  function closeAllFlyouts(except) {
    sections.forEach(function (section) {
      if (section !== except && isCollapsed()) closeSection(section);
    });
    syncFlyoutShellClass();
  }

  function syncFlyoutShellClass() {
    if (!shell) return;
    var anyOpen =
      isCollapsed() &&
      Array.prototype.some.call(sections, function (section) {
        return section.classList.contains("is-open");
      });
    shell.classList.toggle("nav-flyout-open", anyOpen);
  }

  function openSection(section) {
    var toggle = section.querySelector(".nav-section-toggle");
    section.classList.add("is-open");
    if (toggle) toggle.setAttribute("aria-expanded", "true");
    syncFlyoutShellClass();
  }

  function closeSection(section) {
    var toggle = section.querySelector(".nav-section-toggle");
    section.classList.remove("is-open");
    if (toggle) toggle.setAttribute("aria-expanded", "false");
    syncFlyoutShellClass();
  }

  sections.forEach(function (section) {
    var toggle = section.querySelector(".nav-section-toggle");
    if (!toggle) return;

    // Accordion terbuka saat sidebar penuh; flyout tidak auto-buka saat sidebar ciut.
    if (section.querySelector(".nav-link.active") && !isCollapsed()) {
      openSection(section);
    }

    toggle.addEventListener("click", function (e) {
      e.stopPropagation();
      var open = section.classList.contains("is-open");
      if (isCollapsed()) {
        closeAllFlyouts(section);
        if (open) closeSection(section);
        else openSection(section);
        return;
      }
      if (open) closeSection(section);
      else openSection(section);
    });
  });

  document.addEventListener("click", function (e) {
    if (!isCollapsed()) return;
    if (e.target.closest("[data-nav-section]")) return;
    closeAllFlyouts(null);
  });

  document.addEventListener("mousedown", function (e) {
    if (!isCollapsed()) return;
    if (e.target.closest(".sidebar")) {
      if (
        e.target.closest(".nav-section-body") ||
        e.target.closest(".nav-section-toggle")
      ) {
        return;
      }
      closeAllFlyouts(null);
      return;
    }
    closeAllFlyouts(null);
  }, true);

  document.querySelectorAll(".master-admin-links a").forEach(function (link) {
    link.addEventListener("click", function () {
      closeAllFlyouts(null);
    });
  });

  if (shell) {
    shell.addEventListener("sidebar-collapse-change", function (e) {
      if (e.detail && e.detail.collapsed) closeAllFlyouts(null);
    });
  }

  window.addEventListener("resize", function () {
    if (!isCollapsed()) {
      shell.classList.remove("nav-flyout-open");
    }
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && isCollapsed()) closeAllFlyouts(null);
  });

  document.querySelectorAll(".nav-link").forEach(function (link) {
    link.addEventListener("click", function () {
      if (isCollapsed()) closeAllFlyouts(null);
    });
  });
})();
