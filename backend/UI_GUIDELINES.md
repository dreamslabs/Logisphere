# Pedoman UI — Logisphere

Catatan untuk developer agar **tidak ada duplikasi** kontrol navigasi.

## Aturan sidebar (ciutkan / lebarkan)

| Konteks | Satu-satunya kontrol | Lokasi |
|---------|----------------------|--------|
| **Desktop** (>980px) | `#topbar-sidebar-btn` | Topbar putih (di luar sidebar), sebelum judul halaman |
| **Mobile** (≤980px) | `#mobile-menu-toggle` | Mobile topbar (hamburger) |

**Jangan** menempatkan tombol burger di baris brand sidebar — logo tertekan.
**Jangan** menambahkan tombol collapse di sidebar **dan** topbar (duplikat).
- Tombol menu di mobile topbar **dan** bottom nav untuk fungsi yang sama
- Tombol chevron `‹` terpisah dari hamburger untuk aksi identik

## Profil user

| Konteks | Kontrol |
|---------|---------|
| Desktop topbar | `#profile-dropdown` (pojok kanan) |
| Sidebar footer | `#sidebar-profile-dropdown` |
| Mobile topbar | `#mobile-topbar-profile` → buka dropdown footer |

Keduanya (topbar + footer) boleh ada — konten sama, konteks berbeda. Mobile tidak punya topbar profil penuh.

## Scan QR

| Konteks | Kontrol |
|---------|---------|
| Field scan | Input + ikon kamera (satu set per field) |
| Scanner gun | Auto-fokus field; tidak perlu tombol submit duplikat |

## Modul navigasi

Satu entitas = satu menu di sidebar. Jangan duplikat URL yang sama di grup berbeda tanpa alasan.

## Sidebar flyout (sidebar ciut)

- Flyout submenu **tidak** auto-buka saat sidebar ciut — hanya saat user klik ikon grup.
- Tab **Master Data** (SKU, Customer, …) di konten utama; flyout tidak boleh menutupi saat navigasi harian.
- Klik di area konten menutup flyout.

## Checklist sebelum merge UI

- [ ] Tidak ada dua tombol untuk aksi sidebar di desktop
- [ ] Mobile: hanya satu pembuka menu sidebar
- [ ] Tidak ada ikon pagination (`‹`) yang terlihat di header (harus di footer list)
- [ ] Toggle modul tidak menduplikat form edit cabang tanpa label jelas

---

*Terakhir diperbarui: Juli 2026*
