# Alur Aplikasi Logisphere — Django Backend

Dokumen ini menjelaskan **alur operasional** aplikasi Django Logisphere berdasarkan implementasi aktual di `backend/`. Untuk kebutuhan bisnis lengkap, lihat juga [PRD2.md](../PRD2.md) dan [PRD_DJANGO.md](../PRD_DJANGO.md).

**Panduan khusus owner pabrik:** [OWNER.md](./OWNER.md) — onboarding, cabang, pekerja, tagihan, dan dashboard owner.

**Peta CRUD operasional (lapangan):** [FIELD.md](./FIELD.md) — entitas yang bisa dibuat dari UI per role.

---

## 1. Gambaran Umum

Logisphere adalah sistem **MES + WMS multi-tenant** untuk pelacakan produksi dan gudang. Satu instalasi melayani banyak pabrik (tenant) dengan data terisolasi per user login.

**Rantai operasional inti:**

```
MES (Produksi)  →  WMS (Gudang)  →  Outbound (Logistik)  →  Portal Audit
```

**Traceability QR tiga tingkat:**

```
BUNGKUS  →  SLOP  →  BAL
```

Setiap level adalah `PackagingUnit` dengan hierarki `parent` → `children`. Pita cukai (`RegulatoryLabel`) terhubung ke unit bungkus.

---

## 2. Arsitektur & Isolasi Tenant

```mermaid
flowchart TB
    subgraph Login
        U[User login]
    end

    subgraph Middleware
        TM[TenantMiddleware]
    end

    subgraph Request
        RT[request.tenant = user.tenant]
        GT[get_request_tenant]
        Q[Query filter tenant=...]
    end

    U --> TM --> RT --> GT --> Q
```

| Komponen | Lokasi | Fungsi |
|----------|--------|--------|
| `Tenant` | `apps/tenants/models.py` | Profil cabang: nama, kode cabang, kebijakan FIFO/putaway |
| `TenantMembership` | `apps/tenants/models.py` | Relasi user ↔ cabang (`is_owner`, `is_primary`) |
| `TenantMiddleware` | `apps/tenants/middleware.py` | Set `request.tenant` dari user + session cabang aktif |
| `resolve_active_tenant()` | `apps/tenants/utils.py` | Cabang aktif dari session switcher atau membership primary |
| `get_request_tenant()` | `apps/tenants/middleware.py` | Tenant untuk filter query operasional |
| Filter query | Semua view operasional | `Model.objects.filter(tenant=tenant)` |

**Catatan implementasi saat ini:**
- Cabang aktif untuk modul MES/WMS/Outbound ditentukan oleh **session switcher** topbar + `TenantMembership`.
- Owner dapat punya banyak cabang; pekerja di-assign per cabang via membership.
- Kebijakan tenant (`fifo_policy`, `putaway_required`, `variance_tolerance_pct`) dapat diatur di **Master Lokasi** dan **di-enforce** saat alokasi DO (FIFO/FEFO, putaway) serta inbound RM (variance → karantina + notifikasi).
- Toggle modul & sub-fitur per cabang: **Master Lokasi → Pengaturan modul** (lihat `apps/tenants/module_registry.py`).

---

## 3. Peran Pengguna & Navigasi

### 3.1 Daftar Role

| Role | Username demo | Halaman utama |
|------|---------------|---------------|
| `platform_admin` | `superadmin` | `/` (Dashboard Platform) |
| `tenant_owner` | `owner1` … `owner5` | `/` (Dashboard Owner) · `/cabang/` |
| `tenant_admin` | `admin` | `/master/lokasi/` (cabang `o1-cab01`) |
| `qc_officer` | `qc` | `/mes/qc/` |
| `packing_operator` | `packing` | `/mes/packing/` |
| `whoperatorowner1` | `warehouse` | `/wms/inbound/` |
| `logistics` | `logistics` | `/outbound/so/` |
| `auditor` | `auditor` | `/portal/audit/` |

Password semua akun demo: **`Logisphere123!`**

Seed: **5 owner × 10 cabang** (50 tenant), **20 record** per entitas per cabang. Kode cabang contoh: `o1-cab01`, `o5-cab10`.

### 3.2 Grup Akses Modul

