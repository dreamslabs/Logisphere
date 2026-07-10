# ANALISIS BISNIS & PRODUCT REQUIREMENT DOCUMENT (PRD)
**Nama Proyek:** Core-Trace-ERP  
**Konsep Sistem:** Multi-Tenant Manufacturing Execution System (MES) & Warehouse Management System (WMS)  

---

## BAGIAN 1: ANALISIS STRATEGIS & VALIDASI BISNIS

### 1.1 Pergeseran Sudut Pandang (Pivot Strategy)
Alih-alih membangun aplikasi spesifik untuk Bea Cukai (yang berbenturan dengan birokrasi ketat dan sistem CEISA 4.0), proyek ini dialihkan menjadi **Internal WMS & Production Tracking System (Mini ERP Industri)** dengan model arsitektur *Multi-Tenant*. 

**Keuntungan Strategis:**
* **Pasar Jauh Lebih Luas:** Tidak hanya terbatas pada pabrik rokok (SKT), tetapi siap dikomersialkan ke berbagai industri manufaktur lain (FMCG, garmen, makanan-minuman, farmasi) dengan perubahan konfigurasi minimal.
* **Kemandirian Regulasi:** Sistem fokus membenahi tata kelola internal pabrik (manajemen stok, HPP, borongan). Kepatuhan terhadap Bea Cukai/regulator dicapai cukup dengan menyediakan gerbang pantau *Read-Only*.
* **Skalabilitas Produk:** Dibangun sekali sebagai produk SaaS (Software-as-a-Service), sehingga satu basis kode dapat melayani banyak pabrik (tenant) secara terisolasi.

### 1.2 Langkah Taktis Menghadapi "Modal Dulu"
1. **Gunakan Prototype First:** Jangan menulis kode backend/frontend penuh terlebih dahulu. Gunakan PRD di bawah ini untuk membuat *High-Fidelity Wireframe* (misal di Figma) sebagai modal Pak Bobby melakukan *pitching* ke pabrik mitra.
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
* **Solusi / Fitur:** ringkas alur Pelinting → QC → Packing + Pita Cukai → Scan QR → Slop/Bal → Gudang.
* **Compliance / Audit Portal:** highlight portal *read-only* untuk Bea Cukai (volume produksi, pemakaian pita cukai, stok) — tanpa data finansial pabrik.
* **Tentang / Kontak:** identitas perusahaan/produk + CTA hubungi Pak Bobby / tim.

**Batasan penting:**
* Website ini **bukan** klaim bahwa sistem sudah terintegrasi resmi dengan CEISA 4.0.
* Fokus: tata kelola internal pabrik + gerbang pantau read-only untuk auditor.
* Konten & visual harus siap dipakai pitching tanpa menyesatkan secara regulasi.

---

## BAGIAN 2: PRODUCT REQUIREMENT DOCUMENT (PRD)

## 1. PENDAHULUAN & TUJUAN STRATEGIS
Dokumen ini mendefinisikan kebutuhan untuk sistem pelacakan produksi dan manajemen gudang multi-tenant. Sistem ini dirancang secara modular agar dapat diadopsi pertama kali oleh industri Sigaret Kretek Tangan (SKT/Rokok), namun memiliki abstraksi data yang fleksibel sehingga dapat diterapkan pada manufaktur industri lain dengan perubahan konfigurasi minimal.

### Tujuan Utama:
1. **Multi-Tenancy:** Satu infrastruktur sistem dapat digunakan oleh banyak perusahaan pabrik secara terisolasi dan aman.
2. **End-to-End Traceability:** Melacak siklus hidup komoditas dari bahan baku, proses produksi harian, pengemasan bertingkat, hingga keluar dari gudang logistik.
3. **Compliance Ready:** Menyediakan gerbang data (Read-Only Portal) bagi auditor eksternal (seperti Bea Cukai untuk rokok, atau BPOM/MUI untuk industri lain) tanpa mengganggu operasional internal.

---

## 2. ARSITEKTUR DATA MULTI-PABRIK (GENERALISASI)
Untuk memastikan sistem dapat digunakan oleh pabrik non-rokok, penamaan entitas data diabstraksikan sebagai berikut:

| Istilah Spesifik Rokok | Abstraksi Sistem (General) | Karakteristik Data |
| :--- | :--- | :--- |
| Tembakau / Cengkeh | **Raw Material (Bahan Baku)** | Berbasis berat (Kg), volume, atau lot. |
| Pelinting / Borongan | **Operator Assembly Line** | Penghitungan upah berdasarkan hasil kerja layak. |
| Bungkus -> Slop -> Ball | **Multi-level Packaging Units** | Hirarki kemasan N-tier yang dapat dikonfigurasi. |
| Pita Cukai | **Regulatory Stamp / Serial Label** | Label bernilai legalitas/pajak khusus dari regulator. |

