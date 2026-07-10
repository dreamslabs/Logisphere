# ANALISIS BISNIS & PRODUCT REQUIREMENT DOCUMENT (PRD v2)
**Nama Proyek:** Core-Trace-ERP  
**Konsep Sistem:** Multi-Tenant Manufacturing Execution System (MES) & Warehouse Management System (WMS)  
**Versi Dokumen:** 2.0  
**Status:** Draft lengkap (melengkapi celah Inbound WMS & Outbound Logistik dari PRD v1)

---

## BAGIAN 1: ANALISIS STRATEGIS & VALIDASI BISNIS

### 1.1 Pergeseran Sudut Pandang (Pivot Strategy)
Alih-alih membangun aplikasi spesifik untuk Bea Cukai (yang berbenturan dengan birokrasi ketat dan sistem CEISA 4.0), proyek ini dialihkan menjadi **Internal WMS & Production Tracking System (Mini ERP Industri)** dengan model arsitektur *Multi-Tenant*.

**Keuntungan Strategis:**
* **Pasar Jauh Lebih Luas:** Tidak hanya terbatas pada pabrik rokok (SKT), tetapi siap dikomersialkan ke berbagai industri manufaktur lain (FMCG, garmen, makanan-minuman, farmasi) dengan perubahan konfigurasi minimal.
* **Kemandirian Regulasi:** Sistem fokus membenahi tata kelola internal pabrik (manajemen stok, HPP, borongan). Kepatuhan terhadap Bea Cukai/regulator dicapai cukup dengan menyediakan gerbang pantau *Read-Only*.
* **Skalabilitas Produk:** Dibangun sekali sebagai produk SaaS (Software-as-a-Service), sehingga satu basis kode dapat melayani banyak pabrik (tenant) secara terisolasi.

### 1.2 Langkah Taktis Menghadapi "Modal Dulu"
1. **Gunakan Prototype First:** Jangan menulis kode backend/frontend penuh terlebih dahulu. Gunakan PRD ini untuk membuat *High-Fidelity Wireframe* (misal di Figma) sebagai modal Pak Bobby melakukan *pitching* ke pabrik mitra.
2. **Website Company Profile (aset pitching):** Buat website company profile produk agar Pak Bobby bisa pitching ke Bea Cukai / mitra seolah pabrik sudah memakai sistem ini — tampilan profesional, kredibel, dan siap demo visual (bukan klaim integrasi resmi ke CEISA).
3. **Komitmen Hitam di Atas Putih:** Pastikan sebelum masuk fase *coding* penuh, sudah ada MoU jelas mengenai pendanaan pengembangan atau jaminan bahwa pabrik mitra bersedia menjadi *paid pilot project* jika aplikasi selesai diuji coba.

### 1.3 Deliverable Awal: Website Company Profile
Website ini adalah **aset presentasi & kredibilitas**, bukan backend produksi penuh. Tujuan: mendukung pitching Pak Bobby ke Bea Cukai dan calon mitra pabrik.

**Tujuan bisnis:**
* Menampilkan produk Core-Trace-ERP sebagai solusi pelacakan produksi & gudang yang sudah “hidup” secara visual.
* Memberi kesan pabrik mitra memakai sistem modern (traceability, QC, packing, scan QR, portal audit read-only).
* Menjadi pintu masuk demo: dari company profile → mock dashboard / portal compliance (read-only) untuk Bea Cukai.

**Halaman minimum (MVP website):**
* **Beranda:** brand produk, value proposition (traceability end-to-end, multi-tenant, compliance-ready).
* **Solusi / Fitur:** ringkas alur Pelinting → QC → Packing + Pita Cukai → Scan QR → Slop/Bal → Gudang → Outbound.
* **Compliance / Audit Portal:** highlight portal *read-only* untuk Bea Cukai (volume produksi, pemakaian pita cukai, stok) — tanpa data finansial pabrik.
* **Tentang / Kontak:** identitas perusahaan/produk + CTA hubungi Pak Bobby / tim.

**Batasan penting:**
* Website ini **bukan** klaim bahwa sistem sudah terintegrasi resmi dengan CEISA 4.0.
* Fokus: tata kelola internal pabrik + gerbang pantau read-only untuk auditor.
* Konten & visual harus siap dipakai pitching tanpa menyesatkan secara regulasi.

### 1.4 Ringkasan Perubahan PRD v1 → v2
| Area | PRD v1 | PRD v2 |
| :--- | :--- | :--- |
| Produksi (MES) | Sudah detail | Dipertahankan + diperjelas handoff ke WMS |
| Inbound WMS | 3 bullet singkat | Alur penuh: RM inbound + FG inbound, GRN, putaway, status stok |
| Outbound | Surat jalan + scan | Order → alokasi → pick → load → confirm → POD + retur |
| Status & aturan | Belum ada | State machine stok, FIFO/FEFO, reservasi |
| Entitas data | Implisit | Katalog entitas + status lifecycle |
| Acceptance criteria | Belum ada | Kriteria penerimaan per modul kritis |

---

## BAGIAN 2: PRODUCT REQUIREMENT DOCUMENT (PRD)

