from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "action", "resource", "object_repr", "user", "tenant")
    list_filter = ("action", "resource", "tenant")
    search_fields = ("object_repr", "object_id", "user__username")
    readonly_fields = (
        "tenant",
        "user",
        "action",
        "resource",
        "object_id",
        "object_repr",
        "changes",
        "created_at",
    )
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
