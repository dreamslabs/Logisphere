from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST
from django.contrib.auth.decorators import login_required
import json

from apps.tenants.forms import TenantFeatureForm, TenantPolicyForm
from apps.tenants.middleware import get_request_tenant
from apps.tenants.supply_delegation import user_can_manage_supply

from apps.accounts.models import User

from apps.tenants.module_registry import feature_required, tenant_feature_enabled

from apps.audit.view_helpers import archive_record, save_create, save_update
from apps.audit.permissions import require_crud
from apps.audit.services import audit_update, snapshot_model

from .decorators import ADMIN_ROLES, AUDITOR_ROLES, MES_ROLES, OUTBOUND_ROLES, WMS_ROLES, role_required
from apps.tenants.platform_dashboard import build_platform_dashboard
from .staff_dashboard import build_staff_dashboard, resolve_dashboard_route
from .delivery_orders import (
    allocate_delivery_order,
    confirm_ship_do,
    release_delivery_order_units,
    scan_load_line,
    scan_pick_line,
    sync_do_line_statuses,
)
from .forms import (
    ApplyLabelForm,
    CustomerForm,
    DeliveryOrderForm,
    InboundReceiveForm,
    LocationForm,
    PackingGenerateForm,
    ProductionBatchForm,
    ProductSKUForm,
    PutawayConfirmForm,
    QrScanForm,
    RegulatoryLabelForm,
    SalesOrderForm,
    SupplierForm,
    WarehouseForm,
)
from .inbound_service import receive_bal_unit
from .listing import apply_search, paginate, query_string
from .models import (
    Customer,
    DeliveryOrder,
    DeliveryOrderLine,
    HelpChatLog,
    InboundFGDraft,
    Location,
    PackagingUnit,
    ProductionBatch,
    PutawayTask,
    ProductSKU,
    RegulatoryLabel,
    SalesOrder,
    Supplier,
    Warehouse,
)
from .packing_service import apply_label_to_bungkus, generate_packaging_hierarchy
from .warehouse_utils import (
    clear_active_warehouse,
    filter_putaway_tasks,
    filter_units_by_warehouse,
    filter_units_pending_inbound,
    get_request_warehouse,
    set_active_warehouse,
    tenant_fg_scope_merged,
    unit_belongs_to_warehouse,
    user_scopes_warehouse,
    user_views_all_warehouses,
)


def health_check(request):
    return JsonResponse({"status": "ok"})


@login_required
@require_POST
def switch_warehouse(request):
    tenant = get_request_tenant(request)
    from .models import Warehouse

    if tenant_fg_scope_merged(tenant) and not user_scopes_warehouse(request.user):
        messages.info(
            request,
            "Cabang dan gudang FG digabung. Aktifkan pisah gudang di Master → Pengaturan modul.",
        )
        next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
        return redirect(next_url)

    wh_id = (request.POST.get("warehouse_id") or "").strip()
    if not wh_id and user_views_all_warehouses(request.user):
        clear_active_warehouse(request)
        messages.success(request, "Menampilkan semua gudang FG cabang ini.")
        next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
        return redirect(next_url)

    warehouse = get_object_or_404(
        Warehouse,
        pk=wh_id,
        tenant=tenant,
        warehouse_type="FG",
    )
    if set_active_warehouse(request, warehouse):
        messages.success(request, f"Filter gudang: {warehouse.code}")
    else:
        messages.error(request, "Gagal mengganti gudang aktif.")
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
    return redirect(next_url)


def _ctx(request, **extra):
    return {"query_string": query_string(request), **extra}


def _redirect_tab(url_name, tab, **query):
    params = {"tab": tab}
    for key, val in query.items():
        if val:
            params[key] = val
    qs = "&".join(f"{k}={v}" for k, v in params.items())
    return redirect(f"{reverse(url_name)}?{qs}")


def _outbound_active_tab(request, do_edit_form=None, do_form=None):
    tab = request.GET.get("tab", "").strip()
    if tab in ("so", "do"):
        return tab
    if (
        request.GET.get("edit_do")
        or request.GET.get("so_for_do")
        or request.GET.get("do_status")
        or request.GET.get("dq")
    ):
        return "do"
    if do_edit_form or (do_form and do_form.errors):
        return "do"
    return "so"


def _packing_active_tab(request, label_edit_form=None, label_form=None):
    tab = request.GET.get("tab", "").strip()
    if tab in ("generate", "labels", "browse"):
        return tab
    if request.GET.get("edit_label") or request.GET.get("label_status"):
        return "labels"
    if label_edit_form or (label_form and label_form.errors):
        return "labels"
    if request.GET.get("q") or request.GET.get("sku"):
        return "browse"
    return "generate"


@role_required(*MES_ROLES, *WMS_ROLES, *OUTBOUND_ROLES, *AUDITOR_ROLES, *ADMIN_ROLES)
def dashboard(request):
    user = request.user
    route = resolve_dashboard_route(user)

    if route == "platform":
        return render(request, "dashboard/platform.html", build_platform_dashboard())

    if route == "owner":
        from .owner_dashboard import build_owner_dashboard

        return render(request, "dashboard/owner.html", build_owner_dashboard(user))

    tenant = get_request_tenant(request)
    return render(request, "dashboard/staff.html", build_staff_dashboard(user, tenant))


