import django.db.models.deletion
from django.db import migrations, models


def create_memberships_from_users(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    TenantMembership = apps.get_model("tenants", "TenantMembership")

    for user in User.objects.exclude(tenant_id=None):
        TenantMembership.objects.get_or_create(
            user_id=user.id,
            tenant_id=user.tenant_id,
            defaults={"is_primary": True},
        )


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_user_profile_photo"),
        ("tenants", "0002_tenant_module_inbound_enabled"),
    ]

    operations = [
        migrations.CreateModel(
            name="TenantMembership",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("is_primary", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "tenant",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="memberships",
                        to="tenants.tenant",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="tenant_memberships",
                        to="accounts.user",
                    ),
                ),
            ],
            options={
                "ordering": ["-is_primary", "tenant__name"],
                "unique_together": {("user", "tenant")},
            },
        ),
        migrations.RunPython(create_memberships_from_users, migrations.RunPython.noop),
    ]
