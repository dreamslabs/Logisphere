from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from apps.audit.permissions import require_crud
from apps.audit.permissions import require_crud
from apps.audit.services import audit_create, audit_update, snapshot_model
from apps.audit.view_helpers import archive_record, save_create, save_update
from apps.operations.decorators import ADMIN_ROLES, role_required
from apps.operations.listing import apply_search, paginate, query_string
from apps.tenants.middleware import get_request_tenant
from apps.tenants.modules import supply_module_required
from apps.tenants.supply_delegation import user_can_manage_supply

from .forms import (
    MaterialRequestForm,
    MaterialRequestLineFormSet,
    PurchaseOrderForm,
    PurchaseOrderLineFormSet,
    RawMaterialForm,
)
from .models import MaterialRequest, PurchaseOrder, RawMaterial
from .services import create_po_from_request, next_po_no, next_request_no


def _ctx(request, **extra):
    return {"query_string": query_string(request), **extra}


PROCUREMENT_ROLES = ADMIN_ROLES
REQUEST_ROLES = ("tenant_owner", "tenant_admin", "platform_admin")


@supply_module_required("procurement")
@role_required(*PROCUREMENT_ROLES)
def raw_material_list(request):
    tenant = get_request_tenant(request)
    qs = RawMaterial.objects.filter(tenant=tenant)
    search = request.GET.get("q", "").strip()
    qs = apply_search(qs, search, "code", "name")
    page = paginate(request, qs.order_by("code"), per_page=10)

    form = RawMaterialForm()
    if request.method == "POST" and request.POST.get("action") == "create":
        form = RawMaterialForm(request.POST)
        if form.is_valid():
            obj = save_create(request, "raw_material", form, tenant=tenant)
            messages.success(request, f"Bahan baku {obj.code} ditambahkan.")
            return redirect("procurement_material_list")

    return render(
        request,
        "procurement/material_list.html",
        _ctx(request, page=page, materials=page.object_list, form=form, filters={"q": search}),
    )


@supply_module_required("procurement")
@role_required(*PROCUREMENT_ROLES)
def po_list(request):
    tenant = get_request_tenant(request)
    qs = PurchaseOrder.objects.filter(tenant=tenant).select_related("supplier")
    status = request.GET.get("status", "").strip()
    search = request.GET.get("q", "").strip()
    if status:
        qs = qs.filter(status=status)
    qs = apply_search(qs, search, "po_no", "asn_no", "supplier__name")
    page = paginate(request, qs.order_by("-created_at"), per_page=10)

    return render(
        request,
        "procurement/po_list.html",
        _ctx(request, page=page, orders=page.object_list, filters={"q": search, "status": status}),
    )


@supply_module_required("procurement")
@role_required(*PROCUREMENT_ROLES)
def po_create(request):
    tenant = get_request_tenant(request)
    if not user_can_manage_supply(request.user, tenant):
        messages.error(request, "Anda tidak berwenang mengelola procurement cabang ini.")
        return redirect("procurement_po_list")

    po = PurchaseOrder(tenant=tenant, po_no=next_po_no(tenant), created_by=request.user)
    form = PurchaseOrderForm(instance=po, tenant=tenant)
    line_formset = PurchaseOrderLineFormSet(instance=po, form_kwargs={"tenant": tenant})

    if request.method == "POST":
        form = PurchaseOrderForm(request.POST, instance=po, tenant=tenant)
        line_formset = PurchaseOrderLineFormSet(request.POST, instance=po, form_kwargs={"tenant": tenant})
        if form.is_valid() and line_formset.is_valid():
            require_crud(request.user, "purchase_order", "create")
            po = form.save(commit=False)
            po.tenant = tenant
            po.created_by = request.user
            po.save()
            line_formset.instance = po
            line_formset.save()
            audit_create(request, "purchase_order", po, tenant=tenant)
            messages.success(request, f"PO {po.po_no} dibuat.")
            return redirect("procurement_po_list")

    return render(
        request,
        "procurement/po_form.html",
        _ctx(request, form=form, line_formset=line_formset, title="Buat Purchase Order"),
    )


