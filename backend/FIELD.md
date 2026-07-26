# Panduan CRUD Operasional — Logisphere

Dokumen ini memetakan **semua entitas yang bisa dibuat/diubah** dari UI operasional (tanpa Django Admin), per role dan modul.

Terkait: [FLOW.md](./FLOW.md) (alur teknis), [OWNER.md](./OWNER.md) (owner), FAQ di `/help/`.

---

## 1. Ringkasan cepat

| Lapisan | Entitas yang bisa di-create | URL utama |
|---------|---------------------------|-----------|
| Platform | Pabrik, assign owner, billing | `/platform/pabrik/`, `/platform/billing/` |
| Owner | Cabang, pekerja | `/cabang/`, `/cabang/pekerja/` |
| Admin cabang | SKU, customer, gudang, lokasi | `/master/*` |
| Produksi | Batch QC, pita cukai, QR packing | `/mes/qc/`, `/mes/packing/` |
| Gudang | Receive bal, putaway | `/wms/inbound/`, `/wms/putaway/` |
| Outbound | SO, DO, pick, load, ship | `/outbound/*` |

**Django Admin** (`/admin/`) hanya untuk koreksi data IT — bukan jalur operator.

---

## 2. Platform (superadmin)

| Operasi | URL | Catatan |
|---------|-----|---------|
| Create tenant / pabrik | `/platform/pabrik/` → Tambah | Bisa sekalian assign owner |
| Edit tenant | `/platform/tenants/<id>/` | |
| Assign / hapus owner | Detail pabrik | |
| Atur tarif billing | `/platform/billing/` | Rp/batang |
| Tagihkan / lunas | `/platform/billing/` | Ubah status ledger |

Ledger tagihan **tidak** dibuat manual — dihitung otomatis dari QC pass per cabang × bulan.

---

## 3. Owner pabrik

| Operasi | URL |
|---------|-----|
| Tambah cabang | `/cabang/baru/` |
| Edit cabang, modul inbound | `/cabang/<id>/` |
| Buat pekerja | `/cabang/pekerja/` |
| Edit penempatan / nonaktifkan pekerja | `/cabang/pekerja/<id>/` |
| Lihat tagihan platform | `/cabang/tagihan/` (read-only) |

---

## 4. Master data (tenant admin / owner)

Navigasi tab: **SKU · Customer · Gudang · Lokasi**

| Entitas | Create | Edit | Delete | URL |
|---------|:------:|:----:|:------:|-----|
| Product SKU | ✅ | ✅ | ✅* | `/master/sku/` |
| Customer | ✅ | ✅ | ✅* | `/master/customer/` |
| Warehouse (gudang) | ✅ | ✅ | ✅* | `/master/gudang/` |
| Supplier (bahan baku) | ✅* | ✅* | ✅* | `/master/supplier/` |
| Location (rak) | ✅ | ✅ | ✅ | `/master/lokasi/` |
| Pengaturan modul inbound | — | ✅ | — | `/master/lokasi/` |

\* Tidak bisa dihapus jika sudah dipakai — nonaktifkan atau hubungi IT. Tenant admin kelola supplier hanya jika owner mengaktifkan delegasi di `/cabang/delegasi/`.

**Delegasi owner:** `/cabang/delegasi/` — owner sebagai supplier bahan baku + delegasi ke tenant admin per cabang.

**Urutan setup cabang baru:**
1. Gudang → 2. Lokasi → 3. SKU → 4. Customer → 5. Supplier (owner/eksternal) → 6. Pita cukai

---

## 5. MES — Produksi

### 5.1 Pelinting + QC (`/mes/qc/`)

| Operasi | Entitas |
|---------|---------|
| Create / edit / hapus | `ProductionBatch` |

### 5.2 Packing + QR (`/mes/packing/`)

| Operasi | Entitas | Keterangan |
|---------|---------|------------|
| Generate QR | `PackagingUnit` (bungkus, slop, bal) | Dari batch QC; bal → `PENDING_RECEIPT` |
| Tambah / edit / hapus pita | `RegulatoryLabel` | |
| Pasang pita ke bungkus | Link label ↔ bungkus | Status label → APPLIED |
| Auto inbound draft | `InboundFGDraft` | Saat generate QR |

