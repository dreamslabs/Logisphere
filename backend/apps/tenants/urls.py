from django.urls import path

from apps.billing.views import platform_billing

from . import views

urlpatterns = [
    path("", views.platform_dashboard, name="platform_dashboard"),
    path("pabrik/", views.platform_tenant_list, name="platform_tenant_list"),
    path("tenants/new/", views.platform_tenant_create, name="platform_tenant_create"),
    path("tenants/<int:pk>/", views.platform_tenant_detail, name="platform_tenant_detail"),
    path("switch-tenant/", views.switch_tenant, name="switch_tenant"),
    path("billing/", platform_billing, name="platform_billing"),
]
