from django.db import models

from apps.audit.mixins import SoftDeleteMixin


def _alive_unique(fields, name):
    return models.UniqueConstraint(
        fields=fields,
        condition=models.Q(is_deleted=False),
        name=name,
    )


class ProductSKU(SoftDeleteMixin, models.Model):
    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="skus")
    code = models.CharField(max_length=32)
    name = models.CharField(max_length=120)
    stems_per_pack = models.PositiveSmallIntegerField(default=16)
    unit_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="HPP per bal (opsional) untuk laporan keuangan.",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]
        indexes = [
            models.Index(fields=["tenant", "is_active"], name="sku_tenant_active_idx"),
        ]
        constraints = [
            _alive_unique(["tenant", "code"], "sku_tenant_code_alive_uniq"),
        ]

    def __str__(self):
        return f"{self.code} · {self.name}"


class Warehouse(SoftDeleteMixin, models.Model):
    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="warehouses")
    code = models.CharField(max_length=32)
    name = models.CharField(max_length=120)
    warehouse_type = models.CharField(max_length=16, choices=[("RM", "RM"), ("FG", "FG")])

    class Meta:
        constraints = [
            _alive_unique(["tenant", "code"], "wh_tenant_code_alive_uniq"),
        ]

    def __str__(self):
        return self.code


class Location(SoftDeleteMixin, models.Model):
    class ZoneType(models.TextChoices):
        RM = "RM", "Raw Material"
        FG = "FG", "Finished Goods"
        QUARANTINE = "QUARANTINE", "Quarantine"
        STAGING_OUT = "STAGING_OUT", "Staging Out"
        REGULATORY = "REGULATORY", "Regulatory Vault"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="locations")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="locations")
    code = models.CharField(max_length=32)
    zone_type = models.CharField(max_length=16, choices=ZoneType.choices, default=ZoneType.FG)
    parent_code = models.CharField(max_length=32, blank=True)
    capacity_bal = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["code"]
        constraints = [
            _alive_unique(["tenant", "code"], "loc_tenant_code_alive_uniq"),
        ]

    def __str__(self):
        return self.code


class Supplier(SoftDeleteMixin, models.Model):
    class SourceType(models.TextChoices):
        OWNER = "OWNER", "Owner / pemasok internal"
        EXTERNAL = "EXTERNAL", "Supplier eksternal"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="suppliers")
    code = models.CharField(max_length=32)
    name = models.CharField(max_length=120)
    source_type = models.CharField(
        max_length=16,
        choices=SourceType.choices,
        default=SourceType.EXTERNAL,
    )
    owner_user = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_supplier_records",
        help_text="Owner yang memasok bahan baku jika source_type=OWNER.",
    )

    class Meta:
        constraints = [
            _alive_unique(["tenant", "code"], "sup_tenant_code_alive_uniq"),
        ]

    def __str__(self):
        return self.name


class Customer(SoftDeleteMixin, models.Model):
    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="customers")
    code = models.CharField(max_length=32)
    name = models.CharField(max_length=120)

    class Meta:
        constraints = [
            _alive_unique(["tenant", "code"], "cust_tenant_code_alive_uniq"),
        ]

    def __str__(self):
        return self.name


class RegulatoryLabel(SoftDeleteMixin, models.Model):
    class Status(models.TextChoices):
        RECEIVED = "RECEIVED", "Received"
        AVAILABLE = "AVAILABLE", "Available"
        ISSUED = "ISSUED", "Issued to packing"
        APPLIED = "APPLIED", "Applied"
        DAMAGED = "DAMAGED", "Damaged"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="labels")
    seri_label = models.CharField(max_length=32)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.AVAILABLE)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["seri_label"]
        constraints = [
            _alive_unique(["tenant", "seri_label"], "label_tenant_seri_alive_uniq"),
        ]

    def __str__(self):
        return self.seri_label


class ProductionBatch(SoftDeleteMixin, models.Model):
    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="batches")
    batch_no = models.CharField(max_length=32)
    sku = models.ForeignKey(ProductSKU, on_delete=models.PROTECT, related_name="batches")
    operator_code = models.CharField(max_length=32)
    shift = models.CharField(max_length=16, default="A")
    gross_qty = models.PositiveIntegerField(default=0)
    qc_pass = models.PositiveIntegerField(default=0)
    qc_reject = models.PositiveIntegerField(default=0)
    reject_notes = models.TextField(blank=True)
    status = models.CharField(max_length=16, default="POSTED")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "-created_at"], name="batch_tenant_created_idx"),
        ]
        constraints = [
            _alive_unique(["tenant", "batch_no"], "batch_tenant_no_alive_uniq"),
        ]

    def __str__(self):
        return self.batch_no


