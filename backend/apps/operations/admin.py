from django.contrib import admin

from .models import (
    Customer,
    DeliveryOrder,
    DeliveryOrderLine,
    HelpChatLog,
    InboundFGDraft,
    Location,
    PackagingUnit,
    ProductionBatch,
    ProductSKU,
    PutawayTask,
    RegulatoryLabel,
    SalesOrder,
    Supplier,
    Warehouse,
)


@admin.register(ProductSKU)
class ProductSKUAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "tenant", "stems_per_pack")
    list_filter = ("tenant",)


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "warehouse_type", "tenant")


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("code", "zone_type", "warehouse", "tenant")


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "tenant")


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "tenant")


@admin.register(RegulatoryLabel)
class RegulatoryLabelAdmin(admin.ModelAdmin):
    list_display = ("seri_label", "status", "tenant")


@admin.register(ProductionBatch)
class ProductionBatchAdmin(admin.ModelAdmin):
    list_display = ("batch_no", "sku", "qc_pass", "qc_reject", "tenant")


@admin.register(PackagingUnit)
class PackagingUnitAdmin(admin.ModelAdmin):
    list_display = ("qr_code", "unit_level", "status", "sku", "tenant")
    list_filter = ("unit_level", "status", "tenant")


@admin.register(InboundFGDraft)
class InboundFGDraftAdmin(admin.ModelAdmin):
    list_display = ("draft_no", "batch", "status", "received_bal", "expected_bal")


@admin.register(PutawayTask)
class PutawayTaskAdmin(admin.ModelAdmin):
    list_display = ("unit", "suggested_location", "status")


@admin.register(SalesOrder)
class SalesOrderAdmin(admin.ModelAdmin):
    list_display = ("so_no", "customer", "qty_ordered", "status")


@admin.register(DeliveryOrder)
class DeliveryOrderAdmin(admin.ModelAdmin):
    list_display = ("do_no", "sales_order", "qty", "status")


@admin.register(DeliveryOrderLine)
class DeliveryOrderLineAdmin(admin.ModelAdmin):
    list_display = ("delivery_order", "unit", "pick_status", "load_status")


@admin.register(HelpChatLog)
class HelpChatLogAdmin(admin.ModelAdmin):
    list_display = ("question", "user", "tenant", "matched_label", "was_matched", "created_at")
    list_filter = ("was_matched", "tenant", "created_at")
    search_fields = ("question", "matched_label", "user__username")
    readonly_fields = ("tenant", "user", "question", "matched_intent", "matched_label", "was_matched", "created_at")
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
