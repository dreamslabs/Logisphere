# PRD IMPLEMENTASI DJANGO — LOGISPHERE PLATFORM
**Nama Proyek:** Logisphere  
**Stack target:** Django 5.x + Django REST Framework + PostgreSQL  
**Versi Dokumen:** 1.0  
**Status:** Draft arsitektur modular (reusable / partial install)  
**Acuan bisnis:** PRD.md + PRD2.md  

---

## 1. TUJUAN DOKUMEN

Dokumen ini mendefinisikan **cara membangun Logisphere di Django** agar:

1. Bisa dipakai penuh sebagai rantai **hulu→hilir** pabrik plus modul yang **sering dibutuhkan** (planning, devices, offline, analytics, SSO, multi-site, dll.).
2. Bisa dipakai **sebagian (partial)** di project lain — misalnya **hanya RBAC**, hanya **procurement+inbound**, hanya **finance**, dll.
3. Satu codebase / paket internal bisa di-install ulang tanpa copy-paste logika.

**Prinsip utama:** setiap kemampuan adalah **Django app (modul)** dengan **batas dependensi jelas**. Modul hilir boleh bergantung ke modul hulu; modul hulu **tidak** boleh bergantung ke modul hilir.

---

## 2. VISI ARSITEKTUR: PLATFORM, BUKAN MONOLIT KAKU

```
┌─────────────────────────────────────────────────────────────┐
│                    PROJECT KONSUMEN                          │
│         (Logisphere full / Project X / Project Y)            │
└───────────────────────────┬─────────────────────────────────┘
                            │ pip install / path apps
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                 LOGISPHERE DJANGO PACKAGES                   │
│                                                              │
│  [ls_rbac]  [ls_tenants]  [ls_catalog]  [ls_partners]        │
│  [ls_inventory]  [ls_bom]  [ls_procurement]  [ls_quality]    │
│  [ls_mes]  [ls_inbound]  [ls_wms]  [ls_outbound]  [ls_returns]│
│  [ls_finance]  [ls_documents]  [ls_notify]  [ls_integrations]│
│  [ls_compliance]  [ls_audit]  [ls_common]                    │
└─────────────────────────────────────────────────────────────┘
```

* **Full product:** aktifkan hampir semua app (operasional + finance + pelengkap hulu–hilir).  
* **Partial product:** aktifkan subset di `INSTALLED_APPS` + URL + settings flags.  
* **Project lain:** bisa hanya `ls_rbac`, atau `ls_procurement`+`ls_inbound`, dll.

---

## 3. PERUNTUKAN PABRIK: DARI BAHAN BAKU SAMPAI PRODUK JADI

Bagian ini menjelaskan **untuk apa** platform dipakai di pabrik: melacak transformasi material dari **bahan baku (RM)** hingga **barang jadi (FG / product)** yang siap kirim — termasuk label regulasi (pita cukai), QC, packing QR, gudang, dan distribusi.

### 3.1 Tujuan operasional pabrik

1. **Stok bahan baku akurat** — lot, qty, lokasi, siap di-issue ke lini.  
2. **Label regulasi terkendali** — penerimaan, issue ke packing, pemakaian per bungkus.  
3. **Hasil produksi terukur** — lolos QC vs reject; upah borongan berbasis data layak.  
4. **Produk jadi terlacak** — setiap tingkat kemasan punya QR + relasi parent–child.  
5. **Gudang & kirim anti-bocor** — hanya `AVAILABLE` yang boleh outbound; scan manifes wajib.  
6. **Keuangan management** — HPP, nilai stok, revenue, gross profit (internal; bukan untuk auditor eksternal).  
7. **Audit regulator siap** — volume & jejak **tanpa** buka data finansial.

### 3.2 Rantai nilai pabrik (end-to-end)

```
[Supplier / Bea Cukai]
        │
        ├─► Bahan baku (tembakau, cengkeh, kertas, dll.)
        └─► Label regulasi (pita cukai / stamp)
        │
        ▼
┌─────────────────────── INBOUND RM & LABEL ───────────────────────┐
│  PO/ASN → GRN → (variance?) → Putaway zona RM / vault label      │
│  Status: AVAILABLE (siap dipakai produksi)                       │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────── PRODUKSI (MES) ───────────────────────────┐
│  1. Material Issue: kurangi stok RM ke batch/shift               │
│  2. Pelinting / assembly → hasil kotor                           │
│  3. QC: LOLOS vs REJECT (reject tidak packing)                   │
│  4. Packing: bungkus (12/16/20) + pasang pita cukai + QR         │
│  5. Agregasi QR: 10 bungkus → 1 slop → 20 slop → 1 bal           │
│  Output: unit FG tingkat tertinggi (Bal) = PRODUCT jadi          │
└───────────────────────────────┬─────────────────────────────────┘
                                │ event mes.bal_created
                                ▼
┌─────────────────────── INBOUND FG ───────────────────────────────┐
│  Draft GRN dari produksi → scan receive Bal → RECEIVED           │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────── WMS FG ───────────────────────────────────┐
│  Putaway rack/bin → AVAILABLE  (= product siap jual/kirim)       │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────── OUTBOUND ─────────────────────────────────┐
│  SO → DO → reserve QR → pick → load scan → SHIPPED → customer    │
└─────────────────────────────────────────────────────────────────┘
```

### 3.3 Objek material di pabrik

| Objek | Contoh SKT | Abstraksi sistem | Modul utama |
| :--- | :--- | :--- | :--- |
| **Bahan baku (RM)** | Tembakau, cengkeh, lem, kertas | `RawMaterial` / lot + qty + UOM | inbound → inventory → (issue) mes |
| **Label regulasi** | Pita cukai | `RegulatoryLabel` (serial/range) | inbound → inventory → mes packing |
| **WIP / hasil lini** | Batang hasil pelinting | `ProductionBatch` / shift log | mes |
| **Semi-FG kemasan** | Bungkus, slop | `PackagingUnit` level menengah | mes |
| **Produk jadi (FG)** | Bal siap gudang | `PackagingUnit` level tertinggi | mes → inbound → wms |
| **Product (SKU jual)** | SKT-12 / SKT-16 / SKT-20 | `ProductSKU` + packaging profile | catalog |

**Definisi “jadi product” di Logisphere:**  
Unit FG pada tingkat kemasan tertinggi (default: **Bal**) yang sudah **receive + putaway** dan berstatus **`AVAILABLE`** di zona FG — barulah boleh dialokasi ke SO/DO sebagai produk siap kirim.

### 3.4 Tahapan → modul Django

| Tahap pabrik | Aktivitas | App |
| :--- | :--- | :--- |
| A. Master data | SKU, lokasi, hirarki kemasan | `ls_catalog` |
| A2. Mitra & harga jual | Supplier, customer, carrier, price list | `ls_partners` |
| A3. Resep konsumsi | BOM per SKU | `ls_bom` |
| B0. Pengadaan | PO, approval, harga beli | `ls_procurement` |
| B. Datang bahan baku | ASN/GRN RM, lot, variance | `ls_inbound` |
| B1. QC incoming | Inspeksi lot → hold/release | `ls_quality` |
| C. Datang pita cukai | GRN label, opname ketat | `ls_inbound` (+ quality jika perlu) |
| D. Simpan RM / label | Putaway zona RM / vault | `ls_wms` |
| E. Pakai ke lini | Material issue (vs BOM) | `ls_mes` + `ls_inventory` + `ls_bom` |
| F. Produksi & QC | Pelinting, lolos/reject | `ls_mes` |
| G. Packing → product unit | Pita + QR + agregasi | `ls_mes` |
| H. Serah terima gudang | Inbound FG + scan Bal | `ls_inbound` |
| I. Product di rak | Putaway FG → AVAILABLE | `ls_wms` |
| J. Jual / kirim | SO/DO, pick, load, ship | `ls_outbound` |
| J2. Dokumen & alert | Cetak SJ/label; notifikasi exception | `ls_documents` + `ls_notify` |
| J3. Retur / recall | RMA, tarik lot/QR | `ls_returns` |
| K. Cost & profit | HPP, COGS, revenue, margin | `ls_finance` |
| L. Audit regulator | Volume, stamp, stok (tanpa uang) | `ls_compliance` |
| M. Integrasi luar | Webhook / export akuntansi | `ls_integrations` |

