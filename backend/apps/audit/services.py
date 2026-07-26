import json
from decimal import Decimal
from datetime import date, datetime

from django.forms.models import model_to_dict

from apps.tenants.middleware import get_request_tenant

from .models import AuditLog


def _serialize(value):
    if value is None:
        return None
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if hasattr(value, "pk"):
        return value.pk
    return value


def snapshot_model(instance, fields=None):
    if fields:
        data = {}
        for name in fields:
            if hasattr(instance, name):
                data[name] = _serialize(getattr(instance, name))
        return data
    raw = model_to_dict(instance)
    return {k: _serialize(v) for k, v in raw.items()}


def diff_snapshots(before: dict, after: dict):
    changes = {}
    for key in set(before.keys()) | set(after.keys()):
        old = before.get(key)
        new = after.get(key)
        if old != new:
            changes[key] = {"old": old, "new": new}
    return changes


def write_audit_log(
    request,
    action: str,
    resource: str,
    instance,
    changes=None,
    tenant=None,
):
    tenant = tenant or getattr(instance, "tenant", None) or get_request_tenant(request)
    user = request.user if request.user.is_authenticated else None
    AuditLog.objects.create(
        tenant=tenant,
        user=user,
        action=action,
        resource=resource,
        object_id=str(instance.pk),
        object_repr=str(instance)[:255],
        changes=changes or {},
    )


def audit_create(request, resource: str, instance, tenant=None):
    write_audit_log(
        request,
        AuditLog.Action.CREATE,
        resource,
        instance,
        changes={"created": snapshot_model(instance)},
        tenant=tenant,
    )


def audit_update(request, resource: str, instance, before: dict, fields=None, tenant=None):
    after = snapshot_model(instance, fields)
    changes = diff_snapshots(before, after)
    if changes:
        write_audit_log(
            request,
            AuditLog.Action.UPDATE,
            resource,
            instance,
            changes=changes,
            tenant=tenant,
        )


def soft_delete_with_audit(request, resource: str, instance, tenant=None):
    before = snapshot_model(instance)
    instance.soft_delete(user=request.user if request.user.is_authenticated else None)
    write_audit_log(
        request,
        AuditLog.Action.SOFT_DELETE,
        resource,
        instance,
        changes={"soft_deleted": before},
        tenant=tenant,
    )
