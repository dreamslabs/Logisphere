"""Konteks gudang aktif & filter stok per gudang dalam satu cabang."""

from django.db.models import Q

from apps.accounts.models import User

from .models import PackagingUnit, Warehouse

SESSION_WAREHOUSE_KEY = "active_warehouse_id"

WMS_SCOPE_ROLES = frozenset({User.Role.WAREHOUSE})
WAREHOUSE_VIEW_ALL_ROLES = frozenset(
    {
        User.Role.TENANT_OWNER,
        User.Role.TENANT_ADMIN,
        User.Role.PLATFORM_ADMIN,
        User.Role.AUDITOR,
    }
)


def fg_warehouses_for_tenant(tenant):
    return Warehouse.objects.filter(tenant=tenant, warehouse_type="FG").order_by("code")


def default_fg_warehouse(tenant):
    return fg_warehouses_for_tenant(tenant).first()


def user_scopes_warehouse(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    return user.role in WMS_SCOPE_ROLES


def user_views_all_warehouses(user) -> bool:
    """Owner/admin/auditor: default lihat semua gudang FG; filter opsional."""
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return user.role in WAREHOUSE_VIEW_ALL_ROLES


def tenant_fg_scope_separated(tenant) -> bool:
    if tenant is None:
        return False
    return bool(tenant.fg_warehouse_scope_separated)


def tenant_fg_scope_merged(tenant) -> bool:
    return not tenant_fg_scope_separated(tenant)


def resolve_active_warehouse(request, tenant):
    if tenant is None:
        return None

    fg_list = list(fg_warehouses_for_tenant(tenant))
    if not fg_list:
        return None

    merged = tenant_fg_scope_merged(tenant)

    if merged and not user_scopes_warehouse(request.user):
        wh = default_fg_warehouse(tenant)
        if wh:
            request.session[SESSION_WAREHOUSE_KEY] = wh.pk
        return wh

    wh_id = request.session.get(SESSION_WAREHOUSE_KEY)
    if wh_id:
        for wh in fg_list:
            if wh.pk == wh_id:
                return wh

    if user_scopes_warehouse(request.user):
        wh = fg_list[0]
        request.session[SESSION_WAREHOUSE_KEY] = wh.pk
        return wh

    if merged:
        wh = default_fg_warehouse(tenant)
        if wh:
            request.session[SESSION_WAREHOUSE_KEY] = wh.pk
        return wh

    return None


def sync_warehouse_after_tenant_change(request, tenant):
    """Sesuaikan gudang aktif setelah ganti cabang."""
    fg_list = list(fg_warehouses_for_tenant(tenant))
    if not fg_list:
        clear_active_warehouse(request)
        return

    if tenant_fg_scope_merged(tenant):
        if user_scopes_warehouse(request.user):
            wh_id = request.session.get(SESSION_WAREHOUSE_KEY)
            if wh_id:
                for wh in fg_list:
                    if wh.pk == wh_id:
                        set_active_warehouse(request, wh)
                        return
            set_active_warehouse(request, fg_list[0])
        else:
            wh = default_fg_warehouse(tenant)
            if wh:
                set_active_warehouse(request, wh)
        return

    wh_id = request.session.get(SESSION_WAREHOUSE_KEY)
    if wh_id and not any(wh.pk == wh_id for wh in fg_list):
        clear_active_warehouse(request)
    elif user_scopes_warehouse(request.user) and not wh_id:
        set_active_warehouse(request, fg_list[0])


def clear_active_warehouse(request):
    request.session.pop(SESSION_WAREHOUSE_KEY, None)
    request.warehouse = None


def set_active_warehouse(request, warehouse):
    tenant = getattr(request, "tenant", None)
    if warehouse is None or tenant is None or warehouse.tenant_id != tenant.pk:
        return False
    if warehouse.warehouse_type != "FG":
        return False
    request.session[SESSION_WAREHOUSE_KEY] = warehouse.pk
    request.warehouse = warehouse
    return True


def get_request_warehouse(request, tenant, required=False):
    warehouse = getattr(request, "warehouse", None)
    if warehouse is None and tenant is not None:
        warehouse = resolve_active_warehouse(request, tenant)
        request.warehouse = warehouse

    if required and warehouse is None and user_scopes_warehouse(request.user):
        from django.http import Http404

        raise Http404("Pilih gudang FG aktif terlebih dahulu.")
    return warehouse


def unit_belongs_to_warehouse(unit, warehouse):
    if warehouse is None:
        return True
    if unit.location_id:
        return unit.location.warehouse_id == warehouse.pk
    return unit.warehouse_id == warehouse.pk


def filter_units_by_warehouse(qs, warehouse):
    if warehouse is None:
        return qs
    return qs.filter(
        Q(location__warehouse=warehouse) | Q(location__isnull=True, warehouse=warehouse)
    )


def filter_units_pending_inbound(qs, warehouse):
    """Bal inbound belum/sedang putaway — scoped per gudang."""
    if warehouse is None:
        return qs
    return qs.filter(Q(warehouse=warehouse) | Q(warehouse__isnull=True))


def filter_putaway_tasks(qs, warehouse):
    if warehouse is None:
        return qs
    return qs.filter(
        Q(unit__location__warehouse=warehouse)
        | Q(unit__location__isnull=True, unit__warehouse=warehouse)
    )


def sync_unit_warehouse_from_location(unit):
    if unit.location_id:
        unit.warehouse_id = unit.location.warehouse_id
        unit.save(update_fields=["warehouse"])


def fg_warehouse_stock_rows(tenant):
    """Ringkasan stok bal per gudang FG — untuk owner/admin."""
    from .models import DeliveryOrder, PackagingUnit

    rows = []
    for wh in fg_warehouses_for_tenant(tenant):
        scoped = filter_units_by_warehouse(
            PackagingUnit.objects.filter(tenant=tenant, unit_level=PackagingUnit.Level.BAL),
            wh,
        )
        rows.append(
            {
                "warehouse": wh,
                "available": scoped.filter(status=PackagingUnit.Status.AVAILABLE).count(),
                "pending_receipt": scoped.filter(status=PackagingUnit.Status.PENDING_RECEIPT).count(),
                "received": scoped.filter(status=PackagingUnit.Status.RECEIVED).count(),
                "open_do": DeliveryOrder.objects.filter(tenant=tenant, warehouse=wh)
                .exclude(status=DeliveryOrder.Status.SHIPPED)
                .count(),
            }
        )
    return rows
