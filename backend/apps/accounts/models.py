from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        PLATFORM_ADMIN = "platform_admin", "Platform Super Admin"
        TENANT_OWNER = "tenant_owner", "Owner Pabrik"
        TENANT_ADMIN = "tenant_admin", "Tenant Admin"
        QC_OFFICER = "qc_officer", "QC Officer"
        PACKING_OPERATOR = "packing_operator", "Packing Operator"
        WAREHOUSE = "warehouse", "Warehouse Operator"
        LOGISTICS = "logistics", "Logistics / Shipping"
        AUDITOR = "auditor", "Compliance Auditor"

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=32, choices=Role.choices, default=Role.WAREHOUSE)
    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )
    operator_code = models.CharField(max_length=32, blank=True)
    profile_photo = models.ImageField(upload_to="profiles/", blank=True, null=True)

    REQUIRED_FIELDS = ["email"]

    def __str__(self):
        return self.username

    @property
    def initials(self):
        first = (self.first_name or "").strip()
        last = (self.last_name or "").strip()
        if first and last:
            return f"{first[0]}{last[0]}".upper()
        if first:
            return first[:2].upper()
        return self.username[:2].upper()

    @property
    def role_label(self):
        return self.get_role_display()

    def is_platform_admin(self):
        return self.is_superuser or self.role == self.Role.PLATFORM_ADMIN

    def is_auditor(self):
        return self.role == self.Role.AUDITOR

    def can_access_finance(self):
        return self.role in {self.Role.TENANT_OWNER, self.Role.TENANT_ADMIN, self.Role.PLATFORM_ADMIN}
