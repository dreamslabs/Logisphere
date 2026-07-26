"""Matriks CRUD per resource — Create / Read / Update / Soft delete."""

from django.core.exceptions import PermissionDenied

from apps.accounts.models import User

# Role grup (selaras dengan apps.operations.decorators)
ADMIN_ROLES = frozenset({"tenant_owner", "tenant_admin", "platform_admin"})
MES_QC_ROLES = frozenset({"qc_officer", *ADMIN_ROLES})
MES_PACK_ROLES = frozenset({"packing_operator", *ADMIN_ROLES})
MES_READ_ROLES = frozenset({"qc_officer", "packing_operator", *ADMIN_ROLES, "auditor"})
WMS_ROLES = frozenset({"warehouse", *ADMIN_ROLES})
OUTBOUND_ROLES = frozenset({"logistics", *ADMIN_ROLES})
AUDITOR_READ = frozenset({"auditor", "platform_admin"})
PROCUREMENT_WRITE = ADMIN_ROLES
OWNER_ONLY = frozenset({"tenant_owner", "platform_admin"})

# resource → action → roles yang diizinkan
CRUD_MATRIX = {
    "product_sku": {
        "create": ADMIN_ROLES,
        "read": frozenset({*ADMIN_ROLES, "qc_officer", "packing_operator", "warehouse", "logistics", "auditor"}),
        "update": ADMIN_ROLES,
        "delete": ADMIN_ROLES,
    },
    "customer": {
        "create": ADMIN_ROLES,
        "read": frozenset({*ADMIN_ROLES, "logistics", "auditor"}),
        "update": ADMIN_ROLES,
        "delete": ADMIN_ROLES,
    },
    "warehouse": {
        "create": ADMIN_ROLES,
        "read": frozenset({*ADMIN_ROLES, "warehouse", "auditor"}),
        "update": ADMIN_ROLES,
        "delete": ADMIN_ROLES,
    },
    "location": {
        "create": ADMIN_ROLES,
        "read": frozenset({*ADMIN_ROLES, "warehouse", "auditor"}),
        "update": ADMIN_ROLES,
        "delete": ADMIN_ROLES,
    },
    "supplier": {
        "create": ADMIN_ROLES,
        "read": frozenset({*ADMIN_ROLES, "auditor"}),
        "update": ADMIN_ROLES,
        "delete": ADMIN_ROLES,
    },
    "production_batch": {
        "create": MES_QC_ROLES,
        "read": MES_READ_ROLES,
        "update": MES_QC_ROLES,
        "delete": MES_QC_ROLES,
    },
    "regulatory_label": {
        "create": MES_PACK_ROLES,
        "read": MES_READ_ROLES,
        "update": MES_PACK_ROLES,
        "delete": MES_PACK_ROLES,
    },
    "sales_order": {
        "create": OUTBOUND_ROLES,
        "read": frozenset({*OUTBOUND_ROLES, "auditor"}),
        "update": OUTBOUND_ROLES,
        "delete": OUTBOUND_ROLES,
    },
    "delivery_order": {
        "create": OUTBOUND_ROLES,
        "read": frozenset({*OUTBOUND_ROLES, "auditor"}),
        "update": OUTBOUND_ROLES,
        "delete": OUTBOUND_ROLES,
    },
    "raw_material": {
        "create": PROCUREMENT_WRITE,
        "read": frozenset({*ADMIN_ROLES, "warehouse", "qc_officer", "packing_operator", "auditor"}),
        "update": PROCUREMENT_WRITE,
        "delete": ADMIN_ROLES,
    },
    "purchase_order": {
        "create": PROCUREMENT_WRITE,
        "read": frozenset({*ADMIN_ROLES, "warehouse", "auditor"}),
        "update": PROCUREMENT_WRITE,
        "delete": ADMIN_ROLES,
    },
    "material_request": {
        "create": frozenset({*ADMIN_ROLES, "tenant_owner"}),
        "read": frozenset({*ADMIN_ROLES, "tenant_owner", "auditor"}),
        "update": frozenset({*ADMIN_ROLES, "tenant_owner"}),
        "delete": ADMIN_ROLES,
    },
    "material_issue": {
        "create": MES_QC_ROLES,
        "read": frozenset({*MES_QC_ROLES, "auditor"}),
        "update": MES_QC_ROLES,
        "delete": ADMIN_ROLES,
    },
    "tenant_module": {
        "create": frozenset(),
        "read": ADMIN_ROLES,
        "update": ADMIN_ROLES,
        "delete": frozenset(),
    },
}


def user_can_crud(user, resource: str, action: str) -> bool:
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    policy = CRUD_MATRIX.get(resource, {})
    allowed = policy.get(action, frozenset())
    return user.role in allowed


def require_crud(user, resource: str, action: str):
    if not user_can_crud(user, resource, action):
        raise PermissionDenied(
            f"Role {user.get_role_display()} tidak boleh {action} pada {resource.replace('_', ' ')}."
        )


ACTION_LABELS = {
    "create": "membuat",
    "read": "membaca",
    "update": "mengubah",
    "delete": "mengarsipkan (soft delete)",
}
