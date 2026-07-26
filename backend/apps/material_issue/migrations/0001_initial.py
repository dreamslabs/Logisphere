# Generated manually

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("inbound_rm", "0001_initial"),
        ("operations", "0001_initial"),
        ("tenants", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="MaterialIssue",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("issue_no", models.CharField(max_length=32)),
                ("status", models.CharField(choices=[("DRAFT", "Draft"), ("POSTED", "Posted")], default="DRAFT", max_length=16)),
                ("notes", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("batch", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="material_issues", to="operations.productionbatch")),
                ("issued_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="material_issues", to=settings.AUTH_USER_MODEL)),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="material_issues", to="tenants.tenant")),
            ],
            options={"ordering": ["-created_at"], "unique_together": {("tenant", "issue_no")}},
        ),
        migrations.CreateModel(
            name="MaterialIssueLine",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("qty_issued", models.DecimalField(decimal_places=3, max_digits=12)),
                ("issue", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="lines", to="material_issue.materialissue")),
                ("lot", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="issue_lines", to="inbound_rm.rawmateriallot")),
            ],
            options={"ordering": ["id"]},
        ),
    ]
