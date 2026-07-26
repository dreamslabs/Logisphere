# Panduan Owner Pabrik — Logisphere

Dokumen ini menjelaskan **alur kerja owner pabrik** (`tenant_owner`) di Logisphere: dari login, mengelola banyak cabang, tim pekerja, tagihan platform, hingga mengawasi operasional MES → WMS → Outbound.

Untuk detail teknis modul operasional, lihat [FLOW.md](./FLOW.md). Untuk peta CRUD lapangan, lihat [FIELD.md](./FIELD.md). Untuk setup server dan kredensial demo, lihat [README.md](./README.md).

**FAQ interaktif di aplikasi:** Bantuan & FAQ → [Owner Pabrik](/help/#owner) (chatbot juga mengarah ke bagian ini).

---

## 1. Siapa Owner dan Tugasnya?

**Owner pabrik** adalah pemilik bisnis yang memakai platform Logisphere. Satu akun owner dapat mengelola **beberapa cabang pabrik** (tenant). Setiap cabang punya data operasional terpisah: SKU, batch QC, stok QR, sales order, dan tagihan.

| Tugas owner | Bukan tugas owner (delegasi ke pekerja) |
|-------------|----------------------------------------|
| Membuka cabang baru | Input batch QC harian |
| Mengatur tim & penempatan cabang | Scan receive / putaway |
| Memantau dashboard & tagihan | Picking, loading, confirm ship |
| Mengatur master SKU & lokasi (bisa langsung atau via tenant admin) | Menandai tagihan lunas (superadmin platform) |
| Berpindah cabang aktif via switcher | |

Owner **tidak** mengelola tenant milik owner lain. Isolasi data dijamin lewat `TenantMembership` dengan flag `is_owner=True`.

---

## 2. Konsep Penting

```mermaid
flowchart TB
    subgraph Platform["Platform Logisphere"]
        SA[Superadmin]
        CFG[Tarif Rp/batang]
    end

    subgraph Owner["Owner (Anda)"]
        O[Akun owner1]
    end

    subgraph Cabang["Cabang / Tenant"]
        C1[Cabang Jakarta]
        C2[Cabang Surabaya]
        C3[Cabang ...]
    end

    subgraph Pekerja["Tim pekerja"]
        W1[QC · warehouse · logistics ...]
    end

    SA -->|atur tarif & tagihkan| CFG
    CFG -->|ledger per cabang × bulan| C1
    CFG --> C2
    O -->|owner membership| C1
    O --> C2
    O --> C3
    O -->|buat & assign| W1
    W1 -->|membership pekerja| C1
    W1 --> C2
```

| Istilah | Arti |
|---------|------|
| **Tenant / cabang** | Satu pabrik atau cabang operasional; entitas `Tenant` di database |
| **Kode cabang** | Identitas unik (`slug`), contoh: `o1-cab01` |
| **Cabang aktif** | Cabang yang dipilih di switcher topbar; semua modul MES/WMS/Outbound memfilter data cabang ini |
| **Membership** | Relasi user ↔ cabang; owner punya `is_owner=True`, pekerja `is_owner=False` |
| **Ledger tagihan** | Tagihan platform per cabang per bulan (`2026-07`) berdasarkan batang lolos QC |

---

## 3. Alur dari Awal (Onboarding Owner)

```mermaid
sequenceDiagram
    participant SA as Superadmin platform
    participant O as Owner
    participant Sys as Logisphere

  Note over SA: Opsional — superadmin buat pabrik pertama
    SA->>Sys: /platform/pabrik/ → Tambah pabrik + assign owner
    SA->>O: Kirim username & password

    O->>Sys: Login /login/
    O->>Sys: Dashboard Owner (/)

    alt Owner buat cabang sendiri
        O->>Sys: /cabang/ → Tambah cabang
        Sys->>Sys: Owner otomatis jadi owner cabang baru
    end

    O->>Sys: /cabang/pekerja/ → Buat akun pekerja per divisi
    O->>Sys: Assign cabang ke pekerja

    O->>Sys: Master SKU & Lokasi (per cabang aktif)
    O->>Sys: Pekerja jalankan MES → WMS → Outbound

    loop Setiap bulan
        Sys->>Sys: Hitung batang QC → ledger tagihan
        SA->>O: Superadmin menagihkan (status Ditagihkan)
        O->>Sys: Owner lihat di /cabang/tagihan/
        O->>SA: Bayar ke platform (di luar sistem)
        SA->>Sys: Superadmin tandai Lunas
    end
```

### Langkah praktis

1. **Login** di `/login/` dengan akun role `tenant_owner`.
2. **Buka dashboard** di `/` — ringkasan semua cabang Anda (QC, tagihan, DO, per cabang).
3. **Tambah cabang** (jika perlu) di `/cabang/` → **+ Tambah cabang**.
4. **Pilih cabang aktif** di dropdown topbar (switcher pabrik).
5. **Siapkan master data** di cabang aktif: Master SKU (`/master/sku/`) dan Master Lokasi (`/master/lokasi/`).
6. **Buat tim** di `/cabang/pekerja/` — assign role dan cabang.
7. **Pantau operasional** via dashboard dan modul MES/WMS/Outbound (owner punya akses semua modul).
8. **Pantau tagihan** di `/cabang/tagihan/` dan notifikasi di topbar.

---

## 4. Navigasi Menu (Sidebar)

| Menu | URL | Fungsi untuk owner |
|------|-----|------------------|
| Dashboard | `/` | KPI lintas cabang, grafik QC, ringkasan tagihan |
| Pelinting + QC | `/mes/qc/` | Input / kelola batch (owner bisa, biasanya QC officer) |
| Packing + QR | `/mes/packing/` | Lihat hierarki QR |
| Inbound FG | `/wms/inbound/` | Receive (jika modul aktif di cabang) |
| Putaway | `/wms/putaway/` | Konfirmasi penempatan rak |
| Inquiry QR | `/wms/inquiry/` | Lacak unit QR |
| SO / DO | `/outbound/so/` | Sales order & delivery order |
| Picking · Load · Ship | `/outbound/pick/` … | Alur outbound |
| **Cabang Pabrik** | `/cabang/` | Daftar & kelola cabang |
| **Tim Pekerja** | `/cabang/pekerja/` | Buat & assign pekerja |
| **Delegasi** | `/cabang/delegasi/` | Owner sebagai supplier · delegasi bahan ke tenant admin |
| **Tagihan** | `/cabang/tagihan/` | Riwayat & tunggakan platform |
| Master SKU | `/master/sku/` | Produk per cabang aktif |
| Master Lokasi | `/master/lokasi/` | Rak, zona, kebijakan inbound |
| Bantuan & FAQ | `/help/` | Panduan per modul |

Menu **Cabang Pabrik**, **Tim Pekerja**, **Delegasi**, dan **Tagihan** hanya tampil untuk owner (dan superadmin).

---

## 4b. Delegasi — Owner sebagai supplier

Owner bisa **sekaligus memasok bahan baku** ke cabang miliknya (mis. tembakau, wrapper dari gudang pusat owner), bukan hanya mengawasi bisnis.

**URL:** `/cabang/delegasi/`

### Profil supplier owner

| Pengaturan | Fungsi |
|------------|--------|
| Owner memasok bahan baku | Aktifkan jika Anda yang supply ke cabang |
| Nama / kode supplier | Tampil di master **Supplier** cabang (default `OWNER-SUPPLY`) |

### Delegasi per cabang

| Toggle | Arti |
|--------|------|
| **Terima supply owner** | Cabang ini menerima bahan dari Anda; sistem buat supplier OWNER di cabang |
| **Delegasi ke tenant admin** | Tenant admin cabang boleh kelola **Master Supplier** (`/master/supplier/`) |

Tenant admin **tanpa** delegasi tidak bisa mengubah data supplier — hanya owner atau admin yang sudah didelegasikan.

**Alur tipikal:**

1. Owner aktifkan **memasok bahan baku** + isi nama supplier
2. Centang cabang yang terima supply + centang **delegasi ke tenant admin**
3. Tenant admin di cabang itu mengisi / memantau supplier & (nantinya) inbound bahan baku
4. Owner tetap bisa mengubah delegasi kapan saja

---

## 5. Mengelola Cabang

### 5.1 Daftar cabang

- URL: **`/cabang/`**
- Menampilkan semua cabang di mana Anda adalah owner (`is_owner=True`).
- Kolom: nama, kode cabang, batch, anggota, status, aksi **Kelola** / **Aktifkan**.

### 5.2 Tambah cabang baru

- URL: **`/cabang/baru/`**
- Isi: nama cabang, **kode cabang** (huruf kecil, tanpa spasi), profil industri (mis. SKT).
- Setelah simpan: Anda otomatis menjadi owner cabang tersebut dan cabang itu dijadikan **cabang aktif**.

### 5.3 Edit cabang

- URL: **`/cabang/<id>/`**
- Ubah nama, kode cabang, profil industri.
- **Arsip cabang** — nonaktifkan cabang (toggle `owner_branch_archive` di Master Lokasi).
- **Pengaturan modul & kebijakan** — di **Master Lokasi** (`/master/lokasi/`): matikan grup (MES, WMS, Outbound, Supply, Keuangan) atau sub-fitur (POD, retur, wave, FIFO/FEFO, packing realistis, dll.) per cabang.
- Tombol **Jadikan cabang aktif** untuk berpindah konteks operasional.

### 5.4 Switcher cabang (topbar)

Jika Anda punya lebih dari satu cabang, dropdown di header memungkinkan berpindah **cabang aktif** tanpa logout.

- Data di MES, WMS, Outbound, dan Master Admin mengikuti **cabang yang dipilih**.
- Dashboard owner (`/`) tetap menampilkan **agregasi semua cabang** Anda.

---

## 6. Mengelola Tim Pekerja

### 6.1 Buat pekerja

- URL: **`/cabang/pekerja/`**
- Form: username, email, password (min. 10 karakter), **role**, **cabang penempatan** (boleh beberapa), operator code (opsional).

Role yang bisa Anda assign:

| Role | Tugas operasional |
|------|-------------------|
| Tenant Admin | Master data, oversight operasional |
| QC Officer | Input batch pelinting + QC |
| Packing Operator | Packing & QR |
| Warehouse | Inbound receive, putaway |
| Logistics | SO, DO, pick, load, ship |
| Auditor | Portal audit read-only |

**Penting:** Pekerja hanya bisa login ke cabang yang Anda centang. Data tidak bocor ke owner lain di platform.

### 6.2 Edit penempatan cabang

- URL: **`/cabang/pekerja/<id>/`**
- Ubah cabang assignment atau **nonaktifkan** akun pekerja.

### 6.3 Alur delegasi operasional

```mermaid
flowchart LR
    O[Owner]
    subgraph CabangA[Cabang aktif]
        QC[QC Officer]
        PK[Packing]
        WH[Warehouse]
        LG[Logistics]
    end

    O -->|setup SKU & lokasi| CabangA
    O -->|buat akun| QC
    O -->|buat akun| PK
    O -->|buat akun| WH
    O -->|buat akun| LG

    QC -->|batch QC| PK
    PK -->|QR BAL| WH
    WH -->|stok AVAILABLE| LG
    LG -->|SHIPPED| Audit
```

Owner biasanya **mengawasi** via dashboard; pekerja menjalankan langkah harian di modul sesuai role.

---

## 7. Tagihan Platform

Owner membayar **biaya platform** ke superadmin berdasarkan produksi QC (batang lolos), bukan tagihan ke customer/pelanggan Anda.

### 7.1 Cara dihitung

```
Tagihan periode = jumlah batang lolos QC (qc_pass) × tarif platform (Rp/batang)
```

- Periode = kalender bulan, format `YYYY-MM` (contoh: `2026-07`).
- Tarif default: **Rp 75/batang** — diatur superadmin di `/platform/billing/`.
- Satu **ledger** per cabang per bulan.

### 7.2 Status tagihan

```mermaid
stateDiagram-v2
    [*] --> Terbuka: batch QC tercatat
    Terbuka --> Ditagihkan: superadmin menagihkan
    Ditagihkan --> Lunas: superadmin tandai lunas
```

| Status | Arti untuk owner |
|--------|------------------|
| **Terbuka** | Periode berjalan atau belum ditagihkan |
| **Ditagihkan** | Invoice resmi — menunggu pembayaran Anda ke platform |
| **Lunas** | Sudah dibayar dan ditandai superadmin |

**Pembayaran bulan ini tidak menutup tunggakan bulan lama.** Setiap periode punya ledger dan status sendiri.

### 7.3 Halaman tagihan owner

- URL: **`/cabang/tagihan/`**
- Ringkasan: tunggakan, tagihan bulan berjalan, total sudah lunas.
- Tabel per cabang × periode: batang QC, tarif, nominal, status.

### 7.4 Notifikasi

Saat superadmin menandai tagihan **Ditagihkan**, owner cabang tersebut mendapat notifikasi di **ikon bell** topbar. Buka **Tagihan** untuk detail; notifikasi ditandai dibaca saat Anda membuka halaman tagihan.

Owner **tidak** bisa mengubah status tagihan di UI — hubungi superadmin atau bayar sesuai instruksi platform.

---

## 8. Dashboard Owner

URL: **`/`** (setelah login sebagai owner)

| Bagian | Kegunaan |
|--------|----------|
| KPI cabang & pekerja | Jumlah cabang, tim, QC bulan ini, reject rate |
| KPI tagihan | Tunggakan, tagihan berjalan, bal siap kirim, DO aktif |
| Grafik tren QC | 6 bulan terakhir, semua cabang Anda |
| Grafik QC per cabang | Perbandingan cabang bulan ini |
| Status tagihan & DO | Snapshot operasional |
| Tabel ringkasan per cabang | QC, pekerja, bal, DO, tagihan periode berjalan |
| Batch terbaru | Jejak produksi lintas cabang |

Gunakan dashboard untuk **monitoring harian**; detail operasional ada di modul MES/WMS/Outbound.

---

## 9. Alur Operasional End-to-End (Perspektif Owner)

Urutan ideal dari produksi hingga kirim — owner memastikan master data dan tim siap; pekerja menjalankan langkah:

| # | Tahap | Siapa | Hasil |
|---|-------|-------|-------|
| 1 | Master SKU & lokasi siap | Owner / Tenant Admin | Produk & rak terdefinisi |
| 2 | Input QC batch | QC Officer | `ProductionBatch` |
| 3 | Packing & QR (Bungkus→Slop→Bal) | Packing Operator | `PackagingUnit` |
| 4 | Handoff ke gudang | Sistem | Bal `PENDING_RECEIPT` |
| 5 | Receive inbound | Warehouse | Bal `RECEIVED` |
| 6 | Putaway | Warehouse | Bal `AVAILABLE` + lokasi |
| 7 | Sales Order | Logistics | `SalesOrder` |
| 8 | Delivery Order + alokasi | Logistics | `DeliveryOrder` |
| 9 | Pick → Load → Ship | Warehouse / Logistics | `SHIPPED` |
| 10 | Audit (opsional) | Auditor | Read-only compliance |

Traceability QR: setiap **BAL** bisa ditelusuri ke batch, SKU, lokasi, dan DO melalui **Inquiry QR**.

---

## 10. API & Login Mobile

Owner dapat memakai JWT untuk integrasi atau aplikasi mobile:

```bash
curl -X POST http://localhost:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"owner1","password":"Logisphere123!"}'
```

Response menyertakan `role` dan daftar `tenants` (cabang yang boleh diakses).

| Endpoint | Keterangan |
|----------|------------|
| `POST /api/auth/token/` | Login → access + refresh token |
| `POST /api/auth/token/refresh/` | Perbarui access token |
| `GET /api/auth/me/` | Profil + daftar cabang |

Web UI memakai session login di `/login/`; switcher cabang tetap berlaku di session browser.

---

## 11. Akun Demo (Seed)

Password semua akun demo: **`Logisphere123!`**

| Username | Cabang | Keterangan |
|----------|--------|------------|
| `owner1` … `owner5` | 10 cabang per owner | Slug: `o1-cab01` … `o5-cab10` |
| `admin`, `qc`, `packing`, … | Cabang `o1-cab01` | Pekerja contoh milik owner1 |

Seed data:

```bash
cd backend
.venv/bin/python manage.py seed_demo --force
```

---

## 12. FAQ Singkat

**Saya punya banyak cabang — data operasional campur?**  
Tidak. Setiap cabang terisolasi. Switcher topbar menentukan cabang aktif untuk modul operasional. Dashboard owner mengagregasi semua cabang Anda saja.

**Bisa satu pekerja di dua cabang saya?**  
Ya. Centang beberapa cabang saat buat/edit pekerja.

**Siapa yang menagih saya?**  
Superadmin platform di `/platform/billing/`. Anda hanya melihat dan memantau di `/cabang/tagihan/`.

**Owner bisa hapus cabang?**  
Tidak dari UI owner saat ini. Hubungi superadmin platform.

**Modul Inbound tidak muncul?**  
Cabang aktif mungkin menonaktifkan Inbound FG. Edit di `/cabang/<id>/` atau Master Lokasi → pengaturan modul.

**Lupa password pekerja?**  
Reset via Django Admin (`/admin/`) jika Anda punya akses staff, atau hubungi superadmin.

---

## 13. Peta URL Owner (Cepat)

| URL | Nama halaman |
|-----|----------------|
| `/` | Dashboard Owner |
| `/cabang/` | Daftar cabang |
| `/cabang/baru/` | Tambah cabang |
| `/cabang/<id>/` | Detail / edit cabang |
| `/cabang/pekerja/` | Tim pekerja |
| `/cabang/delegasi/` | Delegasi supply & tenant admin |
| `/cabang/tagihan/` | Tagihan platform |
| `/master/sku/` | Master SKU (cabang aktif) |
| `/master/lokasi/` | Master Lokasi (cabang aktif) |
| `/help/` | Bantuan & FAQ |

---

*Dokumen ini mengikuti implementasi di `backend/` per Juli 2026. Jika UI berubah, verifikasi terhadap `apps/tenants/owner_urls.py` dan template di `templates/owner/`.*
