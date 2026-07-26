from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.operations.listing import paginate, query_string
from apps.operations.models import PackagingUnit, ProductionBatch, SalesOrder

from .decorators import owner_required, platform_required
from .forms import (
    AssignOwnerForm,
    BranchCreateForm,
    OwnerBranchEditForm,
    OwnerSupplyProfileForm,
    TenantCreateForm,
    TenantEditForm,
    attach_owner_to_branch,
    create_owner_membership,
)
from .supply_delegation import get_or_create_supply_profile, sync_all_owner_suppliers
from .models import Tenant, TenantMembership
from .utils import get_owner_branches, get_user_accessible_tenants, set_active_tenant, user_can_access_tenant, user_owns_branch

User = get_user_model()


@platform_required
def platform_dashboard(request):
    return redirect("dashboard")


@platform_required
def platform_tenant_list(request):
    tenant_qs = Tenant.objects.prefetch_related(
        "memberships__user",
    ).annotate(
        user_count=Count("memberships", distinct=True),
        batch_count=Count("batches", distinct=True),
    ).order_by("name")

    search = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    if search:
        tenant_qs = tenant_qs.filter(
            Q(name__icontains=search)
            | Q(slug__icontains=search)
            | Q(memberships__user__username__icontains=search, memberships__is_owner=True)
        ).distinct()
    if status == "active":
        tenant_qs = tenant_qs.filter(is_active=True)
    elif status == "inactive":
        tenant_qs = tenant_qs.filter(is_active=False)

    page_obj = paginate(request, tenant_qs, per_page=10)
    inactive_count = Tenant.objects.filter(is_active=False).count()
    return render(
        request,
        "platform/tenant_list.html",
        {
            "page_obj": page_obj,
            "tenants": page_obj.object_list,
            "tenant_total": Tenant.objects.filter(is_active=True).count(),
            "owner_count": User.objects.filter(role=User.Role.TENANT_OWNER).count(),
            "inactive_count": inactive_count,
            "filters": {"q": search, "status": status},
            "query_string": query_string(request),
        },
    )


@platform_required
def platform_tenant_create(request):
    form = TenantCreateForm()
    if request.method == "POST":
        form = TenantCreateForm(request.POST)
        if form.is_valid():
            tenant = form.save()
            username = form.cleaned_data.get("owner_username", "").strip()
            email = form.cleaned_data.get("owner_email", "").strip()
            if username:
                create_owner_membership(tenant, username, email)
            messages.success(request, f"Pabrik {tenant.name} berhasil dibuat.")
            return redirect("platform_tenant_detail", pk=tenant.pk)
    return render(request, "platform/tenant_form.html", {"form": form, "is_create": True})


@platform_required
def platform_tenant_detail(request, pk):
    tenant = get_object_or_404(Tenant, pk=pk)
    edit_form = TenantEditForm(instance=tenant)
    assign_form = AssignOwnerForm(tenant=tenant)
    owners = (
        tenant.memberships.filter(user__role=User.Role.TENANT_OWNER)
        .select_related("user")
        .order_by("-is_primary", "user__username")
    )
    stats = {
        "batches": ProductionBatch.objects.filter(tenant=tenant).count(),
        "bal": PackagingUnit.objects.filter(tenant=tenant, unit_level=PackagingUnit.Level.BAL).count(),
        "orders": SalesOrder.objects.filter(tenant=tenant).count(),
        "members": tenant.memberships.count(),
    }

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "update":
            edit_form = TenantEditForm(request.POST, instance=tenant)
            if edit_form.is_valid():
                edit_form.save()
                messages.success(request, "Data pabrik diperbarui.")
                return redirect("platform_tenant_detail", pk=tenant.pk)
        elif action == "assign_owner":
            assign_form = AssignOwnerForm(request.POST, tenant=tenant)
            if assign_form.is_valid():
                username = assign_form.cleaned_data["username"]
                email = assign_form.cleaned_data.get("email", "").strip()
                create_owner_membership(tenant, username, email)
                messages.success(request, f"Owner {username} ditambahkan ke {tenant.name}.")
                return redirect("platform_tenant_detail", pk=tenant.pk)
        elif action == "remove_owner":
            membership = get_object_or_404(TenantMembership, pk=request.POST.get("membership_id"), tenant=tenant)
            username = membership.user.username
            membership.delete()
            messages.success(request, f"{username} dihapus dari {tenant.name}.")
            return redirect("platform_tenant_detail", pk=tenant.pk)

    return render(
        request,
        "platform/tenant_detail.html",
        {
            "tenant": tenant,
            "edit_form": edit_form,
            "assign_form": assign_form,
            "owners": owners,
            "stats": stats,
        },
    )


