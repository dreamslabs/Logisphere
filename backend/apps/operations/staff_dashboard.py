from datetime import timedelta

from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.accounts.models import User
from apps.operations.models import (
    DeliveryOrder,
    InboundFGDraft,
    PackagingUnit,
    ProductionBatch,
    PutawayTask,
    RegulatoryLabel,
    SalesOrder,
)
from apps.operations.owner_dashboard import _bar_series, _month_labels

ROLE_CONFIG = {
    User.Role.QC_OFFICER: {
        "page_title": "Dashboard Produksi & QC",
        "welcome": "Pantau batch produksi, hasil QC, dan reject rate harian Anda.",
        "accent_kpi": 1,
    },
    User.Role.PACKING_OPERATOR: {
        "page_title": "Dashboard Packing",
        "welcome": "Pantau unit bal, status packing, dan pita cukai yang terpasang.",
        "accent_kpi": 0,
    },
    User.Role.WAREHOUSE: {
        "page_title": "Dashboard Gudang",
        "welcome": "Pantau putaway, inbound FG, dan ketersediaan stok bal.",
        "accent_kpi": 0,
    },
    User.Role.LOGISTICS: {
        "page_title": "Dashboard Pengiriman",
        "welcome": "Pantau sales order, delivery order, dan status pengiriman.",
        "accent_kpi": 1,
    },
    User.Role.AUDITOR: {
        "page_title": "Dashboard Audit",
        "welcome": "Ringkasan read-only untuk kepatuhan dan jejak audit produksi.",
        "accent_kpi": 0,
    },
    User.Role.TENANT_ADMIN: {
        "page_title": "Dashboard Operasional",
        "welcome": "Ringkasan lintas modul untuk mengawasi operasional pabrik.",
        "accent_kpi": 0,
    },
    User.Role.PLATFORM_ADMIN: {
        "page_title": "Dashboard Platform",
        "welcome": "Akses cepat ke kelola pabrik dan billing platform.",
        "accent_kpi": 0,
    },
}


def _tenant_qs(model, tenant):
    return model.objects.filter(tenant=tenant)


def _reject_rate(tenant):
    totals = _tenant_qs(ProductionBatch, tenant).aggregate(
        gross=Sum("gross_qty"),
        reject=Sum("qc_reject"),
    )
    if totals["gross"]:
        return round((totals["reject"] or 0) / totals["gross"] * 100, 1)
    return 0


def _status_chart(queryset, status_field="status", choices=None):
    rows = queryset.values(status_field).annotate(count=Count("id")).order_by(status_field)
    labels = dict(choices) if choices else {}
    items = [{"label": labels.get(row[status_field], row[status_field]), "value": row["count"]} for row in rows]
    return _bar_series(items)


def _apply_role_meta(data, role):
    meta = ROLE_CONFIG.get(role, ROLE_CONFIG[User.Role.TENANT_ADMIN])
    data["page_title"] = meta["page_title"]
    data["welcome_text"] = meta["welcome"]
    data["accent_kpi"] = meta["accent_kpi"]
    return data


def _build_mes_qc(tenant, now):
    month_batches = _tenant_qs(ProductionBatch, tenant).filter(
        created_at__year=now.year,
        created_at__month=now.month,
    )
    qc_month = month_batches.aggregate(total=Sum("qc_pass"))["total"] or 0
    monthly_raw = {
        row["month"].strftime("%Y-%m"): row["stems"]
        for row in _tenant_qs(ProductionBatch, tenant)
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(stems=Sum("qc_pass"))
        if row["month"]
    }
    return {
        "dashboard_type": "mes_qc",
        "page_sub": f"Pelinting & QC · {tenant.name}",
        "quick_links": [{"label": "Input Batch QC", "url_name": "mes_qc", "primary": True}],
        "kpis": [
            {"label": "Batch bulan ini", "value": month_batches.count(), "em": "batch"},
            {"label": "Lolos QC bulan ini", "value": qc_month, "em": "batang", "format": "int"},
            {"label": "Reject rate", "value": _reject_rate(tenant), "em": "%", "format": "raw"},
            {"label": "Shift aktif", "value": month_batches.values("shift").distinct().count(), "em": "shift"},
        ],
        "charts": [
            {
                "title": "Tren QC 6 bulan",
                "subtitle": "batang lolos",
                "items": _bar_series(
                    [
                        {"label": label, "value": monthly_raw.get(label, 0), "display": label[5:]}
                        for label in _month_labels(6)
                    ]
                ),
            }
        ],
        "recent_batches": _tenant_qs(ProductionBatch, tenant)
        .select_related("sku")
        .order_by("-created_at")[:8],
    }


