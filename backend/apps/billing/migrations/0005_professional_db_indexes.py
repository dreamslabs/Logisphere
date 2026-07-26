from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("billing", "0004_billingnotification"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="tenantbillingledger",
            index=models.Index(fields=["tenant", "status"], name="ledger_tenant_status_idx"),
        ),
        migrations.AddIndex(
            model_name="tenantbillingledger",
            index=models.Index(fields=["-period_label"], name="ledger_period_idx"),
        ),
    ]