### 3.5 Status singkat sepanjang perjalanan ke product

```
RM:     ORDERED → RECEIVED → AVAILABLE → ISSUED_TO_PRODUCTION
Label:  RECEIVED → AVAILABLE → ISSUED_TO_PACKING → APPLIED
FG QR:  IN_PRODUCTION → PENDING_RECEIPT → RECEIVED → AVAILABLE
                                                      → RESERVED → PICKED → LOADED → SHIPPED
```

### 3.6 Config tenant pabrik (contoh SKT)

```python
LOGISPHERE_FACTORY = {
    "industry_profile": "SKT",  # atau "FMCG", "PHARMA", ...
    "packaging_hierarchy": [
        {"level": "BUNGKUS", "child_qty": None, "stem_qty_options": [12, 16, 20]},
        {"level": "SLOP", "child_level": "BUNGKUS", "child_qty": 10},
        {"level": "BAL", "child_level": "SLOP", "child_qty": 20},  # = finished product unit
    ],
    "finished_goods_level": "BAL",
    "regulatory_label_required_at": "BUNGKUS",
    "rm_issue_required_before_qc": True,
    "putaway_required_for_available": True,
}
```

Profile industri lain hanya mengganti hierarchy + flag — **bukan** fork codebase.

### 3.7 Partial untuk pabrik (bukan full)

| Kebutuhan pabrik | Modul minimal |
| :--- | :--- |
| Hanya catat bahan baku masuk | catalog + inventory + **inbound** (+ wms jika perlu lokasi) |
| Hanya produksi + QR (belum gudang penuh) | + **mes** |
| Produksi sampai product di rak | + inbound FG + **wms** |
| Sampai kirim ke distributor | + **outbound** |
| Siap diaudit Bea Cukai | + **compliance** |
| HPP + profit management | + **finance** (jangan beri akses ke auditor) |
| Target harian / usulan beli | + **planning** (+ bom, procurement) |
| Printer QR + scan luring | + **devices** + **offline** |
| KPI pimpinan | + **analytics** |
| Multi-lokasi | + **sites** |

---


## 4. MANAJEMEN KEUANGAN: COST, HPP, PROFIT

Modul **`ls_finance`** menyediakan **manajemen biaya & profit untuk internal management** — bukan portal Bea Cukai. Data harga, HPP, upah, dan margin **wajib dilindungi RBAC** dan **tidak pernah** diekspos ke `ls_compliance`.

### 4.1 Tujuan

1. Menghitung **biaya bahan baku** per lot/GRN dan saat di-issue ke produksi.  
2. Menghitung **biaya label regulasi** (pita cukai) yang terpasang.  
3. Menghitung **biaya tenaga kerja** (borongan) dari qty lolos QC.  
4. Mengalokasikan **overhead** (opsional, per batch/SKU/periode).  
5. Menurunkan **HPP / cost per unit product** (per batang, bungkus, slop, bal, atau per SKU).  
6. Mencatat **harga jual** & **pendapatan** saat SO/ship.  
7. Menampilkan **gross profit, margin %, kontribusi per SKU/periode** untuk manajemen.  
8. Menilai **nilai stok** (inventory valuation) RM & FG.

### 4.2 Prinsip pemisahan (wajib)

| Lapisan | Boleh lihat cost/profit? |
| :--- | :---: |
| Owner / Finance / Tenant Admin (role berizin) | Ya |
| Operasional gudang/produksi | Default **tidak** (kecuali permission khusus) |
| Compliance Auditor (`ls_compliance`) | **Tidak pernah** |
| API `/api/v1/compliance/*` | **Tidak ada field harga/HPP/upah** |

### 4.3 Komponen biaya (cost breakdown)

```
HPP unit product ≈
    Biaya RM terpakai (FIFO/FEFO lot cost)
  + Biaya label regulasi terpasang
  + Biaya packing material (jika dicatat)
  + Biaya tenaga kerja (tarif borongan × qty lolos)
  + Overhead alokasi (opsional)
  + Biaya reject terserap (opsional policy)
```

| Komponen | Sumber data | Kapan tercatat |
| :--- | :--- | :--- |
| **RM cost** | Harga beli di GRN / lot (`unit_cost`) | Inbound RM; mengalir saat material issue |
| **Label cost** | Harga per lembar/seri pita | Inbound label; mengalir saat APPLIED ke bungkus |
| **Labor cost** | Tarif borongan × qty lolos QC | Posting QC / tutup shift |
| **Packaging material** | SKU bahan kemasan (opsional) | Issue ke packing |
| **Overhead** | Rate bulanan / per batch | Job alokasi periode |
| **COGS** | HPP × qty shipped | Saat `outbound.shipped` |
| **Revenue** | Harga jual line SO/DO | Saat confirm ship (atau invoice MVP) |
| **Gross profit** | Revenue − COGS | Laporan management |

### 4.4 Entitas inti `ls_finance` (usulan)

```text
MoneyAmount          # decimal + currency (IDR default)
CostElement          # RM, LABEL, LABOR, OVERHEAD, OTHER
LotCostLayer         # lot_id, unit_cost, qty_remaining (untuk FIFO costing)
LaborRate            # role/SKU/tenant, rate_per_unit, effective_date
SkuPrice             # sku_id, sell_price, cost_standard (opsional), valid_from
CostRollup           # batch_id / packaging_qr / sku + period → total & per-unit
CogsEntry            # do_id, qr/sku, qty, unit_cogs, amount
RevenueEntry         # do_id, sku, qty, unit_price, amount
ProfitSnapshot       # period, sku, revenue, cogs, gross_profit, margin_pct
InventoryValuation   # as_of_date, sku/lot, qty, unit_cost, total_value
```

* Costing memakai **layer biaya lot** (bukan hanya harga standar), agar HPP mengikuti pembelian aktual.  
* Harga standar (`cost_standard`) boleh dipakai untuk simulasi / budget, terpisah dari actual.

### 4.5 Alur biaya mengikuti pabrik

```
GRN RM (unit_cost) ──► LotCostLayer
         │
         ▼ material issue
   Cost ke ProductionBatch (RM consumed)
         │
GRN Label (unit_cost) ──► saat APPLIED ──► Cost ke Bungkus/Batch
         │
QC lolos × LaborRate ──► Labor cost ke Batch
         │
         ▼ packing + agregasi
   CostRollup ke Slop / Bal (product unit)
         │
         ▼ putaway AVAILABLE
   InventoryValuation FG (nilai stok product)
         │
         ▼ SHIPPED
   COGS + Revenue ──► Gross Profit / Margin
```

### 4.6 Laporan management (MVP)

| Laporan | Isi |
| :--- | :--- |
| **HPP per SKU / per Bal** | Breakdown RM + label + labor + overhead |
| **Nilai stok** | RM AVAILABLE + FG AVAILABLE (qty × cost) |
| **COGS periode** | Total harga pokok dari barang shipped |
| **Revenue periode** | Total penjualan (dari harga SO/DO) |
| **Gross profit & margin** | Per SKU, per customer (opsional), per bulan |
| **Labor cost vs output** | Biaya borongan vs batang lolos |
| **Simulasi harga** | What-if: ubah sell_price → margin (tanpa ubah actual) |

### 4.7 Partial use keuangan

| Kebutuhan | Modul minimal |
| :--- | :--- |
| Hanya harga beli & nilai stok RM | catalog + inventory + inbound + **finance** |
| HPP produksi | + mes (+ labor rates) |
| Profit penjualan | + outbound (harga jual + ship) |
| Finance saja di project lain | finance + catalog ringan (tanpa MES) — cost manual/import |

### 4.8 Permission keuangan (contoh)

```text
finance.cost.read
finance.cost.write
finance.price.write
finance.labor_rate.write
finance.report.profit
finance.report.valuation
finance.overhead.run
```

Role contoh: `finance_manager`, `owner`.  
Role `auditor` **tidak** mendapat permission di atas.

### 4.9 Non-goals keuangan (fase MVP)

