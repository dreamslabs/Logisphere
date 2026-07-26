from apps.accounts.mobile_nav import get_mobile_nav_items


def mobile_nav_context(request):
    user = getattr(request, "user", None)
    tenant = getattr(request, "tenant", None)
    current_url_name = ""
    if hasattr(request, "resolver_match") and request.resolver_match:
        current_url_name = request.resolver_match.url_name or ""

    return {
        "mobile_nav_items": get_mobile_nav_items(user, tenant),
        "current_url_name": current_url_name,
    }
