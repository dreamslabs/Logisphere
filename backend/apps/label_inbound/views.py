from django.contrib import messages
from django.shortcuts import redirect, render

from apps.operations.decorators import ADMIN_ROLES, role_required
from apps.operations.listing import paginate, query_string
from apps.tenants.middleware import get_request_tenant
from apps.tenants.modules import supply_module_required

from .forms import LabelInboundForm
from .models import LabelInboundDocument
from .services import next_document_no, post_label_inbound


def _ctx(request, **extra):
    return {"query_string": query_string(request), **extra}


@supply_module_required("label_inbound")
@role_required(*ADMIN_ROLES)
def document_list(request):
    tenant = get_request_tenant(request)
    qs = LabelInboundDocument.objects.filter(tenant=tenant)
    page = paginate(request, qs.order_by("-created_at"), per_page=10)

    form = LabelInboundForm()
    if request.method == "POST":
        form = LabelInboundForm(request.POST)
        if form.is_valid():
            seri_text = form.cleaned_data["seri_bulk"]
            scan = form.cleaned_data.get("seri_scan", "").strip()
            if scan:
                seri_text = seri_text + "\n" + scan
            seri_list = [s.strip() for s in seri_text.replace(",", "\n").splitlines() if s.strip()]
            if not seri_list:
                messages.error(request, "Masukkan minimal satu seri label.")
                return redirect("label_inbound_list")

            doc = LabelInboundDocument.objects.create(
                tenant=tenant,
                document_no=next_document_no(tenant),
                bea_cukai_ref=form.cleaned_data["bea_cukai_ref"],
                notes=form.cleaned_data.get("notes", ""),
            )
            created, dup = post_label_inbound(tenant, doc, seri_list, request.user)
            messages.success(
                request,
                f"Dokumen {doc.document_no}: {created} label diterima, {dup} duplikat diabaikan.",
            )
            return redirect("label_inbound_list")

    return render(
        request,
        "label_inbound/document_list.html",
        _ctx(request, page=page, documents=page.object_list, form=form),
    )