def _build_mes_packing(tenant, now):
    bal_qs = _tenant_qs(PackagingUnit, tenant).filter(unit_level=PackagingUnit.Level.BAL)
    unit_qs = _tenant_qs(PackagingUnit, tenant)
    labels_applied = _tenant_qs(RegulatoryLabel, tenant).filter(status=RegulatoryLabel.Status.APPLIED).count()
    return {
        "dashboard_type": "mes_packing",
        "page_sub": f"Packing & QR · {tenant.name}",
        "quick_links": [{"label": "Packing + QR", "url_name": "mes_packing", "primary": True}],
        "kpis": [
            {"label": "Bal produksi", "value": bal_qs.filter(status=PackagingUnit.Status.IN_PRODUCTION).count(), "em": "unit"},
            {"label": "Menunggu receipt", "value": bal_qs.filter(status=PackagingUnit.Status.PENDING_RECEIPT).count(), "em": "bal"},
            {"label": "Pita terpasang", "value": labels_applied, "em": "label"},
            {
                "label": "QR dibuat bulan ini",
                "value": unit_qs.filter(created_at__year=now.year, created_at__month=now.month).count(),
                "em": "unit",
            },
        ],
        "charts": [
            {
                "title": "Status unit bal",
                "subtitle": "semua periode",
                "items": _status_chart(bal_qs, choices=PackagingUnit.Status.choices),
                "wide": True,
            }
        ],
        "recent_units": bal_qs.select_related("sku", "batch").order_by("-created_at")[:8],
    }


def _build_wms(tenant, now):
    bal_qs = _tenant_qs(PackagingUnit, tenant).filter(unit_level=PackagingUnit.Level.BAL)
    putaway_qs = _tenant_qs(PutawayTask, tenant)
    inbound_qs = _tenant_qs(InboundFGDraft, tenant)
    quick_links = [
        {"label": "Putaway", "url_name": "wms_putaway", "primary": True},
        {"label": "Inquiry QR", "url_name": "wms_inquiry"},
    ]
    if tenant.module_inbound_enabled:
        quick_links.insert(1, {"label": "Inbound FG", "url_name": "wms_inbound"})
    return {
        "dashboard_type": "wms",
        "page_sub": f"Warehouse · {tenant.name}",
        "quick_links": quick_links,
        "kpis": [
            {"label": "Putaway antre", "value": putaway_qs.filter(status=PutawayTask.Status.QUEUED).count(), "em": "task"},
            {"label": "Putaway proses", "value": putaway_qs.filter(status=PutawayTask.Status.IN_PROGRESS).count(), "em": "task"},
            {"label": "Inbound terbuka", "value": inbound_qs.exclude(status=InboundFGDraft.Status.COMPLETE).count(), "em": "draft"},
            {"label": "Bal available", "value": bal_qs.filter(status=PackagingUnit.Status.AVAILABLE).count(), "em": "siap"},
        ],
        "charts": [
            {
                "title": "Stok bal per status",
                "subtitle": "snapshot gudang",
                "items": _status_chart(bal_qs, choices=PackagingUnit.Status.choices),
                "wide": True,
            },
            {
                "title": "Status putaway",
                "subtitle": "task aktif",
                "items": _status_chart(putaway_qs, choices=PutawayTask.Status.choices),
                "fill_class": "chart-bar-fill-alt",
                "wide": True,
            },
        ],
        "recent_tasks": putaway_qs.select_related("unit", "suggested_location").order_by("-id")[:8],
    }


def _build_outbound(tenant, now):
    do_qs = _tenant_qs(DeliveryOrder, tenant)
    so_qs = _tenant_qs(SalesOrder, tenant)
    return {
        "dashboard_type": "outbound",
        "page_sub": f"Logistics · {tenant.name}",
        "quick_links": [
            {"label": "SO / DO", "url_name": "outbound_so", "primary": True},
            {"label": "Picking", "url_name": "outbound_pick"},
            {"label": "Load Scan", "url_name": "outbound_load"},
            {"label": "Confirm Ship", "url_name": "outbound_ship"},
        ],
        "kpis": [
            {"label": "SO terbuka", "value": so_qs.exclude(status=SalesOrder.Status.FULFILLED).count(), "em": "order"},
            {"label": "DO aktif", "value": do_qs.exclude(status=DeliveryOrder.Status.SHIPPED).count(), "em": "belum ship"},
            {"label": "DO picking", "value": do_qs.filter(status=DeliveryOrder.Status.PICKING).count(), "em": "proses"},
            {"label": "DO shipped", "value": do_qs.filter(status=DeliveryOrder.Status.SHIPPED).count(), "em": "selesai"},
        ],
        "charts": [
            {
                "title": "Status delivery order",
                "subtitle": "semua DO",
                "items": _status_chart(do_qs, choices=DeliveryOrder.Status.choices),
                "fill_class": "chart-bar-fill-warn",
                "wide": True,
            },
            {
                "title": "Status sales order",
                "subtitle": "semua SO",
                "items": _status_chart(so_qs, choices=SalesOrder.Status.choices),
                "fill_class": "chart-bar-fill-alt",
                "wide": True,
            },
        ],
        "recent_orders": do_qs.select_related("sales_order").order_by("-id")[:8],
    }


