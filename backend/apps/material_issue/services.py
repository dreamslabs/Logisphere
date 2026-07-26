"""Post material issue — kurangi stok RM lot."""

from decimal import Decimal

from django.db import transaction

from apps.inbound_rm.models import RawMaterialLot

from .models import MaterialIssue


@transaction.atomic
def post_material_issue(issue):
    if issue.status == MaterialIssue.Status.POSTED:
        return False, "Issue sudah diposting."

    for line in issue.lines.select_related("lot"):
        lot = line.lot
        qty = Decimal(str(line.qty_issued))
        if lot.status != RawMaterialLot.Status.AVAILABLE:
            return False, f"Lot {lot.lot_no} tidak AVAILABLE."
        if lot.qty_available < qty:
            return False, f"Stok lot {lot.lot_no} tidak mencukupi."

        lot.qty_available -= qty
        lot.qty_on_hand -= qty
        if lot.qty_on_hand <= 0:
            lot.status = RawMaterialLot.Status.DEPLETED
        lot.save(update_fields=["qty_available", "qty_on_hand", "status"])

    issue.status = MaterialIssue.Status.POSTED
    issue.save(update_fields=["status"])
    return True, f"Issue {issue.issue_no} diposting."


def next_issue_no(tenant):
    prefix = tenant.slug.replace("-", "").upper()[:8]
    last = MaterialIssue.objects.filter(tenant=tenant, issue_no__startswith=f"ISS-{prefix}").order_by("-issue_no").first()
    seq = 1
    if last:
        try:
            seq = int(last.issue_no.rsplit("-", 1)[-1]) + 1
        except ValueError:
            pass
    return f"ISS-{prefix}-{seq:04d}"
