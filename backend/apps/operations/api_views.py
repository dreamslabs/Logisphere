"""API operasional untuk mobile / PDA."""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.tenants.middleware import get_request_tenant
from apps.tenants.module_registry import tenant_feature_enabled

from .delivery_orders import scan_load_line, scan_pick_line
from .inbound_service import receive_bal_unit
from .models import DeliveryOrder, PackagingUnit


class _TenantAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_tenant(self, request):
        tenant = get_request_tenant(request)
        if tenant is None and request.user.tenant_id:
            tenant = request.user.tenant
        return tenant


class ScanReceiveAPIView(_TenantAPIView):
    def post(self, request):
        if not tenant_feature_enabled(self.get_tenant(request), "inbound_fg"):
            return Response({"ok": False, "error": "feature_disabled"}, status=403)
        tenant = self.get_tenant(request)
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


class ScanPickAPIView(_TenantAPIView):
    def post(self, request):
        if not tenant_feature_enabled(self.get_tenant(request), "outbound_pick"):
            return Response({"ok": False, "error": "feature_disabled"}, status=403)
        tenant = self.get_tenant(request)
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
        if not tenant_feature_enabled(self.get_tenant(request), "outbound_load"):
            return Response({"ok": False, "error": "feature_disabled"}, status=403)
        tenant = self.get_tenant(request)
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