@login_required
@require_POST
def switch_tenant(request):
    tenant = get_object_or_404(Tenant, pk=request.POST.get("tenant_id"), is_active=True)
    if not user_can_access_tenant(request.user, tenant):
        messages.error(request, "Anda tidak memiliki akses ke pabrik tersebut.")
        return redirect(request.META.get("HTTP_REFERER", "dashboard"))

    set_active_tenant(request, tenant)
    messages.success(request, f"Pabrik aktif: {tenant.name}")
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
    return redirect(next_url)


@owner_required
def owner_branches(request):
    branch_qs = get_owner_branches(request.user).annotate(
        batch_count=Count("batches", distinct=True),
        member_count=Count("memberships", distinct=True),
    )
    page_obj = paginate(request, branch_qs, per_page=10)
    return render(
        request,
        "owner/branches.html",
        {
            "page_obj": page_obj,
            "branches": page_obj.object_list,
            "query_string": query_string(request),
        },
    )


@owner_required
def owner_branch_create(request):
    form = BranchCreateForm(owner=request.user)
    if request.method == "POST":
        form = BranchCreateForm(request.POST, owner=request.user)
        if form.is_valid():
            tenant = form.save()
            attach_owner_to_branch(request.user, tenant)
            set_active_tenant(request, tenant)
            messages.success(request, f"Cabang {tenant.name} berhasil ditambahkan dan diaktifkan.")
            return redirect("owner_branch_detail", pk=tenant.pk)
    return render(request, "owner/branch_form.html", {"form": form})


@owner_required
def owner_branch_detail(request, pk):
    tenant = get_object_or_404(Tenant, pk=pk)
    if not user_owns_branch(request.user, tenant):
        raise PermissionDenied("Anda tidak memiliki akses ke cabang ini.")

    from apps.tenants.module_registry import tenant_feature_enabled

    edit_form = OwnerBranchEditForm(instance=tenant)
    can_archive = tenant_feature_enabled(tenant, "owner_branch_archive")
    stats = {
        "batches": ProductionBatch.objects.filter(tenant=tenant).count(),
        "bal": PackagingUnit.objects.filter(tenant=tenant, unit_level=PackagingUnit.Level.BAL).count(),
        "orders": SalesOrder.objects.filter(tenant=tenant).count(),
    }
    from apps.operations.warehouse_utils import fg_warehouse_stock_rows

    warehouse_rows = fg_warehouse_stock_rows(tenant)

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "archive" and can_archive:
            if tenant.is_active:
                tenant.is_active = False
                tenant.save(update_fields=["is_active", "updated_at"])
                messages.success(request, f"Cabang {tenant.name} dinonaktifkan.")
            return redirect("owner_branches")
        edit_form = OwnerBranchEditForm(request.POST, instance=tenant)
        if edit_form.is_valid():
            edit_form.save()
            messages.success(request, "Data cabang diperbarui.")
            return redirect("owner_branch_detail", pk=tenant.pk)
        messages.error(request, "Gagal menyimpan perubahan.")

    return render(
        request,
        "owner/branch_detail.html",
        {
            "tenant": tenant,
            "edit_form": edit_form,
            "stats": stats,
            "can_archive": can_archive,
            "warehouse_rows": warehouse_rows,
        },
    )


@owner_required
def owner_delegation(request):
    profile = get_or_create_supply_profile(request.user)
    profile_form = OwnerSupplyProfileForm(instance=profile)
    branches = list(get_owner_branches(request.user))

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "profile":
            profile_form = OwnerSupplyProfileForm(request.POST, instance=profile)
            if profile_form.is_valid():
                profile = profile_form.save()
                sync_all_owner_suppliers(request.user, profile)
                messages.success(request, "Profil supplier owner disimpan.")
                return redirect("owner_delegation")
            messages.error(request, "Gagal menyimpan profil supplier.")
        elif action == "branches":
            for branch in branches:
                branch.owner_supply_enabled = request.POST.get(f"supply_{branch.pk}") == "on"
                branch.delegate_supply_to_admin = request.POST.get(f"delegate_{branch.pk}") == "on"
                branch.save(update_fields=["owner_supply_enabled", "delegate_supply_to_admin", "updated_at"])
            profile = get_or_create_supply_profile(request.user)
            sync_all_owner_suppliers(request.user, profile)
            messages.success(request, "Delegasi per cabang diperbarui.")
            return redirect("owner_delegation")

    return render(
        request,
        "owner/delegation.html",
        {
            "profile_form": profile_form,
            "branches": branches,
        },
    )
