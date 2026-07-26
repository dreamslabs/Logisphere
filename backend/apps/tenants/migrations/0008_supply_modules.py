# Generated manually

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tenants", "0007_owner_delegation"),
    ]

    operations = [
        migrations.AddField(
            model_name="tenant",
            name="module_procurement_enabled",
            field=models.BooleanField(
                default=False,
                help_text="PO / ASN / permintaan bahan baku.",
            ),
        ),
        migrations.AddField(
            model_name="tenant",
            name="module_inbound_rm_enabled",
            field=models.BooleanField(
                default=False,
                help_text="Inbound bahan baku ke gudang RM + GRN + variance.",
            ),
        ),
        migrations.AddField(
            model_name="tenant",
            name="module_label_inbound_enabled",
            field=models.BooleanField(
                default=False,
                help_text="Terima pita cukai resmi dari Bea Cukai.",
            ),
        ),
        migrations.AddField(
            model_name="tenant",
            name="module_material_issue_enabled",
            field=models.BooleanField(
                default=False,
                help_text="Issue bahan baku ke lini produksi.",
            ),
        ),
    ]