## 1. PENDAHULUAN & TUJUAN STRATEGIS
Dokumen ini mendefinisikan kebutuhan untuk sistem pelacakan produksi dan manajemen gudang multi-tenant. Sistem ini dirancang secara modular agar dapat diadopsi pertama kali oleh industri Sigaret Kretek Tangan (SKT/Rokok), namun memiliki abstraksi data yang fleksibel sehingga dapat diterapkan pada manufaktur industri lain dengan perubahan konfigurasi minimal.

### Tujuan Utama:
1. **Multi-Tenancy:** Satu infrastruktur sistem dapat digunakan oleh banyak perusahaan pabrik secara terisolasi dan aman.
2. **End-to-End Traceability:** Melacak siklus hidup komoditas dari bahan baku, proses produksi harian, pengemasan bertingkat, hingga keluar dari gudang logistik.
3. **Compliance Ready:** Menyediakan gerbang data (Read-Only Portal) bagi auditor eksternal (seperti Bea Cukai untuk rokok, atau BPOM/MUI untuk industri lain) tanpa mengganggu operasional internal.
4. **Inventory Integrity:** Stok gudang selalu konsisten dengan scan QR, dokumen inbound/outbound, dan status lokasi — mencegah kebocoran distribusi dan selisih opname.

### Ruang Lingkup End-to-End (MVP)

```
[Supplier / Bea Cukai]
        │
        ▼
[Inbound Bahan Baku & Label Regulasi] ──► [Gudang RM]
        │
        ▼
[MES: Pelinting → QC → Packing → Agregasi QR]
        │
        ▼
[Inbound Barang Jadi (FG)] ──► [Putaway] ──► [Stok AVAILABLE]
        │
        ▼
[Outbound: SO/DO → Alokasi → Pick → Load Scan → Confirm]
        │
        ▼
[Customer / Distributor] (+ Retur opsional)
```

### Di Luar Ruang Lingkup MVP (Non-Goals)
* Integrasi resmi CEISA 4.0 / e-Faktur / ERP akuntansi penuh.
* Perencanaan produksi lanjut (MRP, capacity planning, APS).
* WMS otomatisasi robotik / ASRS.
* Marketplace B2B atau portal pelanggan self-service penuh.
* Modul payroll lengkap (cukup data hasil borongan sebagai input upah).

---

## 2. ARSITEKTUR DATA MULTI-PABRIK (GENERALISASI)
Untuk memastikan sistem dapat digunakan oleh pabrik non-rokok, penamaan entitas data diabstraksikan sebagai berikut:

| Istilah Spesifik Rokok | Abstraksi Sistem (General) | Karakteristik Data |
| :--- | :--- | :--- |
| Tembakau / Cengkeh | **Raw Material (Bahan Baku)** | Berbasis berat (Kg), volume, atau lot. |
| Pelinting / Borongan | **Operator Assembly Line** | Penghitungan upah berdasarkan hasil kerja layak. |
| Bungkus -> Slop -> Ball | **Multi-level Packaging Units** | Hirarki kemasan N-tier yang dapat dikonfigurasi. |
| Pita Cukai | **Regulatory Stamp / Serial Label** | Label bernilai legalitas/pajak khusus dari regulator. |
| Gudang penyiapan | **Finished Goods Warehouse** | Zona/rack, status stok, putaway. |
| Surat jalan | **Delivery Order / Shipping Manifest** | Manifes + scan outbound. |

### Prinsip Abstraksi Wajib
* Semua transaksi wajib membawa `tenant_id`.
* Semua unit kemasan FG wajib punya **QR unik** + relasi parent–child.
* Semua pergerakan stok wajib punya **dokumen sumber** (GRN, Transfer, DO, Adjustment, Return).
* Status stok dan lokasi adalah *source of truth* untuk ketersediaan outbound.

---

## 3. PERAN PENGGUNA (ROLES) & HAK AKSES

| Peran | Modul utama | Hak inti |
| :--- | :--- | :--- |
| **Tenant Admin** | Konfigurasi | SKU, hirarki kemasan, zona gudang, user, policy FIFO/FEFO |
| **Purchasing / Receiving** | Inbound RM | PO/ASN, GRN bahan baku, variance, lot |
| **Regulatory Custodian** | Label regulasi | Penerimaan & opname pita cukai / stamp |
| **Production Operator** | MES | Input hasil kerja, konsumsi RM ke lini |
| **QC Officer** | MES QC | Lolos vs reject |
| **Packing Operator** | MES Packing | Packing, pita cukai, QR, agregasi |
| **Warehouse Operator** | WMS | Receive FG, putaway, pick, stock opname |
| **Warehouse Supervisor** | WMS | Approve variance, hold/release, adjustment |
| **Logistics / Shipping** | Outbound | DO, load scan, confirm, POD |
| **Sales / Order Desk** | Outbound | Sales Order, partial ship, backorder |
| **Compliance Auditor (eksternal)** | Portal read-only | Lihat volume, stamp usage, stok — tanpa finansial |
| **Platform Super Admin** | SaaS ops | Provision tenant, billing meta (bukan data operasional pabrik) |

---

## 4. CAKUPAN FITUR UTAMA (MVP MODULES)

