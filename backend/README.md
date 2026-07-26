# Logisphere — Backend Django

Aplikasi MES + WMS multi-tenant dengan Django 5, SQLite (sementara), dan Docker.

## Dokumentasi

| Dokumen | Isi |
| :--- | :--- |
| [FLOW.md](./FLOW.md) | Alur MES→WMS→Outbound, state machine, status implementasi |
| [STATUS.md](./STATUS.md) | **Sudah vs belum** — gap bisnis & roadmap |
| [UI_GUIDELINES.md](./UI_GUIDELINES.md) | Pedoman UI — hindari duplikasi kontrol |
| [FIELD.md](./FIELD.md) | Peta CRUD operasional per role (lapangan & admin) |
| [AUDIT.md](./AUDIT.md) | Audit log DB, soft delete, matriks CRUD per resource |
| [OWNER.md](./OWNER.md) | Panduan owner: cabang, tim, tagihan, onboarding |
| `/help/` → **Owner Pabrik** | FAQ interaktif + chatbot bantuan |

## Jalankan dengan Docker

```bash
# Pastikan Docker daemon berjalan
cd /home/chloride/Logisphere
cp backend/.env.example backend/.env   # jika belum ada
docker compose up --build
```

Buka: http://localhost:8000

## Jalankan lokal (tanpa Docker)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
mkdir -p data
python manage.py migrate
python manage.py seed_demo --force
python manage.py runserver 0.0.0.0:8000
```

## Kredensial login demo

**Password semua akun:** `Logisphere123!`

| Peran | Username | Halaman utama |
| :--- | :--- | :--- |
| Superadmin platform | `superadmin` | `/` (Dashboard Platform) |
| Owner pabrik | `owner1` … `owner5` | `/` · `/cabang/` (10 cabang per owner) |
| Tenant admin | `admin` | `/master/lokasi/` (cabang `o1-cab01`) |
| QC officer | `qc` | `/mes/qc/` |
| Packing operator | `packing` | `/mes/packing/` |
| Warehouse operator | `whoperatorowner1` | `/wms/inbound/` |
| Logistics | `logistics` | `/outbound/so/` |
| Auditor Bea Cukai | `auditor` | `/portal/audit/` |

**Kode cabang contoh:** `o1-cab01` … `o5-cab10`

## Platform & owner (URL penting)

| URL | Fungsi |
| :--- | :--- |
| `/` | Dashboard (owner / superadmin / staff sesuai role) |
| `/platform/pabrik/` | Superadmin: daftar & kelola tenant |
| `/platform/billing/` | Superadmin: tarif & tagihan platform |
| `/cabang/` | Owner: daftar cabang |
| `/cabang/baru/` | Owner: tambah cabang |
| `/cabang/pekerja/` | Owner: tim pekerja |
| `/cabang/tagihan/` | Owner: riwayat tagihan platform |
| `/help/#owner` | FAQ owner |
| `/master/sku/` | Admin: master SKU |
| `/master/customer/` | Admin: master customer |
| `/master/gudang/` | Admin: master gudang |
| `/master/lokasi/` | Admin: master lokasi rak |
| `/master/modul/` | Admin: **pengaturan modul & sub-fitur** per cabang |

## Fitur list (pagination & filter)

- **Pagination:** umumnya 5–10 data per halaman (daftar pabrik platform: 10/halaman)
- **Filter diterapkan dulu**, baru paginasi — parameter filter (`q`, `status`, dll.) **tidak hilang** saat pindah halaman
- Tombol **Reset** mengembalikan filter tanpa mengubah pagination logic

## Scan lapangan (kamera / PDA / scanner gun)

Halaman inbound, putaway, inquiry, pick, dan load mendukung:

- **Scanner gun (keyboard wedge):** field scan auto-fokus → scan → Enter mengirim form
- **Kamera / PDA:** ikon kamera di samping field → scan QR via kamera belakang
- Putaway: scan QR bal → scan lokasi → Enter

Detail: [STATUS.md](./STATUS.md) § Scan lapangan.

## Supply chain & API mobile

- Supply: `/supply/po/`, `/supply/inbound-rm/`, `/supply/issue/` — autocomplete form, seed demo termasuk PO/GRN/issue
- API JWT: `POST /api/scan/receive|putaway|pick|load|ship/` — lihat [STATUS.md](./STATUS.md)

## CRUD (status per modul)

