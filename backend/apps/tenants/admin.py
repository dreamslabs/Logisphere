from django.contrib import admin

from .models import Tenant, TenantMembership


class TenantMembershipInline(admin.TabularInline):
    model = TenantMembership
    extra = 1
    autocomplete_fields = ("user",)


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "industry_profile", "module_inbound_enabled", "is_active")
    list_filter = ("module_inbound_enabled", "is_active", "industry_profile")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "slug")
    inlines = [TenantMembershipInline]
    fieldsets = (
        (None, {"fields": ("name", "slug", "industry_profile", "is_active")}),
        ("Kebijakan", {"fields": ("fifo_policy", "putaway_required", "variance_tolerance_pct")}),
        ("Modul", {"fields": ("module_inbound_enabled",)}),
    )


@admin.register(TenantMembership)
class TenantMembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "tenant", "is_owner", "is_primary", "created_at")
    list_filter = ("is_owner", "is_primary", "tenant")
    search_fields = ("user__username", "tenant__name")