### Modul 1: Manajemen Tenant & Konfigurasi Produk
* **Tenant Isolation:** Pemisahan database atau skema data antar pabrik mitra. Pabrik A tidak boleh melihat data Pabrik B.
* **Dynamic Packaging Hierarchy:** Pengaturan hirarki kemasan per tenant.
  * *Contoh Rokok:* Batang -> Bungkus (isi 12/16/20) -> Slop (isi 10) -> Ball (isi 20 slop).
  * *Contoh FMCG:* Sachet -> Pack (isi 6) -> Kardus (isi 4 pack).
* **Master Data minimum:**
  * SKU / Product Variant
  * Unit of Measure (batang, bungkus, kg, liter, dll.)
  * Warehouse, Zone, Rack/Bin
  * Supplier, Customer, Carrier (opsional MVP)
  * Inventory policy per SKU: **FIFO** atau **FEFO** (jika ada expiry)
* **Konfigurasi status & aturan:**
  * Apakah FG dari produksi **auto-create inbound draft** saat Bal terbentuk.
  * Apakah putaway wajib sebelum stok `AVAILABLE`.
  * Toleransi variance inbound (% atau qty absolut).

---

### Modul 2: Tracking Produksi Harian (MES)
* **Pencatatan Bahan Masuk ke Lini:** Issue/konsumsi Raw Material dari Gudang RM ke area produksi (bukan sekadar catatan bebas — harus mengurangi stok RM).
* **Work-in-Progress (WIP) & QC Counter (dari Pelinting):**
  * Input hasil kerja pelinting/operator lini per shift/hari.
  * Pemisahan kuantitas wajib: **Hasil Lolos QC** (dasar upah borongan & masuk packing) vs **Hasil Reject** (tidak lanjut packing).
* **Packing & Pita Cukai:**
  * Hanya batang yang lolos QC yang masuk packing.
  * Saat packing, setiap bungkus dipasangi **Pita Cukai** (regulatory stamp) dan **label QR** sebelum diagregasi ke tingkat kemasan berikutnya.
  * Pemakaian nomor seri pita cukai dicatat dan mengurangi stok label regulasi.
* **Hirarki Kemasan SKT (konfigurasi default):**
  * **Bungkus:** isi **12 / 16 / 20 batang** (varian produk per SKU).
  * **Slop:** **10 bungkus** = 1 slop.
  * **Bal:** **20 slop** = 1 bal.
* **Packaging Aggregation (Metode Scanning QR):**
  * Setiap kenaikan tingkat kemasan wajib melakukan agregasi lewat **scan QR**.
  * Sistem menghasilkan internal **QR Code** unik untuk setiap unit kemasan (Bungkus, Slop, dan Bal).

#### Alur Produksi: Pelinting → QC → Packing → Scan QR → Agregasi

```
[Pelinting: Hasil Kerja Harian]
              │
              ▼
[QC: Catat Jumlah Lolos vs Reject]
              │
     ┌────────┴────────┐
     ▼                 ▼
[Reject]        [Lolos QC]
(tidak packing)        │
                       ▼
        [Packing: Bungkus + Pasang Pita Cukai]
        (varian: 12 / 16 / 20 batang per bungkus)
                       │
                       ▼
        [Tempel Label QR per Bungkus]
                       │
                       ▼
        [Scan QR: 10 Bungkus → Generate QR Slop]
                       │
                       ▼
        [Scan QR: 20 Slop → Generate QR Bal]
                       │
                       ▼
[Validasi Keunikan QR & Tenant ID]
                       │
                       ▼
[Data Tersimpan di Database Tenant (Terisolasi)]
                       │
                       ▼
[Handoff: Buat Inbound FG Draft / Transfer ke Gudang]
```

**Ringkasan langkah:**
1. Pelinting menyerahkan hasil kerja harian ke stasiun QC.
2. QC mencatat berapa yang **lolos** dan berapa yang **reject**; hanya yang lolos masuk packing.
3. Di packing, batang dikemas menjadi bungkus (12/16/20 batang sesuai SKU), **dipasangi pita cukai**, lalu **ditempeli label QR** unik per bungkus.
4. Operator **scan QR** 10 bungkus → sistem generate **1 QR Slop** (parent).
5. Operator **scan QR** 20 slop → sistem generate **1 QR Bal** (parent).
6. Sistem memvalidasi keunikan QR & `tenant_id`, lalu menyimpan relasi parent–child di database tenant yang terisolasi.
7. **(Baru di v2)** Saat unit tingkat tertinggi (Bal) terbentuk dan tervalidasi, sistem membuat **Inbound FG Draft** (atau Transfer Order produksi→gudang) berisi daftar QR Bal siap diterima gudang.

#### Aturan Handoff MES → WMS (wajib)
* Unit kemasan tingkat tertinggi yang belum di-receive gudang berstatus **`IN_PRODUCTION` / `PENDING_RECEIPT`** — **belum boleh** dialokasikan ke DO outbound.
* Setelah warehouse receive + (opsional) putaway selesai → status menjadi **`AVAILABLE`**.
* QR yang sudah di-agregasi ke parent tidak boleh di-scan outbound sebagai unit terpisah kecuali ada proses *break/disaggregate* resmi.

---

