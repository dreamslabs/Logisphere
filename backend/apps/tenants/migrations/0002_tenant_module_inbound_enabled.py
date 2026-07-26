from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tenants", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="tenant",
            name="module_inbound_enabled",
            field=models.BooleanField(
                default=True,
                help_text="Nonaktifkan jika tenant tidak memakai proses receive FG dari produksi.",
            ),
        ),
    ]