@feature_required("mes_qc")
@role_required(*MES_ROLES, *ADMIN_ROLES)
def mes_qc(request):
    tenant = get_request_tenant(request)
    form = ProductionBatchForm(tenant=tenant, user=request.user)
    edit_form = None
    edit_obj = None

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create":
            form = ProductionBatchForm(request.POST, tenant=tenant, user=request.user)
            if form.is_valid():
                batch = save_create(
                    request,
                    "production_batch",
                    form,
                    tenant=tenant,
                )
                messages.success(request, f"Batch {batch.batch_no} berhasil disimpan.")
                return redirect("mes_qc")
            messages.error(request, "Gagal menyimpan batch. Periksa form.")
        elif action == "update":
            edit_obj = get_object_or_404(ProductionBatch, pk=request.POST.get("pk"), tenant=tenant)
            edit_form = ProductionBatchForm(request.POST, instance=edit_obj, tenant=tenant, user=request.user)
            if edit_form.is_valid():
                save_update(
                    request,
                    "production_batch",
                    edit_obj,
                    edit_form,
                    success_msg=f"Batch {edit_obj.batch_no} diperbarui.",
                )
                return redirect("mes_qc")
            form = ProductionBatchForm(tenant=tenant, user=request.user)
            messages.error(request, "Gagal memperbarui batch.")
        elif action == "delete":
            obj = get_object_or_404(ProductionBatch, pk=request.POST.get("pk"), tenant=tenant)
            archive_record(
                request,
                "production_batch",
                obj,
                success_msg=f"Batch {obj.batch_no} diarsipkan.",
            )
            return redirect("mes_qc")

    if request.GET.get("edit"):
        edit_obj = get_object_or_404(ProductionBatch, pk=request.GET["edit"], tenant=tenant)
        edit_form = ProductionBatchForm(instance=edit_obj, tenant=tenant)

    qs = ProductionBatch.objects.filter(tenant=tenant).select_related("sku")
    search = request.GET.get("q", "").strip()
    shift = request.GET.get("shift", "").strip()
    sku_id = request.GET.get("sku", "").strip()
    qs = apply_search(qs, search, "batch_no", "operator_code")
    if shift:
        qs = qs.filter(shift=shift)
    if sku_id:
        qs = qs.filter(sku_id=sku_id)
    page_obj = paginate(request, qs.order_by("-created_at"), per_page=5)

    show_rm = tenant_feature_enabled(tenant, "mes_rm_consumption")
    batch_issues = {}
    if show_rm:
        try:
            from apps.material_issue.models import MaterialIssue

            for batch in page_obj.object_list:
                issues = MaterialIssue.objects.filter(
                    tenant=tenant,
                    batch=batch,
                    status=MaterialIssue.Status.POSTED,
                ).prefetch_related("lines__lot__material")
                if issues.exists():
                    batch_issues[batch.pk] = issues
        except ImportError:
            show_rm = False

    return render(
        request,
        "mes/qc.html",
        _ctx(
            request,
            form=form,
            edit_form=edit_form,
            edit_obj=edit_obj,
            page_obj=page_obj,
            batches=page_obj.object_list,
            skus=ProductSKU.objects.filter(tenant=tenant, is_active=True),
            show_rm_consumption=show_rm,
            batch_issues=batch_issues,
            filters={"q": search, "shift": shift, "sku": sku_id},
        ),
    )


@feature_required("mes_packing")
@role_required(*MES_ROLES, *ADMIN_ROLES)
def mes_packing(request):
    tenant = get_request_tenant(request)
    generate_form = PackingGenerateForm(tenant=tenant)
    apply_form = ApplyLabelForm()
    label_form = RegulatoryLabelForm(tenant=tenant)
    label_edit_form = None

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "generate":
            generate_form = PackingGenerateForm(request.POST, tenant=tenant)
            if generate_form.is_valid():
                batch = generate_form.cleaned_data["batch"]
                bal_count = generate_form.cleaned_data["bal_count"]
                apply_labels = generate_form.cleaned_data["apply_labels"]
                ok, err, bals = generate_packaging_hierarchy(tenant, batch, bal_count, apply_labels)
                if ok:
                    messages.success(
                        request,
                        f"{len(bals)} bal di-generate dari batch {batch.batch_no} (status PENDING_RECEIPT).",
                    )
                else:
                    messages.error(request, err)
                return _redirect_tab("mes_packing", "generate")
            messages.error(request, "Gagal generate QR. Periksa form.")
        elif action == "apply_label":
            apply_form = ApplyLabelForm(request.POST)
            if apply_form.is_valid():
                ok, err = apply_label_to_bungkus(
                    tenant,
                    apply_form.cleaned_data["bungkus_qr"].strip(),
                    apply_form.cleaned_data["label_seri"].strip(),
                )
                if ok:
                    messages.success(request, "Pita cukai berhasil dipasang ke bungkus.")
                else:
                    messages.error(request, err)
                return _redirect_tab("mes_packing", "generate")
        elif action == "create_label":
            label_form = RegulatoryLabelForm(request.POST, tenant=tenant)
            if label_form.is_valid():
                save_create(
                    request,
                    "regulatory_label",
                    label_form,
                    tenant=tenant,
                )
                messages.success(request, f"Pita ditambahkan.")
                return _redirect_tab("mes_packing", "labels")
            messages.error(request, "Gagal menambah pita cukai.")
        elif action == "update_label":
            label = get_object_or_404(RegulatoryLabel, pk=request.POST.get("pk"), tenant=tenant)
            label_edit_form = RegulatoryLabelForm(request.POST, instance=label, tenant=tenant)
            if label_edit_form.is_valid():
                save_update(
                    request,
                    "regulatory_label",
                    label,
                    label_edit_form,
                    success_msg=f"Pita {label.seri_label} diperbarui.",
                )
                return _redirect_tab("mes_packing", "labels")
            label_form = RegulatoryLabelForm(tenant=tenant)
        elif action == "delete_label":
            label = get_object_or_404(RegulatoryLabel, pk=request.POST.get("pk"), tenant=tenant)
            if label.applied_units.exists():
                messages.error(request, "Pita sudah dipasang — tidak bisa diarsipkan.")
            else:
                archive_record(
                    request,
                    "regulatory_label",
                    label,
                    success_msg=f"Pita {label.seri_label} diarsipkan.",
                )
            return _redirect_tab("mes_packing", "labels")

    if request.GET.get("edit_label"):
        label = get_object_or_404(RegulatoryLabel, pk=request.GET["edit_label"], tenant=tenant)
        label_edit_form = RegulatoryLabelForm(instance=label, tenant=tenant)

    qs = PackagingUnit.objects.filter(tenant=tenant, unit_level=PackagingUnit.Level.BUNGKUS).select_related(
        "sku", "regulatory_label"
    )
    search = request.GET.get("q", "").strip()
    sku_id = request.GET.get("sku", "").strip()
    qs = apply_search(qs, search, "qr_code")
    if sku_id:
        qs = qs.filter(sku_id=sku_id)
    page_obj = paginate(request, qs.order_by("-created_at"), per_page=5)

    label_qs = RegulatoryLabel.objects.filter(tenant=tenant)
    label_status = request.GET.get("label_status", "").strip()
    if label_status:
        label_qs = label_qs.filter(status=label_status)
    labels_page = paginate(request, label_qs.order_by("seri_label"), per_page=5, page_param="label_page")

    return render(
        request,
        "mes/packing.html",
        _ctx(
            request,
            page_obj=page_obj,
            bungkus=page_obj.object_list,
            labels_page=labels_page,
            labels=labels_page.object_list,
            skus=ProductSKU.objects.filter(tenant=tenant, is_active=True),
            generate_form=generate_form,
            apply_form=apply_form,
            label_form=label_form,
            label_edit_form=label_edit_form,
            filters={"q": search, "sku": sku_id, "label_status": label_status},
            active_tab=_packing_active_tab(request, label_edit_form=label_edit_form, label_form=label_form),
        ),
    )


