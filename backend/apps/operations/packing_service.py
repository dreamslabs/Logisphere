"""Generate hierarki QR packing & kelola pita cukai."""

from django.db import transaction

from .models import (
    InboundFGDraft,
    PackagingUnit,
    ProductionBatch,
    RegulatoryLabel,
)
from .policy import tenant_uses_realistic_packing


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


def _create_legacy_chain(tenant, sku, batch, prefix, label=None):
    """Satu rantai bungkus → slop → bal (kompatibilitas data lama)."""
    seq = _next_unit_seq(tenant, "BAL")
    bungkus_seq = _next_unit_seq(tenant, "B")
    slop_seq = _next_unit_seq(tenant, "S")

    bungusz = PackagingUnit.objects.create(
        tenant=tenant,
        qr_code=f"{prefix}-B-{bungkus_seq:05d}",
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
    return bal


def _create_realistic_bal(tenant, sku, batch, prefix, label_qs, bungkus_per_slop, slop_per_bal):
    """Satu bal dengan banyak slop dan bungkus (bal → slop → bungkus)."""
    bal_seq = _next_unit_seq(tenant, "BAL")
    bal = PackagingUnit.objects.create(
        tenant=tenant,
        qr_code=f"{prefix}-BAL-{bal_seq:05d}",
        sku=sku,
        batch=batch,
        unit_level=PackagingUnit.Level.BAL,
        status=PackagingUnit.Status.PENDING_RECEIPT,
    )

    for _ in range(slop_per_bal):
        slop_seq = _next_unit_seq(tenant, "S")
        slop = PackagingUnit.objects.create(
            tenant=tenant,
            qr_code=f"{prefix}-S-{slop_seq:05d}",
            sku=sku,
            batch=batch,
            unit_level=PackagingUnit.Level.SLOP,
            parent=bal,
            status=PackagingUnit.Status.IN_PRODUCTION,
        )
        for _ in range(bungkus_per_slop):
            bungkus_seq = _next_unit_seq(tenant, "B")
            label = label_qs.pop(0) if label_qs else None
            if label:
                label.status = RegulatoryLabel.Status.APPLIED
                label.save(update_fields=["status"])
            PackagingUnit.objects.create(
                tenant=tenant,
                qr_code=f"{prefix}-B-{bungkus_seq:05d}",
                sku=sku,
                batch=batch,
                unit_level=PackagingUnit.Level.BUNGKUS,
                parent=slop,
                status=PackagingUnit.Status.IN_PRODUCTION,
                regulatory_label=label,
            )
    return bal


@transaction.atomic
def generate_packaging_hierarchy(tenant, batch, bal_count, apply_labels=False):
    """Buat hierarki QR untuk satu batch QC."""
    if bal_count <= 0:
        return False, "Jumlah bal harus lebih dari 0.", []

    sku = batch.sku
    prefix = tenant_qr_prefix(tenant)
    created_bals = []
    realistic = tenant_uses_realistic_packing(tenant)
    bungkus_per_slop = max(1, int(tenant.packing_bungkus_per_slop or 10))
    slop_per_bal = max(1, int(tenant.packing_slop_per_bal or 20))

    label_qs = None
    if apply_labels:
        labels_needed = bal_count
        if realistic:
            labels_needed = bal_count * slop_per_bal * bungkus_per_slop
        label_qs = list(
            RegulatoryLabel.objects.filter(
                tenant=tenant,
                status=RegulatoryLabel.Status.AVAILABLE,
            ).order_by("seri_label")[:labels_needed]
        )
        if len(label_qs) < labels_needed:
            return False, (
                f"Pita cukai tidak cukup. Butuh {labels_needed}, tersedia {len(label_qs)}."
            ), []

    for _ in range(bal_count):
        if realistic:
            bal = _create_realistic_bal(
                tenant,
                sku,
                batch,
                prefix,
                list(label_qs) if label_qs else None,
                bungkus_per_slop,
                slop_per_bal,
            )
            if label_qs:
                consumed = slop_per_bal * bungkus_per_slop
                label_qs = label_qs[consumed:]
        else:
            label = None
            if label_qs:
                label = label_qs.pop(0)
                label.status = RegulatoryLabel.Status.APPLIED
                label.save(update_fields=["status"])
            bal = _create_legacy_chain(tenant, sku, batch, prefix, label)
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
