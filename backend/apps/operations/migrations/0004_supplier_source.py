from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("operations", "0003_professional_db_indexes"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="supplier",
            name="owner_user",
            field=models.ForeignKey(
                blank=True,
                help_text="Owner yang memasok bahan baku jika source_type=OWNER.",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="owned_supplier_records",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="supplier",
            name="source_type",
            field=models.CharField(
                choices=[("OWNER", "Owner / pemasok internal"), ("EXTERNAL", "Supplier eksternal")],
                default="EXTERNAL",
                max_length=16,
            ),
        ),
    ]
