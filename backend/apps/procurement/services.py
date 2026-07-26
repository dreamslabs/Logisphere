"""Konversi permintaan bahan → PO."""

from django.db import transaction

from .models import MaterialRequest, PurchaseOrder, PurchaseOrderLine


@transaction.atomic
def create_po_from_request(request_obj, supplier, user, po_no):
    if request_obj.status not in {
        MaterialRequest.Status.APPROVED,
        MaterialRequest.Status.SUBMITTED,
    }:
        return None, "Permintaan harus disetujui atau diajukan."

    po = PurchaseOrder.objects.create(
        tenant=request_obj.tenant,
        po_no=po_no,
        supplier=supplier,
        status=PurchaseOrder.Status.APPROVED,
        notes=f"Dari permintaan {request_obj.request_no}",
        created_by=user,
    )
    for line in request_obj.lines.select_related("material"):
        PurchaseOrderLine.objects.create(
            purchase_order=po,
            material=line.material,
            qty_ordered=line.qty_requested,
        )
    request_obj.status = MaterialRequest.Status.PO_CREATED
    request_obj.purchase_order = po
    request_obj.save(update_fields=["status", "purchase_order", "updated_at"])
    return po, None


def next_po_no(tenant):
    prefix = tenant.slug.replace("-", "").upper()[:8]
    last = PurchaseOrder.objects.filter(tenant=tenant, po_no__startswith=f"PO-{prefix}").order_by("-po_no").first()
    seq = 1
    if last:
        try:
            seq = int(last.po_no.rsplit("-", 1)[-1]) + 1
        except ValueError:
            pass
    return f"PO-{prefix}-{seq:04d}"


def next_request_no(tenant):
    prefix = tenant.slug.replace("-", "").upper()[:8]
    last = MaterialRequest.objects.filter(tenant=tenant, request_no__startswith=f"REQ-{prefix}").order_by("-request_no").first()
    seq = 1
    if last:
        try:
            seq = int(last.request_no.rsplit("-", 1)[-1]) + 1
        except ValueError:
            pass
    return f"REQ-{prefix}-{seq:04d}"
