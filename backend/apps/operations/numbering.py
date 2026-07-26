"""Penomoran dokumen otomatis per cabang."""

from django.utils import timezone


def tenant_doc_prefix(tenant) -> str:
    return tenant.slug.replace("-", "")


def next_document_no(tenant, model, field: str, tag: str, width: int = 4) -> str:
    prefix = tenant_doc_prefix(tenant)
    head = f"{prefix}-{tag}-"
    last = (
        model.objects.filter(tenant=tenant, **{f"{field}__startswith": head})
        .order_by(field)
        .last()
    )
    seq = 1
    if last:
        tail = str(getattr(last, field))
        if tail.startswith(head):
            try:
                seq = int(tail[len(head):]) + 1
            except ValueError:
                seq = model.objects.filter(tenant=tenant).count() + 1
    return f"{head}{seq:0{width}d}"


def default_shift() -> str:
    hour = timezone.localtime().hour
    if 6 <= hour < 14:
        return "A"
    return "B"


def slugify_branch_name(name: str) -> str:
    import re

    slug = name.strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug[:50] or "cabang"
