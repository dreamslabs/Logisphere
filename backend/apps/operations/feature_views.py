"""Views POD, retur, wave, opname, finance, karantina, notifikasi."""

from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.tenants.middleware import get_request_tenant
from apps.tenants.module_registry import feature_required

from .decorators import ADMIN_ROLES, OUTBOUND_ROLES, WMS_ROLES, role_required
from .delivery_orders import count_available_bals, scan_pick_line
from .feature_forms import (
    ProofOfDeliveryForm,
    QuarantineForm,
    QuarantineReleaseForm,
    ReturnOrderForm,
    ReturnScanForm,
    StockOpnameForm,
    WavePickScanForm,
)
from .listing import apply_search, paginate, query_string
from .models import (
    DeliveryOrder,
    DeliveryOrderLine,
    OpsNotification,
    PackagingUnit,
    ProductSKU,
    ProofOfDelivery,
    ReturnOrder,
    ReturnOrderLine,
    SalesOrder,
    StockAdjustment,
)
from .numbering import next_document_no
from .opname_service import apply_stock_opname


def _ctx(request, **extra):
    return {"query_string": query_string(request), **extra}


@feature_required("outbound_pod")
@role_required(*OUTBOUND_ROLES, *ADMIN_ROLES)
def outbound_pod(request):
    tenant = get_request_tenant(request)
    form = ProofOfDeliveryForm(tenant=tenant)

    if request.method == "POST":
        form = ProofOfDeliveryForm(tenant=tenant, data=request.POST)
        if form.is_valid():
            pod = form.save(commit=False)
            pod.tenant = tenant
            pod.save()
            messages.success(request, f"POD untuk DO {pod.delivery_order.do_no} disimpan.")
            return redirect("outbound_pod")
        messages.error(request, "Gagal menyimpan POD.")

    pods = ProofOfDelivery.objects.filter(tenant=tenant).select_related(
        "delivery_order", "delivery_order__sales_order__customer"
    )
    search = request.GET.get("q", "").strip()
    pods = apply_search(pods, search, "delivery_order__do_no", "receiver_name")
    page_obj = paginate(request, pods.order_by("-received_at"), per_page=10)

    pending = DeliveryOrder.objects.filter(
        tenant=tenant,
        status=DeliveryOrder.Status.SHIPPED,
    ).exclude(pod__isnull=False).count()

    return render(
        request,
        "outbound/pod.html",
        _ctx(
            request,
            form=form,
            page_obj=page_obj,
            pods=page_obj.object_list,
            pending_count=pending,
            filters={"q": search},
        ),
    )


@feature_required("outbound_return")
@role_required(*OUTBOUND_ROLES, *ADMIN_ROLES)
def outbound_return(request):
    tenant = get_request_tenant(request)
    create_form = ReturnOrderForm(tenant=tenant)
    scan_form = ReturnScanForm()
    active_return = None

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create":
            create_form = ReturnOrderForm(tenant=tenant, data=request.POST)
            if create_form.is_valid():
                ret = create_form.save(commit=False)
                ret.tenant = tenant
                ret.return_no = next_document_no(tenant, ReturnOrder, "return_no", "RMA")
                do = ret.delivery_order
                if do:
                    ret.sales_order = do.sales_order
                ret.save()
                messages.success(request, f"Retur {ret.return_no} dibuat.")
                return redirect(f"{reverse('outbound_return')}?return_id={ret.pk}")
            messages.error(request, "Gagal membuat retur.")
        elif action == "scan":
            ret_id = request.POST.get("return_id")
            active_return = get_object_or_404(ReturnOrder, pk=ret_id, tenant=tenant)
            scan_form = ReturnScanForm(request.POST)
            if scan_form.is_valid():
                qr = scan_form.cleaned_data["qr_code"].strip()
                unit = PackagingUnit.objects.filter(
                    tenant=tenant,
                    qr_code=qr,
                    unit_level=PackagingUnit.Level.BAL,
                ).first()
                if not unit:
                    messages.error(request, "QR bal tidak ditemukan.")
                elif unit.status != PackagingUnit.Status.SHIPPED:
                    messages.error(request, f"Unit status {unit.get_status_display()} — harus SHIPPED.")
                elif ReturnOrderLine.objects.filter(unit=unit).exists():
                    messages.error(request, "Bal sudah tercatat di retur lain.")
                else:
                    ReturnOrderLine.objects.create(
                        return_order=active_return,
                        unit=unit,
                        condition=scan_form.cleaned_data["condition"],
                    )
                    if scan_form.cleaned_data["condition"] == "DAMAGED":
                        unit.status = PackagingUnit.Status.QUARANTINE
                    else:
                        unit.status = PackagingUnit.Status.AVAILABLE
                    unit.location = None
                    unit.save(update_fields=["status", "location"])
                    active_return.status = ReturnOrder.Status.RECEIVED
                    active_return.save(update_fields=["status"])
                    messages.success(request, f"{qr} diterima retur.")
                return redirect(f"?return_id={active_return.pk}")
            messages.error(request, "Scan retur gagal.")

    ret_id = request.GET.get("return_id")
    if ret_id:
        active_return = get_object_or_404(ReturnOrder, pk=ret_id, tenant=tenant)

    returns_qs = ReturnOrder.objects.filter(tenant=tenant).select_related("delivery_order")
    search = request.GET.get("q", "").strip()
    returns_qs = apply_search(returns_qs, search, "return_no", "delivery_order__do_no")
    page_obj = paginate(request, returns_qs.order_by("-created_at"), per_page=10)

    lines = []
    if active_return:
        lines = active_return.lines.select_related("unit").all()

    return render(
        request,
        "outbound/return.html",
        _ctx(
            request,
            create_form=create_form,
            scan_form=scan_form,
            active_return=active_return,
            lines=lines,
            page_obj=page_obj,
            returns=page_obj.object_list,
            filters={"q": search},
        ),
    )