```
MES_ROLES      = qc_officer, packing_operator, tenant_owner, tenant_admin, platform_admin
WMS_ROLES      = warehouse, tenant_owner, tenant_admin, platform_admin
OUTBOUND_ROLES = logistics, tenant_owner, tenant_admin, platform_admin
AUDITOR_ROLES  = auditor, platform_admin
ADMIN_ROLES    = tenant_owner, tenant_admin, platform_admin
```

`is_superuser` selalu lolos pengecekan `@role_required`.

### 3.3 Peta Menu Sidebar

| Menu | URL | Role yang melihat menu |
|------|-----|------------------------|
| Dashboard | `/` | Semua role operasional + auditor |
| Platform · Kelola Pabrik | `/platform/pabrik/` | `platform_admin` |
| Platform · Billing | `/platform/billing/` | `platform_admin` |
| Cabang Pabrik | `/cabang/` | `tenant_owner` |
| Tim Pekerja | `/cabang/pekerja/` | `tenant_owner` |
| Tagihan | `/cabang/tagihan/` | `tenant_owner` |
| MES · Pelinting + QC | `/mes/qc/` | MES + Admin |
| MES · Packing + QR | `/mes/packing/` | MES + Admin |
| WMS · Inbound FG | `/wms/inbound/` | WMS + Admin (jika modul aktif) |
| WMS · Putaway | `/wms/putaway/` | WMS + Admin |
| WMS · Inquiry QR | `/wms/inquiry/` | WMS + MES + Outbound + Auditor + Admin |
| Outbound · SO / DO | `/outbound/so/` | Outbound + Admin |
| Outbound · Picking | `/outbound/pick/` | Outbound + WMS + Admin |
| Outbound · Load Scan | `/outbound/load/` | Outbound + Admin |
| Outbound · Confirm Ship | `/outbound/ship/` | Outbound + Admin |
| Admin · Master SKU | `/master/sku/` | Admin |
| Admin · Master Lokasi | `/master/lokasi/` | Admin |
| Bantuan & FAQ | `/help/` | Semua (termasuk `#owner` untuk owner) |
| Portal Audit | `/portal/audit/` | Auditor + superuser (nav) |
| Django Admin | `/admin/` | `is_staff=True` |

---

## 4. Alur Bisnis End-to-End

```mermaid
flowchart LR
    subgraph MES["MES — Produksi"]
        B[ProductionBatch<br/>QC pass/reject]
        P[PackagingUnit<br/>BUNGKUS→SLOP→BAL]
        L[RegulatoryLabel<br/>pita cukai]
        B --> P
        L --> P
    end

    subgraph WMS["WMS — Gudang"]
        D[InboundFGDraft]
        R[Receive scan BAL]
        PT[PutawayTask]
        S[Stok AVAILABLE<br/>+ lokasi]
        D -.-> R
        R --> PT --> S
    end

    subgraph OUT["Outbound — Logistik"]
        SO[SalesOrder]
        DO[DeliveryOrder]
        PK[Pick]
        LD[Load]
        SH[Confirm Ship]
        SO --> DO --> PK --> LD --> SH
    end

    subgraph AUDIT["Compliance"]
        PA[Portal Audit<br/>read-only]
    end

    P -->|PENDING_RECEIPT| R
    S -->|RESERVED| DO
    SH -->|SHIPPED| PA
```

### Urutan operasional ideal

| # | Tahap | Aktor | Output |
|---|-------|-------|--------|
| 1 | Input hasil pelinting & QC | QC officer | `ProductionBatch` tercatat |
| 2 | Packing & agregasi QR | Packing operator | Hierarki `PackagingUnit` + label terpasang |
| 3 | Handoff ke gudang | Sistem / MES | Bal berstatus `PENDING_RECEIPT` |
| 4 | Receive inbound FG | Warehouse | Bal → `RECEIVED` |
| 5 | Putaway ke rak | Warehouse | Bal → `AVAILABLE` + `location` |
| 6 | Buat Sales Order | Logistics | `SalesOrder` |
| 7 | Alokasi & buat DO | Logistics / Admin | `DeliveryOrder` + line |
| 8 | Pick | Warehouse / Logistics | Unit → `PICKED` |
| 9 | Load ke kendaraan | Logistics | Unit → `LOADED` |
| 10 | Confirm ship | Logistics | DO → `SHIPPED`, unit → `SHIPPED` |
| 11 | Audit | Auditor Bea Cukai | Lihat agregasi read-only |

