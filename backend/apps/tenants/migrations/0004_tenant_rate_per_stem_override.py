from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tenants", "0003_tenantmembership"),
    ]

    operations = [
        migrations.AddField(
            model_name="tenant",
            name="rate_per_stem_override",
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text="Override tarif per batang untuk cabang ini. Kosongkan untuk pakai tarif platform.",
                max_digits=12,
                null=True,
            ),
        ),
    ]
