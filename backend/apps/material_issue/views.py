from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from apps.audit.permissions import require_crud
from apps.audit.services import audit_create
from apps.audit.view_helpers import save_create

from apps.operations.decorators import ADMIN_ROLES, MES_ROLES, role_required
from apps.operations.listing import paginate, query_string
from apps.tenants.middleware import get_request_tenant
from apps.tenants.modules import supply_module_required

from .forms import MaterialIssueForm, MaterialIssueLineFormSet
from .models import MaterialIssue
from .services import next_issue_no, post_material_issue


def _ctx(request, **extra):
    return {"query_string": query_string(request), **extra}


@supply_module_required("material_issue")
@role_required(*MES_ROLES, *ADMIN_ROLES)
def issue_list(request):
    tenant = get_request_tenant(request)
    qs = MaterialIssue.objects.filter(tenant=tenant).select_related("batch", "issued_by")
    page = paginate(request, qs.order_by("-created_at"), per_page=10)
    return render(
        request,
        "material_issue/issue_list.html",
        _ctx(request, page=page, issues=page.object_list),
    )


@supply_module_required("material_issue")
@role_required(*MES_ROLES, *ADMIN_ROLES)
def issue_create(request):
    tenant = get_request_tenant(request)
    issue = MaterialIssue(tenant=tenant, issue_no=next_issue_no(tenant), issued_by=request.user)
    form = MaterialIssueForm(instance=issue, tenant=tenant)
    line_formset = MaterialIssueLineFormSet(instance=issue, form_kwargs={"tenant": tenant})

    if request.method == "POST":
        form = MaterialIssueForm(request.POST, instance=issue, tenant=tenant)
        line_formset = MaterialIssueLineFormSet(request.POST, instance=issue, form_kwargs={"tenant": tenant})
        if form.is_valid() and line_formset.is_valid():
            require_crud(request.user, "material_issue", "create")
            issue = form.save(commit=False)
            issue.tenant = tenant
            issue.issued_by = request.user
            issue.save()
            line_formset.instance = issue
            line_formset.save()
            audit_create(request, "material_issue", issue, tenant=tenant)
            if request.POST.get("action") == "post":
                ok, msg = post_material_issue(issue)
                if ok:
                    messages.success(request, msg)
                else:
                    messages.error(request, msg)
            else:
                messages.success(request, f"Issue {issue.issue_no} disimpan sebagai draft.")
            return redirect("material_issue_list")

    return render(
        request,
        "material_issue/issue_form.html",
        _ctx(request, form=form, line_formset=line_formset),
    )


@supply_module_required("material_issue")
@role_required(*MES_ROLES, *ADMIN_ROLES)
def issue_post(request, pk):
    tenant = get_request_tenant(request)
    issue = get_object_or_404(MaterialIssue, pk=pk, tenant=tenant)
    if request.method == "POST":
        ok, msg = post_material_issue(issue)
        if ok:
            messages.success(request, msg)
        else:
            messages.error(request, msg)
    return redirect("material_issue_list")
