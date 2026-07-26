(function () {
  var LIB_URL = "https://cdn.jsdelivr.net/npm/html5-qrcode@2.3.8/html5-qrcode.min.js";
  var libPromise = null;
  var activeScanner = null;
  var activeTarget = null;

  function loadLib() {
    if (window.Html5Qrcode) return Promise.resolve();
    if (libPromise) return libPromise;
    libPromise = new Promise(function (resolve, reject) {
      var script = document.createElement("script");
      script.src = LIB_URL;
      script.async = true;
      script.onload = function () { resolve(); };
      script.onerror = function () { reject(new Error("Gagal memuat library scan.")); };
      document.head.appendChild(script);
    });
    return libPromise;
  }

  function getModal() {
    return document.getElementById("qr-scan-modal");
  }

  function getReaderId() {
    return "qr-scan-reader";
  }

  function stopScanner() {
    if (!activeScanner) return Promise.resolve();
    var scanner = activeScanner;
    activeScanner = null;
    return scanner.stop().catch(function () {}).then(function () {
      try { scanner.clear(); } catch (e) {}
    });
  }

  function closeModal() {
    var modal = getModal();
    if (!modal) return;
    stopScanner().then(function () {
      modal.hidden = true;
      document.body.classList.remove("qr-scan-open");
      activeTarget = null;
    });
  }

  function openModal(input) {
    var modal = getModal();
    if (!modal || !input) return;
    activeTarget = input;
    modal.hidden = false;
    document.body.classList.add("qr-scan-open");
    var status = modal.querySelector(".qr-scan-status");
    if (status) status.textContent = "Mengaktifkan kamera…";

    loadLib()
      .then(function () {
        return stopScanner();
      })
      .then(function () {
        var readerId = getReaderId();
        activeScanner = new Html5Qrcode(readerId);
        return activeScanner.start(
          { facingMode: "environment" },
          { fps: 12, qrbox: function (w, h) {
            var size = Math.min(w, h, 280) * 0.75;
            return { width: size, height: size };
          } },
          function (decoded) {
            if (!activeTarget) return;
            activeTarget.value = decoded.trim();
            activeTarget.dispatchEvent(new Event("input", { bubbles: true }));
            closeModal();
            activeTarget.focus();
            var form = activeTarget.closest("form");
            if (form && form.hasAttribute("data-qr-scan-auto-submit")) {
              var inputs = form.querySelectorAll("[data-qr-scan]");
              var idx = Array.prototype.indexOf.call(inputs, activeTarget);
              if (idx < inputs.length - 1) {
                inputs[idx + 1].focus();
              } else {
                if (typeof form.requestSubmit === "function") form.requestSubmit();
                else form.submit();
              }
            }
          },
          function () {}
        );
      })
      .then(function () {
        if (status) status.textContent = "Arahkan kamera ke QR code";
      })
      .catch(function (err) {
        if (status) status.textContent = err.message || "Kamera tidak tersedia.";
      });
  }

  function wrapInput(input) {
    if (input.closest(".qr-scan-wrap")) return;
    var wrap = document.createElement("div");
    wrap.className = "qr-scan-wrap";
    input.parentNode.insertBefore(wrap, input);
    wrap.appendChild(input);

    var camBtn = document.createElement("button");
    camBtn.type = "button";
    camBtn.className = "qr-scan-cam-btn";
    camBtn.setAttribute("aria-label", "Buka kamera untuk scan QR");
    camBtn.title = "Scan dengan kamera";
    camBtn.innerHTML = "<span aria-hidden=\"true\">📷</span>";
    camBtn.addEventListener("click", function (e) {
      e.preventDefault();
      openModal(input);
    });
    wrap.appendChild(camBtn);
  }

  function handleEnter(e, input) {
    if (e.key !== "Enter") return;
    var form = input.closest("form");
    if (!form || !form.hasAttribute("data-qr-scan-auto-submit")) return;
    if (!input.value.trim()) return;
    e.preventDefault();

    var inputs = form.querySelectorAll("[data-qr-scan]");
    var idx = Array.prototype.indexOf.call(inputs, input);
    if (idx < inputs.length - 1) {
      inputs[idx + 1].focus();
      inputs[idx + 1].select();
      return;
    }
    if (typeof form.requestSubmit === "function") form.requestSubmit();
    else form.submit();
  }

  function initScanInputs() {
    document.querySelectorAll("[data-qr-scan]").forEach(function (input) {
      if (input.type === "hidden") return;
      wrapInput(input);
      input.addEventListener("keydown", function (e) {
        handleEnter(e, input);
      });
    });

    document.querySelectorAll("[data-qr-scan-form]").forEach(function (form) {
      var first = form.querySelector("[data-qr-scan]");
      if (first && !form.querySelector("[data-qr-scan-ignore-focus]")) {
        setTimeout(function () {
          if (document.activeElement === document.body || document.activeElement === first) {
            first.focus();
          }
        }, 120);
      }
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initScanInputs();

    var modal = getModal();
    if (!modal) return;

    modal.querySelectorAll("[data-qr-scan-close]").forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        e.preventDefault();
        closeModal();
      });
    });

    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && !modal.hidden) closeModal();
    });
  });
})();
