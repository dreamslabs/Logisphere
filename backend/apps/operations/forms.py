from django import forms

from .models import (
    Customer,
    DeliveryOrder,
    InboundFGDraft,
    Location,
    ProductionBatch,
    ProductSKU,
    PutawayTask,
    RegulatoryLabel,
    SalesOrder,
    Supplier,
    Warehouse,
)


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


class DeliveryOrderForm(forms.ModelForm):
    class Meta:
        model = DeliveryOrder
        fields = ["do_no", "sales_order", "qty", "vehicle", "status"]
        widgets = {
            "do_no": forms.TextInput(attrs={"class": "input", "placeholder": "DO-2026-0001"}),
            "qty": forms.NumberInput(attrs={"class": "input", "min": 1}),
            "vehicle": forms.TextInput(attrs={"class": "input", "placeholder": "B 1234 XYZ"}),
        }
        labels = {
            "do_no": "Nomor DO",
            "sales_order": "Sales Order",
            "qty": "Qty bal",
            "vehicle": "Kendaraan",
            "status": "Status",
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant:
            so_qs = SalesOrder.objects.filter(tenant=tenant).select_related("customer", "sku")
            if self.instance.pk:
                self.fields["sales_order"].queryset = so_qs.filter(pk=self.instance.sales_order_id)
            else:
                self.fields["sales_order"].queryset = so_qs.filter(
                    status__in=[SalesOrder.Status.OPEN, SalesOrder.Status.PARTIAL],
                )
        if self.instance.pk:
            self.fields["sales_order"].widget = forms.HiddenInput()
            self.fields["qty"].widget = forms.HiddenInput()
            if self.instance.status == DeliveryOrder.Status.SHIPPED:
                for field in self.fields.values():
                    field.disabled = True
            else:
                self.fields["status"].choices = [
                    (DeliveryOrder.Status.DRAFT, "Draft"),
                    (DeliveryOrder.Status.ALLOCATED, "Allocated"),
                    (DeliveryOrder.Status.PICKING, "Picking"),
                    (DeliveryOrder.Status.LOADING, "Loading"),
                ]
        else:
            self.fields["status"].initial = DeliveryOrder.Status.ALLOCATED
            self.fields["status"].choices = [
                (DeliveryOrder.Status.DRAFT, "Draft"),
                (DeliveryOrder.Status.ALLOCATED, "Allocated"),
                (DeliveryOrder.Status.PICKING, "Picking"),
            ]

    def clean_qty(self):
        qty = self.cleaned_data["qty"]
        if qty <= 0:
            raise forms.ValidationError("Qty harus lebih dari 0.")
        return qty


class InboundReceiveForm(forms.Form):
    qr_code = forms.CharField(max_length=64, label="QR Bal")


class PutawayConfirmForm(forms.Form):
    qr_code = forms.CharField(max_length=64, label="QR barang")
    location_code = forms.CharField(max_length=32, label="Kode lokasi")


class PutawayTaskForm(forms.ModelForm):
    class Meta:
        model = PutawayTask
        fields = ["status"]


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ["code", "name"]
        widgets = {
            "code": forms.TextInput(attrs={"class": "input", "placeholder": "CUST-001"}),
            "name": forms.TextInput(attrs={"class": "input"}),
        }
        labels = {"code": "Kode customer", "name": "Nama customer"}

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant

    def clean_code(self):
        code = self.cleaned_data["code"].strip().upper()
        qs = Customer.objects.filter(tenant=self.tenant, code__iexact=code)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Kode customer sudah digunakan.")
        return code


class WarehouseForm(forms.ModelForm):
    class Meta:
        model = Warehouse
        fields = ["code", "name", "warehouse_type"]
        widgets = {
            "code": forms.TextInput(attrs={"class": "input", "placeholder": "FG-01"}),
            "name": forms.TextInput(attrs={"class": "input"}),
        }
        labels = {
            "code": "Kode gudang",
            "name": "Nama gudang",
            "warehouse_type": "Tipe",
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant

    def clean_code(self):
        code = self.cleaned_data["code"].strip().upper()
        qs = Warehouse.objects.filter(tenant=self.tenant, code__iexact=code)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Kode gudang sudah digunakan.")
        return code


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ["code", "name"]
        widgets = {
            "code": forms.TextInput(attrs={"class": "input", "placeholder": "SUP-001"}),
            "name": forms.TextInput(attrs={"class": "input"}),
        }
        labels = {"code": "Kode supplier", "name": "Nama supplier"}

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if self.instance.pk and self.instance.source_type == Supplier.SourceType.OWNER:
            for field in self.fields.values():
                field.disabled = True

    def clean_code(self):
        code = self.cleaned_data["code"].strip().upper()
        qs = Supplier.objects.filter(tenant=self.tenant, code__iexact=code)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Kode supplier sudah digunakan.")
        return code


class RegulatoryLabelForm(forms.ModelForm):
    class Meta:
        model = RegulatoryLabel
        fields = ["seri_label", "status"]
        widgets = {
            "seri_label": forms.TextInput(attrs={"class": "input", "placeholder": "Seri-00001"}),
        }
        labels = {"seri_label": "Seri pita cukai", "status": "Status"}

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if not self.instance.pk:
            self.fields["status"].initial = RegulatoryLabel.Status.AVAILABLE

    def clean_seri_label(self):
        seri = self.cleaned_data["seri_label"].strip()
        qs = RegulatoryLabel.objects.filter(tenant=self.tenant, seri_label__iexact=seri)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Seri label sudah terdaftar.")
        return seri


class PackingGenerateForm(forms.Form):
    batch = forms.ModelChoiceField(queryset=ProductionBatch.objects.none(), label="Batch QC")
    bal_count = forms.IntegerField(min_value=1, max_value=500, label="Jumlah bal", initial=1)
    apply_labels = forms.BooleanField(required=False, label="Pasang pita AVAILABLE otomatis")

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant:
            self.fields["batch"].queryset = ProductionBatch.objects.filter(tenant=tenant).order_by("-created_at")


class ApplyLabelForm(forms.Form):
    bungkus_qr = forms.CharField(max_length=64, label="QR bungkus")
    label_seri = forms.CharField(max_length=32, label="Seri pita cukai")


class QrScanForm(forms.Form):
    qr_code = forms.CharField(max_length=64, label="Scan / ketik QR bal")
