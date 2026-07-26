from apps.tenants.utils import get_user_accessible_tenants

from .module_registry import (
    FEATURE_BY_KEY,
    any_supply_feature_enabled,
    tenant_feature_enabled,
    tenant_group_enabled,
)
from .modules import SUPPLY_MODULES, tenant_module_enabled


def tenant_context(request):
    user = getattr(request, "user", None)
    accessible = get_user_accessible_tenants(user) if user and user.is_authenticated else []
    accessible_list = list(accessible)
    tenant = getattr(request, "tenant", None)
    supply_modules = {
        key: tenant_module_enabled(tenant, key) for key in SUPPLY_MODULES
    }
    tenant_features = {
        key: tenant_feature_enabled(tenant, key) if tenant else True
        for key in FEATURE_BY_KEY
    }
    tenant_groups = {
        group_key: tenant_group_enabled(tenant, group_key) if tenant else True
        for group_key in (
            "mes",
            "wms",
            "outbound",
            "policy",
            "finance",
            "owner_tools",
            "procurement",
            "inbound_rm",
            "label_inbound",
            "material_issue",
        )
    }
    ops_unread = 0
    if tenant and tenant_feature_enabled(tenant, "ops_notifications"):
        from apps.operations.models import OpsNotification

        ops_unread = OpsNotification.objects.filter(tenant=tenant, is_read=False).count()

    current_warehouse = getattr(request, "warehouse", None)
    accessible_fg_warehouses = []
    can_switch_warehouse = False
    can_filter_warehouse = False
    warehouse_scope_required = False
    warehouse_viewing_all = False
    warehouse_scope_separated = False
    warehouse_scope_merged = True
    if tenant and user and user.is_authenticated:
        from apps.operations.warehouse_utils import (
            fg_warehouses_for_tenant,
            tenant_fg_scope_merged,
            tenant_fg_scope_separated,
            user_scopes_warehouse,
            user_views_all_warehouses,
        )

        accessible_fg_warehouses = list(fg_warehouses_for_tenant(tenant))
        warehouse_scope_required = user_scopes_warehouse(user)
        warehouse_scope_separated = tenant_fg_scope_separated(tenant)
        warehouse_scope_merged = tenant_fg_scope_merged(tenant)
        multi_fg = len(accessible_fg_warehouses) > 1
        can_switch_warehouse = (
            warehouse_scope_separated and multi_fg and warehouse_scope_required
        )
        can_filter_warehouse = (
            warehouse_scope_separated
            and multi_fg
            and user_views_all_warehouses(user)
        )
        warehouse_viewing_all = can_filter_warehouse and current_warehouse is None

    return {
        "current_tenant": tenant,
        "accessible_tenants": accessible_list,
        "can_switch_tenant": len(accessible_list) > 1,
        "current_warehouse": current_warehouse,
        "accessible_fg_warehouses": accessible_fg_warehouses,
        "can_switch_warehouse": can_switch_warehouse,
        "can_filter_warehouse": can_filter_warehouse,
        "warehouse_viewing_all": warehouse_viewing_all,
        "warehouse_scope_required": warehouse_scope_required,
        "warehouse_scope_separated": warehouse_scope_separated,
        "warehouse_scope_merged": warehouse_scope_merged,
        "supply_modules": supply_modules,
        "tenant_features": tenant_features,
        "tenant_groups": tenant_groups,
        "any_supply_enabled": any_supply_feature_enabled(tenant) if tenant else True,
        "ops_unread_count": ops_unread,
    }