@feature_required("outbound_wave")
@role_required(*OUTBOUND_ROLES, *ADMIN_ROLES)
def outbound_wave(request):
    tenant = get_request_tenant(request)
    scan_form = WavePickScanForm()

    if request.method == "POST":
        scan_form = WavePickScanForm(request.POST)
        if scan_form.is_valid():
            do = get_object_or_404(
                DeliveryOrder,
                pk=scan_form.cleaned_data["do_id"],
                tenant=tenant,
            )
            qr = scan_form.cleaned_data["qr_code"].strip()
            ok, err = scan_pick_line(do, tenant, qr)
            if ok:
                messages.success(request, f"{qr} di-pick untuk DO {do.do_no}.")
            else:
                messages.error(request, err)
            return redirect("outbound_wave")

    dos = (
        DeliveryOrder.objects.filter(
            tenant=tenant,
            status__in=[DeliveryOrder.Status.PICKING, DeliveryOrder.Status.ALLOCATED],
        )
        .select_related("sales_order", "sales_order__customer", "sales_order__sku")
        .order_by("status", "-updated_at")
    )
    lines = (
        DeliveryOrderLine.objects.filter(
            delivery_order__tenant=tenant,
            delivery_order__status__in=[
                DeliveryOrder.Status.PICKING,
                DeliveryOrder.Status.ALLOCATED,
            ],
        )
        .select_related("unit", "delivery_order")
        .order_by("delivery_order__do_no", "unit__qr_code")
    )
    return render(
        request,
        "outbound/wave.html",
        _ctx(
            request,
            dos=dos,
            lines=lines,
            scan_form=scan_form,
            total_lines=lines.count(),
        ),
    )


@feature_required("wms_stock_opname")
@role_required(*WMS_ROLES, *ADMIN_ROLES)
def wms_stock_opname(request):
    tenant = get_request_tenant(request)
    form = StockOpnameForm()

    if request.method == "POST":
        form = StockOpnameForm(request.POST)
        if form.is_valid():
            qr = form.cleaned_data["qr_code"].strip()
            unit = PackagingUnit.objects.filter(tenant=tenant, qr_code=qr).first()
            if not unit:
                messages.error(request, "QR tidak ditemukan.")
            else:
                ok, result = apply_stock_opname(
                    tenant,
                    unit,
                    form.cleaned_data["adjustment_type"],
                    form.cleaned_data["reason"],
                    form.cleaned_data.get("notes", ""),
                    request.user,
                )
                if ok:
                    messages.success(request, f"Opname {result.adj_no} untuk {qr} dicatat.")
                else:
                    messages.error(request, result)
            return redirect("wms_stock_opname")
        messages.error(request, "Gagal mencatat opname.")

    adj_qs = StockAdjustment.objects.filter(tenant=tenant).select_related("unit", "sku", "created_by")
    search = request.GET.get("q", "").strip()
    adj_qs = apply_search(adj_qs, search, "adj_no", "unit__qr_code", "reason")
    page_obj = paginate(request, adj_qs.order_by("-created_at"), per_page=10)

    return render(
        request,
        "wms/opname.html",
        _ctx(
            request,
            form=form,
            page_obj=page_obj,
            adjustments=page_obj.object_list,
            filters={"q": search},
        ),
    )


