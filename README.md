<p align="center">
  <img src="assets/logo-wordmark.svg" alt="Logisphere" width="320" />
</p>

# Logisphere

Platform **MES + WMS + Outbound** multi-tenant untuk pabrik — lacak produksi, stok gudang FG per cabang, pengiriman, dan jejak audit.

**Stack:** Django 5 · SQLite (dev) · Docker · Cloudflare (opsional)

---

## Fitur utama

- **MES** — QC batch, packing hierarki QR (bungkus → slop → bal), pita cukai
- **WMS** — inbound FG, putaway, inquiry traceability
- **Outbound** — Sales Order / Delivery Order, pick, load, ship
- **Multi-cabang** — isolasi data per tenant; owner kelola banyak cabang
- **Multi-gudang FG** — stok & outbound dikunci per gudang; owner lihat lintas gudang
- **Audit** — soft delete (arsip) + log CRUD di database
- **Supply chain** — procurement, inbound RM, material issue (modul opsional per cabang)
- **Bantuan** — FAQ `/help/` + chatbot kontekstual

---

## Mulai cepat

### Docker (disarankan)

```bash
git clone https://github.com/dreamslabs/Logisphere.git
cd Logisphere
cp backend/.env.example backend/.env
docker compose up --build
```

Buka **http://localhost:8000**

### Lokal (tanpa Docker)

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

**Password demo:** `Logisphere123!` · contoh owner: `owner1` · cabang: `o1-cab01` · operator gudang: `whoperatorowner1`

Detail akun dan URL modul: [backend/README.md](backend/README.md)

---

## Struktur repositori

| Path | Isi |
|------|-----|
| `backend/` | Aplikasi Django (MES, WMS, outbound, admin, API) |
| `docs/` | Prototipe UI statis & aset desain awal |
| `assets/` | Logo & gambar untuk README / GitHub |
| `PRD*.md` | Product requirement & arsitektur target |

---

## Dokumentasi teknis

Semua di folder `backend/`:

| Dokumen | Topik |
|---------|--------|
| [backend/README.md](backend/README.md) | Setup, kredensial, URL penting |
| [backend/FLOW.md](backend/FLOW.md) | Alur end-to-end & state machine |
| [backend/FIELD.md](backend/FIELD.md) | CRUD per role |
| [backend/AUDIT.md](backend/AUDIT.md) | Soft delete & audit log |
| [backend/OWNER.md](backend/OWNER.md) | Panduan owner pabrik |
| [backend/UI_GUIDELINES.md](backend/UI_GUIDELINES.md) | Pedoman UI |

---

## Logo & branding

| File | Penggunaan |
|------|------------|
| [assets/logo.svg](assets/logo.svg) | Ikon aplikasi (favicon) |
| [assets/logo-wordmark.svg](assets/logo-wordmark.svg) | Logo + teks untuk README |
| [assets/social-preview.svg](assets/social-preview.svg) | Banner GitHub (Social preview) |
| [backend/static/favicon.svg](backend/static/favicon.svg) | Favicon di UI Django |

**Mengatur tampilan di GitHub:**

1. **README** — otomatis setelah file `README.md` di root di-push.
2. **Social preview** (banner repo) — GitHub → **Settings** → **General** → **Social preview** → upload `assets/social-preview.svg` (atau export PNG 1280×640).
3. **Ikon repo** (bulat di sidebar) — GitHub tidak memakai file di repo; upload manual di **Settings** → **General** → **Repository details** → **Upload an image** (gunakan `assets/logo.svg` atau export PNG 512×512).

---

## Lisensi

Proprietary — dreamslabs / Logisphere. Hubungi maintainer untuk penggunaan di luar organisasi.
