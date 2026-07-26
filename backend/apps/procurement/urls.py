from django.urls import path

from . import views

urlpatterns = [
    path("bahan/", views.raw_material_list, name="procurement_material_list"),
    path("po/", views.po_list, name="procurement_po_list"),
    path("po/baru/", views.po_create, name="procurement_po_create"),
    path("po/<int:pk>/", views.po_edit, name="procurement_po_edit"),
    path("permintaan/", views.request_list, name="procurement_request_list"),
    path("permintaan/baru/", views.request_create, name="procurement_request_create"),
    path("permintaan/<int:pk>/aksi/", views.request_approve, name="procurement_request_approve"),
]