@feature_required("inbound_fg")
@role_required(*WMS_ROLES, *ADMIN_ROLES)
def wms_inbound(request):
    tenant = get_request_tenant(request)
    warehouse = get_request_warehouse(
        request, tenant, required=user_scopes_warehouse(request.user)
    )
    receive_form = InboundReceiveForm()

    if request.method == "POST":
        receive_form = InboundReceiveForm(request.POST)
        if receive_form.is_valid():
            qr = receive_form.cleaned_data["qr_code"]
            unit = PackagingUnit.objects.filter(
                tenant=tenant,
                qr_code=qr,
                unit_level=PackagingUnit.Level.BAL,
            ).first()
            if unit:
                ok, err = receive_bal_unit(tenant, unit, warehouse=warehouse)
                if ok:
                    messages.success(request, f"{qr} berhasil di-receive.")
                else:
                    messages.error(request, err)
            else:
                messages.error(request, f"{qr} tidak valid atau sudah di-receive.")
            return redirect("wms_inbound")

    draft_qs = InboundFGDraft.objects.filter(tenant=tenant).select_related("batch")
    status = request.GET.get("status", "").strip()
    search = request.GET.get("q", "").strip()
    if status:
        draft_qs = draft_qs.filter(status=status)
    draft_qs = apply_search(draft_qs, search, "draft_no", "batch__batch_no")
    drafts_page = paginate(request, draft_qs.order_by("-created_at"), per_page=5)

    pending_qs = PackagingUnit.objects.filter(
        tenant=tenant, unit_level=PackagingUnit.Level.BAL, status=PackagingUnit.Status.PENDING_RECEIPT
    )
    pending_qs = filter_units_pending_inbound(pending_qs, warehouse)
    pending_qs = apply_search(pending_qs, request.GET.get("pq", "").strip(), "qr_code")
    pending_page = paginate(request, pending_qs.order_by("qr_code"), per_page=5, page_param="pending_page")

    return render(
        request,
        "wms/inbound.html",
        _ctx(
            request,
            receive_form=receive_form,
            drafts_page=drafts_page,
            drafts=drafts_page.object_list,
            pending_page=pending_page,
            pending=pending_page.object_list,
            filters={"q": search, "status": status, "pq": request.GET.get("pq", "")},
            active_warehouse=warehouse,
        ),
    )


