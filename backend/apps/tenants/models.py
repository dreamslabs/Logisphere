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
    module_procurement_enabled = models.BooleanField(
        default=True,
        help_text="PO / ASN / permintaan bahan baku.",
    )
    module_inbound_rm_enabled = models.BooleanField(
        default=True,
        help_text="Inbound bahan baku ke gudang RM + GRN + variance.",
    )
    module_label_inbound_enabled = models.BooleanField(
        default=True,
        help_text="Terima pita cukai resmi dari Bea Cukai.",
    )
    module_material_issue_enabled = models.BooleanField(
        default=True,
        help_text="Issue bahan baku ke lini produksi.",
    )
    feature_flags = models.JSONField(
        default=dict,
        blank=True,
        help_text="Override per fitur: key=False menonaktifkan sub-fitur modul.",
    )
    owner_supply_enabled = models.BooleanField(
        default=False,
        help_text="Cabang menerima bahan baku dari owner (owner bertindak sebagai supplier).",
    )
    delegate_supply_to_admin = models.BooleanField(
        default=False,
        help_text="Tenant admin cabang ini boleh mengelola supplier dan data bahan baku.",
    )
    rate_per_stem_override = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Override tarif per batang untuk cabang ini. Kosongkan untuk pakai tarif platform.",
    )
    packing_bungkus_per_slop = models.PositiveSmallIntegerField(
        default=10,
        help_text="Jumlah bungkus per slop saat agregasi packing realistis.",
    )
    packing_slop_per_bal = models.PositiveSmallIntegerField(
        default=20,
        help_text="Jumlah slop per bal saat agregasi packing realistis.",
    )
    fg_warehouse_scope_separated = models.BooleanField(
        default=False,
        verbose_name="Pisahkan gudang FG dari cabang",
        help_text=(
            "Nonaktif (default): cabang aktif = gudang FG utama otomatis. "
            "Aktif: dropdown gudang terpisah di header; owner/admin bisa filter per gudang."
        ),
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


class OwnerSupplyProfile(models.Model):
    """Profil owner sebagai pemasok bahan baku ke cabang miliknya."""

    owner = models.OneToOneField(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="supply_profile",
    )
    acts_as_supplier = models.BooleanField(
        default=False,
        help_text="Owner memasok bahan baku ke cabang (selain sebagai pemilik bisnis).",
    )
    supply_name = models.CharField(
        max_length=120,
        default="Supply Owner",
        help_text="Nama tampilan sebagai supplier di cabang.",
    )
    supply_code = models.CharField(
        max_length=32,
        default="OWNER-SUPPLY",
        help_text="Kode supplier di master cabang.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Supply {self.owner.username}"
