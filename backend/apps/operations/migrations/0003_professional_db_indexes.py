from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ("operations", "0002_helpchatlog"),
    ]

    operations = [
        migrations.AddField(
            model_name="deliveryorder",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="deliveryorder",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="putawaytask",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="salesorder",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="salesorder",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AddIndex(
            model_name="productsku",
            index=models.Index(fields=["tenant", "is_active"], name="sku_tenant_active_idx"),
        ),
        migrations.AddIndex(
            model_name="productionbatch",
            index=models.Index(fields=["tenant", "-created_at"], name="batch_tenant_created_idx"),
        ),
        migrations.AddIndex(
            model_name="packagingunit",
            index=models.Index(fields=["tenant", "status"], name="unit_tenant_status_idx"),
        ),
        migrations.AddIndex(
            model_name="packagingunit",
            index=models.Index(fields=["tenant", "unit_level"], name="unit_tenant_level_idx"),
        ),
        migrations.AddIndex(
            model_name="salesorder",
            index=models.Index(fields=["tenant", "status"], name="so_tenant_status_idx"),
        ),
        migrations.AddIndex(
            model_name="deliveryorder",
            index=models.Index(fields=["tenant", "status"], name="do_tenant_status_idx"),
        ),
        migrations.AddIndex(
            model_name="putawaytask",
            index=models.Index(fields=["tenant", "status"], name="putaway_tenant_status_idx"),
        ),
    ]
