from django.urls import path

from . import views

urlpatterns = [
    path("", views.issue_list, name="material_issue_list"),
    path("baru/", views.issue_create, name="material_issue_create"),
    path("<int:pk>/post/", views.issue_post, name="material_issue_post"),
]
