from django import template

from apps.accounts.models import User

register = template.Library()


@register.filter
def has_role(user, roles_csv):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    roles = {role.strip() for role in roles_csv.split(",") if role.strip()}
    return user.role in roles


@register.filter
def is_platform_user(user):
    if not user.is_authenticated:
        return False
    return user.is_superuser or user.role == User.Role.PLATFORM_ADMIN


@register.filter
def is_owner_user(user):
    if not user.is_authenticated:
        return False
    return user.is_superuser or user.role == User.Role.TENANT_OWNER


@register.filter
def show_django_admin(user):
    if not user.is_authenticated or not user.is_staff:
        return False
    if user.role == User.Role.TENANT_OWNER:
        return False
    return user.is_superuser or user.role == User.Role.PLATFORM_ADMIN
