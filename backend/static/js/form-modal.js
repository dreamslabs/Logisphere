(function () {
  function getModal(id) {
    return document.getElementById(id);
  }

  function openModal(modal) {
    if (!modal) return;
    modal.hidden = false;
    document.body.classList.add("form-modal-open");
    var focusable = modal.querySelector("input, select, textarea, button");
    if (focusable) focusable.focus();
  }

  function closeModal(modal) {
    if (!modal) return;
    modal.hidden = true;
    if (!document.querySelector(".form-modal:not([hidden])")) {
      document.body.classList.remove("form-modal-open");
    }
  }

  document.querySelectorAll("[data-form-modal-target]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      openModal(getModal(btn.getAttribute("data-form-modal-target")));
    });
  });

  document.querySelectorAll("[data-form-modal-close]").forEach(function (el) {
    el.addEventListener("click", function () {
      closeModal(el.closest(".form-modal"));
    });
  });

  document.querySelectorAll("[data-form-modal-auto-open]").forEach(function (modal) {
    openModal(modal);
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      document.querySelectorAll(".form-modal:not([hidden])").forEach(closeModal);
    }
  });
})();