---

## 5. State Machine Entitas Utama

### 5.1 PackagingUnit (inti traceability)

```mermaid
stateDiagram-v2
    [*] --> IN_PRODUCTION
    IN_PRODUCTION --> PENDING_RECEIPT : selesai packing
    PENDING_RECEIPT --> RECEIVED : inbound receive scan ✅
    RECEIVED --> AVAILABLE : putaway confirm ✅
    AVAILABLE --> RESERVED : alokasi DO ⏳
    RESERVED --> PICKED : pick scan ⏳
    PICKED --> LOADED : load scan ⏳
    LOADED --> SHIPPED : confirm ship ✅
    AVAILABLE --> QUARANTINE : karantina
```

| Status | Arti |
|--------|------|
| `IN_PRODUCTION` | Sedang diproduksi / dikemas |
| `PENDING_RECEIPT` | Menunggu receive gudang |
| `RECEIVED` | Sudah di-scan receive |
| `AVAILABLE` | Tersedia di lokasi rak |
| `RESERVED` | Dialokasikan ke delivery order |
| `PICKED` | Sudah di-pick |
| `LOADED` | Sudah dimuat kendaraan |
| `SHIPPED` | Sudah dikirim |
| `QUARANTINE` | Karantina |

✅ = diimplementasi di UI operasional &nbsp;|&nbsp; ⏳ = hanya di seed / Django Admin

### 5.2 RegulatoryLabel (pita cukai)

```
RECEIVED → AVAILABLE → ISSUED → APPLIED
                              ↘ DAMAGED
```

Saat ini **read-only** di halaman MES Packing; perubahan status via seed atau Django Admin.

### 5.3 InboundFGDraft

```
OPEN → PARTIAL → COMPLETE
```

Tracking dokumen inbound. Receive scan **mengupdate** `received_bal` dan status draft (`OPEN` / `PARTIAL` / `COMPLETE`) via `inbound_service.receive_bal_unit`.

### 5.4 PutawayTask

```
QUEUED → IN_PROGRESS → DONE
```

Konfirmasi putaway di UI mengubah task terkait menjadi `DONE`.

### 5.5 SalesOrder

```
OPEN → PARTIAL → FULFILLED
```

CRUD penuh tersedia di `/outbound/so/`. Transisi status SO otomatis saat **confirm ship** (`qty_shipped`, `FULFILLED` / `PARTIAL`).

### 5.6 DeliveryOrder

```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> ALLOCATED : alokasi ⏳
    ALLOCATED --> PICKING : mulai pick ⏳
    PICKING --> LOADING : selesai pick ⏳
    LOADING --> SHIPPED : confirm ship ✅
```

| Status | Arti |
|--------|------|
| `DRAFT` | Draft |
| `ALLOCATED` | Stok sudah dialokasikan |
| `PICKING` | Sedang picking |
| `LOADING` | Sedang dimuat |
| `SHIPPED` | Sudah dikirim |

---

## 6. Alur per Modul (Detail)

### 6.1 Dashboard — `/`

| | |
|---|---|
| **Role** | MES, WMS, Outbound, Auditor, Admin |
| **Fungsi** | Ringkasan statistik tenant: jumlah batch, bal per status, SO terbuka, dll. |
| **Aksi** | Read-only |

---

### 6.2 MES · Pelinting + QC — `/mes/qc/`

| | |
|---|---|
| **Role** | `qc_officer`, `packing_operator`, Admin |
| **Entitas** | `ProductionBatch` |

**Alur:**

```mermaid
sequenceDiagram
    actor QC as QC Officer
    participant UI as /mes/qc/
    participant DB as ProductionBatch

    QC->>UI: Isi form batch (operator, shift, gross, pass, reject)
    UI->>DB: Create / Update / Delete
    Note over DB: status selalu "POSTED"
```

| Operasi | Status |
|---------|--------|
| Create batch | ✅ |
| List + filter + pagination | ✅ |
| Update batch | ✅ |
| Delete batch | ✅ |
| Auto-create PackagingUnit | ❌ belum |

**Filter:** `q` (batch no / operator), `status`

---

### 6.3 MES · Packing + QR — `/mes/packing/`

| | |
|---|---|
| **Role** | MES + Admin |
| **Entitas** | `PackagingUnit` (BUNGKUS), `RegulatoryLabel` |