* Buku besar (GL) lengkap, neraca, arus kas formal.  
* e-Faktur / pajak otomatis / CEISA.  
* Payroll lengkap (cukup **input tarif borongan × qty** sebagai cost element).  
* Multi-currency kompleks (MVP: 1 currency per tenant).

Integrasi ke software akuntansi eksternal boleh lewat export `CogsEntry` / `RevenueEntry` (fase lanjut).

---


## 5. MODUL PELENGKAP HULU–HILIR (YANG SEBELUMNYA BELUM)

Bagian ini menutup celah rantai **hulu → hilir** di luar operasional inti + finance: pembelian, BOM, QC incoming, master mitra/harga jual, dokumen, notifikasi, retur/recall, dan integrasi eksternal.

### 5.1 Peta celah → modul baru

| Kebutuhan hulu–hilir | App baru | Catatan |
| :--- | :--- | :--- |
| Pembelian ke supplier | **`ls_procurement`** | PO, approval, harga beli; ASN/GRN tetap di `ls_inbound` |
| Resep / standar konsumsi RM | **`ls_bom`** | BOM per SKU; issue MES mengacu standar |
| QC bahan baku masuk | **`ls_quality`** | Incoming QC, NCR, hold/release lot |
| Master supplier/customer/carrier + price list jual | **`ls_partners`** | Mitra dagang; sell price list (finance pakai untuk revenue) |
| Cetak SJ, label, BA, PDF | **`ls_documents`** | Template & render dokumen |
| Alert operasional | **`ls_notify`** | Variance, stok menipis, scan mismatch |
| Retur & recall | **`ls_returns`** | RMA, terima balik, recall by lot/QR |
| Sambung sistem luar | **`ls_integrations`** | Webhook, export akuntansi/ekspedisi |

*Perencanaan MRP / capacity planning* tetap **non-goal** (fase jauh).

### 5.2 `ls_procurement` — pembelian (hulu)

**Tujuan:** mengadakan bahan baku & label sebelum barang fisik masuk gudang.

**Fitur MVP:**
* Master syarat beli (lewat `ls_partners` / supplier).
* **Purchase Request** (opsional) → **Purchase Order** (SKU/RM, qty, harga, ETA).
* Approval PO (RBAC).
* Kirim expected ke inbound sebagai **ASN** / referensi PO.
* Tutup PO: partial receive, over/under, cancel sisa.
* Riwayat harga beli (untuk `ls_finance` lot cost).

**Bukan tanggung jawab procurement:** scan GRN fisik (itu `ls_inbound`).

**Event:** `procurement.po_approved` → inbound boleh buat ASN; `inbound.grn_posted` → update qty received di PO.

### 5.3 `ls_bom` — bill of materials / resep

**Tujuan:** standar “untuk 1 unit product / 1 batch, butuh RM apa saja”.

**Fitur MVP:**
* BOM per `ProductSKU` (atau per variant batang 12/16/20).
* Komponen: RM SKU, qty standar, scrap % opsional.
* Versi BOM (`effective_from` / `effective_to`).
* MES material issue: bandingkan actual vs standar (variance konsumsi).
* Finance: pakai qty BOM × lot cost untuk estimasi HPP (selain actual issue).

**Partial:** pabrik tanpa BOM tetap boleh issue ad-hoc di MES (flag `bom_required=False`).

### 5.4 `ls_quality` — QC incoming & mutu lot

**Tujuan:** mutu **sebelum** stok RM/label jadi `AVAILABLE` penuh.

**Fitur MVP:**
* Incoming inspection terhadap GRN / lot.
* Hasil: `PASS` / `FAIL` / `CONDITIONAL`.
* Otomatis / manual set `QUARANTINE` → `AVAILABLE` atau `REJECTED/SCRAPPED`.
* **NCR** (non-conformance): temuan, disposisi, foto/catatan.
* Sampling plan sederhana (opsional MVP: checklist saja).

**Abas dengan MES:** QC pelinting/packing tetap di `ls_mes`; `ls_quality` fokus **incoming & lot hold**. Shared enum status mutu boleh di `ls_common`.

### 5.5 `ls_partners` — mitra & harga jual

**Tujuan:** master pihak luar + komersial jual.

**Fitur MVP:**
* Supplier, Customer, Carrier (ekspedisi).
* Alamat, NPWP (opsional), kontak.
* **Sell price list** per customer/SKU/periode (revenue di finance).
* Syarat pembayaran / tempo (metadata; bukan accounting penuh).

Procurement memakai Supplier; outbound memakai Customer + Carrier; finance memakai price list.

### 5.6 `ls_documents` — dokumen & cetak

**Tujuan:** artefak resmi operasional.

**Fitur MVP:**
* Template: PO, ASN/GRN, Surat Jalan (DO), label QR (payload), BA variance, RMA.
* Render PDF (dan/atau HTML print-ready).
* Nomor dokumen unik per tenant + audit siapa cetak ulang.
* Storage file (local/S3) dengan ACL tenant.

Tidak menyimpan logika bisnis stok — hanya **baca snapshot** dari modul sumber.

### 5.7 `ls_notify` — notifikasi & exception

**Tujuan:** orang yang tepat tahu saat proses macet / menyimpang.

**Fitur MVP:**
* Channel: in-app + email (WhatsApp gateway opsional fase lanjut).
* Trigger contoh: variance inbound, scan mismatch outbound, stok di bawah threshold, QC FAIL, PO menunggu approval, recall dibuka.
* Preferensi per user/role.
* Deduplikasi & TTL agar tidak spam.

### 5.8 `ls_returns` — retur & recall

**Tujuan:** barang kembali dari hilir ke hulu secara terkendali.

**Fitur MVP — RMA:**
* Klaim customer → approve → inbound return receive (scan QR).
* Alasan: rusak / salah kirim / lain.
* Disposisi: `QUARANTINE` → QC (`ls_quality`) → `AVAILABLE` / `SCRAPPED`.
* Stok & finance: reverse COGS / adjustment (event ke `ls_finance`).

**Fitur MVP — Recall:**
* Recall by `lot` / `parent_qr` / rentang serial label.
* Blok outbound untuk unit terdampak.
* Daftar QR terkena + status penarikan.
* Compliance boleh lihat **volume recall** tanpa harga.

### 5.9 `ls_integrations` — integrasi eksternal

**Tujuan:** keluar/masuk data tanpa couplling erat.

**Fitur MVP:**
* Outbox event / webhook signed (`order.shipped`, `grn.posted`, `finance.cogs_posted`).
* Export CSV/API: journal ringkas ke software akuntansi.
* Adapter ekspedisi (nomor resi) — opsional.
* Idempotent ingest dari sistem lain (ASN eksternal).

**Bukan:** ganti CEISA / e-Faktur (tetap non-goal regulasi resmi).

### 5.10 Urutan enable disarankan (setelah inti)

```
P0 inti: rbac → tenants → catalog → inventory → mes → inbound → wms → outbound
P1: finance + compliance
P1–P2 pelengkap hulu–hilir:
  partners → procurement → bom → quality
  documents → notify → returns
  integrations
```

### 5.11 Partial examples

| Ingin | Enable |
| :--- | :--- |
| Hanya pembelian + terima barang | partners + procurement + inbound (+ wms) |
| Hanya BOM + produksi | bom + mes (+ inventory) |
| Hanya QC incoming | quality + inbound + inventory |
| Hanya cetak SJ | documents + outbound |
| Hanya alert stok | notify + inventory |
| Hanya retur | returns + inbound + inventory |

---


## 6. MODUL YANG SERING DIBUTUHKAN (OPERASIONAL LANJUT)

Modul di bawah ini sering muncul di pabrik nyata setelah inti hulu–hilir + finance jalan. Semuanya **opsional / partial** (P2–P3), kecuali disebut sebagai penguatan modul yang sudah ada.

### 6.1 Peta kebutuhan → modul

