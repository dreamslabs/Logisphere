from django.contrib import admin

from .models import BillingNotification, PlatformBillingConfig, TenantBillingLedger


@admin.register(PlatformBillingConfig)
class PlatformBillingConfigAdmin(admin.ModelAdmin):
    list_display = ("rate_per_stem", "updated_at")


@admin.register(TenantBillingLedger)
class TenantBillingLedgerAdmin(admin.ModelAdmin):
    list_display = ("tenant", "period_label", "stem_count", "rate_per_stem", "amount_idr", "status", "paid_at")
    list_filter = ("status", "period_label")
    readonly_fields = ("created_at", "updated_at", "invoiced_at", "paid_at")


@admin.register(BillingNotification)
class BillingNotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "ledger", "message", "is_read", "created_at")
    list_filter = ("is_read",)
    search_fields = ("user__username", "message")
