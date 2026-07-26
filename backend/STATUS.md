# Status Implementasi — Logisphere

Catatan **sudah vs belum** untuk flow bisnis MES + WMS. Acuan teknis: [FLOW.md](./FLOW.md).

**Terakhir diperbarui:** Juli 2026

---

## Ringkasan cepat

| Lapisan | Status | Keterangan |
|---------|--------|------------|
| Platform & owner | ✅ Inti | Cabang, pekerja, billing, delegasi, **arsip cabang** (toggle) |
| Master data cabang | ✅ | SKU (+ HPP), customer, gudang, lokasi, supplier |
| Toggle modul & sub-fitur | ✅ | Master Lokasi → semua grup modul + kebijakan |
| MES (FG) | ✅ Inti | QC, packing realistis (toggle), issue RM di QC (toggle), karantina |
| WMS FG | ✅ Inti | Inbound, putaway, inquiry, opname, inventori RM, FIFO/putaway enforce (toggle) |
| Outbound FG | ✅ Inti | SO/DO, pick, load, ship, **POD, retur, wave** (toggle per cabang) |
| Hulu (RM / supply) | ✅ Modular | 4 Django apps, toggle per cabang |
| Keuangan | ✅ Minimal | Ringkasan HPP/revenue (toggle) |
| API mobile | ✅ Dasar | JWT + scan receive/pick/load |
| Scan lapangan | ✅ | Kamera, PDA, scanner gun |

---

## Toggle modul oleh owner

Di **Master Lokasi** (`/master/lokasi/`) owner/admin cabang dapat:

1. **Matikan grup modul** (MES, WMS, Outbound, Supply, Keuangan, Kebijakan, Owner tools).
2. **Matikan sub-fitur** satu per satu (POD, retur, wave, opname, FIFO enforce, packing realistis, dll.).
3. **Kebijakan tenant**: FIFO, putaway wajib, rasio bungkus/slop/bal, toleransi variance.

Default: **semua aktif** — cocok untuk pabrik dengan flow lengkap. Cabang dengan flow terbatas bisa mematikan yang tidak dipakai.

Toggle global server (`.env`): `LS_MODULE_PROCUREMENT`, `LS_MODULE_INBOUND_RM`, `LS_MODULE_LABEL_INBOUND`, `LS_MODULE_MATERIAL_ISSUE`.

---

## ✅ Fitur baru (Juli 2026)

| Fitur | URL | Toggle key |
|-------|-----|------------|
| Agregasi packing realistis | `/mes/packing/` | `mes_packing_realistic` + rasio di kebijakan |
| Issue RM di batch QC | `/mes/qc/` | `mes_rm_consumption` |
| Karantina FG | `/wms/quarantine/` | `mes_quarantine` |
| Enforce FIFO alokasi | otomatis di DO | `fifo_enforcement` + `fifo_policy` |
| Enforce putaway sebelum outbound | otomatis di DO | `putaway_enforcement` + `putaway_required` |
| Stock opname | `/wms/opname/` | `wms_stock_opname` |
| Inventori RM | `/wms/rm-inventory/` | `wms_rm_inventory_view` |
| POD | `/outbound/pod/` | `outbound_pod` |
| Retur / RMA | `/outbound/return/` | `outbound_return` |
| Wave picking | `/outbound/wave/` | `outbound_wave` |
| Ringkasan keuangan | `/finance/summary/` | `finance_summary` |
| Notifikasi ops | `/ops/notifications/` | `ops_notifications` |
| Arsip cabang | `/cabang/<id>/` | `owner_branch_archive` |
| API scan receive | `POST /api/scan/receive/` | `inbound_fg` |
| API scan pick/load | `POST /api/scan/pick/`, `/load/` | `outbound_pick`, `outbound_load` |

---

## ❌ Belum / sengaja di luar scope

| Item | Catatan |
|------|---------|
| Offline sync PDA | Belum |
| Pembayaran tagihan di sistem | Manual (luar sistem) |
| Laporan compliance mendalam | Agregasi dasar di portal audit |
| PostgreSQL | Siap via `DJANGO_DB_ENGINE=postgresql` + env DB |

---

## PostgreSQL produksi

Set di `.env`:

```env
DJANGO_DB_ENGINE=postgresql
DJANGO_DB_NAME=logisphere
DJANGO_DB_USER=logisphere
DJANGO_DB_PASSWORD=...
DJANGO_DB_HOST=localhost
DJANGO_DB_PORT=5432
```

Butuh paket `psycopg` di environment produksi.

---

*Detail CRUD per role: [FIELD.md](./FIELD.md). Alur bisnis: [FLOW.md](./FLOW.md).*
