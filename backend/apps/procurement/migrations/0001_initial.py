# Generated manually

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("operations", "0001_initial"),
        ("tenants", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="RawMaterial",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(max_length=32)),
                ("name", models.CharField(max_length=120)),
                ("unit", models.CharField(choices=[("KG", "Kilogram"), ("LOT", "Lot"), ("KARUNG", "Karung"), ("UNIT", "Unit")], default="KG", max_length=16)),
                ("is_active", models.BooleanField(default=True)),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="raw_materials", to="tenants.tenant")),
            ],
            options={"ordering": ["code"], "unique_together": {("tenant", "code")}},
        ),
        migrations.CreateModel(
            name="PurchaseOrder",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("po_no", models.CharField(max_length=32)),
                ("asn_no", models.CharField(blank=True, help_text="Advance Shipment Notice / referensi ASN", max_length=64)),
                ("status", models.CharField(choices=[("DRAFT", "Draft"), ("SUBMITTED", "Diajukan"), ("APPROVED", "Disetujui"), ("PARTIAL", "Partial received"), ("RECEIVED", "Selesai terima"), ("CLOSED", "Closed"), ("CANCELLED", "Dibatalkan")], default="DRAFT", max_length=16)),
                ("expected_date", models.DateField(blank=True, null=True)),
                ("notes", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="purchase_orders_created", to=settings.AUTH_USER_MODEL)),
                ("supplier", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="purchase_orders", to="operations.supplier")),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="purchase_orders", to="tenants.tenant")),
            ],
            options={"ordering": ["-created_at"], "unique_together": {("tenant", "po_no")}},
        ),
        migrations.CreateModel(
            name="MaterialRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("request_no", models.CharField(max_length=32)),
                ("status", models.CharField(choices=[("DRAFT", "Draft"), ("SUBMITTED", "Diajukan"), ("APPROVED", "Disetujui"), ("REJECTED", "Ditolak"), ("PO_CREATED", "PO dibuat")], default="DRAFT", max_length=16)),
                ("notes", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("purchase_order", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="source_requests", to="procurement.purchaseorder")),
                ("requested_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="material_requests", to=settings.AUTH_USER_MODEL)),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="material_requests", to="tenants.tenant")),
            ],
            options={"ordering": ["-created_at"], "unique_together": {("tenant", "request_no")}},
        ),
        migrations.CreateModel(
            name="PurchaseOrderLine",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("qty_ordered", models.DecimalField(decimal_places=3, max_digits=12)),
                ("qty_received", models.DecimalField(decimal_places=3, default=0, max_digits=12)),
                ("material", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="po_lines", to="procurement.rawmaterial")),
                ("purchase_order", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="lines", to="procurement.purchaseorder")),
            ],
            options={"ordering": ["id"]},
        ),
        migrations.CreateModel(
            name="MaterialRequestLine",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("qty_requested", models.DecimalField(decimal_places=3, max_digits=12)),
                ("material", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="request_lines", to="procurement.rawmaterial")),
                ("request", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="lines", to="procurement.materialrequest")),
            ],
            options={"ordering": ["id"]},
        ),
    ]