---

## 6. WMS — Gudang

### 6.1 Inbound FG (`/wms/inbound/`)

| Operasi | Keterangan |
|---------|------------|
| Scan receive bal | `PENDING_RECEIPT` → `RECEIVED` |
| Update inbound draft | `received_bal` + status otomatis |
| Create putaway task | Otomatis setelah receive |

### 6.2 Putaway (`/wms/putaway/`)

| Operasi | Keterangan |
|---------|------------|
| Konfirmasi putaway | Scan QR + kode lokasi → `AVAILABLE` |
| Selesaikan task | Task → `DONE` |

### 6.3 Inquiry (`/wms/inquiry/`)

Read-only — lacak QR.

---

## 7. Outbound — Logistik

### 7.1 SO / DO (`/outbound/so/`)

| Entitas | CRUD |
|---------|------|
| `SalesOrder` | ✅ penuh |
| `DeliveryOrder` | ✅ penuh + alokasi bal otomatis |

Status DO saat create: Draft, Allocated, atau Picking. Alokasi stok `AVAILABLE` otomatis (kecuali Draft).

### 7.2 Pick (`/outbound/pick/`)

| Operasi | Keterangan |
|---------|------------|
| Scan pick | QR bal → `PICKED`; semua selesai → DO `LOADING` |

### 7.3 Load (`/outbound/load/`)

| Operasi | Keterangan |
|---------|------------|
| Scan load | QR bal → `LOADED` |

### 7.4 Confirm ship (`/outbound/ship/`)

| Operasi | Keterangan |
|---------|------------|
| Confirm ship | Semua bal harus `LOADED` → DO `SHIPPED`, unit `SHIPPED`, update `qty_shipped` SO |

---

## 8. Yang dibuat otomatis (bukan form manual)

| Entitas | Dipicu oleh |
|---------|-------------|
| `InboundFGDraft` | Generate QR packing |
| `PutawayTask` | Receive inbound |
| `DeliveryOrderLine` | Alokasi DO |
| `BillingLedger` | Agregasi QC per bulan |
| Hierarki QR | Generate packing |

---

## 9. Matriks UI vs Django Admin

| Kemampuan | UI operasional | Django Admin |
|-----------|:--------------:|:------------:|
| Master SKU / customer / gudang / lokasi | ✅ | ✅ |
| Batch QC | ✅ | ✅ |
| Pita cukai + generate QR | ✅ | ✅ |
| Inbound receive + putaway | ✅ | ✅ |
| SO + DO CRUD | ✅ | ✅ |
| Pick / load scan | ✅ | ✅ |
| Confirm ship + update SO | ✅ | ✅ |
| Supplier (bahan baku) | ✅* | ✅ |
| Koreksi edge case | ❌ | ✅ |

---

## 10. Akun demo & uji flow

Password: `Logisphere123!` · Cabang contoh: `o1-cab01`

| Langkah | User | URL | Aksi |
|---------|------|-----|------|
| 1 | `admin` | `/master/gudang/` | Pastikan gudang ada |
| 2 | `admin` | `/master/customer/` | Tambah customer jika perlu |
| 3 | `qc` | `/mes/qc/` | Input batch |
| 4 | `packing` | `/mes/packing/` | Generate QR + pita |
| 5 | `whoperatorowner1` | `/wms/inbound/` | Receive bal |
| 6 | `whoperatorowner1` | `/wms/putaway/` | Putaway |
| 7 | `logistics` | `/outbound/so/` | SO + DO |
| 8 | `logistics` | `/outbound/pick/` | Scan pick |
| 9 | `logistics` | `/outbound/load/` | Scan load |
| 10 | `logistics` | `/outbound/ship/` | Confirm ship |

---

## 11. File implementasi

| Area | Path |
|------|------|
| Views | `apps/operations/views.py` |
| Forms | `apps/operations/forms.py` |
| Packing | `apps/operations/packing_service.py` |
| Inbound | `apps/operations/inbound_service.py` |
| DO / pick / load | `apps/operations/delivery_orders.py` |
| URLs | `apps/operations/urls.py` |

---

*Terakhir diperbarui: Juli 2026 — sesuaikan dengan `FLOW.md` jika ada perubahan kode.*
