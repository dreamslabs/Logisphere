from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from apps.tenants.middleware import get_request_tenant


def role_required(*roles):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if user.is_superuser or user.role in roles:
                return view_func(request, *args, **kwargs)
            raise PermissionDenied("Anda tidak memiliki akses ke halaman ini.")

        return _wrapped

    return decorator


MES_ROLES = ("qc_officer", "packing_operator", "tenant_owner", "tenant_admin", "platform_admin")
WMS_ROLES = ("warehouse", "tenant_owner", "tenant_admin", "platform_admin")
OUTBOUND_ROLES = ("logistics", "tenant_owner", "tenant_admin", "platform_admin")
AUDITOR_ROLES = ("auditor", "platform_admin")
ADMIN_ROLES = ("tenant_owner", "tenant_admin", "platform_admin")


def module_required(module_name):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return view_func(request, *args, **kwargs)
            tenant = get_request_tenant(request)
            if module_name == "inbound" and not tenant.module_inbound_enabled:
                raise PermissionDenied("Modul Inbound FG tidak aktif untuk tenant ini.")
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator
