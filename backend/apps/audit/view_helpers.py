"""Helper CRUD + audit untuk views operasional."""

from django.contrib import messages

from .permissions import require_crud
from .services import audit_create, audit_update, snapshot_model, soft_delete_with_audit


def save_create(request, resource, form, tenant=None, success_msg=None):
    require_crud(request.user, resource, "create")
    instance = form.save(commit=False)
    if tenant is not None and hasattr(instance, "tenant_id"):
        instance.tenant = tenant
    instance.save()
    audit_create(request, resource, instance, tenant=tenant)
    if success_msg:
        messages.success(request, success_msg)
    return instance


def save_update(request, resource, instance, form, success_msg=None, fields=None):
    require_crud(request.user, resource, "update")
    field_names = fields or list(form.fields.keys())
    before = snapshot_model(instance, field_names)
    form.save()
    instance.refresh_from_db()
    audit_update(request, resource, instance, before, fields=field_names)
    if success_msg:
        messages.success(request, success_msg)
    return instance


def archive_record(request, resource, instance, success_msg=None, blocked_msg=None):
    require_crud(request.user, resource, "delete")
    if getattr(instance, "is_deleted", False):
        if blocked_msg:
            messages.warning(request, blocked_msg or "Data sudah diarsipkan.")
        return False
    soft_delete_with_audit(request, resource, instance)
    if success_msg:
        messages.success(request, success_msg)
    return True
