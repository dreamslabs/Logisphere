from django.urls import path

from . import views

urlpatterns = [
    path("edit/", views.profile_edit, name="profile_edit"),
    path("settings/", views.profile_settings, name="profile_settings"),
]
