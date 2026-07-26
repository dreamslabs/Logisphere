from django.contrib import admin

from .models import MaterialRequest, PurchaseOrder, RawMaterial

admin.site.register(RawMaterial)
admin.site.register(PurchaseOrder)
admin.site.register(MaterialRequest)