| Kebutuhan | App | Fase usulan |
| :--- | :--- | :--- |
| Jadwal & target produksi, MRP ringan | **`ls_planning`** | P2 |
| Perawatan mesin / downtime / sparepart | **`ls_maintenance`** | P3 |
| Absensi & kehadiran lini | **`ls_attendance`** | P2 |
| Printer label, timbangan, scanner tetap | **`ls_devices`** | P2 |
| Offline-first antrian scan | **`ls_offline`** | P2 |
| KPI / BI eksekutif (OEE, yield, OTIF) | **`ls_analytics`** | P2 |
| SSO / IdP (Google, Azure AD, dll.) | **`ls_identity`** | P2 |
| Approval perubahan BOM/resep | Perluasan **`ls_bom`** + **`ls_changecontrol`** | P2 |
| Complaint customer → CAPA | **`ls_capa`** | P3 |
| Multi-gudang / multi-pabrik lanjut | **`ls_sites`** | P2 |

### 6.2 `ls_planning` — perencanaan produksi

**Tujuan:** menyambungkan permintaan/target ke kapasitas lini (tanpa jadi APS penuh).

**Fitur MVP:**
* Kalender shift & lini (work center).
* **Production plan / target harian** per SKU (qty batang/bungkus).
* Pegangan ke `ls_mes` (batch mengacu plan_id).
* **MRP ringan:** dari plan → usulan kebutuhan RM (pakai `ls_bom`) → usulan PO (`ls_procurement`) — bukan optimasi constraint kompleks.
* Status plan: `DRAFT` → `RELEASED` → `IN_PROGRESS` → `CLOSED`.

**Non-goal di modul ini:** finite capacity scheduling detik-detik, APS advanced.

### 6.3 `ls_maintenance` — CMMS ringan

**Tujuan:** mengurangi downtime yang tidak tercatat.

**Fitur MVP:**
* Asset/mesin (kode, lokasi, criticality).
* Work order: breakdown / preventive.
* Downtime log (mulai–selesai, alasan) — bisa di-link ke OEE di analytics.
* Sparepart issue sederhana (opsional ke inventory).

### 6.4 `ls_attendance` — absensi lini

**Tujuan:** kehadiran operator terpisah dari **tarif borongan** di finance.

**Fitur MVP:**
* Check-in/out per shift (PIN/QR badge/device).
* Mapping user → lini/work center.
* Laporan jam hadir vs output (gabung analytics).
* Boleh jadi input validasi “siapa boleh posting QC” (opsional policy).

*Labor cost tetap di `ls_finance` (qty lolos × rate); attendance bukan pengganti payroll.*

### 6.5 `ls_devices` — perangkat lapangan

**Tujuan:** mengelola hardware yang mencetak/menimbang/memindai.

**Fitur MVP:**
* Registry device: printer label, timbangan, scanner fixed, gateway.
* Pairing ke gudang/zona/lini + tenant.
* Antrian **print job** (payload QR dari `ls_documents` / mes).
* Health check / last_seen.
* Mapping timbangan → capture berat ke GRN (event ke inbound).

### 6.6 `ls_offline` — sinkronisasi luring

**Tujuan:** scanner tetap jalan saat jaringan pabrik putus.

**Fitur MVP:**
* Client queue lokal (`event_id` idempotent — selaras PRD2).
* Sync protocol: push batch → server validate → ack / conflict.
* Conflict policy default: **server wins + flag** untuk review supervisor.
* Scope awal: scan packing, inbound FG, putaway, load outbound.

Boleh digabung sebagai library di app mobile; tetap ada batas modul agar bisa di-enable terpisah.

### 6.7 `ls_analytics` — KPI & BI

**Tujuan:** ringkasan eksekutif di atas data operasional (bukan ganti finance detail).

**Fitur MVP (read-model / materialize harian):**
* **Yield** = lolos / (lolos+reject).
* **Output** per shift/SKU.
* **OTIF** pengiriman (on time in full) dari outbound.
* **OEE proxy** (jika maintenance downtime tersedia): availability × performance × quality.
* Stok aging / days of cover (dari inventory).
* Dashboard role-based; angka uang hanya jika user punya `finance.*`.

### 6.8 `ls_identity` — SSO / IdP

**Tujuan:** login perusahaan tanpa mengorbankan RBAC internal.

**Fitur MVP:**
* OIDC/SAML ke Google Workspace / Microsoft Entra / lain.
* JIT provisioning user + map group IdP → `ls_rbac` role (per tenant).
* Session/JWT tetap; `ls_rbac` tetap source of truth permission.
* Fallback login lokal untuk break-glass admin.

### 6.9 `ls_changecontrol` — perubahan BOM / master kritis

**Tujuan:** perubahan resep tidak langsung live tanpa approval.

**Fitur MVP:**
* Change request pada BOM (dan opsional packaging hierarchy).
* Workflow: draft → review → approve → effective_at.
* Audit trail siapa mengubah apa.
* MES hanya memakai BOM berstatus `EFFECTIVE`.

Dapat digabung ke `ls_bom` pada implementasi awal; secara arsitektur tetap diperlakukan sebagai kemampuan terpisah agar partial.

### 6.10 `ls_capa` — complaint & CAPA

**Tujuan:** keluhan hilir → tindakan perbaikan sistematis (lebih dari NCR incoming).

**Fitur MVP:**
* Complaint dari customer / field (link DO/QR opsional).
* Root cause (sederhana), corrective & preventive action.
* Due date, owner, status close.
* Link opsional ke `ls_returns` / `ls_quality` / recall.

### 6.11 `ls_sites` — multi-gudang / multi-pabrik

**Tujuan:** lebih dari satu lokasi fisik dalam satu tenant (atau group).

**Fitur MVP:**
* Hierarki: Organization → Site/Plant → Warehouse (perluas catalog).
* Transfer antar site (scan keluar/masuk) — status `IN_TRANSFER`.
* Policy stok & nomor dokumen per site.
* User membership scoped ke site (bersama `ls_tenants` / rbac).
* Konsinyasi / maklon: flag lokasi milik pihak ketiga (fase lanjut dalam modul yang sama).

### 6.12 Partial examples

| Ingin | Enable |
| :--- | :--- |
| Target harian + usulan beli RM | planning + bom + procurement |
| Cetak QR ke printer shopfloor | devices + documents + mes |
| Scan luring gudang | offline + wms/inbound/outbound |
| Login Microsoft | identity + rbac |
| KPI pimpinan | analytics (+ finance permission untuk angka uang) |
| Dua pabrik satu perusahaan | sites + tenants |
| Downtime mesin | maintenance (+ analytics OEE) |
| Keluhan distributor | capa (+ returns) |

### 6.13 Hubungan dengan non-goals

* **APS / optimasi kapasitas detik:** tetap di luar; `ls_planning` hanya plan & MRP ringan.  
* **Payroll penuh / GL / CEISA:** tetap non-goal.  
* **Robotik ASRS:** tetap non-goal.

---

## 7. DAFTAR MODUL DJANGO (APP BOUNDARIES)

