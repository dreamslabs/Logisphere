from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("mes/qc/", views.mes_qc, name="mes_qc"),
    path("mes/packing/", views.mes_packing, name="mes_packing"),
    path("wms/inbound/", views.wms_inbound, name="wms_inbound"),
    path("wms/putaway/", views.wms_putaway, name="wms_putaway"),
    path("wms/inquiry/", views.wms_inquiry, name="wms_inquiry"),
    path("outbound/so/", views.outbound_so, name="outbound_so"),
    path("outbound/pick/", views.outbound_pick, name="outbound_pick"),
    path("outbound/load/", views.outbound_load, name="outbound_load"),
    path("outbound/ship/", views.outbound_ship, name="outbound_ship"),
    path("master/sku/", views.admin_sku, name="admin_sku"),
    path("master/customer/", views.admin_customer, name="admin_customer"),
    path("master/gudang/", views.admin_warehouse, name="admin_warehouse"),
    path("master/supplier/", views.admin_supplier, name="admin_supplier"),
    path("master/lokasi/", views.admin_lokasi, name="admin_lokasi"),
    path("portal/audit/", views.portal_audit, name="portal_audit"),
    path("help/", views.help_center, name="help_center"),
    path("help/chat-log/", views.help_chat_log, name="help_chat_log"),
]