@feature_required("mes_quarantine")
@role_required(*WMS_ROLES, *ADMIN_ROLES)
def wms_quarantine(request):
    tenant = get_request_tenant(request)
    hold_form = QuarantineForm()
    release_form = QuarantineReleaseForm()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "hold":
            hold_form = QuarantineForm(request.POST)
            if hold_form.is_valid():
                qr = hold_form.cleaned_data["qr_code"].strip()
                unit = PackagingUnit.objects.filter(tenant=tenant, qr_code=qr).first()
                if not unit:
                    messages.error(request, "QR tidak ditemukan.")
                elif unit.status == PackagingUnit.Status.SHIPPED:
                    messages.error(request, "Unit sudah SHIPPED — gunakan retur.")
                else:
                    unit.status = PackagingUnit.Status.QUARANTINE
                    unit.save(update_fields=["status"])
                    StockAdjustment.objects.create(
                        tenant=tenant,
                        adj_no=next_document_no(tenant, StockAdjustment, "adj_no", "HLD"),
                        unit=unit,
                        sku=unit.sku,
                        qty_delta=0,
                        reason=f"Karantina: {hold_form.cleaned_data['reason'][:100]}",
                        created_by=request.user,
                    )
                    messages.success(request, f"{qr} di-hold ke karantina.")
                return redirect("wms_quarantine")
        elif action == "release":
            release_form = QuarantineReleaseForm(request.POST)
            if release_form.is_valid():
                qr = release_form.cleaned_data["qr_code"].strip()
                unit = PackagingUnit.objects.filter(
                    tenant=tenant,
                    qr_code=qr,
                    status=PackagingUnit.Status.QUARANTINE,
                ).first()
                if not unit:
                    messages.error(request, "Unit tidak dalam karantina.")
                else:
                    unit.status = PackagingUnit.Status.AVAILABLE
                    unit.save(update_fields=["status"])
                    messages.success(request, f"{qr} dilepas dari karantina.")
                return redirect("wms_quarantine")

    qs = PackagingUnit.objects.filter(
        tenant=tenant,
        status=PackagingUnit.Status.QUARANTINE,
    ).select_related("sku")
    search = request.GET.get("q", "").strip()
    qs = apply_search(qs, search, "qr_code")
    page_obj = paginate(request, qs.order_by("-created_at"), per_page=10)

    return render(
        request,
        "wms/quarantine.html",
        _ctx(
            request,
            hold_form=hold_form,
            release_form=release_form,
            page_obj=page_obj,
            units=page_obj.object_list,
            filters={"q": search},
        ),
    )


@feature_required("wms_rm_inventory_view")
@role_required(*WMS_ROLES, *ADMIN_ROLES)
def wms_rm_inventory(request):
    tenant = get_request_tenant(request)
    lots = []
    search = request.GET.get("q", "").strip()

    try:
        from apps.inbound_rm.models import RawMaterialLot

        lots_qs = RawMaterialLot.objects.filter(tenant=tenant).select_related(
            "material", "location", "supplier"
        )
        if search:
            lots_qs = lots_qs.filter(material__code__icontains=search) | lots_qs.filter(
                lot_no__icontains=search
            )
        page_obj = paginate(request, lots_qs.order_by("-created_at"), per_page=15)
        lots = page_obj.object_list
    except ImportError:
        page_obj = None
        messages.warning(request, "Modul inbound RM tidak aktif di server.")

    return render(
        request,
        "wms/rm_inventory.html",
        _ctx(request, page_obj=page_obj, lots=lots, filters={"q": search}),
    )


@feature_required("finance_summary")
@role_required(*ADMIN_ROLES, *OUTBOUND_ROLES)
def finance_summary(request):
    tenant = get_request_tenant(request)
    skus = ProductSKU.objects.filter(tenant=tenant, is_active=True)

    stock_value = Decimal("0")
    stock_rows = []
    for sku in skus:
        avail = count_available_bals(tenant, sku)
        cost = sku.unit_cost or Decimal("0")
        value = cost * avail
        stock_value += value
        stock_rows.append({"sku": sku, "avail": avail, "value": value})

    revenue = Decimal("0")
    for so in SalesOrder.objects.filter(tenant=tenant).select_related("sku"):
        cost = so.sku.unit_cost or Decimal("0")
        revenue += cost * so.qty_shipped

    shipped = PackagingUnit.objects.filter(
        tenant=tenant,
        unit_level=PackagingUnit.Level.BAL,
        status=PackagingUnit.Status.SHIPPED,
    ).count()

    return render(
        request,
        "finance/summary.html",
        _ctx(
            request,
            stock_rows=stock_rows,
            stock_value=stock_value,
            revenue=revenue,
            shipped=shipped,
        ),
    )


@feature_required("ops_notifications")
@login_required
def ops_notifications(request):
    tenant = get_request_tenant(request)
    qs = OpsNotification.objects.filter(tenant=tenant)
    unread = qs.filter(is_read=False).count()
    page_obj = paginate(request, qs.order_by("-created_at"), per_page=15)

    if request.method == "POST" and request.POST.get("action") == "mark_read":
        qs.filter(is_read=False).update(is_read=True)
        messages.success(request, "Semua notifikasi ditandai dibaca.")
        return redirect("ops_notifications")

    return render(
        request,
        "ops/notifications.html",
        _ctx(request, page_obj=page_obj, notifications=page_obj.object_list, unread=unread),
    )


@login_required
@require_POST
def ops_notification_mark_read(request, pk):
    tenant = get_request_tenant(request)
    notif = get_object_or_404(OpsNotification, pk=pk, tenant=tenant)
    notif.is_read = True
    notif.save(update_fields=["is_read"])
    return redirect(request.META.get("HTTP_REFERER", "ops_notifications"))
