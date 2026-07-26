# Audit log & matriks CRUD

Setiap **create**, **update**, dan **arsip (soft delete)** dari UI operasional dicatat di tabel `audit_auditlog` (lihat Django Admin → Audit logs).

## Soft delete

- Data yang di-“hapus” dari UI **tetap di database** (`is_deleted=True`, `deleted_at`, `deleted_by`).
- Daftar operasional hanya menampilkan baris aktif (`is_deleted=False`).
- Kode unik (SKU, SO, PO, …) bisa dipakai lagi setelah arsip karena constraint unik hanya untuk baris aktif.

## Matriks per resource

Role: `tenant_owner`, `tenant_admin`, `platform_admin` = **Admin** · `qc_officer` = **QC** · `packing_operator` = **Packing** · `warehouse` = **Gudang** · `logistics` = **Logistik** · `auditor` = **Auditor**

| Resource | Create | Read (list/detail UI) | Update | Soft delete |
|----------|--------|----------------------|--------|-------------|
| `product_sku` | Admin | Admin, QC, Packing, Gudang, Logistik, Auditor | Admin | Admin |
| `customer` | Admin | Admin, Logistik, Auditor | Admin | Admin |
| `warehouse` | Admin | Admin, Gudang, Auditor | Admin | Admin |
| `location` | Admin | Admin, Gudang, Auditor | Admin | Admin |
| `supplier` | Admin* | Admin, Auditor | Admin* | Admin* |
| `production_batch` | QC, Admin | QC, Packing, Auditor | QC, Admin | QC, Admin |
| `regulatory_label` | Packing, Admin | QC, Packing, Auditor | Packing, Admin | Packing, Admin |
| `sales_order` | Logistik, Admin | Logistik, Admin, Auditor | Logistik, Admin | Logistik, Admin |
| `delivery_order` | Logistik, Admin | Logistik, Admin, Auditor | Logistik, Admin† | Logistik, Admin† |
| `raw_material` | Admin | Admin, Gudang, QC, Packing, Auditor | Admin | Admin |
| `purchase_order` | Admin* | Admin, Gudang, Auditor | Admin* | Admin |
| `material_request` | Owner, Admin | Owner, Admin, Auditor | Owner, Admin | Admin |
| `material_issue` | QC, Admin | QC, Admin, Auditor | QC, Admin | Admin |
| `tenant_module` | — | Admin | Admin | — |

\* Supplier eksternal + procurement: perlu delegasi supply (`user_can_manage_supply`) kecuali owner/platform admin.

† DO berstatus **SHIPPED** tidak bisa diubah atau diarsipkan dari UI.

## Implementasi

- App: `apps/audit/`
- Matriks: `apps/audit/permissions.py` (`CRUD_MATRIX`, `require_crud`, `user_can_crud`)
- Helper views: `apps/audit/view_helpers.py`
- Mixin model: `apps/audit/mixins.py` (`SoftDeleteMixin`)

## Isolasi per gudang (FG)

Dalam satu cabang, stok fisik dan outbound dikunci per **gudang FG**:

- **SO** wajib memilih gudang asal (FG).
- **DO** mengikuti gudang SO; alokasi stok hanya dari bal `AVAILABLE` di lokasi gudang itu.
- **Inbound / putaway / inquiry** operator gudang scoped ke **gudang FG aktif** (session).
- **Pick / load / ship** filter DO per gudang aktif (jika dipilih).

Switcher gudang di header (jika cabang punya lebih dari satu gudang FG).

**Owner / admin cabang / auditor:** default **Semua gudang** (data lintas gudang FG). Bisa memfilter satu gudang lewat dropdown header.

**Operator gudang (`warehouse`):** terkunci satu gudang FG aktif.

*Terakhir diperbarui: Juli 2026*