### Modul 3: Manajemen Gudang (WMS) — LENGKAP

Modul ini mencakup **dua jalur inbound** yang berbeda, plus lokasi, status stok, dan opname.

#### 3.1 Jenis Inbound
| Jenis | Sumber | Unit tipikal | Dokumen |
| :--- | :--- | :--- | :--- |
| **Inbound RM** | Supplier / transfer antar gudang | Lot, kg, karung, drum | PO / ASN → **GRN** |
| **Inbound Regulatory Label** | Bea Cukai / distributor resmi | Lembar/seri pita cukai | Dokumen resmi → **GRN Label** |
| **Inbound FG** | Area produksi (MES) | Bal / karton (QR) | Transfer/Inbound Draft → **GRN FG** |

#### 3.2 Inbound Bahan Baku (Raw Material)

**Tujuan:** Memastikan bahan baku masuk stok dengan lot, qty akurat, dan siap di-issue ke produksi.

**Alur:**

```
[Purchase Order / ASN (expected)]
              │
              ▼
[Gate / Dock Check-in] (opsional MVP: catat kendaraan & waktu)
              │
              ▼
[Goods Receipt (GRN)]
  - Scan/input lot & qty aktual
  - Bandingkan vs expected
              │
     ┌────────┴────────┐
     ▼                 ▼
[Within tolerance]  [Variance / Over-short]
     │                 │
     ▼                 ▼
[QC Hold?]      [Supervisor approve /
 (jika perlu)    reject / partial]
     │
     ▼
[Putaway ke Zone/Rack RM]
     │
     ▼
[Status: AVAILABLE]  (atau QUARANTINE jika hold)
```

**Fitur wajib:**
* **PO / ASN (minimal):** nomor referensi, supplier, SKU, qty expected, ETA.
* **GRN:** qty received, lot/batch, expiry (jika ada), foto/catatan (opsional), receiver_id, timestamp.
* **Variance handling:** selisih qty → status `PENDING_APPROVAL`; supervisor approve/reject/adjust.
* **Quarantine / Hold:** barang bisa `QUARANTINE` sampai QC release.
* **Putaway task:** sistem usulkan lokasi (aturan sederhana: zona RM + rack kosong / dedicated SKU); operator konfirmasi scan lokasi.
* **Issue ke produksi:** dokumen *Material Issue* mengurangi stok RM `AVAILABLE` dan mencatat konsumsi ke shift/batch produksi.

#### 3.3 Inbound Label Regulasi (Pita Cukai / Stamp)

**Tujuan:** Melacak aset bernilai legalitas secara ketat (bukan sekadar stok biasa).

**Fitur wajib:**
* Penerimaan berdasarkan dokumen resmi (nomor dokumen, rentang seri jika ada).
* Stok label: `RECEIVED` → `AVAILABLE` → `ISSUED_TO_PACKING` → `APPLIED` / `DAMAGED` / `RETURNED`.
* Stock opname khusus label (fisik vs sistem) dengan approval.
* Laporan pemakaian per periode untuk portal compliance.

#### 3.4 Inbound Barang Jadi (Finished Goods dari Produksi)

**Tujuan:** Memindahkan Bal/karton hasil agregasi QR dari produksi ke gudang penyiapan dengan jejak scan penuh.

**Alur:**

```
[MES: Bal + QR valid] ──► [Inbound FG Draft otomatis]
              │
              ▼
[Warehouse Receive]
  - Scan QR tingkat tertinggi (Bal/Karton)
  - Validasi: tenant, belum received, status PENDING_RECEIPT
              │
     ┌────────┴────────┐
     ▼                 ▼
[Scan OK]         [Mismatch / Unknown QR]
     │                 │
     ▼                 ▼
[Status: RECEIVED]  [Blok + alert supervisor]
     │
     ▼
[Putaway Task]
  - Scan QR barang + scan lokasi rack/bin
     │
     ▼
[Status: AVAILABLE]  ← baru boleh dialokasi outbound
```

**Fitur wajib:**
* Receive **per scan QR** (bukan input qty manual tanpa scan untuk FG ber-QR).
* Partial receive: sebagian Bal dari satu batch produksi boleh diterima bertahap; draft tetap terbuka sampai complete/cancel.
* Larangan double-receive QR yang sama.
* Putaway wajib (konfigurasi tenant) sebelum `AVAILABLE`.
* Relasi parent–child tetap utuh; lokasi dicatat di level unit yang di-putaway (biasanya Bal).

#### 3.5 Manajemen Lokasi (Rack / Zone)
* Hierarki lokasi: **Warehouse → Zone → Rack/Aisle → Bin**.
* Tipe zona: `RM`, `FG`, `QUARANTINE`, `STAGING_OUT`, `RETURNS`, `REGULATORY_VAULT`.
* Satu bin bisa dibatasi kapasitas (opsional MVP: soft warning).
* Inquiry: “QR X ada di mana?” dan “Bin Y berisi apa?”.

#### 3.6 State Machine Stok (Inventory Status)

Status berlaku per **stock unit** (QR untuk FG; lot-line untuk RM):