**Alur:** Tampilan read-only dua panel — daftar bungkus dengan pita cukai, dan daftar label regulasi.

| Operasi | Status |
|---------|--------|
| Lihat bungkus + label | ✅ |
| Filter QR, SKU, status pita | ✅ |
| Buat/edit bungkus atau label | ❌ belum (gunakan Django Admin) |

---

### 6.4 WMS · Inbound FG — `/wms/inbound/`

| | |
|---|---|
| **Role** | `warehouse`, Admin |
| **Entitas** | `PackagingUnit` (BAL), `InboundFGDraft` |

**Alur receive:**

```mermaid
sequenceDiagram
    actor WH as Warehouse
    participant UI as /wms/inbound/
    participant DB as PackagingUnit

    WH->>UI: Scan QR bal
    UI->>DB: Cari unit_level=BAL, status=PENDING_RECEIPT
    alt valid
        DB->>DB: status → RECEIVED
        UI-->>WH: Sukses
    else tidak valid
        UI-->>WH: Error
    end
```

| Operasi | Status |
|---------|--------|
| Scan receive bal | ✅ `PENDING_RECEIPT` → `RECEIVED` |
| List draft inbound | ✅ read-only |
| List bal pending receive | ✅ read-only |
| Update InboundFGDraft | ❌ belum |

**Filter draft:** `q`, `status` &nbsp;|&nbsp; **Filter pending:** `pq`

---

### 6.5 WMS · Putaway — `/wms/putaway/`

| | |
|---|---|
| **Role** | `warehouse`, Admin |
| **Entitas** | `PackagingUnit`, `PutawayTask`, `Location` |

**Alur konfirmasi:**

```mermaid
sequenceDiagram
    actor WH as Warehouse
    participant UI as /wms/putaway/
    participant DB as PackagingUnit + PutawayTask

    WH->>UI: Scan QR + kode lokasi
    UI->>DB: Cari unit & lokasi di tenant
    alt ditemukan
        DB->>DB: unit.status → AVAILABLE, assign location
        DB->>DB: PutawayTask → DONE
        UI-->>WH: Sukses
    else tidak ditemukan
        UI-->>WH: Error
    end
```

| Operasi | Status |
|---------|--------|
| Konfirmasi putaway | ✅ |
| List task + filter | ✅ |
| Validasi status unit sebelumnya | ❌ belum (menerima QR apa pun) |

**Filter:** `q`, `status`

---

### 6.6 WMS · Inquiry QR — `/wms/inquiry/`

| | |
|---|---|
| **Role** | WMS, MES, Outbound, Auditor, Admin |
| **Fungsi** | Lookup traceability: unit, lokasi, label, children (agregasi hierarki) |
| **Aksi** | Read-only |

---

### 6.7 Outbound · SO / DO — `/outbound/so/`

| | |
|---|---|
| **Role** | `logistics`, Admin |
| **Entitas** | `SalesOrder`, `DeliveryOrder` |

**Alur Sales Order:**

```mermaid
flowchart TD
    A[Buka /outbound/so/] --> B{Form SO}
    B -->|Create| C[Simpan SalesOrder baru]
    B -->|Update| D[Edit SO existing]
    B -->|Delete| E[Hapus SO]
    A --> F[List DO terkait - read only]
```

| Operasi | Status |
|---------|--------|
| CRUD Sales Order | ✅ |
| CRUD Delivery Order + alokasi | ✅ |
| Pick scan | ✅ |
| Load scan | ✅ |
| Confirm ship + update SO | ✅ |

**Filter SO:** `q`, `status` &nbsp;|&nbsp; **Filter DO:** `do_q`, `do_status`

---

### 6.8 Outbound · Picking — `/outbound/pick/`

| | |
|---|---|
| **Role** | `logistics`, `warehouse`, Admin |
| **Fungsi** | Tampilkan DO `PICKING` + scan pick mengubah status unit |
| **Aksi** | Scan QR bal → `PICKED`; semua selesai → DO `LOADING` |

---

### 6.9 Outbound · Load Scan — `/outbound/load/`

| | |
|---|---|
| **Role** | `logistics`, Admin |
| **Fungsi** | Tampilkan DO `LOADING` + scan load |
| **Aksi** | Scan QR bal → `LOADED` |

---

### 6.10 Outbound · Confirm Ship — `/outbound/ship/`

