"""Sinkron supplier owner & pengecekan delegasi bahan baku."""

from apps.accounts.models import User
from apps.operations.models import Supplier

from .models import OwnerSupplyProfile, Tenant
from .utils import get_owner_branches


def get_or_create_supply_profile(owner):
    profile, _ = OwnerSupplyProfile.objects.get_or_create(
        owner=owner,
        defaults={
            "supply_name": f"Supply {owner.get_full_name() or owner.username}",
            "supply_code": "OWNER-SUPPLY",
        },
    )
    return profile


def sync_owner_supplier_for_branch(owner, tenant, profile):
    """Buat/perbarui record Supplier OWNER di cabang jika delegasi supply aktif."""
    if not profile.acts_as_supplier or not tenant.owner_supply_enabled:
        return None

    code = profile.supply_code.strip().upper()
    name = profile.supply_name.strip() or f"Supply {owner.username}"
    supplier, _ = Supplier.objects.update_or_create(
        tenant=tenant,
        code=code,
        defaults={
            "name": name,
            "source_type": Supplier.SourceType.OWNER,
            "owner_user": owner,
        },
    )
    return supplier


def sync_all_owner_suppliers(owner, profile=None):
    profile = profile or get_or_create_supply_profile(owner)
    synced = []
    for tenant in get_owner_branches(owner):
        supplier = sync_owner_supplier_for_branch(owner, tenant, profile)
        if supplier:
            synced.append(supplier)
    return synced


def user_can_manage_supply(user, tenant):
    """Owner cabang atau tenant admin dengan delegasi supply."""
    if not user or not user.is_authenticated or not tenant:
        return False
    if user.is_superuser or user.role == User.Role.PLATFORM_ADMIN:
        return True
    if user.role == User.Role.TENANT_OWNER:
        return tenant.memberships.filter(user=user, is_owner=True).exists()
    if user.role == User.Role.TENANT_ADMIN:
        return tenant.delegate_supply_to_admin and tenant.memberships.filter(user=user).exists()
    return False
