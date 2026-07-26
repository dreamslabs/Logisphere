# Generated manually for warehouse scoping

from django.db import migrations, models
import django.db.models.deletion


def populate_warehouse_fields(apps, schema_editor):
    Warehouse = apps.get_model("operations", "Warehouse")
    SalesOrder = apps.get_model("operations", "SalesOrder")
    DeliveryOrder = apps.get_model("operations", "DeliveryOrder")
    PackagingUnit = apps.get_model("operations", "PackagingUnit")
    Location = apps.get_model("operations", "Location")
    Tenant = apps.get_model("tenants", "Tenant")

    for tenant in Tenant.objects.all():
        wh_fg = (
            Warehouse.objects.filter(tenant_id=tenant.pk, warehouse_type="FG", is_deleted=False)
            .order_by("code")
            .first()
        )
        if not wh_fg:
            wh_fg = (
                Warehouse.objects.filter(tenant_id=tenant.pk, is_deleted=False)
                .order_by("code")
                .first()
            )
        if not wh_fg:
            continue

        SalesOrder.objects.filter(tenant_id=tenant.pk, warehouse__isnull=True).update(
            warehouse_id=wh_fg.pk
        )
        DeliveryOrder.objects.filter(tenant_id=tenant.pk, warehouse__isnull=True).update(
            warehouse_id=wh_fg.pk
        )

        for unit in PackagingUnit.objects.filter(tenant_id=tenant.pk, warehouse__isnull=True):
            if unit.location_id:
                loc = Location.objects.filter(pk=unit.location_id).first()
                unit.warehouse_id = loc.warehouse_id if loc else wh_fg.pk
            else:
                unit.warehouse_id = wh_fg.pk
            unit.save(update_fields=["warehouse_id"])


class Migration(migrations.Migration):

    dependencies = [
        ("operations", "0006_alter_customer_unique_together_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="packagingunit",
            name="warehouse",
            field=models.ForeignKey(
                blank=True,
                help_text="Gudang FG — diisi saat receive inbound atau dari lokasi rak.",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="units_at_warehouse",
                to="operations.warehouse",
            ),
        ),
        migrations.AddField(
            model_name="salesorder",
            name="warehouse",
            field=models.ForeignKey(
                help_text="Gudang FG asal pengiriman.",
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="sales_orders",
                to="operations.warehouse",
            ),
        ),
        migrations.AddField(
            model_name="deliveryorder",
            name="warehouse",
            field=models.ForeignKey(
                help_text="Gudang FG asal pick/load — mengikuti SO.",
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="delivery_orders",
                to="operations.warehouse",
            ),
        ),
        migrations.RunPython(populate_warehouse_fields, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="salesorder",
            name="warehouse",
            field=models.ForeignKey(
                help_text="Gudang FG asal pengiriman.",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="sales_orders",
                to="operations.warehouse",
            ),
        ),
        migrations.AlterField(
            model_name="deliveryorder",
            name="warehouse",
            field=models.ForeignKey(
                help_text="Gudang FG asal pick/load — mengikuti SO.",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="delivery_orders",
                to="operations.warehouse",
            ),
        ),
        migrations.AddIndex(
            model_name="packagingunit",
            index=models.Index(fields=["tenant", "warehouse"], name="unit_tenant_wh_idx"),
        ),
    ]
