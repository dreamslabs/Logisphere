from django.db import models


class LabelInboundDocument(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="label_inbounds")
    document_no = models.CharField(max_length=32)
    bea_cukai_ref = models.CharField(max_length=64, help_text="No. dokumen resmi Bea Cukai")
    qty_labels = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    received_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        related_name="label_inbounds",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("tenant", "document_no")
        ordering = ["-created_at"]

    def __str__(self):
        return self.document_no


class LabelInboundLine(models.Model):
    document = models.ForeignKey(LabelInboundDocument, on_delete=models.CASCADE, related_name="lines")
    seri_label = models.CharField(max_length=32)
    label = models.ForeignKey(
        "operations.RegulatoryLabel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inbound_lines",
    )

    class Meta:
        unique_together = ("document", "seri_label")
        ordering = ["seri_label"]
