from django.db import models

from apps.audit.mixins import SoftDeleteMixin


def _alive_unique(fields, name):
    return models.UniqueConstraint(
        fields=fields,
        condition=models.Q(is_deleted=False),
        name=name,
    )


class RawMaterial(SoftDeleteMixin, models.Model):
    class Unit(models.TextChoices):
        KG = "KG", "Kilogram"
        LOT = "LOT", "Lot"
        KARUNG = "KARUNG", "Karung"
        UNIT = "UNIT", "Unit"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="raw_materials")
    code = models.CharField(max_length=32)
    name = models.CharField(max_length=120)
    unit = models.CharField(max_length=16, choices=Unit.choices, default=Unit.KG)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]
        constraints = [
            _alive_unique(["tenant", "code"], "rm_tenant_code_alive_uniq"),
        ]

    def __str__(self):
        return f"{self.code} · {self.name}"


class MaterialRequest(SoftDeleteMixin, models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SUBMITTED = "SUBMITTED", "Diajukan"
        APPROVED = "APPROVED", "Disetujui"
        REJECTED = "REJECTED", "Ditolak"
        PO_CREATED = "PO_CREATED", "PO dibuat"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="material_requests")
    request_no = models.CharField(max_length=32)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    notes = models.TextField(blank=True)
    requested_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        related_name="material_requests",
    )
    purchase_order = models.ForeignKey(
        "PurchaseOrder",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_requests",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            _alive_unique(["tenant", "request_no"], "mr_tenant_no_alive_uniq"),
        ]

    def __str__(self):
        return self.request_no


class MaterialRequestLine(models.Model):
    request = models.ForeignKey(MaterialRequest, on_delete=models.CASCADE, related_name="lines")
    material = models.ForeignKey(RawMaterial, on_delete=models.PROTECT, related_name="request_lines")
    qty_requested = models.DecimalField(max_digits=12, decimal_places=3)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.request.request_no} · {self.material.code}"


class PurchaseOrder(SoftDeleteMixin, models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SUBMITTED = "SUBMITTED", "Diajukan"
        APPROVED = "APPROVED", "Disetujui"
        PARTIAL = "PARTIAL", "Partial received"
        RECEIVED = "RECEIVED", "Selesai terima"
        CLOSED = "CLOSED", "Closed"
        CANCELLED = "CANCELLED", "Dibatalkan"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="purchase_orders")
    po_no = models.CharField(max_length=32)
    asn_no = models.CharField(max_length=64, blank=True, help_text="Advance Shipment Notice / referensi ASN")
    supplier = models.ForeignKey(
        "operations.Supplier",
        on_delete=models.PROTECT,
        related_name="purchase_orders",
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    expected_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        related_name="purchase_orders_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            _alive_unique(["tenant", "po_no"], "po_tenant_no_alive_uniq"),
        ]

    def __str__(self):
        return self.po_no


class PurchaseOrderLine(models.Model):
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="lines")
    material = models.ForeignKey(RawMaterial, on_delete=models.PROTECT, related_name="po_lines")
    qty_ordered = models.DecimalField(max_digits=12, decimal_places=3)
    qty_received = models.DecimalField(max_digits=12, decimal_places=3, default=0)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.purchase_order.po_no} · {self.material.code}"
