from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from apps.operations.decorators import ADMIN_ROLES, WMS_ROLES, role_required
from apps.operations.listing import apply_search, paginate, query_string
from apps.procurement.models import PurchaseOrder
from apps.tenants.middleware import get_request_tenant
from apps.tenants.modules import supply_module_required

from .forms import QuarantineReleaseForm, ReceiveRMForm
from .models import GoodsReceiptRM, RawMaterialLot
from .services import receive_po_line, release_lot_from_quarantine


def _ctx(request, **extra):
    return {"query_string": query_string(request), **extra}


@supply_module_required("inbound_rm")
@role_required(*WMS_ROLES, *ADMIN_ROLES)
def grn_list(request):
    tenant = get_request_tenant(request)
    qs = GoodsReceiptRM.objects.filter(tenant=tenant).select_related("purchase_order")
    page = paginate(request, qs.order_by("-created_at"), per_page=10)
    po_qs = PurchaseOrder.objects.filter(
        tenant=tenant,
        status__in=[
            PurchaseOrder.Status.APPROVED,
            PurchaseOrder.Status.PARTIAL,
        ],
    ).prefetch_related("lines__material")

    receive_form = ReceiveRMForm()
    if request.method == "POST" and request.POST.get("action") == "receive":
        receive_form = ReceiveRMForm(request.POST)
        if receive_form.is_valid():
            po = get_object_or_404(PurchaseOrder, pk=receive_form.cleaned_data["po_id"], tenant=tenant)
            from apps.procurement.models import PurchaseOrderLine

            po_line = get_object_or_404(
                PurchaseOrderLine,
                pk=receive_form.cleaned_data["po_line_id"],
                purchase_order=po,
            )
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
        _ctx(request, page=page, grns=page.object_list, po_qs=po_qs, receive_form=receive_form),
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
