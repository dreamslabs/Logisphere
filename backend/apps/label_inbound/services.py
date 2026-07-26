"""Terima pita cukai resmi — status RECEIVED → AVAILABLE."""

from django.db import transaction
from django.utils import timezone

from apps.operations.models import RegulatoryLabel


@transaction.atomic
def post_label_inbound(tenant, document, seri_list, user):
    created = 0
    duplicates = 0
    for raw in seri_list:
        seri = raw.strip().upper()
        if not seri:
            continue
        if RegulatoryLabel.objects.filter(tenant=tenant, seri_label=seri).exists():
            duplicates += 1
            continue
        label = RegulatoryLabel.objects.create(
            tenant=tenant,
            seri_label=seri,
            status=RegulatoryLabel.Status.RECEIVED,
        )
        label.status = RegulatoryLabel.Status.AVAILABLE
        label.received_at = timezone.now()
        label.save(update_fields=["status", "received_at"])
        from .models import LabelInboundLine

        LabelInboundLine.objects.create(document=document, seri_label=seri, label=label)
        created += 1

    document.qty_labels = document.lines.count()
    document.status = document.Status.POSTED
    document.received_by = user
    document.save(update_fields=["qty_labels", "status", "received_by"])

    return created, duplicates


def next_document_no(tenant):
    prefix = tenant.slug.replace("-", "").upper()[:8]
    from .models import LabelInboundDocument

    last = LabelInboundDocument.objects.filter(tenant=tenant, document_no__startswith=f"LBL-{prefix}").order_by("-document_no").first()
    seq = 1
    if last:
        try:
            seq = int(last.document_no.rsplit("-", 1)[-1]) + 1
        except ValueError:
            pass
    return f"LBL-{prefix}-{seq:04d}"
