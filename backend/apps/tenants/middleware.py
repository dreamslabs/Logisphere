from django.http import Http404

from apps.tenants.utils import resolve_active_tenant


class TenantMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.tenant = None
        request.warehouse = None
        user = getattr(request, "user", None)
        if user and user.is_authenticated:
            request.tenant = resolve_active_tenant(request)
            if request.tenant:
                from apps.operations.warehouse_utils import resolve_active_warehouse

                request.warehouse = resolve_active_warehouse(request, request.tenant)
        response = self.get_response(request)
        return response


def get_request_tenant(request):
    tenant = getattr(request, "tenant", None)
    if tenant is None:
        raise Http404("Tenant tidak ditemukan.")
    return tenant
