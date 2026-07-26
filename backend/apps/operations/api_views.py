"""API operasional untuk mobile / PDA."""

from django.utils import timezone

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.tenants.middleware import get_request_tenant
from apps.tenants.module_registry import tenant_feature_enabled

from .delivery_orders import confirm_ship_do, scan_load_line, scan_pick_line
from .inbound_service import receive_bal_unit
from .models import DeliveryOrder, Location, PackagingUnit, PutawayTask


class _TenantAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_tenant(self, request):
        tenant = get_request_tenant(request)
        if tenant is None and request.user.tenant_id:
            tenant = request.user.tenant
        return tenant


class ScanReceiveAPIView(_TenantAPIView):
    def post(self, request):
        tenant = self.get_tenant(request)
        if not tenant_feature_enabled(tenant, "inbound_fg"):
            return Response({"ok": False, "error": "feature_disabled"}, status=403)
        qr = (request.data.get("qr_code") or "").strip()
        if not qr:
            return Response({"ok": False, "error": "missing_qr"}, status=400)
        unit = PackagingUnit.objects.filter(
            tenant=tenant,
            qr_code=qr,
            unit_level=PackagingUnit.Level.BAL,
        ).first()
        if not unit:
            return Response({"ok": False, "error": "not_found"}, status=404)
        ok, err = receive_bal_unit(tenant, unit)
        if ok:
            return Response({"ok": True, "qr_code": qr, "status": unit.status})
        return Response({"ok": False, "error": err}, status=400)


class ScanPutawayAPIView(_TenantAPIView):
    def post(self, request):
        tenant = self.get_tenant(request)
        if not tenant_feature_enabled(tenant, "wms_putaway"):
            return Response({"ok": False, "error": "feature_disabled"}, status=403)
        qr = (request.data.get("qr_code") or "").strip()
        loc_code = (request.data.get("location_code") or "").strip()
        if not qr or not loc_code:
            return Response({"ok": False, "error": "missing_fields"}, status=400)
        unit = PackagingUnit.objects.filter(tenant=tenant, qr_code=qr).first()
        location = Location.objects.filter(tenant=tenant, code=loc_code).first()
        if not unit or not location:
            return Response({"ok": False, "error": "not_found"}, status=404)
        if unit.status not in (
            PackagingUnit.Status.RECEIVED,
            PackagingUnit.Status.AVAILABLE,
        ):
            return Response(
                {"ok": False, "error": f"invalid_status_{unit.status}"},
                status=400,
            )
        unit.status = PackagingUnit.Status.AVAILABLE
        unit.location = location
        unit.save(update_fields=["status", "location"])
        PutawayTask.objects.filter(tenant=tenant, unit=unit).update(
            status=PutawayTask.Status.DONE,
            completed_at=timezone.now(),
        )
        return Response({"ok": True, "qr_code": qr, "location": loc_code, "status": unit.status})


class ScanPickAPIView(_TenantAPIView):
    def post(self, request):
        tenant = self.get_tenant(request)
        if not tenant_feature_enabled(tenant, "outbound_pick"):
            return Response({"ok": False, "error": "feature_disabled"}, status=403)
        qr = (request.data.get("qr_code") or "").strip()
        do_id = request.data.get("do_id")
        if not qr or not do_id:
            return Response({"ok": False, "error": "missing_fields"}, status=400)
        do = DeliveryOrder.objects.filter(pk=do_id, tenant=tenant).first()
        if not do:
            return Response({"ok": False, "error": "do_not_found"}, status=404)
        ok, err = scan_pick_line(do, tenant, qr)
        if ok:
            return Response({"ok": True, "qr_code": qr, "do_status": do.status})
        return Response({"ok": False, "error": err}, status=400)


class ScanLoadAPIView(_TenantAPIView):
    def post(self, request):
        tenant = self.get_tenant(request)
        if not tenant_feature_enabled(tenant, "outbound_load"):
            return Response({"ok": False, "error": "feature_disabled"}, status=403)
        qr = (request.data.get("qr_code") or "").strip()
        do_id = request.data.get("do_id")
        if not qr or not do_id:
            return Response({"ok": False, "error": "missing_fields"}, status=400)
        do = DeliveryOrder.objects.filter(pk=do_id, tenant=tenant).first()
        if not do:
            return Response({"ok": False, "error": "do_not_found"}, status=404)
        ok, err = scan_load_line(do, tenant, qr)
        if ok:
            return Response({"ok": True, "qr_code": qr})
        return Response({"ok": False, "error": err}, status=400)


class ConfirmShipAPIView(_TenantAPIView):
    def post(self, request):
        tenant = self.get_tenant(request)
        if not tenant_feature_enabled(tenant, "outbound_ship"):
            return Response({"ok": False, "error": "feature_disabled"}, status=403)
        do_id = request.data.get("do_id")
        if not do_id:
            return Response({"ok": False, "error": "missing_do_id"}, status=400)
        do = DeliveryOrder.objects.filter(pk=do_id, tenant=tenant).first()
        if not do:
            return Response({"ok": False, "error": "do_not_found"}, status=404)
        if do.status != DeliveryOrder.Status.LOADING:
            return Response({"ok": False, "error": "do_not_loading"}, status=400)
        if do.lines.exclude(load_status="LOADED").exists():
            return Response({"ok": False, "error": "not_all_loaded"}, status=400)
        confirm_ship_do(do)
        return Response({"ok": True, "do_no": do.do_no, "status": do.status})
