from decimal import Decimal

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from apps.billing.models import PlatformBillingConfig, TenantBillingLedger
from apps.billing.notifications import mark_notifications_read
from apps.billing.services import (
    auto_invoice_past_open_ledgers,
    get_owner_ledgers,
    get_platform_rate,
    invoice_ledger,
    pay_ledger,
    summarize_ledgers,
    sync_all_ledgers,
)
from apps.operations.listing import paginate, query_string
from apps.tenants.decorators import owner_required, platform_required
from apps.tenants.models import Tenant
from apps.tenants.utils import get_owner_branches


def _filter_ledgers(request, qs, *, tenant_param="branch"):
    period = request.GET.get("period", "").strip()
    tenant_id = request.GET.get(tenant_param, "").strip()
    status = request.GET.get("status", "").strip()

    if period:
        qs = qs.filter(period_label=period)
    if tenant_id:
        qs = qs.filter(tenant_id=tenant_id)
    if status:
        qs = qs.filter(status=status)

    return qs, {
        "period": period,
        tenant_param: tenant_id,
        "status": status,
    }


def _billing_list_context(request, ledgers_qs, *, tenant_param="branch", tenants=None, branches=None):
    summary = summarize_ledgers(ledgers_qs)
    periods = sorted(set(ledgers_qs.values_list("period_label", flat=True)), reverse=True)
    filtered_qs, filters = _filter_ledgers(request, ledgers_qs, tenant_param=tenant_param)
    page = paginate(request, filtered_qs, per_page=10)

    ctx = {
        "summary": summary,
        "platform_rate": get_platform_rate(),
        "query_string": query_string(request),
        "filters": filters,
        "periods": periods,
        "ledgers": page.object_list,
        "page": page,
    }
    if tenants is not None:
        ctx["tenants"] = tenants
    if branches is not None:
        ctx["branches"] = branches
    return ctx


def _handle_ledger_action(request):
    action = request.POST.get("ledger_action")
    ledger_id = request.POST.get("ledger_id")
    if not action or not ledger_id:
        return None

    ledger = get_object_or_404(TenantBillingLedger, pk=ledger_id)
    if action == "invoice":
        if invoice_ledger(ledger):
            messages.success(request, f"Tagihan {ledger.tenant.name} · {ledger.period_label} ditandai ditagihkan.")
        else:
            messages.warning(request, "Tagihan sudah lunas, tidak bisa ditagihkan ulang.")
    elif action == "pay":
        if pay_ledger(ledger):
            messages.success(request, f"Pembayaran {ledger.tenant.name} · {ledger.period_label} ditandai lunas.")
        else:
            messages.info(request, "Tagihan sudah lunas.")
    return redirect("platform_billing")


@platform_required
def platform_billing(request):
    if request.method == "POST":
        if request.POST.get("ledger_action"):
            return _handle_ledger_action(request)

        if request.POST.get("action") == "sync":
            sync_all_ledgers()
            auto_count = auto_invoice_past_open_ledgers()
            messages.success(request, f"Tagihan disinkronkan. {auto_count} periode lalu otomatis ditagihkan.")
            return redirect("platform_billing")

        config = PlatformBillingConfig.get_solo()
        rate = request.POST.get("rate_per_stem")
        try:
            config.rate_per_stem = Decimal(rate)
            config.save(update_fields=["rate_per_stem", "updated_at"])
            sync_all_ledgers()
            messages.success(request, f"Tarif platform diperbarui: Rp {config.rate_per_stem}/batang.")
            return redirect("platform_billing")
        except Exception:
            messages.error(request, "Tarif tidak valid.")

    sync_all_ledgers()
    auto_invoice_past_open_ledgers()

    config = PlatformBillingConfig.get_solo()
    ledgers_qs = (
        TenantBillingLedger.objects.select_related("tenant")
        .filter(tenant__is_active=True)
        .order_by("-period_label", "tenant__name")
    )
    tenants = Tenant.objects.filter(is_active=True).order_by("name")

    return render(
        request,
        "platform/billing.html",
        {
            "config": config,
            **_billing_list_context(
                request,
                ledgers_qs,
                tenant_param="tenant",
                tenants=tenants,
            ),
        },
    )


@owner_required
def owner_notifications_read(request):
    mark_notifications_read(request.user)
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and next_url.startswith("/"):
        return redirect(next_url)
    return redirect("owner_billing")


@owner_required
def owner_billing(request):
    mark_notifications_read(request.user)
    branches = get_owner_branches(request.user)
    ledgers_qs = get_owner_ledgers(request.user)

    return render(
        request,
        "owner/billing.html",
        _billing_list_context(
            request,
            ledgers_qs,
            tenant_param="branch",
            branches=branches,
        ),
    )
