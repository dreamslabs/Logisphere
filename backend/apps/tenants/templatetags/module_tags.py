from django import template

from apps.tenants.modules import global_module_enabled, tenant_module_enabled

register = template.Library()


@register.filter
def module_enabled(tenant, module_key):
    return tenant_module_enabled(tenant, module_key)


@register.filter
def module_global(module_key):
    return global_module_enabled(module_key)