@feature_required("wms_putaway")
@role_required(*WMS_ROLES, *ADMIN_ROLES)
def wms_putaway(request):
    tenant = get_request_tenant(request)
    warehouse = get_request_warehouse(
        request, tenant, required=user_scopes_warehouse(request.user)
    )
    confirm_form = PutawayConfirmForm()

    if request.method == "POST":
        confirm_form = PutawayConfirmForm(request.POST)
        if confirm_form.is_valid():
            qr = confirm_form.cleaned_data["qr_code"]
            loc_code = confirm_form.cleaned_data["location_code"]
            unit = PackagingUnit.objects.filter(tenant=tenant, qr_code=qr).first()
            location = Location.objects.filter(tenant=tenant, code=loc_code).first()
            if unit and location:
                if warehouse and location.warehouse_id != warehouse.pk:
                    messages.error(request, f"Lokasi {loc_code} tidak ada di gudang {warehouse.code}.")
                    return redirect("wms_putaway")
                if unit.warehouse_id and unit.warehouse_id != location.warehouse_id:
                    messages.error(
                        request,
                        f"Bal terdaftar untuk gudang lain ({unit.warehouse.code}).",
                    )
                    return redirect("wms_putaway")
                unit.status = PackagingUnit.Status.AVAILABLE
                unit.location = location
                unit.warehouse = location.warehouse
                unit.save(update_fields=["status", "location", "warehouse"])
                PutawayTask.objects.filter(tenant=tenant, unit=unit).update(
                    status=PutawayTask.Status.DONE, completed_at=timezone.now()
                )
                messages.success(request, f"Putaway {qr} → {loc_code} selesai.")
            else:
                messages.error(request, "QR atau lokasi tidak ditemukan.")
            return redirect("wms_putaway")

    task_qs = PutawayTask.objects.filter(tenant=tenant).select_related("unit", "suggested_location")
    task_qs = filter_putaway_tasks(task_qs, warehouse)
    status = request.GET.get("status", "").strip()
    search = request.GET.get("q", "").strip()
    if status:
        task_qs = task_qs.filter(status=status)
    task_qs = apply_search(task_qs, search, "unit__qr_code", "suggested_location__code")
    page_obj = paginate(request, task_qs.order_by("-id"), per_page=5)

    return render(
        request,
        "wms/putaway.html",
        _ctx(
            request,
            confirm_form=confirm_form,
            page_obj=page_obj,
            tasks=page_obj.object_list,
            filters={"q": search, "status": status},
            putaway_hints={
                t.unit.qr_code: t.suggested_location.code
                for t in filter_putaway_tasks(
                    PutawayTask.objects.filter(
                        tenant=tenant,
                        status__in=[PutawayTask.Status.QUEUED, PutawayTask.Status.IN_PROGRESS],
                    ),
                    warehouse,
                ).select_related("unit", "suggested_location")
            },
            active_warehouse=warehouse,
        ),
    )


@feature_required("wms_inquiry")
@role_required(*WMS_ROLES, *MES_ROLES, *OUTBOUND_ROLES, *AUDITOR_ROLES, *ADMIN_ROLES)
def wms_inquiry(request):
    tenant = get_request_tenant(request)
    warehouse = get_request_warehouse(request, tenant)
    qr = request.GET.get("qr", "").strip()
    unit = None
    children = []
    if qr:
        unit = PackagingUnit.objects.filter(tenant=tenant, qr_code=qr).select_related(
            "sku", "location", "location__warehouse", "regulatory_label", "warehouse"
        ).first()
        if unit and warehouse and not unit_belongs_to_warehouse(unit, warehouse):
            unit = None
            messages.warning(request, "Unit tidak ada di gudang aktif.")
        if unit:
            children = PackagingUnit.objects.filter(tenant=tenant, parent=unit)
    sample_qs = filter_units_by_warehouse(
        PackagingUnit.objects.filter(tenant=tenant, unit_level=PackagingUnit.Level.BAL),
        warehouse,
    )
    sample = sample_qs.first()
    return render(
        request,
        "wms/inquiry.html",
        _ctx(request, unit=unit, children=children, qr=qr or (sample.qr_code if sample else "")),
    )