| App package | Tanggung jawab | Boleh dipakai sendirian? |
| :--- | :--- | :---: |
| **`ls_common`** | Util bersama: base model, time, ID, exceptions, pagination | Ya (fondasi) |
| **`ls_rbac`** | User/role/permission, policy check, decorators, DRF permissions | **Ya — target partial #1** |
| **`ls_tenants`** | Tenant, membership, isolasi data, context middleware | Ya (butuh `ls_rbac` untuk membership role) |
| **`ls_catalog`** | SKU, UOM, packaging hierarchy, warehouse/location master | Partial (butuh tenants) |
| **`ls_partners`** | Supplier, customer, carrier, sell price list | **Ya — partial master mitra** |
| **`ls_inventory`** | Stock unit, status machine, ledger, FIFO/FEFO helpers | Partial (butuh catalog + tenants) |
| **`ls_bom`** | Bill of materials / resep konsumsi per SKU | Partial (butuh catalog) |
| **`ls_procurement`** | PR/PO, approval, harga beli, tutup PO | **Ya — partial purchasing** |
| **`ls_quality`** | Incoming QC, NCR, hold/release lot | Partial (butuh inbound/inventory) |
| **`ls_mes`** | QC produksi, packing, QR aggregation, emit handoff FG | Hanya jika butuh produksi |
| **`ls_inbound`** | ASN, GRN (RM / Label / FG), variance qty, quarantine dari receive | **Ya — partial receiving** |
| **`ls_wms`** | Putaway, inquiry lokasi/QR, stocktake, transfer internal | Partial gudang (setelah inbound) |
| **`ls_outbound`** | SO/DO, allocate, pick, load, ship | Partial distribusi |
| **`ls_returns`** | RMA, inbound return, recall by lot/QR | Partial aftermarket |
| **`ls_finance`** | Cost/HPP, valuation, COGS, revenue, gross profit, margin | **Ya — partial keuangan** (RBAC ketat) |
| **`ls_documents`** | Template & cetak PDF (PO, GRN, SJ, label, RMA) | Partial (butuh modul sumber) |
| **`ls_notify`** | Alert in-app/email untuk exception & threshold | Ya (opsional di semua project) |
| **`ls_integrations`** | Webhook, export/import adapter eksternal | Ya (opsional) |
| **`ls_planning`** | Jadwal/target produksi, MRP ringan | Partial (butuh mes/bom idealnya) |
| **`ls_maintenance`** | CMMS: asset, WO, downtime | Partial |
| **`ls_attendance`** | Absensi/kehadiran lini per shift | Partial (butuh rbac) |
| **`ls_devices`** | Printer, timbangan, scanner registry + print queue | Partial |
| **`ls_offline`** | Antrian scan luring + sync/conflict | Partial (mobile edge) |
| **`ls_analytics`** | KPI/BI: yield, OTIF, OEE proxy | Partial read-model |
| **`ls_identity`** | SSO/OIDC/SAML → map ke rbac | Partial (butuh rbac) |
| **`ls_changecontrol`** | Approval perubahan BOM/master kritis | Partial (butuh bom) |
| **`ls_capa`** | Complaint & CAPA | Partial |
| **`ls_sites`** | Multi-plant/multi-warehouse, transfer antar site | Partial (perluas tenants/catalog) |
| **`ls_compliance`** | Portal read-only auditor (**tanpa** field keuangan) | Partial (read inventory/inbound) |
| **`ls_audit`** | Append-only activity/event log lintas modul | Ya (opsional di semua project) |

### Batas `ls_procurement` vs `ls_inbound`

| `ls_procurement` | `ls_inbound` |
| :--- | :--- |
| Buat & approve PO | Terima ASN / referensi PO |
| Harga beli & syarat supplier | Scan/input qty aktual GRN |
| Status open/partial/closed PO | Variance qty fisik vs expected |
| — | Quarantine awal dari receive |

### Batas `ls_inbound` vs `ls_wms` (wajib jelas)

| Termasuk `ls_inbound` | Termasuk `ls_wms` |
| :--- | :--- |
| ASN / expected dari PO | Putaway task (scan barang + lokasi) |
| Gate/dock check-in (opsional) | Usulan & konfirmasi bin/rack |
| GRN RM, GRN Label, GRN FG | Inquiry “QR di mana / bin berisi apa” |
| Variance qty + approval supervisor | Cycle count / stocktake / adjustment |
| Status ke `RECEIVED` / `QUARANTINE` | Transfer antar zona/gudang |
| Draft inbound dari event MES | — |

* Setelah receive sukses, unit biasanya `RECEIVED` (atau `QUARANTINE` menunggu `ls_quality`).  
* Menjadi `AVAILABLE` idealnya setelah **quality PASS** (jika wajib) + **putaway** di `ls_wms`.

### Aturan dependensi (wajib)

```
ls_common
    ↑
ls_rbac
    ↑
ls_tenants
    ↑
ls_catalog ──► ls_partners
    ↑              ↑
ls_inventory   ls_procurement ──► ls_inbound
    ↑                ↑                ↑
 ls_bom          (harga beli)    ls_quality
    ↑                                 ↑
 ls_mes ◄─────────────────────────────┘  (status lot)
    ↑
 ls_inbound (FG) ──► ls_wms ──► ls_outbound ──► ls_returns
                          │            │
                          └────► ls_finance ◄──┘
 ls_documents  (baca snapshot dari modul sumber)
 ls_notify     (subscribe event dari semua)
 ls_integrations (outbox dari semua)
 ls_compliance (DILARANG akses ls_finance)
 ls_audit
```

* **`ls_procurement` → `ls_inbound`:** PO menghasilkan expected/ASN; GRN menutup qty PO.  
* **`ls_quality` setelah inbound receive:** hold/release sebelum AVAILABLE.  
* **`ls_bom` dipakai `ls_mes`** saat issue (opsional by config).  
* **`ls_returns`** berdiri sendiri; memakai inventory + quality + finance events.  
* **`ls_compliance` tidak boleh akses `ls_finance`.**  
* Komunikasi silang lewat **service / domain events**, bukan circular import.

---

## 8. PARTIAL USE — SKENARIO KONSUMSI

### 8.1 Hanya RBAC (project lain)

**Kebutuhan:** login, role, permission, guard API/view — tanpa MES/WMS/Inbound.

**Install:**
```python
INSTALLED_APPS = [
    # django defaults...
    "ls_common",
    "ls_rbac",
    # opsional:
    # "ls_audit",
]
```

**Yang didapat:**
* Model: `Role`, `Permission`, `RolePermission`, `UserRole` (atau integrasi `AbstractUser` + role assignment).
* API/helpers: `user.has_perm("inventory.receive")`, DRF `HasPermission("inbound.grn.receive")`.
* Admin Django untuk kelola role.
* Tidak memaksa tenant, QR, atau stok.

**Yang tidak ikut:** tenant isolation, packaging, scan QR, inbound, wms.

**Cara pakai di project lain:**
1. Tambah package `ls_rbac` ke repo/venv.
2. Migrate hanya app RBAC.
3. Map permission string ke fitur project tersebut (`blog.publish`, `hr.approve_leave`, dll.).
4. Permission bersifat **string namespaced** — tidak hardcode ke Logisphere domain.

---

### 8.2 RBAC + Tenant (SaaS ringan / multi-perusahaan)

**Install:** `ls_common`, `ls_rbac`, `ls_tenants`  

**Yang didapat:** user masuk tenant, role per-tenant, middleware `current_tenant`, queryset filter otomatis.

**Cocok untuk:** CRM multi-cabang, portal klien, app internal multi-org — tanpa gudang.

---

### 8.3 Hanya Inbound (receiving tanpa putaway penuh)

**Install:** `ls_common` → `ls_rbac` → `ls_tenants` → `ls_catalog` → `ls_inventory` → **`ls_inbound`**

**Matikan:** `ls_mes`, `ls_wms`, `ls_outbound` (opsional).

**Yang didapat:** ASN/PO, GRN, variance, status `RECEIVED` / `QUARANTINE`.

**Cocok untuk:** project yang hanya butuh pencatatan barang masuk + lot, tanpa rack management.

---

### 8.4 Inbound + WMS (gudang tanpa produksi)

**Install:** sampai **`ls_inbound` + `ls_wms`**

**Matikan:** `ls_mes`, `ls_outbound` (atau outbound belakangan).

**Config:**
```python
LOGISPHERE_MODULES = {
    "mes": False,
    "inbound": True,
    "wms": True,
    "outbound": False,
    "compliance": False,
}
```

Inbound FG bisa dari ASN/manual tanpa produksi; putaway mengaktifkan `AVAILABLE`.

---

### 8.5 Hanya MES (produksi + QR, stok gudang minimal)

**Install sampai** `ls_inventory` + `ls_mes`.  
Handoff ke inbound: event `mes.bal_created` → receiver di `ls_inbound` (jika terpasang) membuat draft GRN FG; jika inbound off → noop / webhook.

---

### 8.6 Hanya Compliance portal

**Install:** fondasi + `ls_inventory` (read) + `ls_compliance`.  
Data bisa diisi modul lain atau **importer** (CSV/API) jika MES/inbound/WMS di sistem terpisah.

---

### 8.7 Full Logisphere (PRD2 + keuangan)

Aktifkan semua modul termasuk **`ls_inbound`**, **`ls_wms`**, **`ls_finance`**, dan **`ls_compliance`**.  
Finance untuk management internal; compliance tetap tanpa angka uang.

---

### 8.8 Hanya Finance (project / tenant fokus biaya)

**Install minimal:** `ls_common` → `ls_rbac` → `ls_tenants` → `ls_catalog` → `ls_inventory` → **`ls_finance`**  

