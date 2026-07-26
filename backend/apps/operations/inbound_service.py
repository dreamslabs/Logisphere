"""Inbound receive, draft, dan putaway task."""

from django.db import transaction
from django.utils import timezone

from .models import InboundFGDraft, Location, PackagingUnit, PutawayTask


@transaction.atomic
def receive_bal_unit(tenant, unit, warehouse=None):
    if unit.unit_level != PackagingUnit.Level.BAL:
        return False, "QR harus level BAL."
    if unit.status != PackagingUnit.Status.PENDING_RECEIPT:
        return False, "Bal tidak dalam status PENDING_RECEIPT."
    if warehouse is None:
        from .warehouse_utils import default_fg_warehouse

        warehouse = default_fg_warehouse(tenant)
    if warehouse is None:
        return False, "Tidak ada gudang FG untuk cabang ini."

    unit.status = PackagingUnit.Status.RECEIVED
    unit.warehouse = warehouse
    unit.save(update_fields=["status", "warehouse"])

    if unit.batch_id:
        drafts = InboundFGDraft.objects.filter(tenant=tenant, batch=unit.batch)
        for draft in drafts:
            draft.received_bal += 1
            if draft.received_bal >= draft.expected_bal:
                draft.status = InboundFGDraft.Status.COMPLETE
            elif draft.received_bal > 0:
                draft.status = InboundFGDraft.Status.PARTIAL
            draft.save(update_fields=["received_bal", "status"])

    suggested = (
        Location.objects.filter(
            tenant=tenant,
            warehouse=warehouse,
            zone_type=Location.ZoneType.FG,
        ).order_by("code").first()
    )
    if suggested and not PutawayTask.objects.filter(tenant=tenant, unit=unit).exists():
        PutawayTask.objects.create(
            tenant=tenant,
            unit=unit,
            suggested_location=suggested,
            status=PutawayTask.Status.QUEUED,
        )

    return True, None
