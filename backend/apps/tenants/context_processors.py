from apps.tenants.utils import get_user_accessible_tenants


def tenant_context(request):
    user = getattr(request, "user", None)
    accessible = get_user_accessible_tenants(user) if user and user.is_authenticated else []
    accessible_list = list(accessible)
    return {
        "current_tenant": getattr(request, "tenant", None),
        "accessible_tenants": accessible_list,
        "can_switch_tenant": len(accessible_list) > 1,
    }
