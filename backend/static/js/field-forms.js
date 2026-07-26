(function () {
  var LOOKUP_BASE = "/lookup/";

  function debounce(fn, ms) {
    var t;
    return function () {
      var args = arguments;
      var ctx = this;
      clearTimeout(t);
      t = setTimeout(function () {
        fn.apply(ctx, args);
      }, ms);
    };
  }

  function closeDropdowns(except) {
    document.querySelectorAll(".ac-dropdown").forEach(function (el) {
      if (el !== except) el.hidden = true;
    });
  }

  function ensureDropdown(input) {
    var wrap = input.closest(".ac-wrap");
    if (!wrap) {
      wrap = document.createElement("div");
      wrap.className = "ac-wrap";
      input.parentNode.insertBefore(wrap, input);
      wrap.appendChild(input);
    }
    var list = wrap.querySelector(".ac-dropdown");
    if (!list) {
      list = document.createElement("div");
      list.className = "ac-dropdown";
      list.hidden = true;
      wrap.appendChild(list);
    }
    return list;
  }

  function renderDropdown(input, items, onPick) {
    var list = ensureDropdown(input);
    list.innerHTML = "";
    if (!items.length) {
      list.hidden = true;
      return;
    }
    items.forEach(function (item) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "ac-option";
      btn.textContent = item.label;
      btn.addEventListener("mousedown", function (e) {
        e.preventDefault();
        onPick(item);
        list.hidden = true;
      });
      list.appendChild(btn);
    });
    list.hidden = false;
  }

  function fetchLookup(kind, q, extraParams, callback) {
    var url = new URL(LOOKUP_BASE + kind + "/", window.location.origin);
    if (q) url.searchParams.set("q", q);
    if (extraParams) {
      Object.keys(extraParams).forEach(function (k) {
        url.searchParams.set(k, extraParams[k]);
      });
    }
    fetch(url, { credentials: "same-origin", headers: { Accept: "application/json" } })
      .then(function (r) {
        return r.json();
      })
      .then(function (data) {
        callback(data.results || []);
      })
      .catch(function () {
        callback([]);
      });
  }

  function initAutocompleteInput(input) {
    var kind = input.getAttribute("data-ac");
    if (!kind) return;

    var debounced = debounce(function () {
      var q = input.value.trim();
      var extra = {};
      if (kind === "putaway_location") {
        var qrInput = document.querySelector("[data-putaway-qr]");
        if (qrInput && qrInput.value.trim()) {
          extra.qr = qrInput.value.trim();
        }
      }
      fetchLookup(kind, q, extra, function (items) {
        renderDropdown(input, items, function (item) {
          input.value = item.value;
          input.dispatchEvent(new Event("change", { bubbles: true }));
        });
      });
    }, 200);

    input.addEventListener("input", debounced);
    input.addEventListener("focus", debounced);
    input.addEventListener("blur", function () {
      setTimeout(function () {
        var list = input.closest(".ac-wrap");
        if (list) {
          var dd = list.querySelector(".ac-dropdown");
          if (dd) dd.hidden = true;
        }
      }, 150);
    });
  }

  function initAutocompleteSelect(select) {
    var kind = select.getAttribute("data-ac");
    if (!kind) return;

    var wrap = document.createElement("div");
    wrap.className = "ac-wrap ac-wrap-select";
    select.parentNode.insertBefore(wrap, select);
    wrap.appendChild(select);

    select.classList.add("ac-native");

    var input = document.createElement("input");
    input.type = "text";
    input.className = "input ac-filter";
    input.placeholder = "Ketik untuk cari…";
    input.autocomplete = "off";
    wrap.insertBefore(input, select);

    function syncInputFromSelect() {
      var opt = select.options[select.selectedIndex];
      input.value = opt && opt.value ? opt.text : "";
    }

    syncInputFromSelect();

    var debounced = debounce(function () {
      var q = input.value.trim();
      fetchLookup(kind, q, null, function (items) {
        if (!items.length && select.options.length) {
          var local = [];
          for (var i = 0; i < select.options.length; i++) {
            var o = select.options[i];
            if (!o.value) continue;
            if (!q || o.text.toLowerCase().indexOf(q.toLowerCase()) >= 0) {
              local.push({ id: o.value, label: o.text, value: o.value });
            }
          }
          items = local.slice(0, 20);
        }
        renderDropdown(input, items, function (item) {
          select.value = String(item.id);
          input.value = item.label;
          select.dispatchEvent(new Event("change", { bubbles: true }));
        });
      });
    }, 200);

    input.addEventListener("input", debounced);
    input.addEventListener("focus", debounced);

    select.addEventListener("change", syncInputFromSelect);
  }

  function initQcCalc(form) {
    var gross = form.querySelector("[data-qc-gross]");
    var reject = form.querySelector("[data-qc-reject]");
    var pass = form.querySelector("[data-qc-pass]");
    if (!gross || !reject || !pass) return;

    function recalc() {
      var g = parseInt(gross.value, 10) || 0;
      var r = parseInt(reject.value, 10) || 0;
      pass.value = Math.max(g - r, 0);
    }

    gross.addEventListener("input", recalc);
    reject.addEventListener("input", recalc);
    recalc();
  }

  function initDoQty(select) {
    var qty = document.querySelector("[data-do-qty]");
    if (!select || !qty) return;

    function updateQty() {
      var id = select.value;
      if (!id) return;
      fetchLookup("sales_order", "", null, function (items) {
        var match = items.find(function (it) {
          return String(it.id) === String(id);
        });
        if (match && match.meta && match.meta.qty_remaining) {
          qty.value = match.meta.qty_remaining;
        }
      });
      fetch(
        LOOKUP_BASE + "sales_order/?q=" + encodeURIComponent(select.options[select.selectedIndex].text),
        { credentials: "same-origin" }
      )
        .then(function (r) {
          return r.json();
        })
        .then(function (data) {
          var items = data.results || [];
          var match = items.find(function (it) {
            return String(it.id) === String(id);
          });
          if (match && match.meta && match.meta.qty_remaining) {
            qty.value = match.meta.qty_remaining;
          }
        });
    }

    select.addEventListener("change", updateQty);
  }

  function initPutawaySuggest() {
    var qrInput = document.querySelector("[data-putaway-qr]");
    var locInput = document.querySelector("[data-putaway-location]");
    if (!qrInput || !locInput) return;

    function suggest() {
      var qr = qrInput.value.trim();
      if (!qr) return;
      fetchLookup("putaway_location", "", { qr: qr }, function (items) {
        if (items.length && items[0].meta && items[0].meta.suggested) {
          locInput.value = items[0].value;
        }
      });
    }

    qrInput.addEventListener("change", suggest);
    qrInput.addEventListener("blur", suggest);
  }

  function initSlugFromName() {
    var nameInput = document.querySelector("[data-slug-source]");
    var slugInput = document.querySelector("[data-slug-target]");
    if (!nameInput || !slugInput) return;
    if (slugInput.value) return;

    nameInput.addEventListener("input", function () {
      var slug = nameInput.value
        .trim()
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/^-+|-+$/g, "")
        .slice(0, 50);
      slugInput.value = slug;
    });
  }

  function initReadonlyCreate() {
    document.querySelectorAll("[data-auto-readonly-create]").forEach(function (el) {
      if (!el.closest("form") || el.closest("form").querySelector("[name='pk']")) return;
      el.setAttribute("readonly", "readonly");
      el.classList.add("input-muted");
    });
  }

  document.addEventListener("click", function (e) {
    if (!e.target.closest(".ac-wrap")) {
      closeDropdowns();
    }
  });

  document.querySelectorAll("input[data-ac]").forEach(initAutocompleteInput);
  document.querySelectorAll("select[data-ac]").forEach(initAutocompleteSelect);
  document.querySelectorAll("form").forEach(initQcCalc);
  document.querySelectorAll("select[data-ac='sales_order']").forEach(initDoQty);
  initPutawaySuggest();
  initSlugFromName();
  initReadonlyCreate();
})();