@feature_required("outbound_so")
@role_required(*OUTBOUND_ROLES, *ADMIN_ROLES)
def outbound_so(request):
    tenant = get_request_tenant(request)
    wh_initial = {}
    active_wh = get_request_warehouse(request, tenant)
    if active_wh:
        wh_initial["warehouse"] = active_wh.pk
    form = SalesOrderForm(tenant=tenant, initial=wh_initial)
    edit_form = None
    do_form = DeliveryOrderForm(
        tenant=tenant,
        sales_order_id=request.GET.get("so_for_do"),
    )
    do_edit_form = None

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create":
            form = SalesOrderForm(request.POST, tenant=tenant)
            if form.is_valid():
                so = save_create(request, "sales_order", form, tenant=tenant)
                messages.success(request, f"SO {so.so_no} dibuat.")
                return _redirect_tab("outbound_so", "so")
            messages.error(request, "Gagal membuat SO.")
        elif action == "update":
            so = get_object_or_404(SalesOrder, pk=request.POST.get("pk"), tenant=tenant)
            edit_form = SalesOrderForm(request.POST, instance=so, tenant=tenant)
            if edit_form.is_valid():
                save_update(request, "sales_order", so, edit_form)
                messages.success(request, f"SO {so.so_no} diperbarui.")
                return _redirect_tab("outbound_so", "so")
            form = SalesOrderForm(tenant=tenant)
        elif action == "delete":
            so = get_object_or_404(SalesOrder, pk=request.POST.get("pk"), tenant=tenant)
            archive_record(request, "sales_order", so, success_msg=f"SO {so.so_no} diarsipkan.")
            return _redirect_tab("outbound_so", "so")
        elif action == "create_do":
            do_form = DeliveryOrderForm(
                request.POST,
                tenant=tenant,
            )
            if do_form.is_valid():
                require_crud(request.user, "delivery_order", "create")
                do = do_form.save(commit=False)
                do.tenant = tenant
                do.warehouse = do.sales_order.warehouse
                do.save()
                from apps.audit.services import audit_create

                audit_create(request, "delivery_order", do, tenant=tenant)
                if do.status != DeliveryOrder.Status.DRAFT:
                    ok, err = allocate_delivery_order(do)
                    if not ok:
                        archive_record(request, "delivery_order", do)
                        messages.error(request, err)
                        return _redirect_tab("outbound_so", "do")
                messages.success(request, f"DO {do.do_no} dibuat.")
                return _redirect_tab("outbound_so", "do")
            messages.error(request, "Gagal membuat DO. Periksa form.")
        elif action == "update_do":
            do = get_object_or_404(DeliveryOrder, pk=request.POST.get("pk"), tenant=tenant)
            if do.status == DeliveryOrder.Status.SHIPPED:
                messages.error(request, "DO sudah SHIPPED — tidak bisa diubah.")
                return _redirect_tab("outbound_so", "do")
            do_edit_form = DeliveryOrderForm(request.POST, instance=do, tenant=tenant)
            if do_edit_form.is_valid():
                prev_status = do.status
                save_update(request, "delivery_order", do, do_edit_form)
                do.refresh_from_db()
                if do.status != prev_status:
                    if do.status != DeliveryOrder.Status.DRAFT and do.lines.count() == 0:
                        ok, err = allocate_delivery_order(do)
                        if not ok:
                            do.status = prev_status
                            do.save(update_fields=["status"])
                            messages.error(request, err)
                            return _redirect_tab("outbound_so", "do")
                    else:
                        sync_do_line_statuses(do)
                messages.success(request, f"DO {do.do_no} diperbarui.")
                return _redirect_tab("outbound_so", "do")
            do_form = DeliveryOrderForm(tenant=tenant)
            messages.error(request, "Gagal memperbarui DO.")
        elif action == "delete_do":
            do = get_object_or_404(DeliveryOrder, pk=request.POST.get("pk"), tenant=tenant)
            if do.status == DeliveryOrder.Status.SHIPPED:
                messages.error(request, "DO sudah SHIPPED — tidak bisa diarsipkan.")
                return _redirect_tab("outbound_so", "do")
            ok, err = release_delivery_order_units(do)
            if not ok:
                messages.error(request, err)
                return _redirect_tab("outbound_so", "do")
            archive_record(request, "delivery_order", do, success_msg=f"DO {do.do_no} diarsipkan.")
            return _redirect_tab("outbound_so", "do")

    if request.GET.get("edit"):
        so = get_object_or_404(SalesOrder, pk=request.GET["edit"], tenant=tenant)
        edit_form = SalesOrderForm(instance=so, tenant=tenant)

    if request.GET.get("edit_do"):
        do = get_object_or_404(DeliveryOrder, pk=request.GET["edit_do"], tenant=tenant)
        do_edit_form = DeliveryOrderForm(instance=do, tenant=tenant)

    so_qs = SalesOrder.objects.filter(tenant=tenant).select_related("customer", "sku", "warehouse")
    so_search = request.GET.get("q", "").strip()
    so_status = request.GET.get("so_status", "").strip()
    so_qs = apply_search(so_qs, so_search, "so_no", "customer__name")
    if so_status:
        so_qs = so_qs.filter(status=so_status)
    orders_page = paginate(request, so_qs.order_by("-id"), per_page=5)

    do_qs = DeliveryOrder.objects.filter(tenant=tenant).select_related("sales_order", "warehouse")
    do_status = request.GET.get("do_status", "").strip()
    if do_status:
        do_qs = do_qs.filter(status=do_status)
    do_qs = apply_search(do_qs, request.GET.get("dq", "").strip(), "do_no", "sales_order__so_no")
    do_page = paginate(request, do_qs.order_by("-id"), per_page=5, page_param="do_page")

    return render(
        request,
        "outbound/so.html",
        _ctx(
            request,
            form=form,
            edit_form=edit_form,
            do_form=do_form,
            do_edit_form=do_edit_form,
            orders_page=orders_page,
            orders=orders_page.object_list,
            do_page=do_page,
            delivery_orders=do_page.object_list,
            filters={"q": so_search, "so_status": so_status, "do_status": do_status, "dq": request.GET.get("dq", "")},
            active_tab=_outbound_active_tab(request, do_edit_form=do_edit_form, do_form=do_form),
        ),
    )


@role_required(*OUTBOUND_ROLES, *WMS_ROLES, *ADMIN_ROLES)
def outbound_pick(request):
    tenant = get_request_tenant(request)
    warehouse = get_request_warehouse(request, tenant)
    do_qs = DeliveryOrder.objects.filter(tenant=tenant, status=DeliveryOrder.Status.PICKING)
    if warehouse:
        do_qs = do_qs.filter(warehouse=warehouse)
    do_id = request.GET.get("do", "").strip()
    do = do_qs.filter(pk=do_id).first() if do_id else do_qs.first()
    scan_form = QrScanForm()
    lines = []
    lines_page = None

    if request.method == "POST" and do:
        scan_form = QrScanForm(request.POST)
        if scan_form.is_valid():
            ok, err = scan_pick_line(do, tenant, scan_form.cleaned_data["qr_code"].strip())
            if ok:
                messages.success(request, "Pick berhasil.")
                do.refresh_from_db()
                if do.status == DeliveryOrder.Status.LOADING:
                    messages.info(request, f"Semua bal di-pick — DO {do.do_no} siap loading.")
            else:
                messages.error(request, err)
            return redirect(f"{reverse('outbound_pick')}?do={do.pk}")

    if do:
        line_qs = DeliveryOrderLine.objects.filter(delivery_order=do).select_related("unit")
        lines_page = paginate(request, line_qs.order_by("id"), per_page=5)
        lines = lines_page.object_list
    return render(
        request,
        "outbound/pick.html",
        _ctx(request, do=do, lines=lines, lines_page=lines_page, pick_dos=do_qs, scan_form=scan_form),
    )