| Status | Arti | Boleh dialokasi DO? |
| :--- | :--- | :--- |
| `IN_PRODUCTION` | Masih di MES / packing | Tidak |
| `PENDING_RECEIPT` | Siap/menunggu receive gudang | Tidak |
| `RECEIVED` | Sudah di-scan masuk, belum putaway | Tidak (default) |
| `QUARANTINE` | Hold QC / investigasi | Tidak |
| `AVAILABLE` | Siap jual/kirim | **Ya** |
| `RESERVED` | Dialokasi ke DO/SO | Tidak untuk DO lain |
| `PICKED` | Sudah dipicking ke staging | Tidak |
| `LOADED` | Sudah di-scan ke truk | Tidak |
| `SHIPPED` | DO confirmed keluar | Tidak (keluar stok) |
| `IN_TRANSIT_RETURN` | Retur dalam perjalanan | Tidak |
| `DAMAGED` / `SCRAPPED` | Tidak layak | Tidak |

**Transisi utama FG:**

```
IN_PRODUCTION → PENDING_RECEIPT → RECEIVED → AVAILABLE
                                              │
                                              ├→ RESERVED → PICKED → LOADED → SHIPPED
                                              │
                                              └→ QUARANTINE → AVAILABLE (release)
                                                           → SCRAPPED
```

#### 3.7 Aturan Alokasi Stok (FIFO / FEFO)
* Default FG SKT: **FIFO** berdasarkan `received_at` (atau `produced_at` jika dikonfigurasi).
* Jika SKU punya `expiry_date`: **FEFO**.
* Alokasi mengunci unit QR spesifik (bukan hanya qty abstrak) agar traceability outbound tetap akurat.
* Over-allocation dilarang: `reserved_qty + requested` tidak boleh melebihi `available`.

#### 3.8 Stock Opname & Adjustment
* Cycle count per zona/rack atau per SKU.
* Hasil: `MATCH` / `VARIANCE`.
* Variance → draft adjustment → approval supervisor → posting.
* Adjustment wajib alasan + user + timestamp (audit trail).
* Opname pita cukai memakai alur approval lebih ketat (dual control jika dikonfigurasi).

#### 3.9 Transfer Internal
* Antar zona/gudang dalam tenant yang sama (mis. FG → STAGING_OUT, atau gudang A → gudang B).
* Scan keluar lokasi asal + scan masuk lokasi tujuan.
* Status sementara `IN_TRANSFER` sampai complete.

---

### Modul 4: Logistik & Distribusi (Outbound) — LENGKAP

#### 4.1 Tujuan Modul
Memastikan barang keluar gudang **sesuai order**, **sesuai QR yang dialokasi**, dan **tercatat** hingga konfirmasi pengiriman — mencegah salah muat dan kebocoran distribusi.

#### 4.2 Objek Dokumen
| Dokumen | Fungsi |
| :--- | :--- |
| **Sales Order (SO)** | Permintaan pelanggan: SKU, qty, tanggal kirim, alamat |
| **Delivery Order (DO) / Surat Jalan** | Manifes pengiriman aktual (bisa partial dari SO) |
| **Pick List** | Daftar unit/lokasi yang harus diambil |
| **Load Manifest** | Daftar QR yang wajib di-scan ke kendaraan |
| **POD (Proof of Delivery)** | Konfirmasi terima di tujuan (tanda tangan/foto/status) |
| **Return Merchandise Authorization (RMA)** | Retur dari pelanggan ke gudang |

#### 4.3 Alur Outbound End-to-End

```
[Sales Order dibuat / diimpor]
              │
              ▼
[Cek ketersediaan stok AVAILABLE]
              │
     ┌────────┴────────┐
     ▼                 ▼
[Cukup]            [Tidak cukup]
     │                 │
     ▼                 ▼
[Create DO]        [Partial DO + Backorder]
     │
     ▼
[Alokasi stok / Reserve QR (FIFO/FEFO)]
  Status unit: AVAILABLE → RESERVED
              │
              ▼
[Generate Pick List per Zone]
              │
              ▼
[Picking]
  - Scan lokasi + scan QR
  - Validasi QR ∈ reserved set
  Status: RESERVED → PICKED
              │
              ▼
[Staging Out / Packing Kirim] (opsional)
              │
              ▼
[Loading / Outbound Scan]
  - Scan QR ke truk vs Load Manifest
  - Tolak QR tidak ada di manifes
  - Tolak QR kurang/lebih
  Status: PICKED → LOADED
              │
              ▼
[Confirm Ship / Post DO]
  - Kurangi stok gudang
  Status: LOADED → SHIPPED
              │
              ▼
[POD / Closed]
```

#### 4.4 Fitur Wajib Outbound

**A. Sales Order & Delivery Order**
* SO berisi: customer, SKU lines, qty ordered, qty shipped, qty backordered, requested date.
* Satu SO dapat dipecah menjadi banyak DO (partial shipment).
* DO berisi: referensi SO, carrier/kendaraan, driver, seal number (opsional), daftar line + QR allocated.
* Status DO: `DRAFT` → `ALLOCATED` → `PICKING` → `STAGED` → `LOADING` → `SHIPPED` → `DELIVERED` / `CANCELLED`.

