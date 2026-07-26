from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("tenants", "0006_professional_db_indexes"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="tenant",
            name="delegate_supply_to_admin",
            field=models.BooleanField(
                default=False,
                help_text="Tenant admin cabang ini boleh mengelola supplier dan data bahan baku.",
            ),
        ),
        migrations.AddField(
            model_name="tenant",
            name="owner_supply_enabled",
            field=models.BooleanField(
                default=False,
                help_text="Cabang menerima bahan baku dari owner (owner bertindak sebagai supplier).",
            ),
        ),
        migrations.CreateModel(
            name="OwnerSupplyProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "acts_as_supplier",
                    models.BooleanField(
                        default=False,
                        help_text="Owner memasok bahan baku ke cabang (selain sebagai pemilik bisnis).",
                    ),
                ),
                (
                    "supply_name",
                    models.CharField(
                        default="Supply Owner",
                        help_text="Nama tampilan sebagai supplier di cabang.",
                        max_length=120,
                    ),
                ),
                (
                    "supply_code",
                    models.CharField(
                        default="OWNER-SUPPLY",
                        help_text="Kode supplier di master cabang.",
                        max_length=32,
                    ),
                ),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "owner",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="supply_profile",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
        ),
    ]
