function navActive(page) {
  document.querySelectorAll(".nav-link[data-page]").forEach((el) => {
    if (el.dataset.page === page) el.classList.add("active");
  });
}

function fakeScan(inputId, listId, prefix) {
  const input = document.getElementById(inputId);
  const list = document.getElementById(listId);
  if (!input || !list) return;
  const code = input.value.trim() || `${prefix}-${Math.floor(Math.random() * 90000 + 10000)}`;
  const item = document.createElement("div");
  item.className = "item";
  item.innerHTML = `<code>${code}</code><span class="badge badge-ok">OK</span>`;
  list.prepend(item);
  input.value = "";
  input.focus();
}

(function injectDeveloperWatermark() {
  if (document.querySelector(".dev-watermark")) return;
  const a = document.createElement("a");
  a.className = "dev-watermark";
  a.href = "https://wa.me/6282116040700?text=Halo%20Gusti%2C%20saya%20tertarik%20dengan%20Logisphere";
  a.target = "_blank";
  a.rel = "noopener";
  a.title = "Hubungi Gusti Permana Putra via WhatsApp";
  a.innerHTML = "<span>Developed by</span><strong>Gusti Permana Putra</strong>";
  document.body.appendChild(a);
})();

(function setupMobileNav() {
  const app = document.querySelector(".app");
  const sidebar = document.querySelector(".sidebar");
  if (!app || !sidebar) return;

  document.querySelectorAll(".card-bd").forEach((bd) => {
    const table = bd.querySelector(":scope > table");
    if (table && !table.parentElement.classList.contains("table-wrap")) {
      const wrap = document.createElement("div");
      wrap.className = "table-wrap";
      table.replaceWith(wrap);
      wrap.appendChild(table);
    }
  });

  if (document.querySelector(".mobile-topbar")) return;

  const topbar = document.createElement("div");
  topbar.className = "mobile-topbar";
  topbar.innerHTML = `
    <button class="menu-toggle" type="button" aria-label="Buka menu" aria-expanded="false">
      <span></span>
    </button>
    <strong>Logisphere</strong>
    <span style="width:42px"></span>
  `;

  const backdrop = document.createElement("div");
  backdrop.className = "sidebar-backdrop";
  backdrop.setAttribute("aria-hidden", "true");

  app.insertBefore(topbar, app.firstChild);
  app.insertBefore(backdrop, sidebar);

  const toggle = topbar.querySelector(".menu-toggle");

  const setOpen = (open) => {
    sidebar.classList.toggle("is-open", open);
    backdrop.classList.toggle("is-open", open);
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
    document.body.style.overflow = open ? "hidden" : "";
  };

  toggle.addEventListener("click", () => {
    setOpen(!sidebar.classList.contains("is-open"));
  });

  backdrop.addEventListener("click", () => setOpen(false));

  sidebar.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => setOpen(false));
  });

  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") setOpen(false);
  });
})();