| | |
|---|---|
| **Role** | `logistics`, Admin |
| **Entitas** | `DeliveryOrder`, `PackagingUnit` |

**Alur:**

```mermaid
sequenceDiagram
    actor LG as Logistics
    participant UI as /outbound/ship/
    participant DO as DeliveryOrder
    participant U as PackagingUnit

    LG->>UI: Klik Confirm Ship
    UI->>DO: Ambil DO pertama status=LOADING
    DO->>DO: status → SHIPPED, shipped_at = now
    loop setiap line
        U->>U: status → SHIPPED
    end
```

| Operasi | Status |
|---------|--------|
| Confirm ship DO LOADING | ✅ |
| Update qty_shipped di SO | ✅ |

---

### 6.11 Admin · Master Lokasi — `/master/lokasi/`

| | |
|---|---|
| **Role** | `tenant_owner`, `tenant_admin`, `platform_admin` |
| **Entitas** | `Location` (+ relasi `Warehouse`) |

| Operasi | Status |
|---------|--------|
| CRUD lokasi | ✅ |
| Filter zone, gudang, pencarian | ✅ |

---

### 6.12 Portal Audit — `/portal/audit/`

| | |
|---|---|
| **Role** | `auditor`, Admin (via decorator), superuser (nav) |
| **Fungsi** | Agregasi read-only: count bal per status, total QC pass, shipped count, daftar pita cukai |
| **Batasan** | Tanpa data finansial, tanpa aksi write |

---

### 6.13 Django Admin — `/admin/`

| | |
|---|---|
| **Role** | `is_staff=True` (superadmin, owner, admin di seed) |
| **Fungsi** | CRUD penuh semua entitas: Tenant, User, SKU, Warehouse, Supplier, Customer, Label, Batch, PackagingUnit, InboundFGDraft, PutawayTask, SalesOrder, DeliveryOrder, DeliveryOrderLine |

Digunakan untuk operasi yang belum ada form di UI operasional (generate QR, koreksi manual edge case).

---

## 7. Diagram Relasi Data

```mermaid
erDiagram
    Tenant ||--o{ User : has
    Tenant ||--o{ ProductSKU : has
    Tenant ||--o{ Warehouse : has
    Warehouse ||--o{ Location : contains
    Tenant ||--o{ Supplier : has
    Tenant ||--o{ Customer : has
    Tenant ||--o{ RegulatoryLabel : has
    Tenant ||--o{ ProductionBatch : has
    ProductSKU ||--o{ ProductionBatch : produces
    ProductionBatch ||--o{ InboundFGDraft : generates
    ProductionBatch ||--o{ PackagingUnit : contains
    PackagingUnit ||--o{ PackagingUnit : parent_child
    PackagingUnit }o--|| RegulatoryLabel : label_on_bungkus
    PackagingUnit }o--o| Location : stored_at
    PackagingUnit ||--o{ PutawayTask : has
    Customer ||--o{ SalesOrder : places
    ProductSKU ||--o{ SalesOrder : ordered
    SalesOrder ||--o{ DeliveryOrder : fulfills
    DeliveryOrder ||--o{ DeliveryOrderLine : contains
    DeliveryOrderLine }o--|| PackagingUnit : ships
```

---

## 8. Data Demo & Cara Uji Flow

### 8.1 Seed

```bash
cd backend
python manage.py seed_demo --force
```

Membuat:

- **5 owner** (`owner1` … `owner5`), masing-masing **10 cabang** (50 tenant total)
- **20 record** per entitas utama per cabang (SKU, batch, customer, SO/DO, dll.)
- Pekerja demo di cabang `o1-cab01`: `admin`, `qc`, `packing`, `whoperatorowner1`, `logistics`, `auditor`
- Ledger tagihan platform per cabang × periode (billing)

### 8.2 Contoh QR di seed

| Level | Pola QR | Contoh (cabang `o1-cab01`) |
|-------|---------|----------------------------|
| Bungkus | `{kode}-B-*` | `o1cab01-B-00001` |
| Slop | `{kode}-S-*` | `o1cab01-S-00001` |
| Bal | `{kode}-BAL-*` | `o1cab01-BAL-00001` |

### 8.3 Skenario uji manual

