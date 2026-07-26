from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from apps.accounts.models import User


def platform_required(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        user = request.user
        if not (user.is_superuser or user.is_platform_admin()):
            raise PermissionDenied("Hanya platform super admin yang dapat mengakses halaman ini.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def owner_required(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        user = request.user
        if not (user.is_superuser or user.role in {User.Role.TENANT_OWNER, User.Role.PLATFORM_ADMIN}):
            raise PermissionDenied("Hanya owner pabrik yang dapat mengakses halaman ini.")
        return view_func(request, *args, **kwargs)

    return _wrapped
