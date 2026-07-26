from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tenants", "0010_tenant_packing_bungkus_per_slop_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="tenant",
            name="fg_warehouse_scope_separated",
            field=models.BooleanField(
                default=False,
                help_text=(
                    "Nonaktif (default): cabang aktif = gudang FG utama otomatis. "
                    "Aktif: dropdown gudang terpisah di header; owner/admin bisa filter per gudang."
                ),
                verbose_name="Pisahkan gudang FG dari cabang",
            ),
        ),
    ]
