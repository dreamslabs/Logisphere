"""Kebijakan gudang per cabang — gated oleh toggle owner."""

from apps.tenants.module_registry import tenant_feature_enabled


def tenant_uses_fifo(tenant) -> bool:
    if tenant is None:
        return False
    return bool(tenant.fifo_policy) and tenant_feature_enabled(tenant, "fifo_enforcement")


def tenant_requires_putaway(tenant) -> bool:
    if tenant is None:
        return False
    return bool(tenant.putaway_required) and tenant_feature_enabled(tenant, "putaway_enforcement")


def tenant_uses_realistic_packing(tenant) -> bool:
    if tenant is None:
        return False
    return tenant_feature_enabled(tenant, "mes_packing_realistic")