@feature_required("outbound_load")
@role_required(*OUTBOUND_ROLES, *ADMIN_ROLES)
def outbound_load(request):
    tenant = get_request_tenant(request)
    warehouse = get_request_warehouse(request, tenant)
    do_qs = DeliveryOrder.objects.filter(tenant=tenant, status=DeliveryOrder.Status.LOADING)
    if warehouse:
        do_qs = do_qs.filter(warehouse=warehouse)
    do_id = request.GET.get("do", "").strip()
    do = do_qs.filter(pk=do_id).first() if do_id else do_qs.first()
    scan_form = QrScanForm()
    lines = []
    lines_page = None

    if request.method == "POST" and do:
        scan_form = QrScanForm(request.POST)
        if scan_form.is_valid():
            ok, err = scan_load_line(do, tenant, scan_form.cleaned_data["qr_code"].strip())
            if ok:
                messages.success(request, "Load berhasil.")
            else:
                messages.error(request, err)
            return redirect(f"{reverse('outbound_load')}?do={do.pk}")

    if do:
        line_qs = DeliveryOrderLine.objects.filter(delivery_order=do).select_related("unit")
        lines_page = paginate(request, line_qs.order_by("id"), per_page=5)
        lines = lines_page.object_list
    return render(
        request,
        "outbound/load.html",
        _ctx(request, do=do, lines=lines, lines_page=lines_page, load_dos=do_qs, scan_form=scan_form),
    )


@feature_required("outbound_ship")
@role_required(*OUTBOUND_ROLES, *ADMIN_ROLES)
def outbound_ship(request):
    tenant = get_request_tenant(request)
    warehouse = get_request_warehouse(request, tenant)
    do_qs = DeliveryOrder.objects.filter(tenant=tenant, status=DeliveryOrder.Status.LOADING)
    if warehouse:
        do_qs = do_qs.filter(warehouse=warehouse)
    do = do_qs.first()
    if request.method == "POST" and do:
        if not do.lines.exclude(load_status="LOADED").exists():
            confirm_ship_do(do)
            messages.success(request, f"DO {do.do_no} dikonfirmasi SHIPPED.")
        else:
            messages.error(request, "Semua bal harus di-load sebelum confirm ship.")
        return redirect("outbound_ship")
    all_loaded = do and not do.lines.exclude(load_status="LOADED").exists() if do else False
    return render(request, "outbound/ship.html", {"do": do, "all_loaded": all_loaded})


@role_required(*ADMIN_ROLES)
def admin_sku(request):
    tenant = get_request_tenant(request)
    form = ProductSKUForm(tenant=tenant)
    edit_form = None
    edit_obj = None

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create":
            form = ProductSKUForm(request.POST, tenant=tenant)
            if form.is_valid():
                sku = save_create(request, "product_sku", form, tenant=tenant)
                messages.success(request, f"SKU {sku.code} berhasil ditambahkan.")
                return redirect("admin_sku")
            messages.error(request, "Gagal menambah SKU. Periksa form.")
        elif action == "update":
            edit_obj = get_object_or_404(ProductSKU, pk=request.POST.get("pk"), tenant=tenant)
            edit_form = ProductSKUForm(request.POST, instance=edit_obj, tenant=tenant)
            if edit_form.is_valid():
                save_update(request, "product_sku", edit_obj, edit_form)
                messages.success(request, f"SKU {edit_obj.code} diperbarui.")
                return redirect("admin_sku")
            form = ProductSKUForm(tenant=tenant)
            messages.error(request, "Gagal memperbarui SKU.")
        elif action == "delete":
            sku = get_object_or_404(ProductSKU, pk=request.POST.get("pk"), tenant=tenant)
            archive_record(
                request,
                "product_sku",
                sku,
                success_msg=f"SKU {sku.code} diarsipkan. Nonaktifkan jika masih dipakai di transaksi aktif.",
            )
            return redirect("admin_sku")

    if request.GET.get("edit"):
        edit_obj = get_object_or_404(ProductSKU, pk=request.GET["edit"], tenant=tenant)
        edit_form = ProductSKUForm(instance=edit_obj, tenant=tenant)

    qs = ProductSKU.objects.filter(tenant=tenant)
    search = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    qs = apply_search(qs, search, "code", "name")
    if status == "active":
        qs = qs.filter(is_active=True)
    elif status == "inactive":
        qs = qs.filter(is_active=False)
    page_obj = paginate(request, qs.order_by("code"), per_page=10)

    return render(
        request,
        "dashboard/admin_sku.html",
        _ctx(
            request,
            form=form,
            edit_form=edit_form,
            edit_obj=edit_obj,
            page_obj=page_obj,
            skus=page_obj.object_list,
            filters={"q": search, "status": status},
        ),
    )


@role_required(*ADMIN_ROLES)
def admin_modul(request):
    """Pengaturan modul & kebijakan cabang — halaman terpisah, lebih ringkas."""
    tenant = get_request_tenant(request)
    module_form = TenantFeatureForm(tenant)
    policy_form = TenantPolicyForm(instance=tenant)

    if request.method == "POST":
        require_crud(request.user, "tenant_module", "update")
        module_form = TenantFeatureForm(tenant, request.POST)
        policy_form = TenantPolicyForm(request.POST, instance=tenant)
        mod_ok = module_form.is_valid()
        pol_ok = policy_form.is_valid()
        if mod_ok and pol_ok:
            before = snapshot_model(tenant)
            module_form.save(tenant)
            policy_form.save()
            tenant.refresh_from_db()
            from .warehouse_utils import resolve_active_warehouse, sync_warehouse_after_tenant_change

            sync_warehouse_after_tenant_change(request, tenant)
            request.warehouse = resolve_active_warehouse(request, tenant)
            audit_update(request, "tenant_module", tenant, before, tenant=tenant)
            messages.success(request, "Pengaturan modul cabang disimpan.")
            return redirect("admin_modul")
        messages.error(request, "Gagal menyimpan. Periksa isian form.")

    return render(
        request,
        "dashboard/admin_modul.html",
        _ctx(
            request,
            tenant=tenant,
            module_form=module_form,
            policy_form=policy_form,
        ),
    )


