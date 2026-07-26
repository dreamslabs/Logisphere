from decimal import Decimal

from django.db import models
from django.utils import timezone


class PlatformBillingConfig(models.Model):
    rate_per_stem = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("75.00"),
        help_text="Tarif platform per batang (IDR) yang dibayar owner ke superadmin.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Konfigurasi billing platform"
        verbose_name_plural = "Konfigurasi billing platform"

    def __str__(self):
        return f"Rp {self.rate_per_stem}/batang"

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1, defaults={"rate_per_stem": Decimal("75.00")})
        return obj


class TenantBillingLedger(models.Model):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Terbuka"
        INVOICED = "INVOICED", "Ditagihkan"
        PAID = "PAID", "Lunas"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="billing_ledgers")
    period_label = models.CharField(max_length=32, help_text="Contoh: 2026-07")
    stem_count = models.PositiveIntegerField(default=0)
    rate_per_stem = models.DecimalField(max_digits=12, decimal_places=2)
    amount_idr = models.DecimalField(max_digits=16, decimal_places=2)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    invoiced_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("tenant", "period_label")
        ordering = ["-period_label", "-created_at"]
        indexes = [
            models.Index(fields=["tenant", "status"], name="ledger_tenant_status_idx"),
            models.Index(fields=["-period_label"], name="ledger_period_idx"),
        ]

    def __str__(self):
        return f"{self.tenant.slug} · {self.period_label}"

    @property
    def is_outstanding(self):
        return self.status in {self.Status.OPEN, self.Status.INVOICED}

    @property
    def status_badge_class(self):
        return {
            self.Status.OPEN: "badge-warn",
            self.Status.INVOICED: "badge-info",
            self.Status.PAID: "badge-ok",
        }.get(self.status, "badge-warn")

    def mark_invoiced(self):
        if self.status == self.Status.PAID:
            return False
        self.status = self.Status.INVOICED
        self.invoiced_at = timezone.now()
        self.save(update_fields=["status", "invoiced_at", "updated_at"])
        return True

    def mark_paid(self):
        if self.status == self.Status.PAID:
            return False
        self.status = self.Status.PAID
        self.paid_at = timezone.now()
        if not self.invoiced_at:
            self.invoiced_at = self.paid_at
        self.save(update_fields=["status", "invoiced_at", "paid_at", "updated_at"])
        return True


class BillingNotification(models.Model):
    user = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="billing_notifications",
    )
    ledger = models.ForeignKey(
        TenantBillingLedger,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username}: {self.message[:40]}"
