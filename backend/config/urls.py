from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from apps.accounts.api import JWTLoginView, JWTRefreshView, MeAPIView
from apps.operations import views as op_views

urlpatterns = [
    path("health/", op_views.health_check, name="health"),
    path("admin/", admin.site.urls),
    path(
        "login/",
        auth_views.LoginView.as_view(template_name="registration/login.html"),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/", include("apps.accounts.urls")),
    path("api/auth/token/", JWTLoginView.as_view(), name="token_obtain_pair"),
    path("api/auth/token/refresh/", JWTRefreshView.as_view(), name="token_refresh"),
    path("api/auth/me/", MeAPIView.as_view(), name="api_me"),
    path("platform/", include("apps.tenants.urls")),
    path("cabang/", include("apps.tenants.owner_urls")),
    path("", include("apps.operations.urls")),
]

if "apps.procurement" in settings.INSTALLED_APPS:
    urlpatterns.append(path("supply/", include("apps.procurement.urls")))
if "apps.inbound_rm" in settings.INSTALLED_APPS:
    urlpatterns.append(path("supply/inbound-rm/", include("apps.inbound_rm.urls")))
if "apps.label_inbound" in settings.INSTALLED_APPS:
    urlpatterns.append(path("supply/pita/", include("apps.label_inbound.urls")))
if "apps.material_issue" in settings.INSTALLED_APPS:
    urlpatterns.append(path("supply/issue/", include("apps.material_issue.urls")))

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
