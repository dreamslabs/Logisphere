from django.db import models


class RawMaterialLot(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        QUARANTINE = "QUARANTINE", "Quarantine"
        DEPLETED = "DEPLETED", "Depleted"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="rm_lots")
    material = models.ForeignKey("procurement.RawMaterial", on_delete=models.PROTECT, related_name="lots")
    lot_no = models.CharField(max_length=32)
    qty_on_hand = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    qty_available = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.AVAILABLE)
    location = models.ForeignKey(
        "operations.Location",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rm_lots",
    )
    supplier = models.ForeignKey(
        "operations.Supplier",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rm_lots",
    )
    variance_flag = models.BooleanField(default=False)
    variance_reason = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("tenant", "lot_no")
        ordering = ["-created_at"]

    def __str__(self):
        return self.lot_no


class GoodsReceiptRM(models.Model):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        PARTIAL = "PARTIAL", "Partial"
        COMPLETE = "COMPLETE", "Complete"
        VARIANCE_HOLD = "VARIANCE_HOLD", "Variance hold"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="grn_rm")
    grn_no = models.CharField(max_length=32)
    purchase_order = models.ForeignKey(
        "procurement.PurchaseOrder",
        on_delete=models.PROTECT,
        related_name="grns",
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    received_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        related_name="grn_rm_received",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("tenant", "grn_no")
        ordering = ["-created_at"]

    def __str__(self):
        return self.grn_no


class GoodsReceiptRMLine(models.Model):
    grn = models.ForeignKey(GoodsReceiptRM, on_delete=models.CASCADE, related_name="lines")
    po_line = models.ForeignKey("procurement.PurchaseOrderLine", on_delete=models.PROTECT, related_name="grn_lines")
    lot = models.ForeignKey(RawMaterialLot, on_delete=models.SET_NULL, null=True, blank=True, related_name="grn_lines")
    qty_expected = models.DecimalField(max_digits=12, decimal_places=3)
    qty_received = models.DecimalField(max_digits=12, decimal_places=3)
    variance_pct = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    variance_flag = models.BooleanField(default=False)

    class Meta:
        ordering = ["id"]
