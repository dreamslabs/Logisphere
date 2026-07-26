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
