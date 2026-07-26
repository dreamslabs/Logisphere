from datetime import date, datetime, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.billing.models import BillingNotification, PlatformBillingConfig, TenantBillingLedger
from apps.billing.services import sync_all_ledgers
from apps.operations.models import (
    Customer,
    DeliveryOrder,
    DeliveryOrderLine,
    InboundFGDraft,
    Location,
    OpsNotification,
    PackagingUnit,
    ProductionBatch,
    ProductSKU,
    ProofOfDelivery,
    PutawayTask,
    RegulatoryLabel,
    ReturnOrder,
    ReturnOrderLine,
    SalesOrder,
    StockAdjustment,
    Supplier,
    Warehouse,
)
from apps.tenants.models import Tenant, TenantMembership

UserModel = get_user_model()

DEMO_PASSWORD = "Logisphere123!"
DEMO_WH_OPERATOR_USERNAME = "whoperatorowner1"

NUM_OWNERS = 5
BRANCHES_PER_OWNER = 10
RECORDS_PER_ENTITY = 20

OWNER_COMPANIES = [
    "PT Kretek Mitra Utama",
    "PT Nusantara Tobacco",
    "PT Surya Kretek Jaya",
    "PT Pelita Agung",
    "PT Berkah Mandiri",
]

BRANCH_CITIES = [
    "Jakarta",
    "Surabaya",
    "Bandung",
    "Medan",
    "Semarang",
    "Makassar",
    "Palembang",
    "Denpasar",
    "Yogyakarta",
    "Balikpapan",
]


