from django.db import migrations, models


def set_membership_owner_flags(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    TenantMembership = apps.get_model("tenants", "TenantMembership")

    for membership in TenantMembership.objects.select_related("user").all():
        is_owner = membership.user.role == "tenant_owner"
        if membership.is_owner != is_owner:
            membership.is_owner = is_owner
            membership.save(update_fields=["is_owner"])

    # Hapus akses owner silang antar pabrik berbeda (jika ada dari seed lama).
    owner = User.objects.filter(username="owner").first()
    owner2 = User.objects.filter(username="owner2").first()
    if owner and owner2 and owner.tenant_id and owner2.tenant_id:
        TenantMembership.objects.filter(user=owner, tenant_id=owner2.tenant_id).delete()
        TenantMembership.objects.filter(user=owner2, tenant_id=owner.tenant_id).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("tenants", "0004_tenant_rate_per_stem_override"),
    ]

    operations = [
        migrations.AddField(
            model_name="tenantmembership",
            name="is_owner",
            field=models.BooleanField(
                default=False,
                help_text="True jika user adalah owner cabang ini (bukan sekadar pekerja).",
            ),
        ),
        migrations.RunPython(set_membership_owner_flags, migrations.RunPython.noop),
    ]