Opsional + inbound/mes/outbound untuk actual costing otomatis.  
Tanpa itu, cost & harga bisa diinput/import manual.
## 9. DESAIN RBAC AGAR BISA DIPAKAI ULANG

### 9.1 Model inti (usulan)

```text
Permission
  - code: str  (unik, contoh: "inbound.grn.receive", "hr.leave.approve")
  - name: str
  - module: str  (namespace bebas: "inbound", "wms", "hr", "blog")
  - description: str

Role
  - code: str
  - name: str
  - tenant: FK null=True  # null = role global/template platform
  - is_system: bool       # tidak boleh dihapus sembarangan

RolePermission
  - role, permission

UserRole
  - user, role, tenant (null jika global)
  - valid_from / valid_to (opsional)
```

### 9.2 Aturan desain partial-friendly

| Aturan | Alasan |
| :--- | :--- |
| Permission = string code, bukan FK ke model bisnis | Project lain bisa daftar permission sendiri |
| Role bisa **global** atau **per-tenant** | SaaS vs app tunggal |
| Tidak mengunci ke Django Groups saja | Groups boleh di-bridge, tapi source of truth di `ls_rbac` |
| Check permission lewat service `rbac.check(user, code, tenant=None)` | Satu pintu, mudah di-mock di test |
| DRF permission class generik | `HasPerm("outbound.ship.confirm")` |

### 9.3 Seed permission Logisphere (contoh namespace)

```text
tenants.manage
catalog.sku.write
partners.supplier.write
partners.customer.write
partners.pricelist.write
bom.write
procurement.po.approve
procurement.po.write
quality.incoming.inspect
quality.ncr.write
mes.qc.write
mes.packing.aggregate
inbound.asn.write
inbound.grn.receive
inbound.variance.approve
wms.putaway.confirm
wms.inquiry.read
wms.stocktake.write
outbound.do.create
outbound.load.scan
outbound.ship.confirm
returns.rma.approve
returns.recall.manage
finance.cost.read
finance.cost.write
finance.price.write
finance.report.profit
finance.report.valuation
documents.render
notify.manage
integrations.manage
compliance.portal.read
```

Project lain **tidak wajib** memakai daftar ini — mereka seed permission sendiri.

### 9.4 Mapping ke peran PRD2

| Peran PRD2 | Role code (contoh) | Permission set (ringkas) |
| :--- | :--- | :--- |
| Tenant Admin | `tenant_admin` | tenants.*, catalog.*, partners.*, rbac.assign |
| Purchasing | `purchasing` | procurement.*, partners.supplier.* |
| Receiving | `receiving` | inbound.asn.*, inbound.grn.* |
| Quality Officer | `quality_officer` | quality.* |
| QC Officer (produksi) | `qc_officer` | mes.qc.* |
| Packing Operator | `packing_op` | mes.packing.* |
| Warehouse Operator | `wh_operator` | inbound.grn.receive, wms.putaway.*, wms.inquiry.* |
| Warehouse Supervisor | `wh_supervisor` | inbound.variance.approve, wms.*, quality.ncr.* |
| Logistics | `logistics` | outbound.*, documents.render |
| Sales / Order Desk | `sales` | outbound.do.*, partners.customer.*, partners.pricelist.read |
| Finance / Owner | `finance_manager` | finance.* |
| Compliance Auditor | `auditor` | compliance.portal.read saja (**tanpa finance.***) |

---

## 10. FEATURE FLAGS & INSTALASI PARTIAL

### 10.1 Settings

```python
# settings/base.py
LOGISPHERE = {
    "MODULES": {
        "rbac": True,
        "tenants": True,
        "catalog": True,
        "partners": True,
        "inventory": True,
        "bom": True,
        "procurement": True,
        "quality": True,
        "mes": True,
        "inbound": True,
        "wms": True,
        "outbound": True,
        "returns": True,
        "finance": True,
        "documents": True,
        "notify": True,
        "integrations": False,
        "planning": False,
        "maintenance": False,
        "attendance": False,
        "devices": False,
        "offline": False,
        "analytics": False,
        "identity": False,
        "changecontrol": False,
        "capa": False,
        "sites": False,
        "compliance": True,
        "audit": True,
    },
    "TENANCY": {
        "mode": "row",  # "row" | "schema" (fase lanjut)
        "require_tenant_header": True,  # API: X-Tenant-ID
    },
    "RBAC": {
        "cache_ttl_seconds": 60,
        "superuser_bypass": True,
    },
    "INBOUND": {
        "putaway_required_for_available": True,  # False = boleh AVAILABLE langsung setelah GRN
    },
    "FINANCE": {
        "currency": "IDR",
        "costing_method": "FIFO",  # FIFO | FEFO | STANDARD
        "absorb_reject_into_hpp": False,
        "post_cogs_on": "ship",  # ship | invoice
        "hide_from_compliance": True,  # wajib True
    },
}
```

### 10.2 Auto-register URL & app

```python
# config/modules.py
def enabled_apps(settings_dict):
    mapping = {
        "rbac": "ls_rbac",
        "tenants": "ls_tenants",
        "catalog": "ls_catalog",
        "partners": "ls_partners",
        "inventory": "ls_inventory",
        "bom": "ls_bom",
        "procurement": "ls_procurement",
        "quality": "ls_quality",
        "mes": "ls_mes",
        "inbound": "ls_inbound",
        "wms": "ls_wms",
        "outbound": "ls_outbound",
        "returns": "ls_returns",
        "finance": "ls_finance",
        "documents": "ls_documents",
        "notify": "ls_notify",
        "integrations": "ls_integrations",
        "planning": "ls_planning",
        "maintenance": "ls_maintenance",
        "attendance": "ls_attendance",
        "devices": "ls_devices",
        "offline": "ls_offline",
        "analytics": "ls_analytics",
        "identity": "ls_identity",
        "changecontrol": "ls_changecontrol",
        "capa": "ls_capa",
        "sites": "ls_sites",
        "compliance": "ls_compliance",
        "audit": "ls_audit",
    }
    return [mapping[k] for k, on in settings_dict["MODULES"].items() if on]
```

* CI wajib gagal jika app di-enable tapi dependensi app belum enabled (contoh: `inbound=True` tapi `inventory=False`; `wms=True` tapi `inbound=False` kecuali mode khusus documented).

### 10.3 Dependency guard (startup check)

```text
IF modules.partners AND NOT modules.catalog → ImproperlyConfigured
IF modules.procurement AND NOT modules.partners → ImproperlyConfigured
IF modules.bom AND NOT modules.catalog → ImproperlyConfigured
IF modules.inbound AND NOT modules.inventory → ImproperlyConfigured
IF modules.quality AND NOT modules.inbound → ImproperlyConfigured
IF modules.wms AND NOT modules.inbound → ImproperlyConfigured
IF modules.wms AND NOT modules.inventory → ImproperlyConfigured
IF modules.tenants AND NOT modules.rbac → ImproperlyConfigured
IF modules.outbound AND NOT modules.inventory → ImproperlyConfigured
IF modules.returns AND NOT modules.inventory → ImproperlyConfigured
IF modules.finance AND NOT modules.inventory → ImproperlyConfigured
IF modules.finance AND NOT modules.rbac → ImproperlyConfigured
IF modules.documents AND NOT modules.rbac → ImproperlyConfigured
IF modules.compliance AND modules.finance → pastikan serializer compliance tidak join finance (test wajib)
IF modules.compliance AND NOT modules.inventory → warning atau error (kebijakan)
```

---

## 11. POLA KODE AGAR MODUL TIDAK “NEMPEL”

### 11.1 Ports & adapters (service layer)

Setiap app mengekspor **facade** publik:

```text
ls_rbac.services.RbacService
ls_partners.services.PartnerService
ls_procurement.services.PurchaseService
ls_bom.services.BomService
ls_quality.services.IncomingQcService
ls_inventory.services.StockService
ls_inbound.services.InboundService
ls_wms.services.PutawayService
ls_wms.services.InquiryService
ls_outbound.services.ShippingService
ls_returns.services.ReturnService
ls_returns.services.RecallService
ls_finance.services.CostingService
ls_finance.services.ProfitService
ls_documents.services.DocumentService
ls_notify.services.NotifyService
ls_integrations.services.OutboxService
```

