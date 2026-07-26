from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ("tenants", "0005_tenantmembership_is_owner"),
    ]

    operations = [
        migrations.AddField(
            model_name="tenant",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AddIndex(
            model_name="tenant",
            index=models.Index(fields=["is_active"], name="tenant_is_active_idx"),
        ),
        migrations.AddIndex(
            model_name="tenant",
            index=models.Index(fields=["slug"], name="tenant_slug_idx"),
        ),
        migrations.AddIndex(
            model_name="tenantmembership",
            index=models.Index(fields=["user", "is_owner"], name="membership_user_owner_idx"),
        ),
        migrations.AddIndex(
            model_name="tenantmembership",
            index=models.Index(fields=["tenant", "is_owner"], name="membership_tenant_owner_idx"),
        ),
    ]
