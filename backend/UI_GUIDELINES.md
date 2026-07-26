# Pedoman UI — Logisphere

Catatan untuk developer agar **tidak ada duplikasi** kontrol navigasi dan pola halaman konsisten.

## Pola halaman operasional

| Pola | Kapan dipakai | Contoh |
|------|---------------|--------|
| **Daftar + modal** | Master data CRUD | SKU, Customer, Gudang, Lokasi, QC |
| **Tab URL** (`?tab=`) | Dua alur besar satu modul | Outbound SO/DO, MES Packing |
| **Wizard / satu form** | Alur berurutan | Inbound RM receive |
| **Formset kartu** | Baris dinamis supply | PO, permintaan, material issue |
| **Scan lapangan** | Input QR di gudang | Pick, load, inbound FG |

### Modal form (`includes/crud_form_modal.html`)

- Daftar full-width; tombol **+ Tambah** di header kartu.
- Form create/edit di modal; `data-form-modal-auto-open` saat edit atau error validasi.
- JS: `static/js/form-modal.js`.

### Tab (`?tab=` + class `.tabs`)

- Satu tab aktif per URL; tidak duplikat form di satu layar.
- Redirect setelah POST harus mempertahankan tab (`_redirect_tab` di views).

### Formset (`includes/formset_lines.html`)

- Baris dalam kartu dengan label **Baris N** dan toggle hapus.
- Field via `includes/form_field.html` (label + help text + error).

## Aturan sidebar (ciutkan / lebarkan)

| Konteks | Satu-satunya kontrol | Lokasi |
|---------|----------------------|--------|
| **Desktop** (>980px) | `#topbar-sidebar-btn` | Topbar putih (di luar sidebar), sebelum judul halaman |
| **Mobile** (≤980px) | `#mobile-menu-toggle` | Mobile topbar (hamburger) |

**Jangan** menempatkan tombol burger di baris brand sidebar — logo tertekan.
**Jangan** menambahkan tombol collapse di sidebar **dan** topbar (duplikat).

## Profil user

| Konteks | Kontrol |
|---------|---------|
| Desktop topbar | `#profile-dropdown` (pojok kanan) |
| Sidebar footer | `#sidebar-profile-dropdown` |
| Mobile topbar | `#mobile-topbar-profile` → buka dropdown footer |

## Scan QR

| Konteks | Kontrol |
|---------|---------|
| Field scan | Input + ikon kamera (satu set per field) |
| Scanner gun | Auto-fokus field; tidak perlu tombol submit duplikat |

## Modul navigasi

Satu entitas = satu menu di sidebar. Pengaturan modul cabang: **`/master/modul/`** (bukan di Master Lokasi).

## Sidebar flyout (sidebar ciut)

- Flyout submenu **tidak** auto-buka saat sidebar ciut — hanya saat user klik ikon grup.
- Tab **Master Data** (SKU, Customer, …) di konten utama.
- Klik di area konten menutup flyout.

## Checklist sebelum merge UI

- [ ] Tidak ada dua tombol untuk aksi sidebar di desktop
- [ ] Mobile: hanya satu pembuka menu sidebar
- [ ] Tidak ada ikon pagination (`‹`) di header (harus di footer list)
- [ ] Master data: daftar + modal, bukan grid form+list
- [ ] Halaman kompleks: tab atau wizard, bukan 4 kartu sejajar
- [ ] Empty state dengan petunjuk langkah berikutnya

---

*Terakhir diperbarui: Juli 2026*
