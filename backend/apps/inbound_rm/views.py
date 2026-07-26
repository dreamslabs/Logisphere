from decimal import Decimal

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from apps.operations.decorators import ADMIN_ROLES, WMS_ROLES, role_required
from apps.operations.listing import apply_search, paginate, query_string
from apps.procurement.models import PurchaseOrder, PurchaseOrderLine
from apps.tenants.middleware import get_request_tenant
from apps.tenants.modules import supply_module_required

from .forms import QuarantineReleaseForm, ReceiveRMForm
from .models import GoodsReceiptRM, RawMaterialLot
from .services import receive_po_line, release_lot_from_quarantine


def _ctx(request, **extra):
    return {"query_string": query_string(request), **extra}


def _po_line_choices(tenant):
    choices = []
    po_qs = PurchaseOrder.objects.filter(
        tenant=tenant,
        status__in=[
            PurchaseOrder.Status.APPROVED,
            PurchaseOrder.Status.PARTIAL,
        ],
    ).prefetch_related("lines__material")
    for po in po_qs:
        for line in po.lines.all():
            remaining = line.qty_ordered - line.qty_received
            if remaining <= Decimal("0"):
                continue
            label = (
                f"{po.po_no} · {line.material.code} — sisa {remaining:.3f} {line.material.unit}"
            )
            choices.append((str(line.pk), label))
    return choices


@supply_module_required("inbound_rm")
@role_required(*WMS_ROLES, *ADMIN_ROLES)
def grn_list(request):
    tenant = get_request_tenant(request)
    qs = GoodsReceiptRM.objects.filter(tenant=tenant).select_related("purchase_order")
    page = paginate(request, qs.order_by("-created_at"), per_page=10)
    line_choices = _po_line_choices(tenant)

    receive_form = ReceiveRMForm(line_choices=line_choices)
    if request.method == "POST" and request.POST.get("action") == "receive":
        receive_form = ReceiveRMForm(request.POST, line_choices=line_choices)
        if receive_form.is_valid():
            po_line = get_object_or_404(
                PurchaseOrderLine,
                pk=receive_form.cleaned_data["po_line_id"],
                purchase_order__tenant=tenant,
            )
            po = po_line.purchase_order
            ok, msg = receive_po_line(
                tenant,
                po,
                po_line,
                receive_form.cleaned_data["qty_received"],
                receive_form.cleaned_data["lot_no"].strip(),
                receive_form.cleaned_data.get("location_code", "").strip(),
                request.user,
            )
            if ok:
                messages.success(request, msg)
            else:
                messages.error(request, msg)
            return redirect("inbound_rm_list")

    return render(
        request,
        "inbound_rm/grn_list.html",
        _ctx(
            request,
            page=page,
            grns=page.object_list,
            receive_form=receive_form,
            has_open_po_lines=bool(line_choices),
        ),
    )


@supply_module_required("inbound_rm")
@role_required(*ADMIN_ROLES)
def quarantine_list(request):
    tenant = get_request_tenant(request)
    qs = RawMaterialLot.objects.filter(tenant=tenant, status=RawMaterialLot.Status.QUARANTINE).select_related("material")
    page = paginate(request, qs.order_by("-created_at"), per_page=10)

    if request.method == "POST":
        form = QuarantineReleaseForm(request.POST)
        if form.is_valid():
            lot = get_object_or_404(RawMaterialLot, pk=form.cleaned_data["lot_id"], tenant=tenant)
            ok, msg = release_lot_from_quarantine(lot, form.cleaned_data.get("note", ""))
            if ok:
                messages.success(request, msg)
            else:
                messages.error(request, msg)
            return redirect("inbound_rm_quarantine")

    return render(
        request,
        "inbound_rm/quarantine_list.html",
        _ctx(request, page=page, lots=page.object_list),
    )
