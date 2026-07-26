from django.urls import path

from . import autocomplete_views
from . import api_views
from . import feature_views
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("switch-warehouse/", views.switch_warehouse, name="switch_warehouse"),
    path("lookup/<str:kind>/", autocomplete_views.lookup, name="lookup"),
    path("mes/qc/", views.mes_qc, name="mes_qc"),
    path("mes/packing/", views.mes_packing, name="mes_packing"),
    path("wms/inbound/", views.wms_inbound, name="wms_inbound"),
    path("wms/putaway/", views.wms_putaway, name="wms_putaway"),
    path("wms/inquiry/", views.wms_inquiry, name="wms_inquiry"),
    path("wms/opname/", feature_views.wms_stock_opname, name="wms_stock_opname"),
    path("wms/quarantine/", feature_views.wms_quarantine, name="wms_quarantine"),
    path("wms/rm-inventory/", feature_views.wms_rm_inventory, name="wms_rm_inventory"),
    path("outbound/so/", views.outbound_so, name="outbound_so"),
    path("outbound/pick/", views.outbound_pick, name="outbound_pick"),
    path("outbound/load/", views.outbound_load, name="outbound_load"),
    path("outbound/ship/", views.outbound_ship, name="outbound_ship"),
    path("outbound/pod/", feature_views.outbound_pod, name="outbound_pod"),
    path("outbound/return/", feature_views.outbound_return, name="outbound_return"),
    path("outbound/wave/", feature_views.outbound_wave, name="outbound_wave"),
    path("finance/summary/", feature_views.finance_summary, name="finance_summary"),
    path("ops/notifications/", feature_views.ops_notifications, name="ops_notifications"),
    path(
        "ops/notifications/<int:pk>/read/",
        feature_views.ops_notification_mark_read,
        name="ops_notification_mark_read",
    ),
    path("api/scan/receive/", api_views.ScanReceiveAPIView.as_view(), name="api_scan_receive"),
    path("api/scan/putaway/", api_views.ScanPutawayAPIView.as_view(), name="api_scan_putaway"),
    path("api/scan/pick/", api_views.ScanPickAPIView.as_view(), name="api_scan_pick"),
    path("api/scan/load/", api_views.ScanLoadAPIView.as_view(), name="api_scan_load"),
    path("api/scan/ship/", api_views.ConfirmShipAPIView.as_view(), name="api_confirm_ship"),
    path("master/sku/", views.admin_sku, name="admin_sku"),
    path("master/customer/", views.admin_customer, name="admin_customer"),
    path("master/gudang/", views.admin_warehouse, name="admin_warehouse"),
    path("master/supplier/", views.admin_supplier, name="admin_supplier"),
    path("master/lokasi/", views.admin_lokasi, name="admin_lokasi"),
    path("master/modul/", views.admin_modul, name="admin_modul"),
    path("portal/audit/", views.portal_audit, name="portal_audit"),
    path("help/", views.help_center, name="help_center"),
    path("help/chat-log/", views.help_chat_log, name="help_chat_log"),
]
