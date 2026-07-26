"""Notifikasi operasional per cabang."""

from .models import OpsNotification


def create_ops_notification(tenant, kind, title, message, link_url=""):
    if tenant is None:
        return None
    return OpsNotification.objects.create(
        tenant=tenant,
        kind=kind,
        title=title[:120],
        message=message[:500],
        link_url=link_url[:200],
    )


def notify_low_stock(tenant, sku_code, available_count, threshold=5):
    if available_count > threshold:
        return None
    return create_ops_notification(
        tenant,
        OpsNotification.Kind.LOW_STOCK,
        f"Stok rendah: {sku_code}",
        f"Tersedia {available_count} bal — perlu replenishment.",
        "/outbound/so/",
    )


def notify_variance_rm(tenant, lot_no, variance_pct, po_no, material_code):
    return create_ops_notification(
        tenant,
        OpsNotification.Kind.VARIANCE,
        f"Variance RM: {lot_no}",
        f"{material_code} variance {variance_pct:.1f}% pada PO {po_no} — lot di karantina.",
        "/supply/inbound-rm/karantina/",
    )
