"""GRN RM — receive, variance, quarantine."""

from decimal import Decimal

from django.db import transaction

from apps.procurement.models import PurchaseOrder

from .models import GoodsReceiptRM, GoodsReceiptRMLine, RawMaterialLot


def _variance_pct(expected, received):
    if expected <= 0:
        return Decimal("0")
    diff = abs(received - expected)
    return (diff / expected) * Decimal("100")


@transaction.atomic
def receive_po_line(tenant, po, po_line, qty_received, lot_no, location, user):
    from apps.operations.models import Location

    qty_received = Decimal(str(qty_received))
    expected = po_line.qty_ordered - po_line.qty_received
    if expected <= 0:
        return False, "Baris PO sudah terpenuhi."

    variance = _variance_pct(expected, qty_received)
    tolerance = tenant.variance_tolerance_pct
    variance_flag = variance > tolerance
    status = RawMaterialLot.Status.QUARANTINE if variance_flag else RawMaterialLot.Status.AVAILABLE

    loc = None
    if location:
        loc = Location.objects.filter(tenant=tenant, code=location).first()

    lot, _ = RawMaterialLot.objects.get_or_create(
        tenant=tenant,
        lot_no=lot_no,
        defaults={
            "material": po_line.material,
            "qty_on_hand": qty_received,
            "qty_available": qty_received if not variance_flag else Decimal("0"),
            "status": status,
            "location": loc,
            "supplier": po.supplier,
            "variance_flag": variance_flag,
            "variance_reason": f"Variance {variance:.2f}%" if variance_flag else "",
        },
    )
    if not _:
        lot.qty_on_hand += qty_received
        if not variance_flag:
            lot.qty_available += qty_received
        lot.save()

    grn = GoodsReceiptRM.objects.filter(tenant=tenant, purchase_order=po).order_by("-created_at").first()
    if not grn:
        prefix = tenant.slug.replace("-", "").upper()[:8]
        grn = GoodsReceiptRM.objects.create(
            tenant=tenant,
            grn_no=f"GRN-{prefix}-{po.pk:04d}",
            purchase_order=po,
            received_by=user,
        )

    GoodsReceiptRMLine.objects.create(
        grn=grn,
        po_line=po_line,
        lot=lot,
        qty_expected=expected,
        qty_received=qty_received,
        variance_pct=variance,
        variance_flag=variance_flag,
    )

    po_line.qty_received += qty_received
    po_line.save(update_fields=["qty_received"])

    all_received = all(
        line.qty_received >= line.qty_ordered for line in po.lines.all()
    )
    any_partial = any(line.qty_received > 0 for line in po.lines.all())
    has_variance = GoodsReceiptRMLine.objects.filter(grn=grn, variance_flag=True).exists()

    if has_variance:
        grn.status = GoodsReceiptRM.Status.VARIANCE_HOLD
    elif all_received:
        grn.status = GoodsReceiptRM.Status.COMPLETE
        po.status = PurchaseOrder.Status.RECEIVED
        po.save(update_fields=["status", "updated_at"])
    elif any_partial:
        grn.status = GoodsReceiptRM.Status.PARTIAL
        po.status = PurchaseOrder.Status.PARTIAL
        po.save(update_fields=["status", "updated_at"])

    grn.save(update_fields=["status"])

    if variance_flag:
        from apps.operations.notifications import notify_variance_rm

        notify_variance_rm(
            tenant,
            lot_no,
            float(variance),
            po.po_no,
            po_line.material.code,
        )
        return True, f"Diterima ke karantina — variance {variance:.1f}% (> {tolerance}%)."
    return True, f"Lot {lot_no} diterima ({qty_received} {po_line.material.unit})."


@transaction.atomic
def release_lot_from_quarantine(lot, user_note=""):
    if lot.status != RawMaterialLot.Status.QUARANTINE:
        return False, "Lot tidak dalam karantina."
    lot.status = RawMaterialLot.Status.AVAILABLE
    lot.qty_available = lot.qty_on_hand
    lot.variance_flag = False
    if user_note:
        lot.variance_reason = user_note
    lot.save()
    return True, f"Lot {lot.lot_no} dilepas dari karantina."
