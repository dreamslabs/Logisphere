SESSION_TENANT_KEY = "active_tenant_id"

from apps.accounts.models import User


def get_user_accessible_tenants(user):
    from apps.tenants.models import Tenant, TenantMembership

    if not user.is_authenticated:
        return Tenant.objects.none()

    if user.is_superuser or user.role == User.Role.PLATFORM_ADMIN:
        return Tenant.objects.filter(is_active=True).order_by("name")

    membership_qs = TenantMembership.objects.filter(user=user, tenant__is_active=True)
    if user.role == User.Role.TENANT_OWNER:
        membership_qs = membership_qs.filter(is_owner=True)

    tenant_ids = set(membership_qs.values_list("tenant_id", flat=True))
    if user.tenant_id and user.role != User.Role.TENANT_OWNER:
        tenant_ids.add(user.tenant_id)

    return Tenant.objects.filter(pk__in=tenant_ids, is_active=True).order_by("name")


def user_can_access_tenant(user, tenant):
    if not user.is_authenticated or tenant is None:
        return False
    if user.is_superuser or user.role == User.Role.PLATFORM_ADMIN:
        return True
    membership = user.tenant_memberships.filter(tenant=tenant)
    if user.role == User.Role.TENANT_OWNER:
        return membership.filter(is_owner=True).exists()
    return membership.exists() or user.tenant_id == tenant.id


def resolve_active_tenant(request):
    from apps.tenants.models import Tenant

    user = request.user
    if not user.is_authenticated:
        return None

    accessible = list(get_user_accessible_tenants(user))
    if not accessible:
        return None

    tenant_id = request.session.get(SESSION_TENANT_KEY)
    if tenant_id:
        for tenant in accessible:
            if tenant.pk == tenant_id:
                return tenant

    for tenant in accessible:
        if user.tenant_memberships.filter(tenant=tenant, is_primary=True, is_owner=True).exists():
            return tenant
        if user.role != User.Role.TENANT_OWNER and user.tenant_memberships.filter(
            tenant=tenant, is_primary=True
        ).exists():
            return tenant

    if user.tenant_id:
        for tenant in accessible:
            if tenant.pk == user.tenant_id:
                return tenant

    return accessible[0]


def set_active_tenant(request, tenant):
    if not user_can_access_tenant(request.user, tenant):
        return False
    request.session[SESSION_TENANT_KEY] = tenant.pk
    request.tenant = tenant
    from apps.operations.warehouse_utils import sync_warehouse_after_tenant_change

    sync_warehouse_after_tenant_change(request, tenant)
    return True


def get_owner_branches(user):
    from apps.tenants.models import Tenant

    if not user.is_authenticated or user.role != User.Role.TENANT_OWNER:
        if user.is_authenticated and (user.is_superuser or user.role == User.Role.PLATFORM_ADMIN):
            return Tenant.objects.filter(is_active=True).order_by("name")
        return Tenant.objects.none()

    return (
        Tenant.objects.filter(memberships__user=user, memberships__is_owner=True, is_active=True)
        .distinct()
        .order_by("name")
    )


def user_owns_branch(user, tenant):
    if not user.is_authenticated or tenant is None:
        return False
    if user.is_superuser or user.role == User.Role.PLATFORM_ADMIN:
        return True
    return (
        user.role == User.Role.TENANT_OWNER
        and user.tenant_memberships.filter(tenant=tenant, is_owner=True).exists()
    )