class PackagingUnit(models.Model):
    class Level(models.TextChoices):
        BUNGKUS = "BUNGKUS", "Bungkus"
        SLOP = "SLOP", "Slop"
        BAL = "BAL", "Bal"

    class Status(models.TextChoices):
        IN_PRODUCTION = "IN_PRODUCTION", "In production"
        PENDING_RECEIPT = "PENDING_RECEIPT", "Pending receipt"
        RECEIVED = "RECEIVED", "Received"
        AVAILABLE = "AVAILABLE", "Available"
        RESERVED = "RESERVED", "Reserved"
        PICKED = "PICKED", "Picked"
        LOADED = "LOADED", "Loaded"
        SHIPPED = "SHIPPED", "Shipped"
        QUARANTINE = "QUARANTINE", "Quarantine"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="packaging_units")
    qr_code = models.CharField(max_length=64)
    sku = models.ForeignKey(ProductSKU, on_delete=models.PROTECT, related_name="packaging_units")
    batch = models.ForeignKey(ProductionBatch, on_delete=models.SET_NULL, null=True, blank=True, related_name="units")
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="units_at_warehouse",
        help_text="Gudang FG — diisi saat receive inbound atau dari lokasi rak.",
    )
    unit_level = models.CharField(max_length=16, choices=Level.choices)
    parent = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="children")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IN_PRODUCTION)
    location = models.ForeignKey(Location, on_delete=models.SET_NULL, null=True, blank=True, related_name="units")
    regulatory_label = models.ForeignKey(
        RegulatoryLabel, on_delete=models.SET_NULL, null=True, blank=True, related_name="applied_units"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("tenant", "qr_code")
        ordering = ["qr_code"]
        indexes = [
            models.Index(fields=["tenant", "status"], name="unit_tenant_status_idx"),
            models.Index(fields=["tenant", "unit_level"], name="unit_tenant_level_idx"),
            models.Index(fields=["tenant", "warehouse"], name="unit_tenant_wh_idx"),
        ]

    def __str__(self):
        return self.qr_code


class InboundFGDraft(models.Model):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        PARTIAL = "PARTIAL", "Partial"
        COMPLETE = "COMPLETE", "Complete"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="inbound_drafts")
    draft_no = models.CharField(max_length=32)
    batch = models.ForeignKey(ProductionBatch, on_delete=models.PROTECT, related_name="inbound_drafts")
    expected_bal = models.PositiveSmallIntegerField(default=1)
    received_bal = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("tenant", "draft_no")

    def __str__(self):
        return self.draft_no


class PutawayTask(models.Model):
    class Status(models.TextChoices):
        QUEUED = "QUEUED", "Queued"
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        DONE = "DONE", "Done"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="putaway_tasks")
    unit = models.ForeignKey(PackagingUnit, on_delete=models.CASCADE, related_name="putaway_tasks")
    suggested_location = models.ForeignKey(Location, on_delete=models.PROTECT, related_name="suggested_tasks")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.QUEUED)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["tenant", "status"], name="putaway_tenant_status_idx"),
        ]

    def __str__(self):
        return f"{self.unit.qr_code} → {self.suggested_location.code}"


class SalesOrder(SoftDeleteMixin, models.Model):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        PARTIAL = "PARTIAL", "Partial"
        FULFILLED = "FULFILLED", "Fulfilled"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="sales_orders")
    so_no = models.CharField(max_length=32)
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="sales_orders",
        help_text="Gudang FG asal pengiriman.",
    )
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="sales_orders")
    sku = models.ForeignKey(ProductSKU, on_delete=models.PROTECT)
    qty_ordered = models.PositiveSmallIntegerField()
    qty_shipped = models.PositiveSmallIntegerField(default=0)
    requested_date = models.DateField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["tenant", "status"], name="so_tenant_status_idx"),
        ]
        constraints = [
            _alive_unique(["tenant", "so_no"], "so_tenant_no_alive_uniq"),
        ]

    def __str__(self):
        return self.so_no