App lain **hanya** boleh memanggil facade / protocol, bukan model internal sembarangan.  
**`ls_compliance` dilarang memanggil `ls_finance`.**

### 11.2 Domain events (untuk partial & decouple)

Contoh event:

| Event | Publisher | Subscriber opsional |
| :--- | :--- | :--- |
| `procurement.po_approved` | ls_procurement | ls_inbound (ASN/expected); ls_notify |
| `inbound.grn_posted` | ls_inbound | ls_procurement (qty PO); ls_quality (inspeksi); ls_wms; ls_finance; ls_documents |
| `quality.lot_released` | ls_quality | ls_inventory / ls_wms (boleh AVAILABLE path) |
| `quality.lot_rejected` | ls_quality | ls_notify; ls_finance (write-off opsional) |
| `mes.bal_created` | ls_mes | ls_inbound (FG draft) |
| `mes.material_issued` | ls_mes | ls_bom (variance konsumsi); ls_finance |
| `mes.label_applied` | ls_mes | ls_finance |
| `mes.qc_posted` | ls_mes | ls_finance (labor) |
| `mes.packaging_rolled_up` | ls_mes | ls_finance (HPP) |
| `inbound.received` | ls_inbound | ls_inventory |
| `wms.putaway_done` | ls_wms | ls_inventory; ls_finance (valuation) |
| `wms.stock_available` | ls_inventory/wms | ls_outbound |
| `outbound.shipped` | ls_outbound | ls_compliance; ls_finance; ls_documents; ls_integrations |
| `returns.rma_received` | ls_returns | ls_quality; ls_finance; ls_notify |
| `returns.recall_opened` | ls_returns | ls_outbound (blok ship); ls_notify; ls_compliance (volume) |
| `rbac.role_assigned` | ls_rbac | ls_audit |

Jika modul pelengkap tidak terpasang, event inti tetap jalan (receiver kosong = noop).

### 11.3 Tidak hardcode istilah SKT di model

Gunakan abstraksi PRD2:

* `PackagingUnit` + `unit_level` (configurable)  
* `RegulatoryLabel` (opsional per tenant)  
* Status stok generik (`AVAILABLE`, `RESERVED`, …)

Istilah “bungkus/slop/bal” hanya di **fixture/config tenant SKT**.

---

## 12. STRUKTUR REPO YANG DISARANKAN

```text
logisphere/
  pyproject.toml
  packages/
    ls_common/
    ls_rbac/
    ls_tenants/
    ls_catalog/
    ls_partners/
    ls_inventory/
    ls_bom/
    ls_procurement/
    ls_quality/
    ls_mes/
    ls_inbound/
    ls_wms/
    ls_outbound/
    ls_returns/
    ls_finance/
    ls_documents/
    ls_notify/
    ls_integrations/
    ls_planning/
    ls_maintenance/
    ls_attendance/
    ls_devices/
    ls_offline/
    ls_analytics/
    ls_identity/
    ls_changecontrol/
    ls_capa/
    ls_sites/
    ls_compliance/
    ls_audit/
  projects/
    logisphere_full/
    demo_rbac_only/
    demo_inbound_only/
    demo_finance_only/
    demo_procurement_chain/   # partners + procurement + inbound
  docs/
  PRD.md / PRD2.md / PRD_DJANGO.md
```

**Manfaat:** project lain bisa:

```bash
pip install ./packages/ls_common ./packages/ls_rbac
# atau
pip install ./packages/ls_inbound   # beserta dependensi deklaratifnya
```

tanpa membawa MES/WMS penuh.

Alternatif fase awal (lebih sederhana): monorepo satu `backend/` dengan banyak app Django, tetap jaga batas dependensi yang sama — extract ke package nanti.

---

## 13. MULTI-TENANCY (RINGKAS UNTUK DJANGO)

| Mode | Kapan | Catatan |
| :--- | :--- | :--- |
| **Row-level** (`tenant_id` di setiap tabel bisnis) | MVP | Paling cepat; middleware set `request.tenant` |
| **Schema-per-tenant** | Skala / compliance ketat | Fase lanjut; tooling lebih berat |

MVP wajib:

* Semua model bisnis inherit `TenantOwnedModel`.
* Manager default filter by tenant.
* API menolak request tanpa tenant context (kecuali super-admin platform).
* Test negatif lintas-tenant.

`ls_rbac` tetap bisa jalan **tanpa** tenant (role global) untuk project tunggal.

---

## 14. API SURFACE (DRF) — MODULAR

Prefix per modul:

```text
/api/v1/rbac/...
/api/v1/tenants/...
/api/v1/catalog/...
/api/v1/partners/...
/api/v1/bom/...
/api/v1/procurement/...
/api/v1/quality/...
/api/v1/mes/...
/api/v1/inbound/...
/api/v1/wms/...
/api/v1/outbound/...
/api/v1/returns/...
/api/v1/finance/...
/api/v1/documents/...
/api/v1/notify/...
/api/v1/integrations/...
/api/v1/planning/...
/api/v1/maintenance/...
/api/v1/attendance/...
/api/v1/devices/...
/api/v1/offline/...
/api/v1/analytics/...
/api/v1/identity/...
/api/v1/changecontrol/...
/api/v1/capa/...
/api/v1/sites/...
/api/v1/compliance/...
```

* Jika modul off → router tidak di-mount (404), bukan error 500.  
* OpenAPI digenerate hanya dari endpoint aktif.  
* Endpoint finance wajib permission `finance.*`; compliance **tidak** me-mount proxy ke finance.

---

## 15. KEAMANAN & COMPLIANCE

* Auditor role: **read-only**; serializer compliance **tidak** expose harga, HPP, upah, margin, atau valuation.  
* Semua mutasi stok → `StockLedger` + `ls_audit` event.  
* Mutasi biaya/profit → journal di `ls_finance` + audit trail.  
* Idempotensi scan: `event_id` unik (dari PRD2).  
* RBAC checks di **service layer**, bukan hanya di UI.  
* Test otomatis: user `auditor` memanggil `/api/v1/finance/*` → **403**.

---

## 16. ROADMAP IMPLEMENTASI DJANGO

| Fase | Isi | Hasil partial |
| :--- | :--- | :--- |
| **P0** | `ls_common` + `ls_rbac` + auth JWT/session | Bisa dipakai project lain (RBAC only) |
| **P0** | `ls_tenants` + membership | Multi-org siap |
| **P0** | `ls_catalog` + `ls_inventory` | Fondasi stok/QR |
| **P0** | `ls_mes` (QC + packing aggregate) | Inti pitching SKT |
| **P0** | **`ls_inbound`** (GRN FG/RM + variance) | Receiving reusable |
| **P0** | **`ls_wms`** putaway + inquiry | Jejak lokasi / AVAILABLE |
| **P0** | `ls_outbound` load scan + ship | Anti-kebocoran |
| **P1** | Regulatory label, **`ls_compliance`** | Pitching auditor |
| **P1** | **`ls_finance`** lot cost, HPP, COGS, profit | Management keuangan |
| **P1** | **`ls_partners`** + **`ls_procurement`** | Hulu pembelian |
| **P1** | **`ls_bom`** + **`ls_quality`** | Resep + QC incoming |
| **P2** | **`ls_documents`** + **`ls_notify`** | Cetak & alert |
| **P2** | **`ls_returns`** (RMA + recall) | Hilir balik / tarik produk |
| **P2** | **`ls_planning`** + **`ls_bom` changecontrol** | Target harian & MRP ringan |
| **P2** | **`ls_devices`** + **`ls_offline`** | Printer/timbangan + scan luring |
| **P2** | **`ls_attendance`** + **`ls_analytics`** | Hadir lini + KPI |
| **P2** | **`ls_identity`** (SSO) + **`ls_sites`** | Login perusahaan + multi-lokasi |
| **P2** | **`ls_integrations`**, overhead finance | Sambungan luar |
| **P3** | **`ls_maintenance`** (CMMS) + **`ls_capa`** | Downtime & complaint/CAPA |
| **P3** | Schema tenancy, extract pip packages | Skala SaaS |

---

## 17. KRITERIA PENERIMAAN ARSITEKTUR (WAJIB)

