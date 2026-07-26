"""API lookup untuk autocomplete field."""

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse

from apps.tenants.middleware import get_request_tenant

from .models import (
    Customer,
    Location,
    PackagingUnit,
    ProductionBatch,
    ProductSKU,
    PutawayTask,
    RegulatoryLabel,
    SalesOrder,
)


def _results(items):
    return JsonResponse({"results": items})


@login_required
def lookup(request, kind: str):
    tenant = get_request_tenant(request)
    if tenant is None:
        return _results([])

    q = (request.GET.get("q") or "").strip()
    limit = min(int(request.GET.get("limit", 12)), 30)

    if kind == "sku":
        qs = ProductSKU.objects.filter(tenant=tenant, is_active=True)
        if q:
            qs = qs.filter(Q(code__icontains=q) | Q(name__icontains=q))
        items = [
            {"id": s.pk, "label": f"{s.code} · {s.name}", "value": s.code}
            for s in qs.order_by("code")[:limit]
        ]
        return _results(items)

    if kind == "customer":
        qs = tenant.customers.all()
        if q:
            qs = qs.filter(Q(code__icontains=q) | Q(name__icontains=q))
        items = [
            {"id": c.pk, "label": f"{c.code} · {c.name}", "value": c.code}
            for c in qs.order_by("code")[:limit]
        ]
        return _results(items)

    if kind == "sales_order":
        qs = SalesOrder.objects.filter(
            tenant=tenant,
            status__in=[SalesOrder.Status.OPEN, SalesOrder.Status.PARTIAL],
        ).select_related("customer", "sku")
        if q:
            qs = qs.filter(
                Q(so_no__icontains=q)
                | Q(customer__name__icontains=q)
                | Q(customer__code__icontains=q)
                | Q(sku__code__icontains=q)
            )
        items = []
        for so in qs.order_by("-id")[:limit]:
            remaining = max(so.qty_ordered - so.qty_shipped, 0)
            wh_code = so.warehouse.code if so.warehouse_id else "?"
            items.append(
                {
                    "id": so.pk,
                    "label": f"{so.so_no} · {so.customer.name} · {so.sku.code} · {wh_code} (sisa {remaining})",
                    "value": so.so_no,
                    "meta": {"qty_remaining": remaining, "warehouse_id": so.warehouse_id},
                }
            )
        return _results(items)

    if kind == "batch":
        qs = ProductionBatch.objects.filter(tenant=tenant).select_related("sku")
        if q:
            qs = qs.filter(Q(batch_no__icontains=q) | Q(sku__code__icontains=q))
        items = [
            {
                "id": b.pk,
                "label": f"{b.batch_no} · {b.sku.code} (lolos {b.qc_pass})",
                "value": b.batch_no,
            }
            for b in qs.order_by("-created_at")[:limit]
        ]
        return _results(items)

    if kind in ("location", "location_parent"):
        qs = Location.objects.filter(tenant=tenant).select_related("warehouse")
        if kind == "location":
            qs = qs.filter(zone_type__in=[Location.ZoneType.FG, Location.ZoneType.RM])
        if q:
            qs = qs.filter(Q(code__icontains=q) | Q(warehouse__code__icontains=q))
        items = [
            {
                "id": loc.pk,
                "label": f"{loc.code} ({loc.get_zone_type_display()})",
                "value": loc.code,
            }
            for loc in qs.order_by("code")[:limit]
        ]
        return _results(items)

    if kind == "label_available":
        qs = RegulatoryLabel.objects.filter(
            tenant=tenant,
            status=RegulatoryLabel.Status.AVAILABLE,
        )
        if q:
            qs = qs.filter(seri_label__icontains=q)
        items = [
            {"id": lb.pk, "label": lb.seri_label, "value": lb.seri_label}
            for lb in qs.order_by("seri_label")[:limit]
        ]
        return _results(items)

    if kind == "putaway_location":
        from .warehouse_utils import get_request_warehouse

        warehouse = get_request_warehouse(request, tenant)
        qr = (request.GET.get("qr") or "").strip()
        if qr:
            task = (
                PutawayTask.objects.filter(
                    tenant=tenant,
                    unit__qr_code=qr,
                    status__in=[PutawayTask.Status.QUEUED, PutawayTask.Status.IN_PROGRESS],
                )
                .select_related("suggested_location")
                .first()
            )
            if task and task.suggested_location:
                loc = task.suggested_location
                return _results(
                    [
                        {
                            "id": loc.pk,
                            "label": f"{loc.code} (usulan)",
                            "value": loc.code,
                            "meta": {"suggested": True},
                        }
                    ]
                )
        qs = Location.objects.filter(tenant=tenant, zone_type=Location.ZoneType.FG)
        if warehouse:
            qs = qs.filter(warehouse=warehouse)
        if q:
            qs = qs.filter(code__icontains=q)
        items = [
            {"id": loc.pk, "label": loc.code, "value": loc.code}
            for loc in qs.order_by("code")[:limit]
        ]
        return _results(items)

    if kind == "bungkus_qr":
        qs = PackagingUnit.objects.filter(
            tenant=tenant,
            unit_level=PackagingUnit.Level.BUNGKUS,
        ).select_related("sku")
        if q:
            qs = qs.filter(qr_code__icontains=q)
        items = [
            {"id": u.pk, "label": f"{u.qr_code} · {u.sku.code}", "value": u.qr_code}
            for u in qs.order_by("-id")[:limit]
        ]
        return _results(items)

    if kind == "supplier":
        qs = tenant.suppliers.all()
        if q:
            qs = qs.filter(Q(code__icontains=q) | Q(name__icontains=q))
        items = [
            {"id": s.pk, "label": f"{s.code} · {s.name}", "value": s.code}
            for s in qs.order_by("name")[:limit]
        ]
        return _results(items)

    if kind == "raw_material":
        try:
            from apps.procurement.models import RawMaterial
        except ImportError:
            return _results([])
        qs = RawMaterial.objects.filter(tenant=tenant, is_active=True)
        if q:
            qs = qs.filter(Q(code__icontains=q) | Q(name__icontains=q))
        items = [
            {"id": m.pk, "label": f"{m.code} · {m.name}", "value": m.code}
            for m in qs.order_by("code")[:limit]
        ]
        return _results(items)

    if kind == "purchase_order":
        try:
            from apps.procurement.models import PurchaseOrder
        except ImportError:
            return _results([])
        qs = PurchaseOrder.objects.filter(tenant=tenant).select_related("supplier")
        if q:
            qs = qs.filter(
                Q(po_no__icontains=q) | Q(asn_no__icontains=q) | Q(supplier__name__icontains=q)
            )
        items = [
            {
                "id": po.pk,
                "label": f"{po.po_no} · {po.supplier.name} ({po.get_status_display()})",
                "value": po.po_no,
            }
            for po in qs.order_by("-created_at")[:limit]
        ]
        return _results(items)

    if kind == "rm_lot_available":
        try:
            from apps.inbound_rm.models import RawMaterialLot
        except ImportError:
            return _results([])
        qs = RawMaterialLot.objects.filter(
            tenant=tenant,
            status=RawMaterialLot.Status.AVAILABLE,
        ).select_related("material")
        if q:
            qs = qs.filter(Q(lot_no__icontains=q) | Q(material__code__icontains=q))
        items = [
            {
                "id": lot.pk,
                "label": f"{lot.lot_no} · {lot.material.code} ({lot.qty_available} {lot.material.unit})",
                "value": lot.lot_no,
            }
            for lot in qs.order_by("created_at")[:limit]
        ]
        return _results(items)

    return _results([])