class DeliveryOrder(SoftDeleteMixin, models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        ALLOCATED = "ALLOCATED", "Allocated"
        PICKING = "PICKING", "Picking"
        LOADING = "LOADING", "Loading"
        SHIPPED = "SHIPPED", "Shipped"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="delivery_orders")
    do_no = models.CharField(max_length=32)
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="delivery_orders",
        help_text="Gudang FG asal pick/load — mengikuti SO.",
    )
    sales_order = models.ForeignKey(SalesOrder, on_delete=models.PROTECT, related_name="delivery_orders")
    qty = models.PositiveSmallIntegerField()
    vehicle = models.CharField(max_length=64, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    shipped_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["tenant", "status"], name="do_tenant_status_idx"),
        ]
        constraints = [
            _alive_unique(["tenant", "do_no"], "do_tenant_no_alive_uniq"),
        ]

    def __str__(self):
        return self.do_no


class DeliveryOrderLine(models.Model):
    delivery_order = models.ForeignKey(DeliveryOrder, on_delete=models.CASCADE, related_name="lines")
    unit = models.ForeignKey(PackagingUnit, on_delete=models.PROTECT, related_name="do_lines")
    pick_status = models.CharField(max_length=16, default="RESERVED")
    load_status = models.CharField(max_length=16, default="PENDING")

    class Meta:
        unique_together = ("delivery_order", "unit")


class ProofOfDelivery(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "CONFIRMED", "Confirmed"
        DISPUTED = "DISPUTED", "Disputed"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="pods")
    delivery_order = models.OneToOneField(
        DeliveryOrder,
        on_delete=models.PROTECT,
        related_name="pod",
    )
    received_at = models.DateTimeField()
    receiver_name = models.CharField(max_length=120)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.CONFIRMED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]

    def __str__(self):
        return f"POD {self.delivery_order.do_no}"


class ReturnOrder(models.Model):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        RECEIVED = "RECEIVED", "Received"
        CLOSED = "CLOSED", "Closed"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="return_orders")
    return_no = models.CharField(max_length=32)
    delivery_order = models.ForeignKey(
        DeliveryOrder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="return_orders",
    )
    sales_order = models.ForeignKey(
        SalesOrder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="return_orders",
    )
    reason = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("tenant", "return_no")
        ordering = ["-created_at"]

    def __str__(self):
        return self.return_no


class ReturnOrderLine(models.Model):
    class Condition(models.TextChoices):
        GOOD = "GOOD", "Good"
        DAMAGED = "DAMAGED", "Damaged"

    return_order = models.ForeignKey(ReturnOrder, on_delete=models.CASCADE, related_name="lines")
    unit = models.ForeignKey(PackagingUnit, on_delete=models.PROTECT, related_name="return_lines")
    condition = models.CharField(max_length=16, choices=Condition.choices, default=Condition.GOOD)

    class Meta:
        unique_together = ("return_order", "unit")


class StockAdjustment(models.Model):
    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="stock_adjustments")
    adj_no = models.CharField(max_length=32)
    unit = models.ForeignKey(
        PackagingUnit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="adjustments",
    )
    sku = models.ForeignKey(
        ProductSKU,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="adjustments",
    )
    qty_delta = models.SmallIntegerField(default=0)
    reason = models.CharField(max_length=120)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_adjustments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("tenant", "adj_no")
        ordering = ["-created_at"]

    def __str__(self):
        return self.adj_no


class OpsNotification(models.Model):
    class Kind(models.TextChoices):
        VARIANCE = "VARIANCE", "Variance"
        LOW_STOCK = "LOW_STOCK", "Low stock"
        GENERAL = "GENERAL", "General"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="ops_notifications")
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.GENERAL)
    title = models.CharField(max_length=120)
    message = models.CharField(max_length=500)
    link_url = models.CharField(max_length=200, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "is_read"], name="opsnotif_tenant_read_idx"),
        ]

    def __str__(self):
        return self.title


class HelpChatLog(models.Model):
    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="help_chat_logs",
    )
    user = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="help_chat_logs",
    )
    question = models.CharField(max_length=500)
    matched_intent = models.CharField(max_length=64, blank=True)
    matched_label = models.CharField(max_length=120, blank=True)
    was_matched = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.question[:60]}…" if len(self.question) > 60 else self.question