**B. Alokasi & Reservasi**
* Soft allocate by qty lalu hard allocate ke QR spesifik saat pick list digenerate (atau langsung hard allocate — konfigurasi tenant).
* Unallocate: jika DO dibatalkan, QR kembali `AVAILABLE`.
* Short pick: boleh partial dengan approval; sisa line jadi backorder.

**C. Picking**
* Mode MVP: **order picking** per DO (wave picking boleh fase berikutnya).
* Validasi scan: QR harus reserved untuk DO tersebut; lokasi harus cocok (warning jika beda, block jika policy ketat).
* Setelah semua line terpenuhi (atau partial approved) → lanjut loading.

**D. Outbound Scan (Loading)**
* Operator memindai setiap QR yang naik ke truk.
* Sistem membandingkan terhadap Load Manifest:
  * **Missing:** ada di manifes belum di-scan → tidak boleh confirm ship.
  * **Extra:** QR tidak di manifes → ditolak.
  * **Wrong SKU / wrong customer allocation** → ditolak.
* Konfirmasi ship hanya jika `scanned_set == manifest_set` (atau partial ship eksplisit dengan approval).

**E. Posting & Inventory Impact**
* Saat `SHIPPED`: stok keluar; QR tidak lagi di lokasi gudang; history menyimpan DO_id, vehicle, timestamp, user.
* Portal compliance dapat melihat volume keluar (tanpa harga jual).

**F. POD**
* MVP: status `DELIVERED` + catatan/waktu + nama penerima.
* Fase lanjut: foto, tanda tangan digital, geo-tag.

**G. Exception Handling**
* Scan mismatch → event log + notifikasi supervisor.
* DO cancel setelah partial pick → reverse putaway ke lokasi semula (task).
* Kerusakan saat picking → pindah status `DAMAGED`, alokasi ulang QR pengganti.

#### 4.5 Retur (RMA) — MVP Minimal
```
[Customer claim / RMA Draft]
        │
        ▼
[Approve RMA] → [Inbound Return Receive]
  - Scan QR kembali
  - Alasan: rusak / salah kirim / recall
        │
        ▼
[QUARANTINE] → QC decide → AVAILABLE / SCRAPPED
```
* QR yang pernah `SHIPPED` hanya boleh masuk lagi lewat RMA (bukan receive FG produksi).

#### 4.6 Anti-Kebocoran (Business Rules Kritis)
1. Tidak ada outbound tanpa DO.
2. Tidak ada confirm ship tanpa outbound scan lengkap (kecuali bypass role supervisor beralasan + audit log).
3. QR `SHIPPED` tidak bisa di-ship ulang.
4. QR beda `tenant_id` selalu ditolak.
5. Child QR yang masih terikat parent tidak bisa keluar sendiri tanpa *break hierarchy* resmi.

---

### Modul 5: Compliance Audit Portal (Read-Only Dashboard)
* Dashboard khusus untuk pihak ketiga (Contoh: Akun khusus petugas Pemeriksa Bea Cukai).
* **Keterbatasan Hak Akses:** Hanya dapat melihat ringkasan volume produksi, riwayat pemakaian Pita Cukai/Label Regulasi, dan sisa stok di gudang secara real-time tanpa akses ke data finansial rahasia pabrik.
* **Tambahan v2 (read-only):**
  * Volume inbound FG harian/mingguan.
  * Volume outbound (qty Bal/Slop) per periode.
  * Stok `AVAILABLE` vs `QUARANTINE`.
  * Jejak scan satu QR (genealogy parent–child) tanpa data harga/customer confidential jika tenant menonaktifkan detail pelanggan.

---

### Modul 6 (Pendukung MVP): Master Trace Inquiry & Notifikasi
* **Trace by QR:** tampilkan genealogy, status, lokasi, dokumen terkait (GRN, DO, RMA).
* **Trace by Lot RM:** ke batch produksi mana saja lot terpakai (forward); dari produk jadi ke lot mana (backward) — level MVP: best-effort via material issue links.
* **Notifikasi operasional:** variance inbound, scan mismatch outbound, stok menipis (threshold sederhana).

---

## 5. ALUR INTEGRASI MES ↔ WMS ↔ OUTBOUND (RINGKASAN OPERASIONAL)

```
 RM Inbound (GRN)          Regulatory Label Inbound
        │                            │
        ▼                            ▼
  Gudang RM AVAILABLE          Label AVAILABLE
        │                            │
        └──────────┬─────────────────┘
                   ▼
            MES Produksi + Packing
                   │
                   ▼
            Bal QR = PENDING_RECEIPT
                   │
                   ▼
            FG Receive + Putaway
                   │
                   ▼
            FG AVAILABLE ──► SO/DO ──► Reserve ──► Pick ──► Load ──► Ship
```

**Definisi “stok siap jual”:** hanya unit dengan status `AVAILABLE` di zona FG (bukan staging produksi).

---

## 6. KATALOG ENTITAS DATA INTI

