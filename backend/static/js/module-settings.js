(function () {
  var form = document.querySelector("[data-module-settings-form]");
  if (!form) return;

  var PRESETS = {
    full: { mode: "all_on" },
    production: {
      groups: {
        mes: true,
        wms: true,
        policy: true,
        outbound: false,
        finance: false,
        owner_tools: true,
        procurement: false,
        inbound_rm: false,
        label_inbound: false,
        material_issue: false,
      },
      features: {
        outbound_pod: false,
        outbound_return: false,
        outbound_wave: false,
        wms_stock_opname: false,
        wms_rm_inventory_view: false,
        mes_rm_consumption: false,
        mes_quarantine: false,
        finance_summary: false,
        ops_notifications: false,
        fifo_enforcement: false,
        putaway_enforcement: false,
        fefo_enforcement: false,
        mes_packing_realistic: true,
      },
    },
    warehouse: {
      groups: {
        mes: false,
        wms: true,
        policy: true,
        outbound: true,
        finance: false,
        owner_tools: true,
        procurement: false,
        inbound_rm: false,
        label_inbound: false,
        material_issue: false,
      },
      features: {
        outbound_pod: false,
        outbound_return: false,
        outbound_wave: false,
        finance_summary: false,
        ops_notifications: false,
      },
    },
    minimal: {
      groups: {
        mes: true,
        wms: true,
        policy: true,
        outbound: true,
        finance: false,
        owner_tools: true,
        procurement: false,
        inbound_rm: false,
        label_inbound: false,
        material_issue: false,
      },
      features: {
        outbound_pod: false,
        outbound_return: false,
        outbound_wave: false,
        wms_stock_opname: false,
        wms_rm_inventory_view: false,
        finance_summary: false,
        ops_notifications: false,
      },
    },
  };

  function setCheckbox(name, on) {
    var el = form.querySelector("[name='" + name + "']");
    if (el) el.checked = on;
  }

  function applyPreset(key) {
    var preset = PRESETS[key];
    if (!preset) return;

    if (preset.mode === "all_on") {
      form.querySelectorAll("input[type=checkbox]").forEach(function (cb) {
        cb.checked = true;
      });
    } else {
      Object.keys(preset.groups || {}).forEach(function (g) {
        setCheckbox("grp_" + g, preset.groups[g]);
      });
      form.querySelectorAll("input[name^='feat_']").forEach(function (cb) {
        var featKey = cb.name.replace("feat_", "");
        if (preset.features && featKey in preset.features) {
          cb.checked = preset.features[featKey];
        } else {
          var groupCard = cb.closest("[data-mod-group]");
          var groupKey = groupCard && groupCard.getAttribute("data-mod-group");
          cb.checked = preset.groups[groupKey] !== false;
        }
      });
    }
    syncAllCards();
  }

  function syncCard(card) {
    var groupCb = card.querySelector("input[name^='grp_']");
    var body = card.querySelector("[data-mod-features]");
    var state = card.querySelector("[data-switch-state]");
    var on = groupCb && groupCb.checked;
    card.classList.toggle("is-off", !on);
    if (state) state.textContent = on ? "Aktif" : "Nonaktif";
    if (body) {
      body.querySelectorAll("input[type=checkbox]").forEach(function (cb) {
        if (!on) cb.checked = false;
      });
    }
  }

  function syncAllCards() {
    form.querySelectorAll("[data-mod-group]").forEach(syncCard);
  }

  form.querySelectorAll("[data-mod-group]").forEach(function (card) {
    var groupCb = card.querySelector("input[name^='grp_']");
    if (groupCb) {
      groupCb.addEventListener("change", function () {
        syncCard(card);
      });
    }
  });

  var presets = form.querySelector("[data-module-presets]");
  if (presets) {
    presets.querySelectorAll("[data-preset]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        applyPreset(btn.getAttribute("data-preset"));
      });
    });
  }

  syncAllCards();
})();
