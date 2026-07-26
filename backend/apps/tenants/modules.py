"""Registry modul supply — microservice-style toggle per tenant + global."""

from .module_registry import (
    FEATURE_GROUPS,
    MODULE_TOGGLE_FIELDS,
    any_supply_feature_enabled,
    feature_required,
    global_supply_enabled,
    tenant_feature_enabled,
    tenant_group_enabled,
    url_name_feature_enabled,
)

# Legacy map untuk sidebar supply (kompatibilitas template)
SUPPLY_MODULES = {
    "procurement": {
        "field": "module_procurement_enabled",
        "label": "Procurement (PO / ASN)",
        "help": "Purchase order dan permintaan bahan baku dari owner.",
        "url_name": "procurement_po_list",
        "nav_label": "Supply · PO",
        "nav_icon": "⊞",
    },
    "inbound_rm": {
        "field": "module_inbound_rm_enabled",
        "label": "Inbound RM",
        "help": "Terima bahan baku ke gudang RM, GRN, variance, karantina.",
        "url_name": "inbound_rm_list",
        "nav_label": "Supply · Inbound RM",
        "nav_icon": "↓",
    },
    "label_inbound": {
        "field": "module_label_inbound_enabled",
        "label": "Inbound Pita Cukai",
        "help": "Terima label regulasi resmi dari Bea Cukai.",
        "url_name": "label_inbound_list",
        "nav_label": "Supply · Pita",
        "nav_icon": "▣",
    },
    "material_issue": {
        "field": "module_material_issue_enabled",
        "label": "Material Issue",
        "help": "Issue bahan baku dari gudang RM ke batch produksi.",
        "url_name": "material_issue_list",
        "nav_label": "Supply · Issue",
        "nav_icon": "⇢",
    },
}


def global_module_enabled(module_key: str) -> bool:
    return global_supply_enabled(module_key)


def tenant_module_enabled(tenant, module_key: str) -> bool:
    if not global_module_enabled(module_key):
        return False
    if tenant is None:
        return False
    meta = SUPPLY_MODULES.get(module_key)
    if not meta:
        return False
    group_key = module_key
    if not tenant_group_enabled(tenant, group_key):
        return False
    return bool(getattr(tenant, meta["field"], True))


def any_supply_module_enabled(tenant) -> bool:
    return any_supply_feature_enabled(tenant)


def supply_module_required(module_key: str):
    meta = SUPPLY_MODULES.get(module_key)
    label = meta["label"] if meta else module_key

    def decorator(view_func):
        from functools import wraps

        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            from apps.tenants.middleware import get_request_tenant

            if not global_module_enabled(module_key):
                raise PermissionDenied(f"Modul {label} tidak diaktifkan di server.")
            tenant = get_request_tenant(request)
            if not tenant_module_enabled(tenant, module_key):
                raise PermissionDenied(f"Modul {label} tidak aktif untuk cabang ini.")
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator
