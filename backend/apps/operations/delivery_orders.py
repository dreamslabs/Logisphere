"""Alokasi stok & sinkron status untuk Delivery Order."""

from django.db import transaction
from django.utils import timezone

from .models import DeliveryOrder, DeliveryOrderLine, PackagingUnit
from .notifications import notify_low_stock
from .policy import order_available_units, tenant_requires_putaway
from .warehouse_utils import unit_belongs_to_warehouse


def count_available_bals(tenant, sku, warehouse=None):
    return _available_units_queryset(tenant, sku, warehouse).count()


def _available_units_queryset(tenant, sku, warehouse):
    qs = PackagingUnit.objects.filter(
        tenant=tenant,
        sku=sku,
        unit_level=PackagingUnit.Level.BAL,
        status=PackagingUnit.Status.AVAILABLE,
    ).exclude(status=PackagingUnit.Status.QUARANTINE)
    if warehouse is not None:
        qs = qs.filter(location__warehouse=warehouse)
    if tenant_requires_putaway(tenant):
        qs = qs.filter(location__isnull=False)
    return order_available_units(qs, tenant)


@transaction.atomic
def allocate_delivery_order(do):
    """Alokasi bal AVAILABLE ke DO hingga qty terpenuhi — hanya dari gudang DO."""
    tenant = do.tenant
    so = do.sales_order
    warehouse = do.warehouse
    needed = do.qty - do.lines.count()
    if needed <= 0:
        sync_do_line_statuses(do)
        return True, None

    units = list(_available_units_queryset(tenant, so.sku, warehouse)[:needed])
    if len(units) < needed:
        extra = ""
        if tenant_requires_putaway(tenant):
            extra = " (putaway/lokasi wajib aktif)"
        wh_label = warehouse.code if warehouse else "?"
        notify_low_stock(tenant, so.sku.code, len(units))
        return False, (
            f"Stok AVAILABLE di gudang {wh_label} tidak cukup untuk SKU {so.sku.code}. "
            f"Butuh {needed} bal, tersedia {len(units)}{extra}."
        )

    for unit in units:
        DeliveryOrderLine.objects.create(
            delivery_order=do,
            unit=unit,
            pick_status="RESERVED",
            load_status="PENDING",
        )

    sync_do_line_statuses(do)
    return True, None


def sync_do_line_statuses(do):
    """Sinkron status baris & unit sesuai status DO."""
    status = do.status
    lines = do.lines.select_related("unit").all()

    if status == DeliveryOrder.Status.DRAFT:
        for line in lines:
            line.pick_status = "RESERVED"
            line.load_status = "PENDING"
            line.save(update_fields=["pick_status", "load_status"])
        return

    if status == DeliveryOrder.Status.ALLOCATED:
        for line in lines:
            line.pick_status = "RESERVED"
            line.load_status = "PENDING"
            line.save(update_fields=["pick_status", "load_status"])
            unit = line.unit
            if unit.status == PackagingUnit.Status.AVAILABLE:
                unit.status = PackagingUnit.Status.RESERVED
                unit.save(update_fields=["status"])
        return

    if status == DeliveryOrder.Status.PICKING:
        for line in lines:
            line.pick_status = "PICKED"
            line.load_status = "PENDING"
            line.save(update_fields=["pick_status", "load_status"])
            unit = line.unit
            if unit.status in (
                PackagingUnit.Status.AVAILABLE,
                PackagingUnit.Status.RESERVED,
            ):
                unit.status = PackagingUnit.Status.PICKED
                unit.save(update_fields=["status"])
        return

    if status == DeliveryOrder.Status.LOADING:
        for line in lines:
            line.pick_status = "PICKED"
            line.load_status = "LOADED"
            line.save(update_fields=["pick_status", "load_status"])
            unit = line.unit
            if unit.status in (
                PackagingUnit.Status.AVAILABLE,
                PackagingUnit.Status.RESERVED,
                PackagingUnit.Status.PICKED,
            ):
                unit.status = PackagingUnit.Status.LOADED
                unit.save(update_fields=["status"])
        return

    if status == DeliveryOrder.Status.SHIPPED:
        for line in lines:
            line.pick_status = "PICKED"
            line.load_status = "LOADED"
            line.save(update_fields=["pick_status", "load_status"])
            unit = line.unit
            if unit.status != PackagingUnit.Status.SHIPPED:
                unit.status = PackagingUnit.Status.SHIPPED
                unit.save(update_fields=["status"])


