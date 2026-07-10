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
