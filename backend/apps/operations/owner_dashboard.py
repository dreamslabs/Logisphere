from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.accounts.models import User
from apps.billing.models import TenantBillingLedger
from apps.billing.services import get_owner_ledgers, summarize_ledgers
from apps.operations.models import DeliveryOrder, PackagingUnit, ProductionBatch
from apps.tenants.utils import get_owner_branches

UserModel = get_user_model()


def _month_labels(count=6):
    first_of_month = timezone.localdate().replace(day=1)
    labels = []
    cursor = first_of_month
    for _ in range(count - 1):
        cursor = (cursor - timedelta(days=1)).replace(day=1)
    for _ in range(count):
        labels.append(cursor.strftime("%Y-%m"))
        year = cursor.year + (1 if cursor.month == 12 else 0)
        month = 1 if cursor.month == 12 else cursor.month + 1
        cursor = cursor.replace(year=year, month=month)
    return labels


MONTH_NAMES_ID = [
    "",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "Mei",
    "Jun",
    "Jul",
    "Agu",
    "Sep",
    "Okt",
    "Nov",
    "Des",
]


def _month_display_id(period_label):
    year, month = period_label.split("-")
    return f"{MONTH_NAMES_ID[int(month)]} '{year[2:]}"


def _bar_series(items, value_key="value"):
    max_value = max((item[value_key] for item in items), default=0) or 1
    for item in items:
        pct = round((item[value_key] / max_value) * 100, 1)
        item["pct"] = pct
        item["width_pct"] = int(round(pct))
    return items


def build_owner_dashboard(user):
    branches = list(get_owner_branches(user))
    branch_ids = [branch.pk for branch in branches]
    now = timezone.localdate()
    current_period = now.strftime("%Y-%m")

    workers_count = (
        UserModel.objects.filter(tenant_memberships__tenant_id__in=branch_ids)
        .exclude(role__in=[User.Role.TENANT_OWNER, User.Role.PLATFORM_ADMIN])
        .distinct()
        .count()
    )

    qc_month = (
        ProductionBatch.objects.filter(
            tenant_id__in=branch_ids,
            created_at__year=now.year,
            created_at__month=now.month,
        ).aggregate(total=Sum("qc_pass"))["total"]
        or 0
    )

    qc_total = (
        ProductionBatch.objects.filter(tenant_id__in=branch_ids).aggregate(total=Sum("qc_pass"))["total"] or 0
    )

    available_bal = PackagingUnit.objects.filter(
        tenant_id__in=branch_ids,
        unit_level=PackagingUnit.Level.BAL,
        status=PackagingUnit.Status.AVAILABLE,
    ).count()

    open_do = (
        DeliveryOrder.objects.filter(tenant_id__in=branch_ids)
        .exclude(status=DeliveryOrder.Status.SHIPPED)
        .count()
    )

    shipped_do = DeliveryOrder.objects.filter(
        tenant_id__in=branch_ids,
        status=DeliveryOrder.Status.SHIPPED,
    ).count()

    ledgers = list(get_owner_ledgers(user))
    billing = summarize_ledgers(ledgers)
    billing_status = {
        "open": sum(1 for ledger in ledgers if ledger.status == TenantBillingLedger.Status.OPEN),
        "invoiced": sum(1 for ledger in ledgers if ledger.status == TenantBillingLedger.Status.INVOICED),
        "paid": sum(1 for ledger in ledgers if ledger.status == TenantBillingLedger.Status.PAID),
    }

    monthly_raw = {
        row["month"].strftime("%Y-%m"): row["stems"]
        for row in ProductionBatch.objects.filter(tenant_id__in=branch_ids)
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

    branch_rows = []
    for branch in branches:
        branch_qc_month = (
            ProductionBatch.objects.filter(
                tenant=branch,
                created_at__year=now.year,
                created_at__month=now.month,
            ).aggregate(total=Sum("qc_pass"))["total"]
            or 0
        )
        branch_workers = (
            UserModel.objects.filter(tenant_memberships__tenant=branch)
            .exclude(role__in=[User.Role.TENANT_OWNER, User.Role.PLATFORM_ADMIN])
            .distinct()
            .count()
        )
        branch_open_do = (
            DeliveryOrder.objects.filter(tenant=branch)
            .exclude(status=DeliveryOrder.Status.SHIPPED)
            .count()
        )
        branch_ledger = next(
            (ledger for ledger in ledgers if ledger.tenant_id == branch.pk and ledger.period_label == current_period),
            None,
        )
        branch_rows.append(
            {
                "tenant": branch,
                "qc_month": branch_qc_month,
                "workers": branch_workers,
                "open_do": branch_open_do,
                "available_bal": PackagingUnit.objects.filter(
                    tenant=branch,
                    unit_level=PackagingUnit.Level.BAL,
                    status=PackagingUnit.Status.AVAILABLE,
                ).count(),
                "billing_status": branch_ledger.get_status_display() if branch_ledger else "—",
                "billing_amount": branch_ledger.amount_idr if branch_ledger else Decimal("0"),
            }
        )

    branch_chart = _bar_series(
        [{"label": row["tenant"].name[:18], "value": row["qc_month"]} for row in branch_rows]
    )

    do_status = (
        DeliveryOrder.objects.filter(tenant_id__in=branch_ids)
        .values("status")
        .annotate(count=Count("id"))
        .order_by("status")
    )
    do_chart = _bar_series(
        [
            {
                "label": dict(DeliveryOrder.Status.choices).get(row["status"], row["status"]),
                "value": row["count"],
            }
            for row in do_status
        ]
    )

    recent_batches = (
        ProductionBatch.objects.filter(tenant_id__in=branch_ids)
        .select_related("tenant", "sku")
        .order_by("-created_at")[:8]
    )

    reject_rate = 0
    totals = ProductionBatch.objects.filter(tenant_id__in=branch_ids).aggregate(
        gross=Sum("gross_qty"),
        reject=Sum("qc_reject"),
    )
    if totals["gross"]:
        reject_rate = round((totals["reject"] or 0) / totals["gross"] * 100, 1)

    return {
        "branches": branches,
        "branch_rows": branch_rows,
        "branch_chart": branch_chart,
        "kpis": {
            "branch_count": len(branches),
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
        },
        "billing": billing,
        "billing_status": billing_status,
        "production_monthly": production_monthly,
        "do_chart": do_chart,
        "recent_batches": recent_batches,
        "current_period": current_period,
    }
