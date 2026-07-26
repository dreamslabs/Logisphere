from decimal import Decimal

from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.operations.models import ProductionBatch
from apps.tenants.models import Tenant

from .models import PlatformBillingConfig, TenantBillingLedger
from .notifications import notify_owners_invoiced


def get_platform_rate():
    return PlatformBillingConfig.get_solo().rate_per_stem


def get_effective_rate(tenant):
    rate = get_platform_rate()
    if getattr(tenant, "rate_per_stem_override", None):
        rate = tenant.rate_per_stem_override
    return Decimal(rate)


def current_period_label():
    return timezone.localdate().strftime("%Y-%m")


def _parse_period(period_label):
    year, month = period_label.split("-")
    return int(year), int(month)


def get_tenant_stem_count_for_period(tenant, period_label):
    year, month = _parse_period(period_label)
    return (
        ProductionBatch.objects.filter(
            tenant=tenant,
            created_at__year=year,
            created_at__month=month,
        ).aggregate(total=Sum("qc_pass"))["total"]
        or 0
    )


def get_tenant_period_labels(tenant):
    months = (
        ProductionBatch.objects.filter(tenant=tenant)
        .annotate(month=TruncMonth("created_at"))
        .values_list("month", flat=True)
        .distinct()
    )
    labels = {month.strftime("%Y-%m") for month in months if month}
    labels.add(current_period_label())
    return sorted(labels)


def sync_tenant_ledger(tenant, period_label):
    stems = get_tenant_stem_count_for_period(tenant, period_label)
    rate = get_effective_rate(tenant)
    amount = Decimal(stems) * rate

    ledger, created = TenantBillingLedger.objects.get_or_create(
        tenant=tenant,
        period_label=period_label,
        defaults={
            "stem_count": stems,
            "rate_per_stem": rate,
            "amount_idr": amount,
            "status": TenantBillingLedger.Status.OPEN,
        },
    )

    if created:
        return ledger

    if ledger.status == TenantBillingLedger.Status.PAID:
        return ledger

    ledger.stem_count = stems
    ledger.rate_per_stem = rate
    ledger.amount_idr = amount
    ledger.save(update_fields=["stem_count", "rate_per_stem", "amount_idr", "updated_at"])
    return ledger


def sync_tenant_ledgers(tenant):
    ledgers = []
    for period_label in get_tenant_period_labels(tenant):
        ledgers.append(sync_tenant_ledger(tenant, period_label))
    return ledgers


def sync_all_ledgers():
    for tenant in Tenant.objects.filter(is_active=True):
        sync_tenant_ledgers(tenant)


def get_tenant_ledgers(tenant):
    sync_tenant_ledgers(tenant)
    return TenantBillingLedger.objects.filter(tenant=tenant).order_by("-period_label")


def get_owner_ledgers(user):
    from apps.tenants.utils import get_owner_branches

    branch_ids = list(get_owner_branches(user).values_list("pk", flat=True))
    if not branch_ids:
        return TenantBillingLedger.objects.none()

    for tenant in get_owner_branches(user):
        sync_tenant_ledgers(tenant)

    return (
        TenantBillingLedger.objects.select_related("tenant")
        .filter(tenant_id__in=branch_ids)
        .order_by("-period_label", "tenant__name")
    )


def summarize_ledgers(ledgers):
    current = current_period_label()
    total_stems = 0
    total_amount = Decimal("0")
    outstanding_amount = Decimal("0")
    current_month_amount = Decimal("0")
    paid_amount = Decimal("0")

    for ledger in ledgers:
        total_stems += ledger.stem_count
        total_amount += ledger.amount_idr
        if ledger.status == TenantBillingLedger.Status.PAID:
            paid_amount += ledger.amount_idr
        elif ledger.period_label == current and ledger.status == TenantBillingLedger.Status.OPEN:
            current_month_amount += ledger.amount_idr
        elif ledger.is_outstanding:
            outstanding_amount += ledger.amount_idr

    return {
        "total_stems": total_stems,
        "total_amount": total_amount,
        "outstanding_amount": outstanding_amount,
        "current_month_amount": current_month_amount,
        "paid_amount": paid_amount,
        "current_period": current,
    }


def get_tenant_billing(tenant, rate=None):
    """Ringkasan billing tenant — kompatibel dengan kode lama."""
    ledgers = list(get_tenant_ledgers(tenant))
    summary = summarize_ledgers(ledgers)
    current_ledger = next((ledger for ledger in ledgers if ledger.period_label == summary["current_period"]), None)
    rate = rate or get_effective_rate(tenant)

    if current_ledger:
        return {
            "stem_count": current_ledger.stem_count,
            "rate_per_stem": current_ledger.rate_per_stem,
            "amount_idr": current_ledger.amount_idr,
            "period_label": current_ledger.period_label,
            "status": current_ledger.status,
            "status_label": current_ledger.get_status_display(),
        }

    stems = get_tenant_stem_count_for_period(tenant, summary["current_period"])
    amount = Decimal(stems) * Decimal(rate)
    return {
        "stem_count": stems,
        "rate_per_stem": rate,
        "amount_idr": amount,
        "period_label": summary["current_period"],
        "status": TenantBillingLedger.Status.OPEN,
        "status_label": TenantBillingLedger.Status.OPEN.label,
    }


def invoice_ledger(ledger):
    if ledger.mark_invoiced():
        notify_owners_invoiced(ledger)
        return True
    return False


def pay_ledger(ledger):
    return ledger.mark_paid()


def auto_invoice_past_open_ledgers():
    current = current_period_label()
    updated = 0
    for ledger in TenantBillingLedger.objects.filter(status=TenantBillingLedger.Status.OPEN).exclude(
        period_label=current
    ):
        if ledger.stem_count > 0 and invoice_ledger(ledger):
            updated += 1
    return updated
