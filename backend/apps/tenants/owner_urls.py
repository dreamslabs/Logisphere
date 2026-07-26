from django.urls import path

from apps.accounts.worker_views import owner_worker_detail, owner_workers
from apps.billing.views import owner_billing, owner_notifications_read

from . import views

urlpatterns = [
    path("", views.owner_branches, name="owner_branches"),
    path("baru/", views.owner_branch_create, name="owner_branch_create"),
    path("<int:pk>/", views.owner_branch_detail, name="owner_branch_detail"),
    path("pekerja/", owner_workers, name="owner_workers"),
    path("pekerja/<int:pk>/", owner_worker_detail, name="owner_worker_detail"),
    path("delegasi/", views.owner_delegation, name="owner_delegation"),
    path("tagihan/", owner_billing, name="owner_billing"),
    path("notifikasi/baca/", owner_notifications_read, name="owner_notifications_read"),
]