| Entitas | Field kunci (ringkas) |
| :--- | :--- |
| `Tenant` | id, name, config_json |
| `User` / `Role` | id, tenant_id, role, credentials |
| `ProductSKU` | id, tenant_id, name, uom, packaging_profile_id, fifo/fefo |
| `PackagingUnit` | qr_code, tenant_id, sku_id, unit_level, parent_qr, status, location_id |
| `RegulatoryLabel` | serial/range, status, applied_to_qr |
| `Warehouse` / `Location` | id, type_zone, code, capacity |
| `StockLedger` | id, ref_doc, qr_or_lot, qty_delta, status_from/to, user, ts |
| `PurchaseOrder` / `ASN` | supplier, lines expected |
| `GoodsReceiptNote` | type (RM/FG/LABEL), lines, variance_flag |
| `MaterialIssue` | to_production_batch, lots, qty |
| `ProductionBatch` / `ShiftLog` | operator, qc_pass, qc_reject |
| `SalesOrder` | customer, lines, status |
| `DeliveryOrder` | so_id, lines, allocated_qrs, vehicle, status |
| `PickTask` | do_id, location, qr, status |
| `ReturnOrder` | rma_id, qrs, reason, disposition |
| `StocktakeSession` | scope, counts, adjustments |

Semua perubahan status material harus menulis **StockLedger** (append-only audit).

---

## 7. KEBUTUHAN NON-FUNGSIONAL

| Aspek | Target MVP |
| :--- | :--- |
| **Latency scan** | Konfirmasi scan < 500ms pada jaringan lokal pabrik (p95) |
| **Konkurensi** | Puluhan scanner simultan per tenant tanpa race double-receive |
| **Offline-first (mobile)** | Antrian scan lokal; sync saat online; conflict resolution: server wins + flag |
| **Keamanan** | Auth per user; RBAC; isolasi tenant ketat; audit log immutable |
| **Idempotensi** | Endpoint scan memakai `event_id` agar retry tidak double-post |
| **Observability** | Log terstruktur untuk setiap scan accept/reject |

---

## 8. KEBUTUHAN TEKNIS & STANDARDISASI KODE

Sistem wajib dibangun menggunakan prinsip rekayasa perangkat lunak modern untuk skalabilitas jangka panjang:

* **Backend Framework:** FastAPI (Python 3.12+) dengan pola pemrograman Asynchronous untuk menangani konkurensi tinggi dari ratusan scanner lapangan.
* **Data Validation & Safety:** Pydantic v2 untuk penegakan skema data dari input operator.
* **Database:** PostgreSQL dengan isolasi data multi-tenant tingkat skema (Schema-based multi-tenancy).
* **Frontend Mobile (Gudang/QC):** Flutter menggunakan pola state management BLoC/Riverpod untuk fungsionalitas pemindaian kamera barcode secara cepat dan luring sebagian (offline-first capability).
* **Frontend Admin/Web:** dashboard tenant admin + portal compliance (boleh React/Next atau setara; keputusan implementasi terpisah).
* **Design Pattern:** Menolak duplikasi kode (DRY), menjaga struktur modular dan independen antar komponen (SOLID), serta menyederhanakan alur logika (KISS).
* **Transactional integrity:** receive/allocate/ship memakai transaksi DB + unique constraint pada `qr_code` + status guards.

---

## 9. SKEMA VALIDASI DATA KRITIKAL (CONTOH)

### 9.1 Packaging Aggregation (dari PRD v1)

```python
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from datetime import datetime

class PackagingLogSchema(BaseModel):
    tenant_id: str = Field(..., description="ID Unik untuk pabrik mitra")
    operator_id: str = Field(..., description="ID Operator pencatat")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    unit_level: str = Field(..., description="Tingkat kemasan: BUNGKUS, SLOP, BALL, KARTON")
    parent_barcode: Optional[str] = Field(None, description="Barcode kemasan tingkat di atasnya")
    child_barcodes: List[str] = Field(..., description="Daftar barcode komponen di dalamnya")

    quantity_count: int = Field(..., ge=1, description="Jumlah unit yang lolos kualifikasi")
    regulatory_label_serial: Optional[str] = Field(None, description="Seri pita cukai/label pajak jika ada")

    @field_validator('unit_level')
    @classmethod
    def validate_unit_level(cls, v: str) -> str:
        allowed_levels = ['BUNGKUS', 'SLOP', 'BALL', 'KARTON', 'PACK', 'CASE']
        if v.upper() not in allowed_levels:
            raise ValueError(f"Tingkat kemasan tidak valid. Harus salah satu dari {allowed_levels}")
        return v.upper()
```

### 9.2 Inbound FG Receive Scan

```python
class InboundFGReceiveSchema(BaseModel):
    tenant_id: str
    operator_id: str
    event_id: str = Field(..., description="UUID idempotensi dari perangkat")
    grn_id: str
    qr_code: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class PutawayConfirmSchema(BaseModel):
    tenant_id: str
    operator_id: str
    event_id: str
    qr_code: str
    location_code: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
```

### 9.3 Outbound Load Scan

```python
class OutboundLoadScanSchema(BaseModel):
    tenant_id: str
    operator_id: str
    event_id: str
    delivery_order_id: str
    qr_code: str
    vehicle_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
```

### 9.4 GRN Raw Material Line

```python
class GRNRawMaterialLineSchema(BaseModel):
    sku_id: str
    lot_number: str
    qty_expected: float = Field(..., ge=0)
    qty_received: float = Field(..., ge=0)
    uom: str
    expiry_date: Optional[datetime] = None
    variance_reason: Optional[str] = None
```