def _build_auditor(tenant, now):
    bal_qs = _tenant_qs(PackagingUnit, tenant).filter(unit_level=PackagingUnit.Level.BAL)
    label_qs = _tenant_qs(RegulatoryLabel, tenant)
    qc_total = _tenant_qs(ProductionBatch, tenant).aggregate(total=Sum("qc_pass"))["total"] or 0
    return {
        "dashboard_type": "auditor",
        "page_sub": f"Audit read-only · {tenant.name}",
        "quick_links": [{"label": "Portal Audit Lengkap", "url_name": "portal_audit", "primary": True}],
        "kpis": [
            {"label": "Lolos QC", "value": qc_total, "em": "batang", "format": "int"},
            {"label": "Pita cukai", "value": label_qs.count(), "em": "record"},
            {"label": "Bal shipped", "value": bal_qs.filter(status=PackagingUnit.Status.SHIPPED).count(), "em": "unit"},
            {"label": "Batch tercatat", "value": _tenant_qs(ProductionBatch, tenant).count(), "em": "batch"},
        ],
        "charts": [
            {
                "title": "Stok bal per status",
                "subtitle": "read-only",
                "items": _status_chart(bal_qs, choices=PackagingUnit.Status.choices),
                "wide": True,
            },
            {
                "title": "Status pita cukai",
                "subtitle": "read-only",
                "items": _status_chart(label_qs, choices=RegulatoryLabel.Status.choices),
                "fill_class": "chart-bar-fill-alt",
                "wide": True,
            },
        ],
        "recent_batches": _tenant_qs(ProductionBatch, tenant)
        .select_related("sku")
        .order_by("-created_at")[:6],
    }


def _build_tenant_admin(tenant, now):
    mes = _build_mes_qc(tenant, now)
    wms = _build_wms(tenant, now)
    outbound = _build_outbound(tenant, now)
    from apps.operations.warehouse_utils import fg_warehouse_stock_rows

    return {
        "dashboard_type": "tenant_admin",
        "page_sub": f"Operasional pabrik · {tenant.name}",
        "quick_links": [
            {"label": "Master SKU", "url_name": "admin_sku", "primary": True},
            {"label": "Admin Lokasi", "url_name": "admin_lokasi"},
            {"label": "Produksi QC", "url_name": "mes_qc"},
            {"label": "Putaway", "url_name": "wms_putaway"},
            {"label": "SO / DO", "url_name": "outbound_so"},
        ],
        "kpis": [
            {"label": "Lolos QC bulan ini", "value": mes["kpis"][1]["value"], "em": "batang", "format": "int"},
            {"label": "Bal available", "value": wms["kpis"][3]["value"], "em": "siap"},
            {"label": "DO aktif", "value": outbound["kpis"][1]["value"], "em": "order"},
            {"label": "Putaway antre", "value": wms["kpis"][0]["value"], "em": "task"},
        ],
        "charts": mes["charts"] + outbound["charts"][:1],
        "recent_batches": mes["recent_batches"],
        "extra_stats": [
            {"label": "Inbound terbuka", "value": wms["kpis"][2]["value"]},
            {"label": "SO terbuka", "value": outbound["kpis"][0]["value"]},
        ],
        "warehouse_rows": fg_warehouse_stock_rows(tenant),
    }


def _build_platform_admin(tenant, now):
    return {
        "dashboard_type": "platform_admin",
        "page_sub": "Kelola seluruh pabrik di platform",
        "quick_links": [
            {"label": "Kelola Pabrik", "url_name": "platform_tenant_list", "primary": True},
            {"label": "Billing Platform", "url_name": "platform_billing"},
        ],
        "kpis": [
            {"label": "Tenant aktif", "value": tenant.__class__.objects.filter(is_active=True).count(), "em": "pabrik"},
            {"label": "Cabang preview", "value": tenant.name, "em": "tenant aktif", "format": "raw"},
            {"label": "Batch tenant ini", "value": _tenant_qs(ProductionBatch, tenant).count(), "em": "batch"},
            {"label": "DO aktif tenant", "value": _tenant_qs(DeliveryOrder, tenant).exclude(status=DeliveryOrder.Status.SHIPPED).count(), "em": "order"},
        ],
        "charts": [],
    }


BUILDERS = {
    User.Role.QC_OFFICER: _build_mes_qc,
    User.Role.PACKING_OPERATOR: _build_mes_packing,
    User.Role.WAREHOUSE: _build_wms,
    User.Role.LOGISTICS: _build_outbound,
    User.Role.AUDITOR: _build_auditor,
    User.Role.TENANT_ADMIN: _build_tenant_admin,
    User.Role.PLATFORM_ADMIN: _build_platform_admin,
}


def resolve_dashboard_route(user):
    if user.is_superuser or user.role == User.Role.PLATFORM_ADMIN:
        return "platform"
    if user.role == User.Role.TENANT_OWNER:
        return "owner"
    return "staff"


def build_staff_dashboard(user, tenant):
    role = user.role
    builder = BUILDERS.get(role, _build_tenant_admin)
    if user.is_superuser:
        builder = _build_platform_admin

    data = builder(tenant, timezone.localdate())
    data["tenant"] = tenant
    data["role_label"] = user.get_role_display()
    return _apply_role_meta(data, role if not user.is_superuser else User.Role.PLATFORM_ADMIN)
