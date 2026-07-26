from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from apps.tenants.decorators import owner_required
from apps.tenants.utils import get_owner_branches, user_owns_branch

from .worker_forms import WorkerBranchForm, WorkerCreateForm

User = get_user_model()


def _owner_worker_queryset(owner):
    branch_ids = get_owner_branches(owner).values_list("pk", flat=True)
    return (
        User.objects.filter(tenant_memberships__tenant_id__in=branch_ids)
        .exclude(role__in=[User.Role.TENANT_OWNER, User.Role.PLATFORM_ADMIN])
        .distinct()
        .prefetch_related("tenant_memberships__tenant")
    )


def _worker_belongs_to_owner(owner, worker):
    branch_ids = set(get_owner_branches(owner).values_list("pk", flat=True))
    worker_branch_ids = set(worker.tenant_memberships.values_list("tenant_id", flat=True))
    return bool(branch_ids & worker_branch_ids)


@owner_required
def owner_workers(request):
    owner_branches = get_owner_branches(request.user)
    workers = _owner_worker_queryset(request.user).order_by("username")
    create_form = WorkerCreateForm(owner_branches=owner_branches)

    if request.method == "POST" and request.POST.get("action") == "create":
        create_form = WorkerCreateForm(request.POST, owner_branches=owner_branches)
        if create_form.is_valid():
            worker = create_form.save()
            messages.success(request, f"Pekerja {worker.username} berhasil dibuat.")
            return redirect("owner_workers")

    return render(
        request,
        "owner/workers.html",
        {"workers": workers, "create_form": create_form, "branches": owner_branches},
    )


@owner_required
def owner_worker_detail(request, pk):
    worker = get_object_or_404(User, pk=pk)
    if not _worker_belongs_to_owner(request.user, worker):
        raise PermissionDenied("Pekerja ini bukan di bawah cabang Anda.")

    owner_branches = get_owner_branches(request.user)
    branch_form = WorkerBranchForm(worker=worker, owner_branches=owner_branches)

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "branches":
            branch_form = WorkerBranchForm(request.POST, worker=worker, owner_branches=owner_branches)
            if branch_form.is_valid():
                branch_form.save()
                messages.success(request, f"Cabang penempatan {worker.username} diperbarui.")
                return redirect("owner_worker_detail", pk=worker.pk)
        elif action == "deactivate":
            worker.is_active = False
            worker.save(update_fields=["is_active"])
            messages.success(request, f"Akun {worker.username} dinonaktifkan.")
            return redirect("owner_workers")

    return render(
        request,
        "owner/worker_detail.html",
        {"worker": worker, "branch_form": branch_form, "branches": owner_branches},
    )
