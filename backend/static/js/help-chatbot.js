(function () {
  var root = document.getElementById("help-chatbot");
  if (!root) return;

  var helpBase = root.dataset.helpUrl || "/help/";
  var logUrl = root.dataset.logUrl || "/help/chat-log/";
  var messagesEl = root.querySelector(".chatbot-messages");
  var chipsEl = root.querySelector(".chatbot-chips");
  var form = root.querySelector(".chatbot-form");
  var input = root.querySelector(".chatbot-input");
  var panel = root.querySelector(".chatbot-panel");
  var toggle = root.querySelector(".chatbot-toggle");
  var closeBtn = root.querySelector(".chatbot-close");
  var minimizeBtn = root.querySelector(".chatbot-minimize");
  var STORAGE_KEY = "logisphere_chatbot_docked";

  function isPanelOpen() {
    return panel && !panel.hidden;
  }

  function dockChatbot() {
    closePanel();
    root.classList.add("chatbot-docked");
    try {
      sessionStorage.setItem(STORAGE_KEY, "1");
    } catch (err) {}
    toggle.setAttribute("aria-label", "Buka chat bantuan");
  }

  function undockChatbot() {
    root.classList.remove("chatbot-docked");
    try {
      sessionStorage.removeItem(STORAGE_KEY);
    } catch (err) {}
    toggle.setAttribute("aria-label", "Buka chat bantuan");
  }

  var INTENTS = [
    {
      keywords: ["login", "logout", "keluar", "masuk", "profil", "password", "sandi", "role", "peran", "tenant", "akun", "foto"],
      answer: "Panduan login, logout, profil, dan peran pengguna ada di bagian Umum & Login.",
      hash: "umum",
      label: "Umum & Login",
    },
    {
      keywords: ["alur", "flow", "proses", "end to end", "rantai", "urutan", "langkah", "siklus"],
      answer: "Alur kerja lengkap dari MES → WMS → Outbound dijelaskan di bagian Alur End-to-End.",
      hash: "alur",
      label: "Alur End-to-End",
    },
    {
      keywords: ["qc", "pelinting", "batch", "reject", "lolos", "produksi", "mes qc", "quality"],
      answer: "Cara input batch QC, pass/reject, dan tips akurasi ada di panduan MES Pelinting + QC.",
      hash: "mes-qc",
      label: "MES · Pelinting + QC",
    },
    {
      keywords: ["packing", "bungkus", "slop", "bal", "qr", "pita", "cukai", "label", "agregasi"],
      answer: "Panduan packing, hierarki QR (bungkus→slop→bal), dan pita cukai ada di MES Packing.",
      hash: "mes-packing",
      label: "MES · Packing + QR",
    },
    {
      keywords: ["inbound", "receive", "terima", "fg", "pending receipt", "draft inbound"],
      answer: "Cara scan receive bal dari produksi dijelaskan di panduan WMS Inbound FG.",
      hash: "wms-inbound",
      label: "WMS · Inbound FG",
    },
    {
      keywords: ["putaway", "rak", "lokasi", "penyimpanan", "suggested", "fg-a"],
      answer: "Langkah konfirmasi putaway (scan QR + kode lokasi) ada di panduan WMS Putaway.",
      hash: "wms-putaway",
      label: "WMS · Putaway",
    },
    {
      keywords: ["inquiry", "lacak", "trace", "traceability", "cari qr", "tracking"],
      answer: "Cara melacak asal-usul unit via QR ada di panduan WMS Inquiry.",
      hash: "wms-inquiry",
      label: "WMS · Inquiry QR",
    },
    {
      keywords: ["sales order", "so", "customer", "order", "pesanan", "delivery order", "do"],
      answer: "Cara buat/edit Sales Order dan info Delivery Order ada di panduan Outbound SO/DO.",
      hash: "outbound-so",
      label: "Outbound · SO / DO",
    },
    {
      keywords: ["pick", "picking", "ambil", "allocated", "reserv"],
      answer: "Panduan picking dan status DO PICKING ada di Outbound Pick & Load.",
      hash: "outbound-pick",
      label: "Outbound · Pick & Load",
    },
    {
      keywords: ["load", "loading", "muat", "kendaraan", "truck"],
      answer: "Informasi load scan dan DO LOADING ada di Outbound Pick & Load.",
      hash: "outbound-pick",
      label: "Outbound · Pick & Load",
    },
    {
      keywords: ["ship", "kirim", "pengiriman", "confirm ship", "shipped", "keluar gudang"],
      answer: "Cara confirm ship dan checklist sebelum kirim ada di panduan Confirm Ship.",
      hash: "outbound-ship",
      label: "Outbound · Confirm Ship",
    },
    {
      keywords: ["owner", "pemilik pabrik", "tenant owner", "dashboard owner", "onboarding owner"],
      answer: "Panduan lengkap owner: cabang, tim, tagihan, dan dashboard ada di bagian Owner Pabrik.",
      hash: "owner",
      label: "Owner Pabrik",
    },
    {
      keywords: ["tagihan", "billing", "tunggakan", "ditagihkan", "lunas", "ledger", "bayar platform", "invoice"],
      answer: "Cara tagihan platform dihitung, status Terbuka/Ditagihkan/Lunas, dan halaman /cabang/tagihan/ dijelaskan di FAQ Owner Pabrik.",
      hash: "owner",
      label: "Owner Pabrik · Tagihan",
    },
    {
      keywords: ["pekerja", "tim", "worker", "buat akun", "assign cabang", "penempatan", "tim pekerja"],
      answer: "Cara membuat pekerja, memilih role, dan assign cabang ada di FAQ Owner Pabrik (Tim Pekerja).",
      hash: "owner",
      label: "Owner Pabrik · Tim",
    },
    {
      keywords: ["switcher", "cabang aktif", "pindah pabrik", "ganti cabang", "multi cabang"],
      answer: "Gunakan dropdown switcher di topbar untuk mengubah cabang aktif. Detail ada di FAQ Umum & Login atau Owner Pabrik.",
      hash: "owner",
      label: "Owner Pabrik",
    },
    {
      keywords: ["cabang", "pabrik baru", "tambah pabrik", "branch", "multi pabrik", "owner cabang", "kode cabang"],
      answer: "Owner menambah cabang di menu Cabang Pabrik (/cabang/). Panduan lengkap di FAQ Owner Pabrik.",
      hash: "owner",
      label: "Owner Pabrik · Cabang",
    },
    {
      keywords: ["gudang fg", "gudang aktif", "semua gudang", "filter gudang", "isolasi gudang", "per gudang", "gudang asal", "stok gudang", "wh-", "lintas gudang"],
      answer: "Stok FG dikunci per gudang: SO memilih gudang asal, DO mengalokasikan dari gudang itu. Owner/admin default lihat semua gudang; operator gudang terkunci satu gudang aktif.",
      hash: "gudang-fg",
      label: "Gudang FG & isolasi stok",
    },
    {
      keywords: ["arsip", "soft delete", "hapus data", "audit log", "jejak audit", "log perubahan", "dihapus", "is_deleted", "crud log"],
      answer: "Tombol Arsip = soft delete (data tetap di DB). Log create/update/arsip ada di Django Admin → Audit logs. Portal Audit (/portal/audit/) untuk agregasi stok/QC.",
      hash: "data-arsip",
      label: "Arsip data & audit log",
    },
    {
      keywords: ["admin lokasi", "master lokasi", "zona", "quarantine", "warehouse master", "pengaturan modul", "master modul"],
      answer: "Kelola lokasi & gudang di Master Lokasi. Toggle modul cabang di Pengaturan modul (/master/modul/).",
      hash: "admin-lokasi",
      label: "Admin · Master Lokasi",
    },
    {
      keywords: ["audit", "auditor", "bea cukai", "compliance", "portal", "read only"],
      answer: "Portal Audit (/portal/audit/) = agregasi read-only stok & QC. Jejak CRUD (create/update/arsip) ada di Django Admin → Audit logs — lihat FAQ Arsip data.",
      hash: "portal-audit",
      label: "Portal Audit",
    },
    {
      keywords: ["status", "available", "received", "shipped", "quarantine", "state", "stok"],
      answer: "Referensi lengkap status stok (PENDING_RECEIPT → SHIPPED) ada di tabel Status Stok.",
      hash: "status",
      label: "Status Stok & QR",
    },
    {
      keywords: ["error", "gagal", "403", "tidak bisa", "masalah", "troubleshoot", "bantuan", "help", "faq"],
      answer: "Solusi masalah umum (akses ditolak, filter, data demo) ada di Troubleshooting.",
      hash: "troubleshoot",
      label: "Troubleshooting",
    },
  ];

  var QUICK_QUESTIONS = [
    "Cara receive inbound?",
    "Cara putaway?",
    "Cara buat Sales Order?",
    "Stok per gudang FG?",
    "Apa itu arsip data?",
    "Apa alur kerja lengkap?",
  ];

  var OWNER_QUICK_QUESTIONS = [
    "Cara tambah cabang?",
    "Lihat semua gudang?",
    "Cara buat pekerja?",
    "Tagihan platform bagaimana?",
    "Apa itu arsip data?",
  ];

  function getCsrfToken() {
    var input = root.querySelector("[name=csrfmiddlewaretoken]");
    if (input && input.value) return input.value;
    var match = document.cookie.match(/csrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : "";
  }

  function logQuestion(query, intent) {
    fetch(logUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCsrfToken(),
      },
      credentials: "same-origin",
      body: JSON.stringify({
        question: query,
        matched_intent: intent ? intent.hash : "",
        matched_label: intent ? intent.label : "",
        was_matched: !!intent,
      }),
    }).catch(function () {});
  }

  function faqUrl(hash) {
    return helpBase + (hash ? "#" + hash : "");
  }

  function escapeHtml(text) {
    return text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function addMessage(text, role, link) {
    var bubble = document.createElement("div");
    bubble.className = "chatbot-msg chatbot-msg-" + role;
    var html = "<p>" + escapeHtml(text) + "</p>";
    if (link) {
      html +=
        '<a class="chatbot-faq-link" href="' +
        escapeHtml(link.url) +
        '">Buka: ' +
        escapeHtml(link.label) +
        " →</a>";
    }
    bubble.innerHTML = html;
    messagesEl.appendChild(bubble);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function normalize(text) {
    return text
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/[^\w\s]/g, " ");
  }

  function matchIntent(query) {
    var text = normalize(query);
    if (!text.trim()) return null;

    var best = null;
    var bestScore = 0;

    INTENTS.forEach(function (intent) {
      var score = 0;
      intent.keywords.forEach(function (keyword) {
        var key = normalize(keyword);
        if (text.indexOf(key) !== -1) {
          score += key.indexOf(" ") !== -1 ? 3 : 1;
        }
      });
      if (score > bestScore) {
        bestScore = score;
        best = intent;
      }
    });

    return bestScore > 0 ? best : null;
  }

  function respond(query) {
    var intent = matchIntent(query);
    logQuestion(query, intent);
    if (intent) {
      addMessage(intent.answer, "bot", {
        url: faqUrl(intent.hash),
        label: intent.label,
      });
      return;
    }

    addMessage(
      "Maaf, saya belum menemukan topik yang cocok. Coba kata kunci: inbound, putaway, gudang FG, arsip, audit log, SO, ship, atau status stok.",
      "bot",
      { url: faqUrl("troubleshoot"), label: "Lihat Troubleshooting" }
    );
    addMessage("Atau buka halaman FAQ lengkap untuk mencari manual.", "bot", {
      url: faqUrl(""),
      label: "Pusat Bantuan & FAQ",
    });
  }

  function renderChips() {
    chipsEl.innerHTML = "";
    var role = root.dataset.userRole || "";
    var questions = role === "tenant_owner" ? OWNER_QUICK_QUESTIONS.concat(QUICK_QUESTIONS.slice(0, 2)) : QUICK_QUESTIONS;
    questions.forEach(function (q) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chatbot-chip";
      btn.textContent = q;
      btn.addEventListener("click", function () {
        addMessage(q, "user");
        respond(q);
      });
      chipsEl.appendChild(btn);
    });
  }

  function openPanel() {
    panel.hidden = false;
    toggle.setAttribute("aria-expanded", "true");
    input.focus();
  }

  function closePanel() {
    panel.hidden = true;
    toggle.setAttribute("aria-expanded", "false");
  }

  toggle.addEventListener("click", function () {
    if (root.classList.contains("chatbot-docked")) {
      undockChatbot();
      openPanel();
      return;
    }
    if (isPanelOpen()) closePanel();
    else openPanel();
  });

  if (closeBtn) {
    closeBtn.addEventListener("click", function (e) {
      e.preventDefault();
      e.stopPropagation();
      closePanel();
    });
  }

  if (minimizeBtn) {
    minimizeBtn.addEventListener("click", function (e) {
      e.preventDefault();
      e.stopPropagation();
      dockChatbot();
    });
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var text = input.value.trim();
    if (!text) return;
    addMessage(text, "user");
    input.value = "";
    respond(text);
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && isPanelOpen()) closePanel();
  });

  try {
    if (sessionStorage.getItem(STORAGE_KEY) === "1") {
      root.classList.add("chatbot-docked");
    }
  } catch (err) {}

  renderChips();
    addMessage(
      "Halo! Saya asisten bantuan Logisphere. Tanyakan inbound, putaway, gudang FG, arsip/audit log, SO, tagihan owner — saya arahkan ke FAQ yang tepat.",
      "bot"
    );
})();
