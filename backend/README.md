# Logisphere — Backend Django

Aplikasi MES + WMS multi-tenant dengan Django 5, SQLite (sementara), dan Docker.

**Dokumentasi alur aplikasi:** [FLOW.md](./FLOW.md) — peran, state machine, alur MES→WMS→Outbound→Audit, dan status implementasi per modul.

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
| Superadmin platform | `superadmin` | `/platform/` (kelola pabrik & owner) |
| Owner (2 pabrik) | `owner` | `/cabang/` · switcher topbar |
| Owner pabrik 2 | `owner2` | `/` (PT Kretek Nusantara) |
| Tenant admin | `admin` | `/master/lokasi/` |
| QC officer | `qc` | `/mes/qc/` |
| Packing operator | `packing` | `/mes/packing/` |
| Warehouse | `warehouse` | `/wms/inbound/` |
| Logistics | `logistics` | `/outbound/so/` |
| Auditor Bea Cukai | `auditor` | `/portal/audit/` |

## Fitur list (pagination & filter)

- **Pagination:** 5 data per halaman (seed 10 record → 2 halaman)
- **Filter diterapkan dulu**, baru paginasi — parameter filter (`q`, `status`, dll.) **tidak hilang** saat pindah halaman
- Tombol **Reset** mengembalikan filter tanpa mengubah pagination logic

## CRUD (status per modul)

| Modul | Create | Read | Update | Delete |
| :--- | :---: | :---: | :---: | :---: |
| MES QC (batch) | ✅ | ✅ + filter/pagination | ✅ | ✅ |
| Master Lokasi | ✅ | ✅ + filter/pagination | ✅ | ✅ |
| Outbound SO | ✅ | ✅ + filter/pagination | ✅ | ✅ |
| WMS Inbound | ✅ receive scan | ✅ + filter/pagination | — | — |
| WMS Putaway | ✅ konfirmasi | ✅ + filter/pagination | — | — |
| Outbound Ship | — | ✅ | ✅ confirm ship | — |
| MES Packing | — | ✅ + filter/pagination | — | — |
| Portal Audit | — | ✅ + filter/pagination | — | — |
| Bantuan & FAQ | — | ✅ panduan per modul | — | — |
| Chatbot Bantuan | — | ✅ arahkan ke FAQ | — | — |
| Log pertanyaan chatbot | ✅ | — | — | — (lihat Django Admin) |
| Delivery Order | — | ✅ list | — | — (belum form CRUD) |
| Packaging QR / Label | — | ✅ | — | — (belum form CRUD) |

Untuk CRUD penuh semua entitas, gunakan **Django Admin** (`/admin/`) sebagai superadmin.


Perintah `seed_demo` membuat **10 record** untuk:
- SKU, lokasi, supplier, customer, pita cukai (Seri 1–10)
- batch produksi, unit kemasan QR, inbound draft, putaway task
- sales order & delivery order

Tenant demo: **PT Mitra Kretek Sejahtera**

## Keamanan (konfigurasi)

- Password hashing: **Argon2**
- Validasi password minimal 10 karakter
- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` dari environment (`.env`)
- CSRF protection, session HttpOnly, XSS / MIME sniffing headers
- Role-based access per halaman modul
- Auditor **tidak** melihat modul operasional finansial (portal read-only)

Untuk produksi: set `DJANGO_DEBUG=False`, aktifkan HTTPS flags, ganti `SECRET_KEY`, dan migrasi ke PostgreSQL.

## Autentikasi JWT (API)

Login JWT untuk owner, pekerja, dan superadmin:

```bash
curl -X POST http://localhost:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"owner","password":"Logisphere123!"}'
```

Response: `access`, `refresh`, `role`, `tenants` (daftar cabang yang boleh diakses).

| Endpoint | Method | Keterangan |
| :--- | :--- | :--- |
| `/api/auth/token/` | POST | Login → JWT access + refresh |
| `/api/auth/token/refresh/` | POST | Perbarui access token |
| `/api/auth/me/` | GET | Profil user + cabang (`Authorization: Bearer <token>`) |

Web UI tetap memakai session login di `/login/`.

## Billing & pekerja

- **Tarif platform:** Rp **75/batang** (lolos QC) — diatur superadmin di `/platform/billing/`
- **Status tagihan per bulan:** `Terbuka` → `Ditagihkan` → `Lunas`
- **Superadmin** tagihkan & tandai lunas di `/platform/billing/`
- **Owner** lihat riwayat & tunggakan per cabang di `/cabang/tagihan/`
- **Owner** buat pekerja per divisi di `/cabang/pekerja/` — penempatan per cabang, terisolasi antar owner
- Pekerja hanya akses cabang yang di-assign via `TenantMembership`
