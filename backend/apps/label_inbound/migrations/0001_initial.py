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
            name="LabelInboundDocument",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("document_no", models.CharField(max_length=32)),
                ("bea_cukai_ref", models.CharField(help_text="No. dokumen resmi Bea Cukai", max_length=64)),
                ("qty_labels", models.PositiveIntegerField(default=0)),
                ("status", models.CharField(choices=[("DRAFT", "Draft"), ("POSTED", "Posted")], default="DRAFT", max_length=16)),
                ("notes", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("received_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="label_inbounds", to=settings.AUTH_USER_MODEL)),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="label_inbounds", to="tenants.tenant")),
            ],
            options={"ordering": ["-created_at"], "unique_together": {("tenant", "document_no")}},
        ),
        migrations.CreateModel(
            name="LabelInboundLine",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("seri_label", models.CharField(max_length=32)),
                ("document", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="lines", to="label_inbound.labelinbounddocument")),
                ("label", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="inbound_lines", to="operations.regulatorylabel")),
            ],
            options={"ordering": ["seri_label"], "unique_together": {("document", "seri_label")}},
        ),
    ]