@supply_module_required("procurement")
@role_required(*PROCUREMENT_ROLES)
def po_edit(request, pk):
    tenant = get_request_tenant(request)
    po = get_object_or_404(PurchaseOrder, pk=pk, tenant=tenant)
    if not user_can_manage_supply(request.user, tenant):
        messages.error(request, "Anda tidak berwenang mengelola procurement cabang ini.")
        return redirect("procurement_po_list")

    form = PurchaseOrderForm(request.POST or None, instance=po, tenant=tenant)
    line_formset = PurchaseOrderLineFormSet(request.POST or None, instance=po, form_kwargs={"tenant": tenant})

    if request.method == "POST":
        if request.POST.get("action") == "delete":
            archive_record(request, "purchase_order", po, success_msg="PO diarsipkan.")
            return redirect("procurement_po_list")

        if form.is_valid() and line_formset.is_valid():
            save_update(request, "purchase_order", po, form)
            line_formset.save()
            messages.success(request, "PO diperbarui.")
            return redirect("procurement_po_list")

    return render(
        request,
        "procurement/po_form.html",
        _ctx(request, form=form, line_formset=line_formset, po=po, title=f"Edit PO {po.po_no}"),
    )


@supply_module_required("procurement")
@role_required(*REQUEST_ROLES)
def request_list(request):
    tenant = get_request_tenant(request)
    qs = MaterialRequest.objects.filter(tenant=tenant).select_related(
        "requested_by", "purchase_order", "tenant"
    ).prefetch_related("tenant__suppliers")
    if request.user.role == "tenant_owner":
        qs = qs.filter(requested_by=request.user)
    status = request.GET.get("status", "").strip()
    search = request.GET.get("q", "").strip()
    if status:
        qs = qs.filter(status=status)
    qs = apply_search(qs, search, "request_no")
    page = paginate(request, qs.order_by("-created_at"), per_page=10)

    return render(
        request,
        "procurement/request_list.html",
        _ctx(request, page=page, requests=page.object_list, filters={"q": search, "status": status}),
    )


@supply_module_required("procurement")
@role_required(*REQUEST_ROLES)
def request_create(request):
    tenant = get_request_tenant(request)
    mr = MaterialRequest(tenant=tenant, request_no=next_request_no(tenant), requested_by=request.user)
    is_owner = request.user.role == "tenant_owner"
    form = MaterialRequestForm(instance=mr, is_owner=is_owner)
    line_formset = MaterialRequestLineFormSet(instance=mr, form_kwargs={"tenant": tenant})

    if request.method == "POST":
        form = MaterialRequestForm(request.POST, instance=mr, is_owner=is_owner)
        line_formset = MaterialRequestLineFormSet(request.POST, instance=mr, form_kwargs={"tenant": tenant})
        if form.is_valid() and line_formset.is_valid():
            require_crud(request.user, "material_request", "create")
            mr = form.save(commit=False)
            mr.tenant = tenant
            mr.requested_by = request.user
            if mr.status == MaterialRequest.Status.DRAFT and request.POST.get("submit_action") == "submit":
                mr.status = MaterialRequest.Status.SUBMITTED
            mr.save()
            line_formset.instance = mr
            line_formset.save()
            audit_create(request, "material_request", mr, tenant=tenant)
            messages.success(request, f"Permintaan {mr.request_no} disimpan.")
            return redirect("procurement_request_list")

    return render(
        request,
        "procurement/request_form.html",
        _ctx(request, form=form, line_formset=line_formset, title="Permintaan bahan baku"),
    )


@supply_module_required("procurement")
@role_required(*PROCUREMENT_ROLES)
def request_approve(request, pk):
    tenant = get_request_tenant(request)
    mr = get_object_or_404(MaterialRequest, pk=pk, tenant=tenant)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "approve":
            before = snapshot_model(mr, ["status"])
            mr.status = MaterialRequest.Status.APPROVED
            mr.save(update_fields=["status", "updated_at"])
            audit_update(request, "material_request", mr, before, fields=["status"], tenant=tenant)
            messages.success(request, "Permintaan disetujui.")
        elif action == "reject":
            before = snapshot_model(mr, ["status"])
            mr.status = MaterialRequest.Status.REJECTED
            mr.save(update_fields=["status", "updated_at"])
            audit_update(request, "material_request", mr, before, fields=["status"], tenant=tenant)
            messages.warning(request, "Permintaan ditolak.")
        elif action == "to_po" and mr.lines.exists():
            supplier_id = request.POST.get("supplier_id")
            from apps.operations.models import Supplier

            supplier = Supplier.objects.filter(tenant=tenant, pk=supplier_id).first()
            if not supplier:
                messages.error(request, "Pilih supplier.")
                return redirect("procurement_request_list")
            po, err = create_po_from_request(mr, supplier, request.user, next_po_no(tenant))
            if err:
                messages.error(request, err)
            else:
                audit_create(request, "purchase_order", po, tenant=tenant)
                messages.success(request, f"PO {po.po_no} dibuat dari permintaan.")
    return redirect("procurement_request_list")