| Langkah | User | URL | Aksi |
|---------|------|-----|------|
| 0 | `owner1` | `/cabang/` | Kelola cabang · switcher topbar |
| 0b | `owner1` | `/cabang/pekerja/` | Buat / assign pekerja |
| 0c | `owner1` | `/cabang/tagihan/` | Pantau tagihan platform |
| 1 | `qc` | `/mes/qc/` | Buat atau edit batch produksi |
| 2 | `packing` | `/mes/packing/` | Lihat bungkus & pita cukai |
| 3 | `whoperatorowner1` | `/wms/inbound/` | Scan bal `PENDING_RECEIPT` |
| 4 | `whoperatorowner1` | `/wms/putaway/` | Scan QR + kode lokasi |
| 5 | `logistics` | `/outbound/so/` | Buat Sales Order baru |
| 6 | `logistics` | `/outbound/so/` | Buat DO dari SO · ubah status ke PICKING/LOADING |
| 7 | `logistics` | `/outbound/ship/` | Confirm ship |
| 8 | `auditor` | `/portal/audit/` | Verifikasi agregasi shipped |
| 9 | `superadmin` | `/platform/billing/` | Tagihkan & tandai lunas |

---

## 9. Ringkasan: UI vs Model

| Kemampuan | Model DB | UI Operasional | Django Admin |
|-----------|:--------:|:--------------:|:------------:|
| QC batch CRUD | ✅ | ✅ | ✅ |
| Pita cukai CRUD | ✅ | ✅ | ✅ |
| Generate QR packing | ✅ | ✅ | ✅ |
| Inbound receive | ✅ | ✅ | ✅ |
| Inbound draft (auto) | ✅ | ✅ | ✅ |
| Putaway confirm | ✅ | ✅ | ✅ |
| Inquiry QR | ✅ | ✅ | — |
| Customer CRUD | ✅ | ✅ | ✅ |
| Warehouse CRUD | ✅ | ✅ | ✅ |
| Master lokasi CRUD | ✅ | ✅ | ✅ |
| Master SKU CRUD | ✅ | ✅ | ✅ |
| Sales Order CRUD | ✅ | ✅ | ✅ |
| Delivery Order CRUD | ✅ | ✅ | ✅ |
| Pick / load scan | ✅ | ✅ | ✅ |
| Confirm ship + SO update | ✅ | ✅ | ✅ |
| Portal audit | ✅ | ✅ | — |
| Supplier CRUD | ✅ | ❌ | ✅ |

---

## 10. File Kunci di Codebase

| Area | Path |
|------|------|
| URL routing | `apps/operations/urls.py`, `config/urls.py`, `apps/tenants/urls.py`, `apps/tenants/owner_urls.py` |
| Views operasional | `apps/operations/views.py` |
| Dashboard owner | `apps/operations/owner_dashboard.py` |
| Dashboard platform | `apps/tenants/platform_dashboard.py` |
| Views tenant / owner | `apps/tenants/views.py` |
| Views pekerja owner | `apps/accounts/worker_views.py` |
| Billing | `apps/billing/views.py`, `apps/billing/services.py` |
| Models & status enum | `apps/operations/models.py`, `apps/tenants/models.py`, `apps/billing/models.py` |
| Role guard | `apps/operations/decorators.py`, `apps/tenants/decorators.py` |
| Pagination & filter | `apps/operations/listing.py` |
| Tenant utils | `apps/tenants/utils.py`, `apps/tenants/middleware.py` |
| Seed demo | `apps/operations/management/commands/seed_demo.py` |
| Panduan owner | `OWNER.md`, `templates/help/index.html` (#owner) |
| Layout & navigasi | `templates/layouts/app.html` |

---

## 11. Pengembangan Berikutnya

Lihat **[STATUS.md](./STATUS.md)** untuk matriks **sudah vs belum** yang terkini.

Inti MES → WMS → Outbound → Supply → POD/retur sudah di UI. Sisa utama: offline PDA, laporan compliance mendalam, modul P2 (planning, analytics, SSO, dll.) — lihat `PRD_DJANGO.md`.

**Scan lapangan:** kamera, PDA, scanner gun — ✅. **API mobile:** receive, putaway, pick, load, confirm ship — ✅ (JWT).

Lihat [FIELD.md](./FIELD.md) untuk peta CRUD lengkap.

---

*Terakhir diperbarui berdasarkan kode di branch saat ini. Lihat [README.md](./README.md) untuk cara menjalankan server.*