---

## 10. KRITERIA PENERIMAAN (ACCEPTANCE CRITERIA)

### AC-MES
* [ ] QC pass/reject tercatat; reject tidak bisa masuk packing.
* [ ] Agregasi 10 bungkus → 1 slop dan 20 slop → 1 bal hanya via scan QR valid.
* [ ] QR duplikat / beda tenant ditolak.
* [ ] Pembentukan Bal membuat inbound FG draft otomatis.

### AC-Inbound RM
* [ ] GRN dapat menerima partial vs ASN/PO.
* [ ] Variance di atas toleransi membutuhkan approval sebelum `AVAILABLE`.
* [ ] Putaway mencatat lokasi; inquiry lokasi lot berhasil.
* [ ] Material issue ke produksi mengurangi stok RM.

### AC-Inbound FG
* [ ] Scan receive Bal mengubah `PENDING_RECEIPT` → `RECEIVED`.
* [ ] Double-receive QR yang sama ditolak.
* [ ] Putaway mengubah ke `AVAILABLE` dan mengisi `location_id`.
* [ ] Unit belum `AVAILABLE` tidak muncul sebagai kandidat alokasi DO.

### AC-Outbound
* [ ] DO tidak bisa ship jika ada QR manifes yang belum di-scan.
* [ ] Scan QR di luar manifes ditolak.
* [ ] Partial SO menghasilkan backorder untuk sisa qty.
* [ ] Cancel DO mengembalikan QR `RESERVED`/`PICKED` ke `AVAILABLE` (via prosedur reverse).
* [ ] Setelah `SHIPPED`, stok gudang berkurang dan QR tidak bisa di-ship ulang.

### AC-Compliance
* [ ] Auditor tidak melihat harga, HPP, atau upah.
* [ ] Auditor melihat volume produksi, pemakaian stamp, dan stok ringkas.

### AC-Multi-tenant
* [ ] Seluruh query dipaksa filter `tenant_id`; uji negatif lintas-tenant gagal.

---

## 11. EPIC & PRIORITAS IMPLEMENTASI (USULAN)

| Prioritas | Epic | Catatan |
| :--- | :--- | :--- |
| P0 | Tenant, auth, SKU, packaging hierarchy | Fondasi |
| P0 | MES QC + packing + QR aggregation | Inti pitching SKT |
| P0 | FG inbound receive + putaway + status | Melengkapi jejak ke gudang |
| P0 | Outbound DO + allocate + load scan + ship | Anti-kebocoran |
| P1 | RM inbound GRN + material issue | Stok bahan baku utuh |
| P1 | Regulatory label stock + opname | Compliance |
| P1 | Compliance read-only portal | Pitching Bea Cukai |
| P2 | RMA/retur, wave pick, POD advanced | Pasca-MVP |
| P2 | Offline sync tangguh + conflict UI | Lapangan |

---

## 12. LAYAR / WIREFRAME MINIMUM (UNTUK FIGMA)

1. Login & pilih gudang/zona kerja  
2. MES: input hasil pelinting + QC  
3. MES: packing + scan agregasi  
4. WMS: daftar inbound FG draft + scan receive  
5. WMS: putaway scan barang + lokasi  
6. WMS: inquiry QR / lokasi  
7. Outbound: form SO/DO  
8. Outbound: pick list + scan pick  
9. Outbound: load scan + progress manifes  
10. Outbound: confirm ship  
11. Admin: master lokasi & toleransi variance  
12. Portal auditor: dashboard volume & stok (read-only)  

---

## 13. GLOSARIUM

| Istilah | Arti |
| :--- | :--- |
| **ASN** | Advanced Shipping Notice — pemberitahuan barang akan datang |
| **GRN** | Goods Receipt Note — berita acara penerimaan barang |
| **SO** | Sales Order — pesanan penjualan |
| **DO** | Delivery Order / surat jalan |
| **POD** | Proof of Delivery |
| **RMA** | Return Merchandise Authorization |
| **FIFO / FEFO** | First In First Out / First Expired First Out |
| **Putaway** | Penempatan barang ke lokasi simpan setelah receive |
| **Hard allocation** | Penguncian unit QR spesifik ke sebuah DO |

---

## 14. LAMPIRAN: CHECKLIST KELENGKAPAN vs PRD v1

| Celah yang diidentifikasi di v1 | Ditutup di v2? |
| :--- | :---: |
| Inbound hanya FG singkat | Ya — RM + Label + FG |
| Tidak ada putaway & status stok | Ya |
| Tidak ada GRN / variance / quarantine | Ya |
| Tidak ada SO → alokasi → pick → load | Ya |
| Tidak ada reservasi & FIFO/FEFO | Ya |
| Tidak ada POD & retur | Ya (MVP minimal) |
| Tidak ada handoff MES→WMS eksplisit | Ya |
| Tidak ada acceptance criteria | Ya |
| Tidak ada katalog entitas & state machine | Ya |

---

*Dokumen ini menggantikan kedalaman operasional Modul 3 & 4 pada PRD v1 tanpa mengubah arah strategis multi-tenant MES + WMS + compliance read-only.*
