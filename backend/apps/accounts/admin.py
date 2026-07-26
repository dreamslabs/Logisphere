from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "email", "role", "tenant", "is_active", "is_staff")
    list_filter = ("role", "tenant", "is_staff", "is_superuser")
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("Logisphere", {"fields": ("role", "tenant", "operator_code")}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ("Logisphere", {"fields": ("role", "tenant", "operator_code", "email")}),
    )
