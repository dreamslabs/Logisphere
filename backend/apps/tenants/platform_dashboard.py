from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.accounts.models import User
from apps.billing.models import TenantBillingLedger
from apps.billing.services import get_platform_rate, summarize_ledgers
from apps.operations.models import DeliveryOrder, PackagingUnit, ProductionBatch
from apps.operations.owner_dashboard import _bar_series, _month_display_id, _month_labels
from apps.tenants.models import Tenant, TenantMembership

UserModel = get_user_model()


def build_platform_dashboard():
    now = timezone.localdate()
    current_period = now.strftime("%Y-%m")
    active_tenants = Tenant.objects.filter(is_active=True).prefetch_related(
        "memberships__user",
    )
    tenant_ids = list(active_tenants.values_list("pk", flat=True))

    owner_count = UserModel.objects.filter(role=User.Role.TENANT_OWNER).count()
    inactive_tenant_count = Tenant.objects.filter(is_active=False).count()

    workers_count = (
        UserModel.objects.filter(tenant_memberships__tenant__is_active=True)
        .exclude(role__in=[User.Role.TENANT_OWNER, User.Role.PLATFORM_ADMIN])
        .distinct()
        .count()
    )

    qc_month = (
        ProductionBatch.objects.filter(
            tenant_id__in=tenant_ids,
            created_at__year=now.year,
            created_at__month=now.month,
        ).aggregate(total=Sum("qc_pass"))["total"]
        or 0
    )

    qc_total = (
        ProductionBatch.objects.filter(tenant_id__in=tenant_ids).aggregate(total=Sum("qc_pass"))["total"] or 0
    )

    available_bal = PackagingUnit.objects.filter(
        tenant_id__in=tenant_ids,
        unit_level=PackagingUnit.Level.BAL,
        status=PackagingUnit.Status.AVAILABLE,
    ).count()

    open_do = (
        DeliveryOrder.objects.filter(tenant_id__in=tenant_ids)
        .exclude(status=DeliveryOrder.Status.SHIPPED)
        .count()
    )

    shipped_do = DeliveryOrder.objects.filter(
        tenant_id__in=tenant_ids,
        status=DeliveryOrder.Status.SHIPPED,
    ).count()

    ledgers = list(
        TenantBillingLedger.objects.select_related("tenant").filter(tenant__is_active=True)
    )
    billing = summarize_ledgers(ledgers)
    billing_status = {
        "open": sum(1 for ledger in ledgers if ledger.status == TenantBillingLedger.Status.OPEN),
        "invoiced": sum(1 for ledger in ledgers if ledger.status == TenantBillingLedger.Status.INVOICED),
        "paid": sum(1 for ledger in ledgers if ledger.status == TenantBillingLedger.Status.PAID),
    }

    monthly_raw = {
        row["month"].strftime("%Y-%m"): row["stems"]
        for row in ProductionBatch.objects.filter(tenant_id__in=tenant_ids)
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(stems=Sum("qc_pass"))
        if row["month"]
    }
    production_monthly = _bar_series(
        [
            {
                "label": label,
                "value": monthly_raw.get(label, 0),
                "display": _month_display_id(label),
            }
            for label in _month_labels(6)
        ]
    )

    ledger_amount_by_period = {}
    for ledger in ledgers:
        ledger_amount_by_period[ledger.period_label] = (
            ledger_amount_by_period.get(ledger.period_label, Decimal("0")) + ledger.amount_idr
        )
    billing_monthly = _bar_series(
        [
            {
                "label": label,
                "value": int(ledger_amount_by_period.get(label, 0)),
                "display": _month_display_id(label),
                "display_value": ledger_amount_by_period.get(label, Decimal("0")),
            }
            for label in _month_labels(6)
        ]
    )

    tenant_rows = []
    for tenant in active_tenants.annotate(
        member_count=Count("memberships", distinct=True),
        batch_count=Count("batches", distinct=True),
    ).order_by("name"):
        tenant_qc_month = (
            ProductionBatch.objects.filter(
                tenant=tenant,
                created_at__year=now.year,
                created_at__month=now.month,
            ).aggregate(total=Sum("qc_pass"))["total"]
            or 0
        )
        tenant_ledger = next(
            (ledger for ledger in ledgers if ledger.tenant_id == tenant.pk and ledger.period_label == current_period),
            None,
        )
        owners = [
            membership.user.username
            for membership in tenant.memberships.filter(
                is_owner=True,
                user__role=User.Role.TENANT_OWNER,
            ).select_related("user")
        ]
        tenant_rows.append(
            {
                "tenant": tenant,
                "owners": owners,
                "qc_month": tenant_qc_month,
                "member_count": tenant.member_count,
                "batch_count": tenant.batch_count,
                "available_bal": PackagingUnit.objects.filter(
                    tenant=tenant,
                    unit_level=PackagingUnit.Level.BAL,
                    status=PackagingUnit.Status.AVAILABLE,
                ).count(),
                "open_do": DeliveryOrder.objects.filter(tenant=tenant)
                .exclude(status=DeliveryOrder.Status.SHIPPED)
                .count(),
                "billing_status": tenant_ledger.get_status_display() if tenant_ledger else "—",
                "billing_amount": tenant_ledger.amount_idr if tenant_ledger else Decimal("0"),
            }
        )

    owner_rows = []
    for owner in UserModel.objects.filter(role=User.Role.TENANT_OWNER).order_by("username"):
        branch_ids = list(
            TenantMembership.objects.filter(user=owner, is_owner=True, tenant__is_active=True).values_list(
                "tenant_id", flat=True
            )
        )
        owner_qc_month = (
            ProductionBatch.objects.filter(
                tenant_id__in=branch_ids,
                created_at__year=now.year,
                created_at__month=now.month,
            ).aggregate(total=Sum("qc_pass"))["total"]
            or 0
        )
        owner_outstanding = sum(
            ledger.amount_idr
            for ledger in ledgers
            if ledger.tenant_id in branch_ids and ledger.is_outstanding
        )
        owner_rows.append(
            {
                "owner": owner,
                "branch_count": len(branch_ids),
                "workers": UserModel.objects.filter(tenant_memberships__tenant_id__in=branch_ids)
                .exclude(role__in=[User.Role.TENANT_OWNER, User.Role.PLATFORM_ADMIN])
                .distinct()
                .count(),
                "qc_month": owner_qc_month,
                "outstanding_amount": owner_outstanding,
            }
        )

    owner_qc_chart = _bar_series(
        [{"label": row["owner"].username, "value": row["qc_month"]} for row in owner_rows]
    )

    billing_status_chart = _bar_series(
        [
            {"label": "Terbuka", "value": billing_status["open"]},
            {"label": "Ditagihkan", "value": billing_status["invoiced"]},
            {"label": "Lunas", "value": billing_status["paid"]},
        ]
    )

    recent_batches = (
        ProductionBatch.objects.filter(tenant_id__in=tenant_ids)
        .select_related("tenant", "sku")
        .order_by("-created_at")[:10]
    )

    action_ledgers = sorted(
        [ledger for ledger in ledgers if ledger.is_outstanding and ledger.stem_count > 0],
        key=lambda ledger: (ledger.period_label, ledger.tenant.name),
    )[:8]

    reject_rate = 0
    totals = ProductionBatch.objects.filter(tenant_id__in=tenant_ids).aggregate(
        gross=Sum("gross_qty"),
        reject=Sum("qc_reject"),
    )
    if totals["gross"]:
        reject_rate = round((totals["reject"] or 0) / totals["gross"] * 100, 1)

    return {
        "tenant_rows": tenant_rows,
        "owner_rows": owner_rows,
        "owner_qc_chart": owner_qc_chart,
        "billing_monthly": billing_monthly,
        "billing_status_chart": billing_status_chart,
        "kpis": {
            "tenant_count": active_tenants.count(),
            "inactive_tenant_count": inactive_tenant_count,
            "owner_count": owner_count,
            "workers_count": workers_count,
            "qc_month": qc_month,
            "qc_total": qc_total,
            "available_bal": available_bal,
            "open_do": open_do,
            "shipped_do": shipped_do,
            "reject_rate": reject_rate,
            "outstanding_amount": billing["outstanding_amount"],
            "current_month_amount": billing["current_month_amount"],
            "paid_amount": billing["paid_amount"],
            "platform_rate": get_platform_rate(),
        },
        "billing": billing,
        "billing_status": billing_status,
        "production_monthly": production_monthly,
        "recent_batches": recent_batches,
        "action_ledgers": action_ledgers,
        "current_period": current_period,
    }
