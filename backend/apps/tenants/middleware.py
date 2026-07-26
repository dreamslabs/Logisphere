from django.http import Http404

from apps.tenants.utils import resolve_active_tenant


class TenantMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.tenant = None
        user = getattr(request, "user", None)
        if user and user.is_authenticated:
            request.tenant = resolve_active_tenant(request)
        response = self.get_response(request)
        return response


def get_request_tenant(request):
    tenant = getattr(request, "tenant", None)
    if tenant is None:
        raise Http404("Tenant tidak ditemukan.")
    return tenant
