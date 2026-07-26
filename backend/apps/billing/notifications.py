from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from apps.accounts.models import User

from .models import BillingNotification, TenantBillingLedger


def _format_idr(value):
    try:
        number = Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError, TypeError):
        number = Decimal("0")
    return f"Rp {int(number):,}".replace(",", ".")


def get_tenant_owner_users(tenant):
    return User.objects.filter(
        tenant_memberships__tenant=tenant,
        tenant_memberships__is_owner=True,
        role=User.Role.TENANT_OWNER,
    ).distinct()


def notify_owners_invoiced(ledger):
    amount = _format_idr(ledger.amount_idr)
    message = (
        f"Tagihan {ledger.period_label} untuk {ledger.tenant.name} "
        f"sebesar {amount} telah ditagihkan."
    )
    for owner in get_tenant_owner_users(ledger.tenant):
        BillingNotification.objects.create(
            user=owner,
            ledger=ledger,
            message=message,
        )


def get_unread_notifications(user, limit=8):
    if not user.is_authenticated or user.role != User.Role.TENANT_OWNER:
        return BillingNotification.objects.none()
    return (
        BillingNotification.objects.select_related("ledger", "ledger__tenant")
        .filter(user=user, is_read=False)
        .order_by("-created_at")[:limit]
    )


def count_unread_notifications(user):
    if not user.is_authenticated or user.role != User.Role.TENANT_OWNER:
        return 0
    return BillingNotification.objects.filter(user=user, is_read=False).count()


def mark_notifications_read(user, notification_ids=None):
    qs = BillingNotification.objects.filter(user=user, is_read=False)
    if notification_ids is not None:
        qs = qs.filter(pk__in=notification_ids)
    return qs.update(is_read=True)
