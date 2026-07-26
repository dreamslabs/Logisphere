# Status Implementasi — Logisphere

Catatan **sudah vs belum** untuk flow bisnis MES + WMS. Acuan: [FLOW.md](./FLOW.md), [OWNER.md](./OWNER.md).

**Terakhir diperbarui:** Juli 2026

---

## Ringkasan cepat

| Lapisan | Status |
|---------|--------|
| Platform & owner | ✅ Cabang, pekerja, billing, delegasi, arsip cabang |
| Toggle modul per cabang | ✅ Grup + sub-fitur + kebijakan gudang |
| MES FG | ✅ QC (+ issue RM), packing realistis, karantina |
| WMS FG | ✅ Inbound, putaway, inquiry, opname (koreksi status), inventori RM |
| Outbound | ✅ SO/DO, pick, load, ship, POD, retur, wave (scan) |
| Supply chain | ✅ PO, GRN, issue — autocomplete form + seed demo |
| Kebijakan | ✅ FIFO/FEFO, putaway enforce, variance RM + notifikasi |
| Keuangan | ✅ Ringkasan HPP/revenue (minimal) |
| API mobile | ✅ Receive, putaway, pick, load, confirm ship (JWT) |
| Scan lapangan | ✅ Kamera, PDA, scanner gun |

---

## Toggle modul (owner / admin cabang)

**Master Lokasi** (`/master/lokasi/`):

- Pengaturan modul — matikan grup atau sub-fitur (POD, retur, wave, opname, supply, dll.)
- Kebijakan gudang — FIFO, putaway, rasio packing, toleransi variance
- Enforcement toggle — `fifo_enforcement`, `fefo_enforcement`, `putaway_enforcement`, `mes_packing_realistic`

Toggle global server: `LS_MODULE_*` di `.env` (lihat `.env.example`).

---

## Supply chain

| Fitur | URL | Catatan |
|-------|-----|---------|
| Master bahan | `/supply/material/` | Autocomplete di form PO |
| PO / ASN | `/supply/po/` | Autocomplete supplier + bahan |
| Inbound RM | `/supply/inbound-rm/` | GRN, variance → karantina + notifikasi |
| Karantina RM | `/supply/inbound-rm/karantina/` | Release approval |
| Material issue | `/supply/issue/` | Autocomplete batch + lot RM |
| Seed demo | `seed_demo --force` | 5 bahan, 5 PO, GRN, 1 issue per cabang |

---

## API operasional (mobile / PDA)

| Endpoint | Body | Fitur toggle |
|----------|------|--------------|
| `POST /api/scan/receive/` | `qr_code` | `inbound_fg` |
| `POST /api/scan/putaway/` | `qr_code`, `location_code` | `wms_putaway` |
| `POST /api/scan/pick/` | `qr_code`, `do_id` | `outbound_pick` |
| `POST /api/scan/load/` | `qr_code`, `do_id` | `outbound_load` |
| `POST /api/scan/ship/` | `do_id` | `outbound_ship` |

Autentikasi: JWT (`/api/auth/token/`).

---

## Notifikasi operasional

- Variance inbound RM → auto-create + bell topbar (⚠)
- Stok FG rendah saat alokasi DO gagal
- Daftar: `/ops/notifications/`

---

## ❌ Belum / di luar scope

| Item | Catatan |
|------|---------|
| Offline sync PDA | Belum |
| Pembayaran tagihan di app | Manual |
| Laporan compliance mendalam | Portal audit = agregasi dasar |
| Keuangan lanjutan | Export, gross profit, overhead |
| Modul P2 PRD | Planning, analytics, SSO, CMMS, CAPA, devices |
| Automated tests | Belum ada suite |
| PostgreSQL produksi | Env siap; butuh `psycopg` + deploy |

---

## PostgreSQL

```env
DJANGO_DB_ENGINE=postgresql
DJANGO_DB_NAME=logisphere
DJANGO_DB_USER=logisphere
DJANGO_DB_PASSWORD=...
DJANGO_DB_HOST=localhost
DJANGO_DB_PORT=5432
```

---

*CRUD per role: [FIELD.md](./FIELD.md). Panduan owner: [OWNER.md](./OWNER.md).*
