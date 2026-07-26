# Generated manually

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("operations", "0001_initial"),
        ("procurement", "0001_initial"),
        ("tenants", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="RawMaterialLot",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("lot_no", models.CharField(max_length=32)),
                ("qty_on_hand", models.DecimalField(decimal_places=3, default=0, max_digits=12)),
                ("qty_available", models.DecimalField(decimal_places=3, default=0, max_digits=12)),
                ("status", models.CharField(choices=[("AVAILABLE", "Available"), ("QUARANTINE", "Quarantine"), ("DEPLETED", "Depleted")], default="AVAILABLE", max_length=16)),
                ("variance_flag", models.BooleanField(default=False)),
                ("variance_reason", models.CharField(blank=True, max_length=200)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("location", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="rm_lots", to="operations.location")),
                ("material", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="lots", to="procurement.rawmaterial")),
                ("supplier", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="rm_lots", to="operations.supplier")),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="rm_lots", to="tenants.tenant")),
            ],
            options={"ordering": ["-created_at"], "unique_together": {("tenant", "lot_no")}},
        ),
        migrations.CreateModel(
            name="GoodsReceiptRM",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("grn_no", models.CharField(max_length=32)),
                ("status", models.CharField(choices=[("OPEN", "Open"), ("PARTIAL", "Partial"), ("COMPLETE", "Complete"), ("VARIANCE_HOLD", "Variance hold")], default="OPEN", max_length=16)),
                ("notes", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("purchase_order", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="grns", to="procurement.purchaseorder")),
                ("received_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="grn_rm_received", to=settings.AUTH_USER_MODEL)),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="grn_rm", to="tenants.tenant")),
            ],
            options={"ordering": ["-created_at"], "unique_together": {("tenant", "grn_no")}},
        ),
        migrations.CreateModel(
            name="GoodsReceiptRMLine",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("qty_expected", models.DecimalField(decimal_places=3, max_digits=12)),
                ("qty_received", models.DecimalField(decimal_places=3, max_digits=12)),
                ("variance_pct", models.DecimalField(decimal_places=2, default=0, max_digits=6)),
                ("variance_flag", models.BooleanField(default=False)),
                ("grn", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="lines", to="inbound_rm.goodsreceiptrm")),
                ("lot", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="grn_lines", to="inbound_rm.rawmateriallot")),
                ("po_line", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="grn_lines", to="procurement.purchaseorderline")),
            ],
            options={"ordering": ["id"]},
        ),
    ]
