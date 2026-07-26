from django.db import models


class Tenant(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, verbose_name="Kode cabang")
    industry_profile = models.CharField(max_length=32, default="SKT")
    is_active = models.BooleanField(default=True)
    fifo_policy = models.BooleanField(default=True)
    putaway_required = models.BooleanField(default=True)
    variance_tolerance_pct = models.DecimalField(max_digits=5, decimal_places=2, default=2)
    module_inbound_enabled = models.BooleanField(
        default=True,
        help_text="Nonaktifkan jika tenant tidak memakai proses receive FG dari produksi.",
    )
    rate_per_stem_override = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Override tarif per batang untuk cabang ini. Kosongkan untuk pakai tarif platform.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["is_active"], name="tenant_is_active_idx"),
            models.Index(fields=["slug"], name="tenant_slug_idx"),
        ]

    def __str__(self):
        return self.name

    @property
    def owner_users(self):
        from apps.accounts.models import User

        return User.objects.filter(
            tenant_memberships__tenant=self,
            tenant_memberships__is_owner=True,
            role=User.Role.TENANT_OWNER,
        ).distinct()


class TenantMembership(models.Model):
    user = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="tenant_memberships",
    )
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    is_primary = models.BooleanField(default=False)
    is_owner = models.BooleanField(
        default=False,
        help_text="True jika user adalah owner cabang ini (bukan sekadar pekerja).",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "tenant")
        ordering = ["-is_primary", "tenant__name"]
        indexes = [
            models.Index(fields=["user", "is_owner"], name="membership_user_owner_idx"),
            models.Index(fields=["tenant", "is_owner"], name="membership_tenant_owner_idx"),
        ]

    def __str__(self):
        return f"{self.user.username} @ {self.tenant.slug}"
