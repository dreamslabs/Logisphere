from django.urls import path

from . import views

urlpatterns = [
    path("", views.grn_list, name="inbound_rm_list"),
    path("karantina/", views.quarantine_list, name="inbound_rm_quarantine"),
]