---

## 3. CAKUPAN FITUR UTAMA (MVP MODULES)

### Modul 1: Manajemen Tenant & Konfigurasi Produk
* **Tenant Isolation:** Pemisahan database atau skema data antar pabrik mitra. Pabrik A tidak boleh melihat data Pabrik B.
* **Dynamic Packaging Hierarchy:** Pengaturan hirarki kemasan per tenant.
  * *Contoh Rokok:* Batang -> Bungkus (isi 12/16/20) -> Slop (isi 10) -> Ball (isi 20 slop).
  * *Contoh FMCG:* Sachet -> Pack (isi 6) -> Kardus (isi 4 pack).

### Modul 2: Tracking Produksi Harian (MES)
* **Pencatatan Bahan Masuk:** Input log penggunaan Bahan Baku (Raw Material) ke area produksi.
* **Work-in-Progress (WIP) & QC Counter (dari Pelinting):**
  * Input hasil kerja pelinting/operator lini per shift/hari.
  * Pemisahan kuantitas wajib: **Hasil Lolos QC** (dasar upah borongan & masuk packing) vs **Hasil Reject** (tidak lanjut packing).
* **Packing & Pita Cukai:**
  * Hanya batang yang lolos QC yang masuk packing.
  * Saat packing, setiap bungkus dipasangi **Pita Cukai** (regulatory stamp) dan **label QR** sebelum diagregasi ke tingkat kemasan berikutnya.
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
```

**Ringkasan langkah:**
1. Pelinting menyerahkan hasil kerja harian ke stasiun QC.
2. QC mencatat berapa yang **lolos** dan berapa yang **reject**; hanya yang lolos masuk packing.
3. Di packing, batang dikemas menjadi bungkus (12/16/20 batang sesuai SKU), **dipasangi pita cukai**, lalu **ditempeli label QR** unik per bungkus.
4. Operator **scan QR** 10 bungkus → sistem generate **1 QR Slop** (parent).
5. Operator **scan QR** 20 slop → sistem generate **1 QR Bal** (parent).
6. Sistem memvalidasi keunikan QR & `tenant_id`, lalu menyimpan relasi parent–child di database tenant yang terisolasi.

### Modul 3: Manajemen Gudang (WMS)
* **Penerimaan Barang Jadi (Inbound Log):** Pindai barcode kemasan tertinggi (Karton/Ball) saat masuk dari ruang produksi ke gudang penyiapan.
* **Manajemen Lokasi (Rack/Zone):** Pemetaan lokasi stok barang berdasarkan zona gudang.
* **Stock Opname & Regulasi:** Fitur pencatatan stok khusus untuk label bernilai (seperti stock opname fisik Pita Cukai yang diterima dari dokumen resmi).

### Modul 4: Logistik & Distribusi (Outbound)
* **Pencatatan Surat Jalan (Delivery Order):** Manajemen manifest pengiriman barang.
* **Pindai Keluar (Outbound Scan):** Memastikan barang yang dimuat ke truk kurir sesuai dengan manifes pesanan untuk mencegah kebocoran distribusi.

### Modul 5: Compliance Audit Portal (Read-Only Dashboard)
* Dashboard khusus untuk pihak ketiga (Contoh: Akun khusus petugas Pemeriksa Bea Cukai).
* **Keterbatasan Hak Akses:** Hanya dapat melihat ringkasan volume produksi, riwayat pemakaian Pita Cukai/Label Regulasi, dan sisa stok di gudang secara real-time tanpa akses ke data finansial rahasia pabrik.

---

## 4. KEBUTUHAN TEKNIS & STANDARDISASI KODE

Sistem wajib dibangun menggunakan prinsip rekayasa perangkat lunak modern untuk skalabilitas jangka panjang:

* **Backend Framework:** FastAPI (Python 3.12+) dengan pola pemrograman Asynchronous untuk menangani konkurensi tinggi dari ratusan scanner lapangan.
* **Data Validation & Safety:** Pydantic v2 untuk penegakan skema data dari input operator.
* **Database:** PostgreSQL dengan isolasi data multi-tenant tingkat skema (Schema-based multi-tenancy).
* **Frontend Mobile (Gudang/QC):** Flutter menggunakan pola state management BLoC/Riverpod untuk fungsionalitas pemindaian kamera barcode secara cepat dan luring sebagian (offline-first capability).
* **Design Pattern:** Menolak duplikasi kode (DRY), menjaga struktur modular dan independen antar komponen (SOLID), serta menyederhanakan alur logika (KISS).

---

## 5. UNIT TEST SCHEMAS (CONTOH VALIDASI DATA KRITIKAL)

Berikut adalah contoh implementasi skema validasi Pydantic v2 untuk memastikan data pelacakan kemasan bertingkat tidak korup saat dikirim oleh perangkat operator lapangan:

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