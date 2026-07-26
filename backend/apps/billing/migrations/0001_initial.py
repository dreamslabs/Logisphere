from django.db import migrations, models
from decimal import Decimal


class Migration(migrations.Migration):

    dependencies = [
        ("tenants", "0003_tenantmembership"),
    ]

    operations = [
        migrations.CreateModel(
            name="PlatformBillingConfig",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "rate_per_stem",
                    models.DecimalField(
                        decimal_places=2,
                        default=Decimal("75.00"),
                        help_text="Tarif platform per batang (IDR) yang dibayar owner ke superadmin.",
                        max_digits=12,
                    ),
                ),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "Konfigurasi billing platform",
                "verbose_name_plural": "Konfigurasi billing platform",
            },
        ),
        migrations.CreateModel(
            name="TenantBillingLedger",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("period_label", models.CharField(help_text="Contoh: 2026-07", max_length=32)),
                ("stem_count", models.PositiveIntegerField(default=0)),
                ("rate_per_stem", models.DecimalField(decimal_places=2, max_digits=12)),
                ("amount_idr", models.DecimalField(decimal_places=2, max_digits=16)),
                (
                    "status",
                    models.CharField(
                        choices=[("OPEN", "Terbuka"), ("INVOICED", " Ditagihkan"), ("PAID", "Lunas")],
                        default="OPEN",
                        max_length=16,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "tenant",
                    models.ForeignKey(
                        on_delete=models.deletion.CASCADE,
                        related_name="billing_ledgers",
                        to="tenants.tenant",
                    ),
                ),
            ],
            options={
                "ordering": ["-created_at"],
                "unique_together": {("tenant", "period_label")},
            },
        ),
    ]