@role_required(*ADMIN_ROLES)
def admin_lokasi(request):
    tenant = get_request_tenant(request)
    form = LocationForm(tenant=tenant)
    edit_form = None
    edit_obj = None

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create":
            form = LocationForm(request.POST, tenant=tenant)
            if form.is_valid():
                loc = save_create(request, "location", form, tenant=tenant)
                messages.success(request, f"Lokasi {loc.code} ditambahkan.")
                return redirect("admin_lokasi")
            messages.error(request, "Gagal menambah lokasi.")
        elif action == "update":
            loc = get_object_or_404(Location, pk=request.POST.get("pk"), tenant=tenant)
            edit_form = LocationForm(request.POST, instance=loc, tenant=tenant)
            if edit_form.is_valid():
                save_update(request, "location", loc, edit_form)
                messages.success(request, f"Lokasi {loc.code} diperbarui.")
                return redirect("admin_lokasi")
            form = LocationForm(tenant=tenant)
        elif action == "delete":
            loc = get_object_or_404(Location, pk=request.POST.get("pk"), tenant=tenant)
            archive_record(request, "location", loc, success_msg=f"Lokasi {loc.code} diarsipkan.")
            return redirect("admin_lokasi")

    if request.GET.get("edit"):
        edit_obj = get_object_or_404(Location, pk=request.GET["edit"], tenant=tenant)
        edit_form = LocationForm(instance=edit_obj, tenant=tenant)

    qs = Location.objects.filter(tenant=tenant).select_related("warehouse")
    search = request.GET.get("q", "").strip()
    zone = request.GET.get("zone", "").strip()
    qs = apply_search(qs, search, "code", "parent_code")
    if zone:
        qs = qs.filter(zone_type=zone)
    page_obj = paginate(request, qs.order_by("code"), per_page=5)

    return render(
        request,
        "dashboard/admin_lokasi.html",
        _ctx(
            request,
            form=form,
            edit_form=edit_form,
            edit_obj=edit_obj,
            page_obj=page_obj,
            locations=page_obj.object_list,
            tenant=tenant,
            filters={"q": search, "zone": zone},
        ),
    )


@role_required(*ADMIN_ROLES)
def admin_customer(request):
    tenant = get_request_tenant(request)
    form = CustomerForm(tenant=tenant)
    edit_form = None
    edit_obj = None

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create":
            form = CustomerForm(request.POST, tenant=tenant)
            if form.is_valid():
                customer = save_create(request, "customer", form, tenant=tenant)
                messages.success(request, f"Customer {customer.code} ditambahkan.")
                return redirect("admin_customer")
            messages.error(request, "Gagal menambah customer.")
        elif action == "update":
            edit_obj = get_object_or_404(Customer, pk=request.POST.get("pk"), tenant=tenant)
            edit_form = CustomerForm(request.POST, instance=edit_obj, tenant=tenant)
            if edit_form.is_valid():
                save_update(request, "customer", edit_obj, edit_form)
                messages.success(request, f"Customer {edit_obj.code} diperbarui.")
                return redirect("admin_customer")
            form = CustomerForm(tenant=tenant)
        elif action == "delete":
            customer = get_object_or_404(Customer, pk=request.POST.get("pk"), tenant=tenant)
            archive_record(request, "customer", customer, success_msg=f"Customer {customer.code} diarsipkan.")
            return redirect("admin_customer")

    if request.GET.get("edit"):
        edit_obj = get_object_or_404(Customer, pk=request.GET["edit"], tenant=tenant)
        edit_form = CustomerForm(instance=edit_obj, tenant=tenant)

    qs = Customer.objects.filter(tenant=tenant)
    search = request.GET.get("q", "").strip()
    qs = apply_search(qs, search, "code", "name")
    page_obj = paginate(request, qs.order_by("code"), per_page=10)

    return render(
        request,
        "dashboard/admin_customer.html",
        _ctx(
            request,
            form=form,
            edit_form=edit_form,
            edit_obj=edit_obj,
            page_obj=page_obj,
            customers=page_obj.object_list,
            filters={"q": search},
        ),
    )


@role_required(*ADMIN_ROLES)
def admin_warehouse(request):
    tenant = get_request_tenant(request)
    form = WarehouseForm(tenant=tenant)
    edit_form = None
    edit_obj = None

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create":
            form = WarehouseForm(request.POST, tenant=tenant)
            if form.is_valid():
                wh = save_create(request, "warehouse", form, tenant=tenant)
                messages.success(request, f"Gudang {wh.code} ditambahkan.")
                return redirect("admin_warehouse")
            messages.error(request, "Gagal menambah gudang.")
        elif action == "update":
            edit_obj = get_object_or_404(Warehouse, pk=request.POST.get("pk"), tenant=tenant)
            edit_form = WarehouseForm(request.POST, instance=edit_obj, tenant=tenant)
            if edit_form.is_valid():
                save_update(request, "warehouse", edit_obj, edit_form)
                messages.success(request, f"Gudang {edit_obj.code} diperbarui.")
                return redirect("admin_warehouse")
            form = WarehouseForm(tenant=tenant)
        elif action == "delete":
            wh = get_object_or_404(Warehouse, pk=request.POST.get("pk"), tenant=tenant)
            archive_record(request, "warehouse", wh, success_msg=f"Gudang {wh.code} diarsipkan.")
            return redirect("admin_warehouse")

    if request.GET.get("edit"):
        edit_obj = get_object_or_404(Warehouse, pk=request.GET["edit"], tenant=tenant)
        edit_form = WarehouseForm(instance=edit_obj, tenant=tenant)

    qs = Warehouse.objects.filter(tenant=tenant)
    search = request.GET.get("q", "").strip()
    qs = apply_search(qs, search, "code", "name")
    page_obj = paginate(request, qs.order_by("code"), per_page=10)

    return render(
        request,
        "dashboard/admin_warehouse.html",
        _ctx(
            request,
            form=form,
            edit_form=edit_form,
            edit_obj=edit_obj,
            page_obj=page_obj,
            warehouses=page_obj.object_list,
            filters={"q": search},
        ),
    )