class Command(BaseCommand):
    help = (
        f"Seed database demo: {NUM_OWNERS} owner × {BRANCHES_PER_OWNER} cabang, "
        f"{RECORDS_PER_ENTITY} record per entitas utama"
    )

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Hapus data demo lalu seed ulang")

    @transaction.atomic
    def handle(self, *args, **options):
        marker_exists = Tenant.objects.filter(slug="o1-cab01").exists()
        if marker_exists and not options["force"]:
            self.stdout.write(
                self.style.WARNING("Data demo sudah ada. Gunakan --force untuk seed ulang.")
            )
            return

        if options["force"]:
            self._clear()

        self._create_superadmin()
        owners = self._create_owners_and_branches()
        self._ensure_legacy_owner_alias(owners[0][0], owners[0][1])

        for owner_idx, (owner_user, branches) in enumerate(owners, start=1):
            for branch_idx, tenant in enumerate(branches, start=1):
                self._seed_tenant_data(tenant, owner_idx, branch_idx)

        self._create_demo_workers(owners[0][1][0])
        self._ensure_billing()

        total_branches = Tenant.objects.count()
        total_owners = UserModel.objects.filter(role=User.Role.TENANT_OWNER).count()
        self.stdout.write(
            self.style.SUCCESS(
                f"Seed selesai: {total_owners} owner, {total_branches} cabang, "
                f"{RECORDS_PER_ENTITY} record/entitas per cabang."
            )
        )
        self._print_credentials()

    def _clear(self):
        self._clear_supply()
        try:
            from apps.label_inbound.models import LabelInboundDocument, LabelInboundLine

            LabelInboundLine.objects.all().delete()
            LabelInboundDocument.objects.all().delete()
        except ImportError:
            pass
        ProofOfDelivery.objects.all().delete()
        ReturnOrderLine.objects.all().delete()
        ReturnOrder.objects.all().delete()
        StockAdjustment.objects.all().delete()
        OpsNotification.objects.all().delete()
        from apps.audit.models import AuditLog

        AuditLog.objects.all().delete()
        BillingNotification.objects.all().delete()
        TenantBillingLedger.objects.all().delete()
        DeliveryOrderLine.objects.all().delete()
        DeliveryOrder.all_objects.all().delete()
        SalesOrder.all_objects.all().delete()
        PutawayTask.objects.all().delete()
        InboundFGDraft.objects.all().delete()
        PackagingUnit.objects.all().delete()
        ProductionBatch.all_objects.all().delete()
        RegulatoryLabel.all_objects.all().delete()
        Customer.all_objects.all().delete()
        Supplier.all_objects.all().delete()
        Location.all_objects.all().delete()
        Warehouse.all_objects.all().delete()
        ProductSKU.all_objects.all().delete()
        TenantMembership.objects.all().delete()
        UserModel.objects.filter(is_superuser=False).delete()
        Tenant.objects.all().delete()

    def _create_superadmin(self):
        user, _ = UserModel.objects.get_or_create(username="superadmin")
        user.email = "superadmin@logisphere.local"
        user.role = User.Role.PLATFORM_ADMIN
        user.tenant = None
        user.is_superuser = True
        user.is_staff = True
        user.set_password(DEMO_PASSWORD)
        user.save()

    def _create_owners_and_branches(self):
        owners = []
        for owner_idx, company in enumerate(OWNER_COMPANIES, start=1):
            username = f"owner{owner_idx}"
            owner, _ = UserModel.objects.get_or_create(username=username)
            owner.email = f"{username}@demo.local"
            owner.role = User.Role.TENANT_OWNER
            owner.set_password(DEMO_PASSWORD)
            owner.save()

            branches = []
            for branch_idx, city in enumerate(BRANCH_CITIES, start=1):
                slug = f"o{owner_idx}-cab{branch_idx:02d}"
                tenant = Tenant.objects.create(
                    name=f"{company} Cabang {city}",
                    slug=slug,
                    industry_profile="SKT",
                    fifo_policy=True,
                    putaway_required=True,
                    variance_tolerance_pct=Decimal("2.00"),
                    module_inbound_enabled=True,
                    module_procurement_enabled=True,
                    module_inbound_rm_enabled=True,
                    module_label_inbound_enabled=True,
                    module_material_issue_enabled=True,
                    feature_flags={},
                )
                TenantMembership.objects.create(
                    user=owner,
                    tenant=tenant,
                    is_primary=branch_idx == 1,
                    is_owner=True,
                )
                branches.append(tenant)

            owner.tenant = branches[0]
            owner.save(update_fields=["tenant"])
            owners.append((owner, branches))
        return owners

    def _ensure_legacy_owner_alias(self, primary_owner, branches):
        """Alias username `owner` → sama hak akses dengan owner1 (kompatibilitas demo)."""
        legacy, _ = UserModel.objects.get_or_create(username="owner")
        legacy.email = "owner@demo.local"
        legacy.role = User.Role.TENANT_OWNER
        legacy.tenant = primary_owner.tenant
        legacy.set_password(DEMO_PASSWORD)
        legacy.save()
        for branch in branches:
            membership, created = TenantMembership.objects.get_or_create(
                user=legacy,
                tenant=branch,
                defaults={
                    "is_owner": True,
                    "is_primary": branch.pk == branches[0].pk,
                },
            )
            if not membership.is_owner:
                membership.is_owner = True
                membership.save(update_fields=["is_owner"])
        return legacy

    def _create_demo_workers(self, primary_tenant):
        """Akun role operasional hanya di cabang pertama owner1 — untuk uji login."""
        UserModel.objects.filter(username="warehouse", role=User.Role.WAREHOUSE).delete()

        workers = [
            ("admin", "admin@demo.local", User.Role.TENANT_ADMIN),
            ("qc", "qc@demo.local", User.Role.QC_OFFICER),
            ("packing", "packing@demo.local", User.Role.PACKING_OPERATOR),
            (DEMO_WH_OPERATOR_USERNAME, f"{DEMO_WH_OPERATOR_USERNAME}@demo.local", User.Role.WAREHOUSE),
            ("logistics", "logistics@demo.local", User.Role.LOGISTICS),
            ("auditor", "auditor@demo.local", User.Role.AUDITOR),
        ]
        for username, email, role in workers:
            user, _ = UserModel.objects.get_or_create(username=username)
            user.email = email
            user.role = role
            user.tenant = primary_tenant
            user.operator_code = f"OP-{username[:3].upper()}"
            user.set_password(DEMO_PASSWORD)
            user.save()
            TenantMembership.objects.get_or_create(
                user=user,
                tenant=primary_tenant,
                defaults={"is_primary": True, "is_owner": False},
            )

    def _seed_tenant_data(self, tenant, owner_idx, branch_idx):
        prefix = tenant.slug.replace("-", "")
        skus = self._create_skus(tenant, prefix)
        warehouses, wh_rm, wh_fg = self._create_warehouses(tenant, prefix)
        locations = self._create_locations(tenant, warehouses, prefix)
        self._create_suppliers(tenant, prefix)
        customers = self._create_customers(tenant, prefix)
        labels = self._create_labels(tenant, prefix)
        batches = self._create_batches(tenant, skus, prefix, owner_idx, branch_idx)
        bal_units = self._create_packaging_hierarchy(tenant, skus, batches, labels, locations, prefix, wh_fg)
        self._create_inbound_drafts(tenant, batches, prefix)
        self._create_putaway_tasks(tenant, bal_units, locations)
        self._create_sales_and_delivery(tenant, customers, skus, bal_units, prefix, wh_fg)
        self._seed_supply_chain(tenant, prefix, locations, batches, wh_rm)
        self._seed_extended_operations(tenant, prefix, skus, bal_units)

    def _create_skus(self, tenant, prefix):
        stems_cycle = [12, 16, 20]
        skus = []
        for i in range(1, RECORDS_PER_ENTITY + 1):
            stems = stems_cycle[(i - 1) % len(stems_cycle)]
            skus.append(
                ProductSKU.objects.create(
                    tenant=tenant,
                    code=f"{prefix}-SKT-{stems:02d}-{i:02d}",
                    name=f"Produk SKT {stems} batang varian #{i}",
                    stems_per_pack=stems,
                )
            )
        return skus

    def _create_warehouses(self, tenant, prefix):
        warehouses = []
        for i in range(1, RECORDS_PER_ENTITY + 1):
            wh_type = "RM" if i % 2 else "FG"
            warehouses.append(
                Warehouse.objects.create(
                    tenant=tenant,
                    code=f"{prefix}-WH-{i:02d}",
                    name=(
                        f"Gudang Bahan Baku #{i}"
                        if wh_type == "RM"
                        else f"Gudang Barang Jadi #{i}"
                    ),
                    warehouse_type=wh_type,
                )
            )
        wh_rm = next(w for w in warehouses if w.warehouse_type == "RM")
        wh_fg = next(w for w in warehouses if w.warehouse_type == "FG")
        return warehouses, wh_rm, wh_fg

    def _create_locations(self, tenant, warehouses, prefix):
        zone_map = {
            "FG": (Location.ZoneType.FG, "FG", 40),
            "RM": (Location.ZoneType.RM, "RM", None),
        }
        extra_zones = [
            Location.ZoneType.QUARANTINE,
            Location.ZoneType.STAGING_OUT,
            Location.ZoneType.REGULATORY,
        ]
        locs = []
        for i in range(1, RECORDS_PER_ENTITY + 1):
            wh = warehouses[(i - 1) % len(warehouses)]
            if wh.warehouse_type == "FG" and i % 4 == 0:
                zone_type = extra_zones[(i // 4) % len(extra_zones)]
                parent = "FG"
                capacity = None
                zone_code = zone_type
            else:
                zone_type, parent, capacity = zone_map[wh.warehouse_type]
                zone_code = zone_type
            locs.append(
                Location.objects.create(
                    tenant=tenant,
                    warehouse=wh,
                    code=f"{prefix}-{zone_code}-R{i:02d}",
                    zone_type=zone_type,
                    parent_code=parent,
                    capacity_bal=capacity,
                )
            )
        return locs

    def _create_suppliers(self, tenant, prefix):
        for i in range(1, RECORDS_PER_ENTITY + 1):
            Supplier.objects.create(
                tenant=tenant,
                code=f"{prefix}-SUP-{i:03d}",
                name=f"Supplier Bahan #{i}",
            )

    def _create_customers(self, tenant, prefix):
        customers = []
        for i in range(1, RECORDS_PER_ENTITY + 1):
            customers.append(
                Customer.objects.create(
                    tenant=tenant,
                    code=f"{prefix}-CUST-{i:03d}",
                    name=f"Pelanggan Distribusi #{i}",
                )
            )
        return customers

    def _create_labels(self, tenant, prefix):
        labels = []
        statuses = [
            RegulatoryLabel.Status.AVAILABLE,
            RegulatoryLabel.Status.APPLIED,
            RegulatoryLabel.Status.ISSUED,
            RegulatoryLabel.Status.RECEIVED,
            RegulatoryLabel.Status.DAMAGED,
        ]
        for i in range(1, RECORDS_PER_ENTITY + 1):
            labels.append(
                RegulatoryLabel.objects.create(
                    tenant=tenant,
                    seri_label=f"{prefix}-Seri-{i:03d}",
                    status=statuses[(i - 1) % len(statuses)],
                )
            )
        return labels

    def _create_batches(self, tenant, skus, prefix, owner_idx, branch_idx):
        batches = []
        for i in range(1, RECORDS_PER_ENTITY + 1):
            gross = 1500 + owner_idx * 200 + branch_idx * 50 + i * 80
            reject = 20 + (i % 15)
            batches.append(
                ProductionBatch.objects.create(
                    tenant=tenant,
                    batch_no=f"{prefix}-PB-{i:04d}",
                    sku=skus[(i - 1) % len(skus)],
                    operator_code=f"PLT-{owner_idx:02d}{branch_idx:02d}-{i:03d}",
                    shift="A" if i % 2 else "B",
                    gross_qty=gross,
                    qc_pass=gross - reject,
                    qc_reject=reject,
                    reject_notes=f"Catatan QC batch {i}",
                )
            )
        return batches

    def _create_packaging_hierarchy(self, tenant, skus, batches, labels, locations, prefix, wh_fg):
        bal_units = []
        statuses_bal = [
            PackagingUnit.Status.PENDING_RECEIPT,
            PackagingUnit.Status.RECEIVED,
            PackagingUnit.Status.AVAILABLE,
            PackagingUnit.Status.RESERVED,
            PackagingUnit.Status.PICKED,
            PackagingUnit.Status.LOADED,
            PackagingUnit.Status.SHIPPED,
            PackagingUnit.Status.QUARANTINE,
        ]
        loc_statuses = {
            PackagingUnit.Status.AVAILABLE,
            PackagingUnit.Status.RESERVED,
            PackagingUnit.Status.PICKED,
            PackagingUnit.Status.LOADED,
        }
        for i in range(1, RECORDS_PER_ENTITY + 1):
            sku = skus[(i - 1) % len(skus)]
            batch = batches[(i - 1) % len(batches)]
            label = labels[(i - 1) % len(labels)]
            loc = locations[(i - 1) % len(locations)]
            status = statuses_bal[(i - 1) % len(statuses_bal)]

            bungkus = PackagingUnit.objects.create(
                tenant=tenant,
                qr_code=f"{prefix}-B-{i:05d}",
                sku=sku,
                batch=batch,
                unit_level=PackagingUnit.Level.BUNGKUS,
                status=PackagingUnit.Status.IN_PRODUCTION,
                regulatory_label=label if label.status == RegulatoryLabel.Status.APPLIED else None,
            )
            slop = PackagingUnit.objects.create(
                tenant=tenant,
                qr_code=f"{prefix}-S-{i:05d}",
                sku=sku,
                batch=batch,
                unit_level=PackagingUnit.Level.SLOP,
                parent=bungkus,
                status=PackagingUnit.Status.IN_PRODUCTION,
            )
            bal = PackagingUnit.objects.create(
                tenant=tenant,
                qr_code=f"{prefix}-BAL-{i:05d}",
                sku=sku,
                batch=batch,
                unit_level=PackagingUnit.Level.BAL,
                parent=slop,
                status=status,
                location=loc if status in loc_statuses else None,
                warehouse=loc.warehouse if status in loc_statuses else wh_fg,
            )
            bal_units.append(bal)
        return bal_units

    def _create_inbound_drafts(self, tenant, batches, prefix):
        statuses = [
            InboundFGDraft.Status.OPEN,
            InboundFGDraft.Status.PARTIAL,
            InboundFGDraft.Status.COMPLETE,
        ]
        for i in range(1, RECORDS_PER_ENTITY + 1):
            expected = 8 + i
            InboundFGDraft.objects.create(
                tenant=tenant,
                draft_no=f"{prefix}-INB-{i:04d}",
                batch=batches[(i - 1) % len(batches)],
                expected_bal=expected,
                received_bal=min(i * 2, expected),
                status=statuses[(i - 1) % len(statuses)],
            )

    def _create_putaway_tasks(self, tenant, bal_units, locations):
        statuses = [
            PutawayTask.Status.QUEUED,
            PutawayTask.Status.IN_PROGRESS,
            PutawayTask.Status.DONE,
        ]
        for i, unit in enumerate(bal_units, start=1):
            status = statuses[(i - 1) % len(statuses)]
            PutawayTask.objects.create(
                tenant=tenant,
                unit=unit,
                suggested_location=locations[(i - 1) % len(locations)],
                status=status,
                completed_at=timezone.now() if status == PutawayTask.Status.DONE else None,
            )

    def _create_sales_and_delivery(self, tenant, customers, skus, bal_units, prefix, wh_fg):
        do_statuses = [
            DeliveryOrder.Status.DRAFT,
            DeliveryOrder.Status.ALLOCATED,
            DeliveryOrder.Status.PICKING,
            DeliveryOrder.Status.LOADING,
            DeliveryOrder.Status.SHIPPED,
        ]
        picked_statuses = {
            DeliveryOrder.Status.PICKING,
            DeliveryOrder.Status.LOADING,
            DeliveryOrder.Status.SHIPPED,
        }
        loaded_statuses = {DeliveryOrder.Status.LOADING, DeliveryOrder.Status.SHIPPED}

        for i in range(1, RECORDS_PER_ENTITY + 1):
            qty_ordered = 10 + i
            qty_shipped = min(i * 2, qty_ordered)
            so = SalesOrder.objects.create(
                tenant=tenant,
                so_no=f"{prefix}-SO-{i:04d}",
                warehouse=wh_fg,
                customer=customers[(i - 1) % len(customers)],
                sku=skus[(i - 1) % len(skus)],
                qty_ordered=qty_ordered,
                qty_shipped=qty_shipped,
                requested_date=date.today() + timedelta(days=i),
                status=SalesOrder.Status.OPEN if i < 16 else SalesOrder.Status.FULFILLED,
            )
            do_status = do_statuses[(i - 1) % len(do_statuses)]
            do = DeliveryOrder.objects.create(
                tenant=tenant,
                do_no=f"{prefix}-DO-{i:04d}",
                warehouse=wh_fg,
                sales_order=so,
                qty=min(5 + i, qty_ordered),
                vehicle=f"B {owner_vehicle_code(prefix)}-{i:03d} KXT",
                status=do_status,
                shipped_at=timezone.now() if do_status == DeliveryOrder.Status.SHIPPED else None,
            )
            unit = bal_units[(i - 1) % len(bal_units)]
            DeliveryOrderLine.objects.create(
                delivery_order=do,
                unit=unit,
                pick_status="PICKED" if do_status in picked_statuses else "RESERVED",
                load_status="LOADED" if do_status in loaded_statuses else "PENDING",
            )

    def _clear_supply(self):
        try:
            from apps.material_issue.models import MaterialIssue, MaterialIssueLine
            from apps.inbound_rm.models import GoodsReceiptRM, GoodsReceiptRMLine, RawMaterialLot
            from apps.procurement.models import (
                MaterialRequest,
                MaterialRequestLine,
                PurchaseOrder,
                PurchaseOrderLine,
                RawMaterial,
            )

            MaterialIssueLine.objects.all().delete()
            MaterialIssue.all_objects.all().delete()
            GoodsReceiptRMLine.objects.all().delete()
            GoodsReceiptRM.objects.all().delete()
            RawMaterialLot.objects.all().delete()
            PurchaseOrderLine.objects.all().delete()
            PurchaseOrder.all_objects.all().delete()
            MaterialRequestLine.objects.all().delete()
            MaterialRequest.all_objects.all().delete()
            RawMaterial.all_objects.all().delete()
        except ImportError:
            pass

    def _seed_supply_chain(self, tenant, prefix, locations, batches, wh_rm):
        try:
            from apps.material_issue.models import MaterialIssue, MaterialIssueLine
            from apps.material_issue.services import next_issue_no, post_material_issue
            from apps.inbound_rm.models import RawMaterialLot
            from apps.inbound_rm.services import receive_po_line
            from apps.label_inbound.models import LabelInboundDocument
            from apps.label_inbound.services import next_document_no, post_label_inbound
            from apps.procurement.models import (
                MaterialRequest,
                MaterialRequestLine,
                PurchaseOrder,
                PurchaseOrderLine,
                RawMaterial,
            )
        except ImportError:
            return

        rm_loc = next((l for l in locations if l.zone_type == Location.ZoneType.RM), locations[0])
        supplier = Supplier.objects.filter(tenant=tenant).first()
        if not supplier:
            return

        materials = []
        rm_suffixes = [
            "TOB-LEAF",
            "PAPER-IN",
            "FILTER-ROD",
            "INK-REG",
            "WRAP-FOIL",
            "ADH-TAPE",
            "CARTON",
            "PALLET",
            "GLUE",
            "FOIL-OUT",
        ]
        for i in range(1, RECORDS_PER_ENTITY + 1):
            base = rm_suffixes[(i - 1) % len(rm_suffixes)]
            materials.append(
                RawMaterial.objects.create(
                    tenant=tenant,
                    code=f"{prefix}-{base}-{i:02d}",
                    name=f"Bahan {base} varian #{i}",
                    unit=RawMaterial.Unit.KG if i % 3 else RawMaterial.Unit.LOT,
                )
            )

        mr_statuses = [
            MaterialRequest.Status.DRAFT,
            MaterialRequest.Status.SUBMITTED,
            MaterialRequest.Status.APPROVED,
            MaterialRequest.Status.REJECTED,
        ]
        for i in range(1, RECORDS_PER_ENTITY + 1):
            mr = MaterialRequest.objects.create(
                tenant=tenant,
                request_no=f"{prefix}-MR-{i:04d}",
                status=mr_statuses[(i - 1) % len(mr_statuses)],
                notes=f"Permintaan bahan demo #{i}",
            )
            for j in range(1, 3):
                mat = materials[(i + j - 2) % len(materials)]
                MaterialRequestLine.objects.create(
                    request=mr,
                    material=mat,
                    qty_requested=Decimal("10") + Decimal(j * 5) + Decimal(i),
                )

        po_statuses = [
            PurchaseOrder.Status.DRAFT,
            PurchaseOrder.Status.SUBMITTED,
            PurchaseOrder.Status.APPROVED,
            PurchaseOrder.Status.PARTIAL,
            PurchaseOrder.Status.RECEIVED,
        ]
        for i in range(1, RECORDS_PER_ENTITY + 1):
            po = PurchaseOrder.objects.create(
                tenant=tenant,
                po_no=f"{prefix}-PO-{i:04d}",
                asn_no=f"ASN-{prefix}-{i:04d}",
                supplier=supplier,
                expected_date=date.today() + timedelta(days=i),
                status=po_statuses[(i - 1) % len(po_statuses)],
                notes=f"PO demo #{i}",
            )
            for j in range(1, 3):
                mat = materials[(i + j - 2) % len(materials)]
                PurchaseOrderLine.objects.create(
                    purchase_order=po,
                    material=mat,
                    qty_ordered=Decimal("100") + Decimal(i * 10) + Decimal(j * 5),
                )

        for i in range(1, RECORDS_PER_ENTITY + 1):
            po = PurchaseOrder.objects.filter(tenant=tenant, po_no=f"{prefix}-PO-{i:04d}").first()
            if not po:
                continue
            line = po.lines.first()
            if not line:
                continue
            if po.status in (
                PurchaseOrder.Status.DRAFT,
                PurchaseOrder.Status.SUBMITTED,
                PurchaseOrder.Status.CANCELLED,
            ):
                po.status = PurchaseOrder.Status.APPROVED
                po.save(update_fields=["status", "updated_at"])
            qty_recv = Decimal("80") + Decimal(i)
            if i == 3:
                qty_recv = Decimal("130")
            receive_po_line(
                tenant,
                po,
                line,
                qty_recv,
                f"{prefix}-LOT-{i:03d}",
                rm_loc.code,
                None,
            )

        lots = list(
            RawMaterialLot.objects.filter(tenant=tenant).order_by("pk")[:RECORDS_PER_ENTITY]
        )
        for i in range(1, RECORDS_PER_ENTITY + 1):
            batch = batches[(i - 1) % len(batches)]
            issue = MaterialIssue.objects.create(
                tenant=tenant,
                issue_no=next_issue_no(tenant),
                batch=batch,
                status=MaterialIssue.Status.DRAFT,
                notes=f"Material issue demo #{i}",
            )
            if lots:
                lot = lots[(i - 1) % len(lots)]
                MaterialIssueLine.objects.create(
                    issue=issue,
                    lot=lot,
                    qty_issued=Decimal("2"),
                )
                if i % 2 == 0 and lot.qty_available >= Decimal("2"):
                    post_material_issue(issue)

        for i in range(1, RECORDS_PER_ENTITY + 1):
            doc = LabelInboundDocument.objects.create(
                tenant=tenant,
                document_no=next_document_no(tenant),
                bea_cukai_ref=f"BC-{prefix}-{i:04d}",
                notes=f"Dokumen inbound pita demo #{i}",
            )
            post_label_inbound(
                tenant,
                doc,
                [f"{prefix}-BCIN-{i:04d}"],
                None,
            )

    def _seed_extended_operations(self, tenant, prefix, skus, bal_units):
        """POD, retur, penyesuaian stok, notifikasi — 20 record per modul."""
        dos = list(
            DeliveryOrder.objects.filter(tenant=tenant).order_by("pk")[:RECORDS_PER_ENTITY]
        )
        for i, do in enumerate(dos, start=1):
            if do.status != DeliveryOrder.Status.SHIPPED:
                do.status = DeliveryOrder.Status.SHIPPED
                do.shipped_at = timezone.now()
                do.save(update_fields=["status", "shipped_at"])
            ProofOfDelivery.objects.get_or_create(
                tenant=tenant,
                delivery_order=do,
                defaults={
                    "received_at": timezone.now() - timedelta(hours=i),
                    "receiver_name": f"Penerima #{i}",
                    "notes": f"POD demo #{i}",
                    "status": (
                        ProofOfDelivery.Status.CONFIRMED
                        if i % 5
                        else ProofOfDelivery.Status.DISPUTED
                    ),
                },
            )

        return_statuses = [
            ReturnOrder.Status.OPEN,
            ReturnOrder.Status.RECEIVED,
            ReturnOrder.Status.CLOSED,
        ]
        for i in range(1, RECORDS_PER_ENTITY + 1):
            do = dos[(i - 1) % len(dos)] if dos else None
            ro = ReturnOrder.objects.create(
                tenant=tenant,
                return_no=f"{prefix}-RET-{i:04d}",
                delivery_order=do,
                sales_order=do.sales_order if do else None,
                reason=f"Retur demo #{i}",
                status=return_statuses[(i - 1) % len(return_statuses)],
            )
            unit = bal_units[(i - 1) % len(bal_units)]
            ReturnOrderLine.objects.create(
                return_order=ro,
                unit=unit,
                condition=(
                    ReturnOrderLine.Condition.GOOD
                    if i % 3
                    else ReturnOrderLine.Condition.DAMAGED
                ),
            )

        for i in range(1, RECORDS_PER_ENTITY + 1):
            unit = bal_units[(i - 1) % len(bal_units)]
            sku = skus[(i - 1) % len(skus)]
            StockAdjustment.objects.create(
                tenant=tenant,
                adj_no=f"{prefix}-ADJ-{i:04d}",
                unit=unit if i % 2 else None,
                sku=sku if i % 2 else None,
                qty_delta=(i % 5) - 2,
                reason=f"Penyesuaian opname demo #{i}",
                notes=f"Koreksi stok #{i}",
            )

        notif_kinds = [
            OpsNotification.Kind.VARIANCE,
            OpsNotification.Kind.LOW_STOCK,
            OpsNotification.Kind.GENERAL,
        ]
        for i in range(1, RECORDS_PER_ENTITY + 1):
            kind = notif_kinds[(i - 1) % len(notif_kinds)]
            OpsNotification.objects.create(
                tenant=tenant,
                kind=kind,
                title=f"Notifikasi {kind} #{i}",
                message=f"Pesan demo notifikasi operasional #{i} untuk cabang {tenant.slug}.",
                link_url="/wms/inbound/" if kind == OpsNotification.Kind.LOW_STOCK else "",
                is_read=i % 4 == 0,
            )

    def _ensure_billing(self):
        PlatformBillingConfig.get_solo()
        PlatformBillingConfig.objects.filter(pk=1).update(rate_per_stem=Decimal("75.00"))

        today = timezone.localdate()
        first_this_month = today.replace(day=1)
        prev_month_date = first_this_month - timedelta(days=1)
        two_months_date = first_this_month - timedelta(days=32)

        batch_qs = ProductionBatch.objects.order_by("id")
        total = batch_qs.count()
        old_cutoff = max(1, total // 3)
        prev_cutoff = max(old_cutoff + 1, total * 2 // 3)

        for index, batch in enumerate(batch_qs):
            if index < old_cutoff:
                day = two_months_date
            elif index < prev_cutoff:
                day = prev_month_date
            else:
                continue
            when = timezone.make_aware(datetime.combine(day, datetime.min.time()))
            ProductionBatch.objects.filter(pk=batch.pk).update(created_at=when)

        sync_all_ledgers()

        prev_label = prev_month_date.strftime("%Y-%m")
        old_label = two_months_date.strftime("%Y-%m")
        TenantBillingLedger.objects.filter(period_label=old_label).update(
            status=TenantBillingLedger.Status.INVOICED,
            invoiced_at=timezone.now(),
        )
        TenantBillingLedger.objects.filter(period_label=prev_label).update(
            status=TenantBillingLedger.Status.PAID,
            invoiced_at=timezone.now(),
            paid_at=timezone.now(),
        )

    def _print_credentials(self):
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("=== KREDENSIAL LOGIN DEMO ==="))
        self.stdout.write(f"Password semua akun: {DEMO_PASSWORD}")
        self.stdout.write("")
        self.stdout.write("  Superadmin platform     username=superadmin")
        self.stdout.write("  Owner (alias owner1)    username=owner  atau  owner1 … owner5")
        for i in range(1, NUM_OWNERS + 1):
            self.stdout.write(
                f"  Owner {i} ({OWNER_COMPANIES[i - 1][:28]})  username=owner{i}  → 10 cabang"
            )
        self.stdout.write("")
        self.stdout.write("  Pekerja demo (cabang o1-cab01):")
        for username in ("admin", "qc", "packing", DEMO_WH_OPERATOR_USERNAME, "logistics", "auditor"):
            self.stdout.write(f"    username={username}")


def owner_vehicle_code(prefix):
    digits = sum(ord(c) for c in prefix) % 9000 + 1000
    return digits