| Modul | Create | Read | Update | Delete |
| :--- | :---: | :---: | :---: | :---: |
| MES QC (batch) | ✅ | ✅ + filter/pagination | ✅ | ✅ |
| MES Packing (QR + pita) | ✅ | ✅ + filter/pagination | ✅ label | ✅ label |
| Master SKU | ✅ | ✅ + filter/pagination | ✅ | ✅ |
| Master Customer | ✅ | ✅ + filter/pagination | ✅ | ✅ |
| Master Gudang | ✅ | ✅ + filter/pagination | ✅ | ✅ |
| Master Lokasi | ✅ | ✅ + filter/pagination | ✅ | ✅ |
| Outbound SO | ✅ | ✅ + filter/pagination | ✅ | ✅ |
| Delivery Order | ✅ + alokasi | ✅ + filter/pagination | ✅ | ✅ |
| Outbound Pick / Load | ✅ scan | ✅ | ✅ status | — |
| WMS Inbound | ✅ receive scan | ✅ + filter/pagination | ✅ draft auto | — |
| WMS Putaway | ✅ konfirmasi | ✅ + filter/pagination | — | — |
| Outbound Ship | — | ✅ | ✅ confirm ship | — |
| Portal Audit | — | ✅ + filter/pagination | — | — |
| Cabang (owner) | ✅ | ✅ + pagination | ✅ | — |
| Tim pekerja (owner) | ✅ | ✅ | ✅ penempatan | ✅ nonaktif |
| Bantuan & FAQ | — | ✅ panduan per modul | — | — |
| Supplier | ✅* | ✅ | ✅ | ✅ |

Detail per role: [FIELD.md](./FIELD.md). Koreksi edge case: **Django Admin** (`/admin/`).

## Modul Supply (microservice Django)

Empat app terpisah — owner bisa **nonaktifkan per cabang** (default: mati):

| Modul | App | URL |
| :--- | :--- | :--- |
| PO / permintaan bahan | `apps.procurement` | `/supply/po/`, `/supply/permintaan/` |
| Inbound RM + karantina | `apps.inbound_rm` | `/supply/inbound-rm/` |
| Inbound pita Bea Cukai | `apps.label_inbound` | `/supply/pita/` |
| Material issue | `apps.material_issue` | `/supply/issue/` |

Aktifkan di **Master Lokasi → Pengaturan modul** atau edit cabang owner. Matikan global via `.env` (`LS_MODULE_*`). Lihat [STATUS.md](./STATUS.md).

## Data demo (`seed_demo`)

```bash
python manage.py seed_demo --force
```

Membuat:

- **5 owner** × **10 cabang** = **50 tenant**
- **20 record** per modul/entitas per cabang, termasuk:
  - Master: SKU, gudang, lokasi, supplier, customer
  - MES: batch QC, pita cukai, hierarki QR (bal)
  - WMS: inbound FG, putaway, POD, retur, penyesuaian stok, notifikasi
  - Outbound: SO, DO
  - Supply: bahan baku, permintaan, PO, GRN/lot RM, material issue, inbound pita
- Ledger tagihan platform (beberapa periode)
- Pekerja demo di cabang pertama owner1 (`o1-cab01`)

## Keamanan (konfigurasi)

- Password hashing: **Argon2**
- Validasi password minimal 10 karakter
- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` dari environment (`.env`)
- CSRF protection, session HttpOnly, XSS / MIME sniffing headers
- Role-based access per halaman modul
- Auditor **tidak** melihat modul operasional finansial (portal read-only)

Untuk produksi: set `DJANGO_DEBUG=False`, aktifkan HTTPS flags, ganti `SECRET_KEY`, dan migrasi ke PostgreSQL.

## Autentikasi JWT (API)

```bash
curl -X POST http://localhost:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"owner1","password":"Logisphere123!"}'
```

Response: `access`, `refresh`, `role`, `tenants` (daftar cabang yang boleh diakses).

| Endpoint | Method | Keterangan |
| :--- | :--- | :--- |
| `/api/auth/token/` | POST | Login → JWT access + refresh |
| `/api/auth/token/refresh/` | POST | Perbarui access token |
| `/api/auth/me/` | GET | Profil user + cabang (`Authorization: Bearer <token>`) |

Web UI memakai session login di `/login/`. Switcher cabang aktif memakai session browser.

## Billing & pekerja

- **Tarif platform:** Rp **75/batang** (lolos QC) — diatur superadmin di `/platform/billing/`
- **Status tagihan per bulan:** `Terbuka` → `Ditagihkan` → `Lunas`
- **Superadmin** tagihkan & tandai lunas di `/platform/billing/`
- **Owner** lihat riwayat & tunggakan per cabang di `/cabang/tagihan/`
- **Owner** buat pekerja per divisi di `/cabang/pekerja/` — penempatan per cabang, terisolasi antar owner
- Pekerja hanya akses cabang yang di-assign via `TenantMembership`