@role_required(*ADMIN_ROLES)
def admin_supplier(request):
    tenant = get_request_tenant(request)
    if not user_can_manage_supply(request.user, tenant):
        raise PermissionDenied("Anda tidak memiliki delegasi untuk mengelola supplier / bahan baku.")

    form = SupplierForm(tenant=tenant)
    edit_form = None
    edit_obj = None

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create":
            form = SupplierForm(request.POST, tenant=tenant)
            if form.is_valid():
                require_crud(request.user, "supplier", "create")
                supplier = form.save(commit=False)
                supplier.tenant = tenant
                supplier.source_type = Supplier.SourceType.EXTERNAL
                supplier.save()
                from apps.audit.services import audit_create

                audit_create(request, "supplier", supplier, tenant=tenant)
                messages.success(request, f"Supplier {supplier.code} ditambahkan.")
                return redirect("admin_supplier")
            messages.error(request, "Gagal menambah supplier.")
        elif action == "update":
            edit_obj = get_object_or_404(Supplier, pk=request.POST.get("pk"), tenant=tenant)
            if edit_obj.source_type == Supplier.SourceType.OWNER:
                messages.error(request, "Supplier owner dikelola dari menu Delegasi owner.")
                return redirect("admin_supplier")
            edit_form = SupplierForm(request.POST, instance=edit_obj, tenant=tenant)
            if edit_form.is_valid():
                save_update(request, "supplier", edit_obj, edit_form)
                messages.success(request, f"Supplier {edit_obj.code} diperbarui.")
                return redirect("admin_supplier")
            form = SupplierForm(tenant=tenant)
        elif action == "delete":
            supplier = get_object_or_404(Supplier, pk=request.POST.get("pk"), tenant=tenant)
            if supplier.source_type == Supplier.SourceType.OWNER:
                messages.error(request, "Supplier owner tidak bisa diarsipkan — ubah di Delegasi.")
                return redirect("admin_supplier")
            archive_record(request, "supplier", supplier, success_msg=f"Supplier {supplier.code} diarsipkan.")
            return redirect("admin_supplier")

    if request.GET.get("edit"):
        edit_obj = get_object_or_404(Supplier, pk=request.GET["edit"], tenant=tenant)
        if edit_obj.source_type == Supplier.SourceType.OWNER:
            messages.warning(request, "Supplier owner hanya bisa diubah lewat /cabang/delegasi/.")
        else:
            edit_form = SupplierForm(instance=edit_obj, tenant=tenant)

    qs = Supplier.objects.filter(tenant=tenant)
    search = request.GET.get("q", "").strip()
    source = request.GET.get("source", "").strip()
    qs = apply_search(qs, search, "code", "name")
    if source:
        qs = qs.filter(source_type=source)
    page_obj = paginate(request, qs.order_by("code"), per_page=10)

    return render(
        request,
        "dashboard/admin_supplier.html",
        _ctx(
            request,
            form=form,
            edit_form=edit_form,
            edit_obj=edit_obj,
            page_obj=page_obj,
            suppliers=page_obj.object_list,
            filters={"q": search, "source": source},
            can_manage_supply=True,
        ),
    )


@role_required(*AUDITOR_ROLES, *ADMIN_ROLES)
def portal_audit(request):
    tenant = get_request_tenant(request)
    status_counts = (
        PackagingUnit.objects.filter(tenant=tenant, unit_level=PackagingUnit.Level.BAL)
        .values("status")
        .annotate(count=Count("id"))
        .order_by("status")
    )
    label_qs = RegulatoryLabel.objects.filter(tenant=tenant)
    label_status = request.GET.get("label_status", "").strip()
    if label_status:
        label_qs = label_qs.filter(status=label_status)
    labels_page = paginate(request, label_qs.order_by("seri_label"), per_page=5)
    qc_total = ProductionBatch.objects.filter(tenant=tenant).aggregate(s=Sum("qc_pass"))["s"] or 0
    shipped = PackagingUnit.objects.filter(
        tenant=tenant, unit_level=PackagingUnit.Level.BAL, status=PackagingUnit.Status.SHIPPED
    ).count()
    return render(
        request,
        "portal/audit.html",
        _ctx(
            request,
            status_counts=status_counts,
            labels_page=labels_page,
            labels=labels_page.object_list,
            qc_total=qc_total,
            shipped=shipped,
            filters={"label_status": label_status},
        ),
    )


@role_required(*MES_ROLES, *WMS_ROLES, *OUTBOUND_ROLES, *AUDITOR_ROLES, *ADMIN_ROLES)
def help_center(request):
    return render(request, "help/index.html", _ctx(request))


@login_required
@require_POST
def help_chat_log(request):
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "error": "invalid_json"}, status=400)

    question = (data.get("question") or "").strip()[:500]
    if not question:
        return JsonResponse({"ok": False, "error": "empty_question"}, status=400)

    tenant = getattr(request, "tenant", None)
    if tenant is None and request.user.tenant_id:
        tenant = request.user.tenant

    HelpChatLog.objects.create(
        tenant=tenant,
        user=request.user,
        question=question,
        matched_intent=(data.get("matched_intent") or "")[:64],
        matched_label=(data.get("matched_label") or "")[:120],
        was_matched=bool(data.get("was_matched")),
    )
    return JsonResponse({"ok": True})
