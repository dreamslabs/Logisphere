from django import forms

from .models import InboundFGDraft, Location, ProductionBatch, ProductSKU, PutawayTask, SalesOrder


class ProductionBatchForm(forms.ModelForm):
    class Meta:
        model = ProductionBatch
        fields = [
            "batch_no",
            "sku",
            "operator_code",
            "shift",
            "gross_qty",
            "qc_pass",
            "qc_reject",
            "reject_notes",
        ]
        widgets = {
            "reject_notes": forms.Textarea(attrs={"rows": 2}),
            "batch_no": forms.TextInput(attrs={"class": "input"}),
            "operator_code": forms.TextInput(attrs={"class": "input"}),
            "shift": forms.Select(attrs={"class": "input"}),
            "gross_qty": forms.NumberInput(attrs={"class": "input"}),
            "qc_pass": forms.NumberInput(attrs={"class": "input"}),
            "qc_reject": forms.NumberInput(attrs={"class": "input"}),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant:
            self.fields["sku"].queryset = ProductSKU.objects.filter(tenant=tenant, is_active=True)


class ProductSKUForm(forms.ModelForm):
    class Meta:
        model = ProductSKU
        fields = ["code", "name", "stems_per_pack", "is_active"]
        widgets = {
            "code": forms.TextInput(attrs={"class": "input", "placeholder": "SKT-16-01"}),
            "name": forms.TextInput(attrs={"class": "input"}),
            "stems_per_pack": forms.NumberInput(attrs={"class": "input", "min": 1}),
            "is_active": forms.CheckboxInput(),
        }
        labels = {
            "code": "Kode SKU",
            "name": "Nama produk",
            "stems_per_pack": "Batang per bungkus",
            "is_active": "Aktif",
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant

    def clean_code(self):
        code = self.cleaned_data["code"].strip().upper()
        qs = ProductSKU.objects.filter(tenant=self.tenant, code__iexact=code)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Kode SKU sudah digunakan di pabrik ini.")
        return code


class LocationForm(forms.ModelForm):
    class Meta:
        model = Location
        fields = ["warehouse", "code", "zone_type", "parent_code", "capacity_bal"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant:
            self.fields["warehouse"].queryset = tenant.warehouses.all()


class SalesOrderForm(forms.ModelForm):
    class Meta:
        model = SalesOrder
        fields = ["so_no", "customer", "sku", "qty_ordered", "requested_date", "status"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant:
            self.fields["customer"].queryset = tenant.customers.all()
            self.fields["sku"].queryset = ProductSKU.objects.filter(tenant=tenant, is_active=True)
        self.fields["requested_date"].widget = forms.DateInput(attrs={"type": "date"})


class InboundReceiveForm(forms.Form):
    qr_code = forms.CharField(max_length=64, label="QR Bal")


class PutawayConfirmForm(forms.Form):
    qr_code = forms.CharField(max_length=64, label="QR barang")
    location_code = forms.CharField(max_length=32, label="Kode lokasi")


class PutawayTaskForm(forms.ModelForm):
    class Meta:
        model = PutawayTask
        fields = ["status"]
