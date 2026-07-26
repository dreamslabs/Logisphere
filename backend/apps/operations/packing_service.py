"""Generate hierarki QR packing & kelola pita cukai."""

from django.db import transaction

from .models import (
    InboundFGDraft,
    PackagingUnit,
    ProductionBatch,
    RegulatoryLabel,
)


def tenant_qr_prefix(tenant):
    return tenant.slug.replace("-", "")


def _next_unit_seq(tenant, level_tag):
    prefix = tenant_qr_prefix(tenant)
    pattern = f"{prefix}-{level_tag}-"
    last = (
        PackagingUnit.objects.filter(tenant=tenant, qr_code__startswith=pattern)
        .order_by("-qr_code")
        .first()
    )
    if last:
        try:
            return int(last.qr_code.rsplit("-", 1)[-1]) + 1
        except ValueError:
            pass
    return 1


@transaction.atomic
def record_inbound_expectation(tenant, batch, bal_count):
    prefix = tenant_qr_prefix(tenant)
    draft_no = f"{prefix}-INB-{batch.pk:05d}"
    draft = InboundFGDraft.objects.filter(tenant=tenant, batch=batch).first()
    if draft:
        draft.expected_bal += bal_count
        if draft.status == InboundFGDraft.Status.COMPLETE:
            draft.status = InboundFGDraft.Status.PARTIAL
        draft.save(update_fields=["expected_bal", "status"])
        return draft

    return InboundFGDraft.objects.create(
        tenant=tenant,
        draft_no=draft_no,
        batch=batch,
        expected_bal=bal_count,
        received_bal=0,
        status=InboundFGDraft.Status.OPEN,
    )


@transaction.atomic
def generate_packaging_hierarchy(tenant, batch, bal_count, apply_labels=False):
    """Buat bungkus → slop → bal untuk satu batch QC."""
    if bal_count <= 0:
        return False, "Jumlah bal harus lebih dari 0.", []

    sku = batch.sku
    prefix = tenant_qr_prefix(tenant)
    created_bals = []
    label_qs = None
    if apply_labels:
        label_qs = list(
            RegulatoryLabel.objects.filter(
                tenant=tenant,
                status=RegulatoryLabel.Status.AVAILABLE,
            ).order_by("seri_label")[:bal_count]
        )

    for _ in range(bal_count):
        seq = _next_unit_seq(tenant, "BAL")
        bungkus_seq = _next_unit_seq(tenant, "B")
        slop_seq = _next_unit_seq(tenant, "S")

        label = None
        if label_qs:
            label = label_qs.pop(0)
            label.status = RegulatoryLabel.Status.APPLIED
            label.save(update_fields=["status"])

        bungusz = PackagingUnit.objects.create(
            tenant=tenant,
            qr_code=f"{prefix}-B-{bungusz_seq:05d}",
            sku=sku,
            batch=batch,
            unit_level=PackagingUnit.Level.BUNGKUS,
            status=PackagingUnit.Status.IN_PRODUCTION,
            regulatory_label=label,
        )
        slop = PackagingUnit.objects.create(
            tenant=tenant,
            qr_code=f"{prefix}-S-{slop_seq:05d}",
            sku=sku,
            batch=batch,
            unit_level=PackagingUnit.Level.SLOP,
            parent=bungusz,
            status=PackagingUnit.Status.IN_PRODUCTION,
        )
        bal = PackagingUnit.objects.create(
            tenant=tenant,
            qr_code=f"{prefix}-BAL-{seq:05d}",
            sku=sku,
            batch=batch,
            unit_level=PackagingUnit.Level.BAL,
            parent=slop,
            status=PackagingUnit.Status.PENDING_RECEIPT,
        )
        created_bals.append(bal)

    record_inbound_expectation(tenant, batch, bal_count)
    return True, None, created_bals


@transaction.atomic
def apply_label_to_bungkus(tenant, bungkus_qr, label_seri):
    unit = PackagingUnit.objects.filter(
        tenant=tenant,
        qr_code=bungkus_qr,
        unit_level=PackagingUnit.Level.BUNGKUS,
    ).first()
    if not unit:
        return False, "QR bungkus tidak ditemukan."

    label = RegulatoryLabel.objects.filter(tenant=tenant, seri_label=label_seri).first()
    if not label:
        return False, "Seri pita cukai tidak ditemukan."
    if label.status not in (
        RegulatoryLabel.Status.AVAILABLE,
        RegulatoryLabel.Status.ISSUED,
        RegulatoryLabel.Status.RECEIVED,
    ):
        return False, f"Pita {label_seri} tidak bisa dipasang (status {label.get_status_display()})."

    if unit.regulatory_label_id:
        return False, "Bungkus sudah memiliki pita cukai."

    label.status = RegulatoryLabel.Status.APPLIED
    label.save(update_fields=["status"])
    unit.regulatory_label = label
    unit.save(update_fields=["regulatory_label"])
    return True, None
