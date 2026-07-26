from django.db import models

from apps.audit.mixins import SoftDeleteMixin


def _alive_unique(fields, name):
    return models.UniqueConstraint(
        fields=fields,
        condition=models.Q(is_deleted=False),
        name=name,
    )


class MaterialIssue(SoftDeleteMixin, models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="material_issues")
    issue_no = models.CharField(max_length=32)
    batch = models.ForeignKey(
        "operations.ProductionBatch",
        on_delete=models.PROTECT,
        related_name="material_issues",
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    issued_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        related_name="material_issues",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            _alive_unique(["tenant", "issue_no"], "mi_tenant_no_alive_uniq"),
        ]

    def __str__(self):
        return self.issue_no


class MaterialIssueLine(models.Model):
    issue = models.ForeignKey(MaterialIssue, on_delete=models.CASCADE, related_name="lines")
    lot = models.ForeignKey("inbound_rm.RawMaterialLot", on_delete=models.PROTECT, related_name="issue_lines")
    qty_issued = models.DecimalField(max_digits=12, decimal_places=3)

    class Meta:
        ordering = ["id"]