@transaction.atomic
def release_delivery_order_units(do):
    """Kembalikan unit ke AVAILABLE saat DO dihapus (kecuali sudah SHIPPED)."""
    if do.status == DeliveryOrder.Status.SHIPPED:
        return False, "DO sudah SHIPPED — tidak bisa dihapus dari UI operasional."

    for line in do.lines.select_related("unit"):
        unit = line.unit
        if unit.status in (
            PackagingUnit.Status.RESERVED,
            PackagingUnit.Status.PICKED,
            PackagingUnit.Status.LOADED,
        ):
            unit.status = PackagingUnit.Status.AVAILABLE
            unit.save(update_fields=["status"])
    return True, None


@transaction.atomic
def scan_pick_line(do, tenant, qr_code):
    line = (
        DeliveryOrderLine.objects.filter(
            delivery_order=do,
            delivery_order__tenant=tenant,
            unit__qr_code=qr_code,
        )
        .select_related("unit")
        .first()
    )
    if not line:
        return False, "QR tidak terdaftar di DO ini."
    if line.pick_status == "PICKED":
        return False, "Bal sudah di-pick."
    unit = line.unit
    if do.warehouse_id and not unit_belongs_to_warehouse(unit, do.warehouse):
        return False, f"Bal tidak berada di gudang {do.warehouse.code}."
    if unit.status == PackagingUnit.Status.QUARANTINE:
        return False, "Unit dalam karantina — tidak bisa di-pick."
    if unit.status not in (
        PackagingUnit.Status.AVAILABLE,
        PackagingUnit.Status.RESERVED,
    ):
        return False, f"Status unit {unit.get_status_display()} tidak valid untuk pick."

    line.pick_status = "PICKED"
    line.save(update_fields=["pick_status"])
    unit.status = PackagingUnit.Status.PICKED
    unit.save(update_fields=["status"])

    if not do.lines.exclude(pick_status="PICKED").exists():
        do.status = DeliveryOrder.Status.LOADING
        do.save(update_fields=["status", "updated_at"])

    return True, None


@transaction.atomic
def scan_load_line(do, tenant, qr_code):
    line = (
        DeliveryOrderLine.objects.filter(
            delivery_order=do,
            delivery_order__tenant=tenant,
            unit__qr_code=qr_code,
        )
        .select_related("unit")
        .first()
    )
    if not line:
        return False, "QR tidak terdaftar di DO ini."
    if line.pick_status != "PICKED":
        return False, "Bal harus di-pick terlebih dahulu."
    if line.load_status == "LOADED":
        return False, "Bal sudah di-load."
    unit = line.unit
    if do.warehouse_id and not unit_belongs_to_warehouse(unit, do.warehouse):
        return False, f"Bal tidak berada di gudang {do.warehouse.code}."
    if unit.status != PackagingUnit.Status.PICKED:
        return False, f"Unit harus PICKED (sekarang {unit.get_status_display()})."

    line.load_status = "LOADED"
    line.save(update_fields=["load_status"])
    unit.status = PackagingUnit.Status.LOADED
    unit.save(update_fields=["status"])
    return True, None


@transaction.atomic
def confirm_ship_do(do):
    do.status = DeliveryOrder.Status.SHIPPED
    do.shipped_at = timezone.now()
    do.save(update_fields=["status", "shipped_at", "updated_at"])
    sync_do_line_statuses(do)

    so = do.sales_order
    shipped_qty = do.lines.count()
    so.qty_shipped = min(so.qty_ordered, so.qty_shipped + shipped_qty)
    if so.qty_shipped >= so.qty_ordered:
        so.status = SalesOrder.Status.FULFILLED
    elif so.qty_shipped > 0:
        so.status = SalesOrder.Status.PARTIAL
    so.save(update_fields=["qty_shipped", "status", "updated_at"])