### AC-Modular
* [ ] Project `demo_rbac_only` jalan hanya dengan `ls_common` + `ls_rbac`.
* [ ] Project `demo_inbound_only` jalan tanpa `ls_wms` / `ls_mes`.
* [ ] Project `demo_finance_only` jalan tanpa compliance melihat angka uang.
* [ ] Menyalakan `inbound` tanpa `inventory` gagal di startup dengan pesan jelas.
* [ ] Menyalakan `wms` tanpa `inbound` gagal di startup dengan pesan jelas.
* [ ] Menyalakan `finance` tanpa `inventory` gagal di startup dengan pesan jelas.
* [ ] Tidak ada import terlarang (bisa dicek CI dengan import-linter / custom check).

### AC-RBAC-Reuse
* [ ] Project luar bisa membuat permission `hr.leave.approve` tanpa model MES.
* [ ] `HasPerm("...")` melindungi endpoint DRF.
* [ ] Role per-tenant tidak bocor ke tenant lain.

### AC-Partial-Inbound
* [ ] Stack tanpa `ls_mes` tetap bisa GRN dari ASN/manual.
* [ ] Event `mes.bal_created` tanpa receiver inbound tidak merusak MES.
* [ ] Stack tanpa `ls_wms` tetap bisa post GRN (status `RECEIVED`); AVAILABLE mengikuti policy.

### AC-Partial-WMS
* [ ] Putaway hanya untuk unit yang sudah `RECEIVED` (dari inbound).
* [ ] Putaway mengubah ke `AVAILABLE` dan mengisi lokasi.

### AC-Finance
* [ ] GRN RM dengan `unit_cost` membentuk lot cost layer.
* [ ] Material issue + label applied + labor rate menghasilkan HPP batch/Bal.
* [ ] Ship menghasilkan COGS + revenue + gross profit.
* [ ] Laporan margin per SKU/periode tersedia untuk role finance.
* [ ] User auditor **tidak** bisa akses endpoint/field finance (403 / field absen).

### AC-HuluHilir-Pelengkap
* [ ] PO approved membuat expected/ASN; GRN mengupdate qty PO.
* [ ] Incoming QC FAIL menahan lot dari AVAILABLE.
* [ ] BOM variance tercatat saat material issue menyimpang dari standar.
* [ ] Dokumen SJ/GRN dapat di-render PDF dengan nomor unik per tenant.
* [ ] Notify terkirim pada variance / stok menipis / recall (channel MVP).
* [ ] RMA receive + disposisi; recall memblokir outbound unit terdampak.
* [ ] Compliance melihat volume recall **tanpa** field harga.

### AC-SeringDibutuhkan
* [ ] Planning: target harian dapat di-release dan diacu batch MES.
* [ ] MRP ringan menghasilkan usulan kebutuhan RM dari BOM (tanpa APS).
* [ ] Devices: print job label QR masuk antrian printer terdaftar.
* [ ] Offline: scan dengan `event_id` tersinkron tanpa double-post.
* [ ] Attendance tercatat per shift; tidak menggantikan payroll.
* [ ] Analytics menampilkan yield/OTIF; field uang hanya untuk role finance.
* [ ] Identity SSO mem-provision user dan map ke role rbac.
* [ ] Change control BOM: MES menolak BOM non-EFFECTIVE.
* [ ] Sites: transfer antar gudang/site mengubah lokasi dengan status IN_TRANSFER.
* [ ] (P3) Maintenance downtime terlog; CAPA dapat ditutup dengan owner/due date.

### AC-Full-PRD2
* [ ] Alur Pelinting→QC→Packing QR→Inbound FG→Putaway→DO→Ship terpenuhi.
* [ ] Bahan baku: PO → GRN RM → (QC incoming) → putaway → material issue ke MES.
* [ ] Label regulasi: GRN → issue packing → APPLIED terikat QR bungkus.
* [ ] Product jadi = Bal `AVAILABLE` setelah putaway; baru boleh alokasi outbound.
* [ ] Portal compliance read-only tanpa field finansial.
* [ ] Dashboard finance menampilkan HPP & profit untuk management.

---

## 18. CONTOH KEPUTUSAN: “SAYA HANYA MAU RBAC”

**Lakukan:**
1. Copy/pakai package `ls_rbac` (+ `ls_common`).
2. `INSTALLED_APPS = [..., "ls_common", "ls_rbac"]`.
3. Seed permission milik domain project Anda.
4. Pasang `RbacService` / DRF permission di view.
5. (Opsional) `ls_audit` untuk log “siapa ubah role”.

**Jangan:**
* Install `ls_mes` / `ls_inbound` “sekalian”.
* Hardcode role name `qc_officer` di project HR.
* Mengaitkan permission ke tabel `PackagingUnit`.

---

## 19. CONTOH KEPUTUSAN: “SAYA HANYA MAU SALAH SATU MODUL BISNIS”

| Ingin | Minimal enable | Catatan |
| :--- | :--- | :--- |
| Hanya authz | rbac | — |
| Multi-perusahaan | rbac + tenants | — |
| Master barang + lokasi | + catalog | — |
| Mitra & harga jual | + partners | — |
| Stok & status | + inventory | — |
| Produksi QR | + mes | Event handoff opsional ke inbound |
| **Hanya receiving** | **+ inbound** | Tanpa putaway/rack |
| Gudang (lokasi + opname) | + inbound + wms | Putaway & inquiry |
| Pengiriman | + outbound | Butuh inventory (+ idealnya wms AVAILABLE) |
| **HPP / profit / nilai stok** | **+ finance** | Jangan expose ke auditor |
| **Pembelian hulu** | **+ partners + procurement** | Lanjut ke inbound |
| **BOM / resep** | **+ bom** | Dipakai MES issue |
| **QC bahan baku** | **+ quality** | Sebelum AVAILABLE |
| **Cetak dokumen** | **+ documents** | Butuh modul sumber |
| **Alert** | **+ notify** | Opt-in channel |
| **Retur / recall** | **+ returns** | Setelah outbound |
| **Integrasi luar** | **+ integrations** | Webhook/export |
| **Target produksi / MRP ringan** | **+ planning** | + bom/procurement ideal |
| **Printer & timbangan** | **+ devices** | + documents |
| **Scan offline** | **+ offline** | Mobile gudang/MES |
| **Absensi lini** | **+ attendance** | Bukan payroll |
| **KPI pimpinan** | **+ analytics** | Uang hanya jika finance.* |
| **SSO perusahaan** | **+ identity** | Map ke rbac |
| **Approval ubah BOM** | **+ changecontrol** | + bom |
| **Multi-pabrik/gudang** | **+ sites** | Transfer antar site |
| **CMMS / downtime** | **+ maintenance** | P3 |
| **Complaint CAPA** | **+ capa** | P3 |
| Portal auditor | + compliance | Volume & stok saja, **tanpa uang** |

---

## 20. NON-GOALS (FASE INI)

* **APS / finite capacity scheduling** detik-detik (hanya plan + MRP ringan di `ls_planning`).  
* Buku besar (GL) / neraca / arus kas formal.  
* Payroll lengkap (attendance ≠ payroll; borongan tetap di finance).  
* e-Faktur / pajak otomatis / CEISA resmi.  
* Robotik ASRS / otomasi gudang penuh.  
* Plugin marketplace publik.  
* Microservices wajib — modul monolith modular dulu.

---

## 21. RINGKASAN EKSEKUTIF

Logisphere di Django = **platform bermodul** hulu → hilir + lapisan yang sering dibutuhkan pabrik:

* **Inti:** catalog → inventory → mes → inbound → wms → outbound  
* **Hulu–hilir pelengkap:** partners, procurement, bom, quality, documents, notify, returns, integrations  
* **Keuangan:** `ls_finance` (terpisah ketat dari compliance)  
* **Sering dibutuhkan:** planning, devices, offline, attendance, analytics, identity, changecontrol, sites (+ P3: maintenance, capa)  
* **Partial by design:** nyalakan hanya modul yang dibutuhkan  

---

*Dokumen ini melengkapi PRD2 dari sisi implementasi Django & strategi reuse. Perubahan aturan bisnis operasional tetap mengacu PRD2.*
