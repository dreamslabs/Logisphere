"""Stock opname — koreksi status unit FG."""

from .models import PackagingUnit, StockAdjustment
from .numbering import next_document_no


def apply_stock_opname(tenant, unit, adjustment_type, reason, notes, user):
    qty_delta = 0
    if adjustment_type == "missing":
        if unit.status == PackagingUnit.Status.SHIPPED:
            return False, "Unit sudah SHIPPED — gunakan retur."
        unit.status = PackagingUnit.Status.QUARANTINE
        unit.save(update_fields=["status"])
        qty_delta = -1
        reason = f"Opname hilang: {reason}"
    elif adjustment_type == "found_ok":
        if unit.status == PackagingUnit.Status.QUARANTINE:
            unit.status = PackagingUnit.Status.AVAILABLE
            unit.save(update_fields=["status"])
        qty_delta = 1
        reason = f"Opname ditemukan: {reason}"
    elif adjustment_type == "hold":
        if unit.status != PackagingUnit.Status.QUARANTINE:
            unit.status = PackagingUnit.Status.QUARANTINE
            unit.save(update_fields=["status"])
        reason = f"Opname hold: {reason}"

    adj = StockAdjustment.objects.create(
        tenant=tenant,
        adj_no=next_document_no(tenant, StockAdjustment, "adj_no", "ADJ"),
        unit=unit,
        sku=unit.sku,
        qty_delta=qty_delta,
        reason=reason[:120],
        notes=notes,
        created_by=user,
    )
    return True, adj
