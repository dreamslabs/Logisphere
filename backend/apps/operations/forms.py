from datetime import date

from django import forms

from .form_widgets import AutocompleteSelect, AutocompleteTextInput, input_attrs
from .models import (
    Customer,
    DeliveryOrder,
    Location,
    ProductionBatch,
    ProductSKU,
    PutawayTask,
    RegulatoryLabel,
    SalesOrder,
    Supplier,
    Warehouse,
)
from .numbering import default_shift, next_document_no

QR_SCAN_INPUT_ATTRS = {
    "class": "input qr-scan-input",
    "autocomplete": "off",
    "spellcheck": "false",
    "data-qr-scan": "true",
}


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
            "reject_notes": forms.Textarea(attrs={"rows": 2, "class": "input"}),
            "batch_no": forms.TextInput(attrs=input_attrs({"data-auto-readonly-create": "true"})),
            "operator_code": forms.TextInput(attrs=input_attrs()),
            "shift": forms.Select(attrs={"class": "input"}),
            "gross_qty": forms.NumberInput(
                attrs=input_attrs({"min": 0, "data-qc-gross": "true"})
            ),
            "qc_pass": forms.NumberInput(
                attrs=input_attrs({"min": 0, "data-qc-pass": "true", "readonly": "readonly"})
            ),
            "qc_reject": forms.NumberInput(
                attrs=input_attrs({"min": 0, "data-qc-reject": "true", "value": "0"})
            ),
        }

    def __init__(self, *args, tenant=None, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            self.fields["sku"].queryset = ProductSKU.objects.filter(tenant=tenant, is_active=True)
            self.fields["sku"].widget = AutocompleteSelect(ac_type="sku")
        if not self.instance.pk:
            if tenant:
                self.fields["batch_no"].initial = next_document_no(
                    tenant, ProductionBatch, "batch_no", "PB"
                )
            if user and user.operator_code:
                self.fields["operator_code"].initial = user.operator_code
            self.fields["shift"].initial = default_shift()
            self.fields["qc_reject"].initial = 0
        self.fields["qc_pass"].help_text = "Dihitung otomatis: bruto − reject."

    def clean(self):
        cleaned = super().clean()
        gross = cleaned.get("gross_qty") or 0
        reject = cleaned.get("qc_reject") or 0
        if gross < reject:
            self.add_error("qc_reject", "Reject tidak boleh lebih besar dari bruto.")
        else:
            cleaned["qc_pass"] = max(gross - reject, 0)
        return cleaned


class ProductSKUForm(forms.ModelForm):
    class Meta:
        model = ProductSKU
        fields = ["code", "name", "stems_per_pack", "unit_cost", "is_active"]
        widgets = {
            "code": forms.TextInput(attrs=input_attrs({"placeholder": "SKT-16-01"})),
            "name": forms.TextInput(attrs=input_attrs()),
            "stems_per_pack": forms.NumberInput(attrs=input_attrs({"min": 1})),
            "unit_cost": forms.NumberInput(attrs=input_attrs({"min": 0, "step": "0.01"})),
            "is_active": forms.CheckboxInput(),
        }
        labels = {
            "code": "Kode SKU",
            "name": "Nama produk",
            "stems_per_pack": "Batang per bungkus",
            "unit_cost": "HPP per bal (Rp)",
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
        widgets = {
            "code": forms.TextInput(attrs=input_attrs()),
            "parent_code": AutocompleteTextInput(ac_type="location_parent"),
            "capacity_bal": forms.NumberInput(attrs=input_attrs({"min": 0})),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant:
            self.fields["warehouse"].queryset = tenant.warehouses.all()
            self.fields["warehouse"].widget.attrs["class"] = "input"
        self.fields["zone_type"].widget.attrs["class"] = "input"


class SalesOrderForm(forms.ModelForm):
    class Meta:
        model = SalesOrder
        fields = ["so_no", "warehouse", "customer", "sku", "qty_ordered", "requested_date", "status"]
        labels = {"warehouse": "Gudang asal (FG)"}
        widgets = {
            "so_no": forms.TextInput(attrs=input_attrs({"data-auto-readonly-create": "true"})),
            "qty_ordered": forms.NumberInput(attrs=input_attrs({"min": 1})),
            "status": forms.Select(attrs={"class": "input"}),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            self.fields["customer"].queryset = tenant.customers.all()
            self.fields["customer"].widget = AutocompleteSelect(ac_type="customer")
            self.fields["sku"].queryset = ProductSKU.objects.filter(tenant=tenant, is_active=True)
            self.fields["sku"].widget = AutocompleteSelect(ac_type="sku")
            from .models import Warehouse

            self.fields["warehouse"].queryset = Warehouse.objects.filter(
                tenant=tenant, warehouse_type="FG"
            )
            self.fields["warehouse"].widget.attrs["class"] = "input"
            self.fields["warehouse"].label = "Gudang asal (FG)"
            if not self.instance.pk:
                from .warehouse_utils import default_fg_warehouse

                default_wh = default_fg_warehouse(tenant)
                if default_wh and "warehouse" not in self.initial:
                    self.fields["warehouse"].initial = default_wh.pk
        self.fields["requested_date"].widget = forms.DateInput(
            attrs={"type": "date", "class": "input"}
        )
        if not self.instance.pk:
            if tenant:
                self.fields["so_no"].initial = next_document_no(
                    tenant, SalesOrder, "so_no", "SO"
                )
            self.fields["requested_date"].initial = date.today()
            self.fields["status"].initial = SalesOrder.Status.OPEN
            self.fields["status"].widget = forms.HiddenInput()
        else:
            self.fields["so_no"].widget.attrs["readonly"] = "readonly"

    def clean_so_no(self):
        return self.cleaned_data["so_no"].strip()

    def clean_warehouse(self):
        wh = self.cleaned_data.get("warehouse")
        if wh and wh.warehouse_type != "FG":
            raise forms.ValidationError("Gudang asal harus tipe FG (barang jadi).")
        return wh


class DeliveryOrderForm(forms.ModelForm):
    class Meta:
        model = DeliveryOrder
        fields = ["do_no", "sales_order", "qty", "vehicle", "status"]
        widgets = {
            "do_no": forms.TextInput(attrs=input_attrs({"data-auto-readonly-create": "true"})),
            "qty": forms.NumberInput(
                attrs=input_attrs({"min": 1, "data-do-qty": "true"})
            ),
            "vehicle": forms.TextInput(attrs=input_attrs({"placeholder": "B 1234 XYZ"})),
            "status": forms.Select(attrs={"class": "input"}),
        }
        labels = {
            "do_no": "Nomor DO",
            "sales_order": "Sales Order",
            "qty": "Qty bal",
            "vehicle": "Kendaraan",
            "status": "Status",
        }

    def __init__(self, *args, tenant=None, sales_order_id=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            so_qs = SalesOrder.objects.filter(tenant=tenant).select_related("customer", "sku")
            if self.instance.pk:
                self.fields["sales_order"].queryset = so_qs.filter(pk=self.instance.sales_order_id)
            else:
                self.fields["sales_order"].queryset = so_qs.filter(
                    status__in=[SalesOrder.Status.OPEN, SalesOrder.Status.PARTIAL],
                )
            self.fields["sales_order"].widget = AutocompleteSelect(ac_type="sales_order")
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
            if tenant:
                self.fields["do_no"].initial = next_document_no(
                    tenant, DeliveryOrder, "do_no", "DO"
                )
            self.fields["status"].initial = DeliveryOrder.Status.ALLOCATED
            self.fields["status"].choices = [
                (DeliveryOrder.Status.DRAFT, "Draft"),
                (DeliveryOrder.Status.ALLOCATED, "Allocated"),
                (DeliveryOrder.Status.PICKING, "Picking"),
            ]
            if sales_order_id:
                self.fields["sales_order"].initial = sales_order_id
                so = SalesOrder.objects.filter(pk=sales_order_id, tenant=tenant).first()
                if so:
                    remaining = max(so.qty_ordered - so.qty_shipped, 0)
                    if remaining:
                        self.fields["qty"].initial = remaining

    def clean_qty(self):
        qty = self.cleaned_data["qty"]
        if qty <= 0:
            raise forms.ValidationError("Qty harus lebih dari 0.")
        return qty


class InboundReceiveForm(forms.Form):
    qr_code = forms.CharField(
        max_length=64,
        label="QR Bal",
        widget=forms.TextInput(
            attrs={
                **QR_SCAN_INPUT_ATTRS,
                "placeholder": "Scan atau ketik QR bal…",
                "aria-label": "QR Bal",
            }
        ),
    )


class PutawayConfirmForm(forms.Form):
    qr_code = forms.CharField(
        max_length=64,
        label="QR barang",
        widget=forms.TextInput(
            attrs={
                **QR_SCAN_INPUT_ATTRS,
                "placeholder": "Scan QR bal…",
                "aria-label": "QR barang",
                "data-putaway-qr": "true",
            }
        ),
    )
    location_code = forms.CharField(
        max_length=32,
        label="Kode lokasi",
        widget=AutocompleteTextInput(
            ac_type="putaway_location",
            attrs={
                "placeholder": "Scan atau pilih lokasi…",
                "aria-label": "Kode lokasi",
                "data-qr-scan-location": "true",
                "data-putaway-location": "true",
            },
        ),
    )


class PutawayTaskForm(forms.ModelForm):
    class Meta:
        model = PutawayTask
        fields = ["status"]


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ["code", "name"]
        widgets = {
            "code": forms.TextInput(attrs=input_attrs({"placeholder": "CUST-001"})),
            "name": forms.TextInput(attrs=input_attrs()),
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
            "code": forms.TextInput(attrs=input_attrs({"placeholder": "FG-01"})),
            "name": forms.TextInput(attrs=input_attrs()),
        }
        labels = {
            "code": "Kode gudang",
            "name": "Nama gudang",
            "warehouse_type": "Tipe",
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        self.fields["warehouse_type"].widget.attrs["class"] = "input"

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
            "code": forms.TextInput(attrs=input_attrs({"placeholder": "SUP-001"})),
            "name": forms.TextInput(attrs=input_attrs()),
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
            "seri_label": forms.TextInput(attrs=input_attrs({"placeholder": "Seri-00001"})),
            "status": forms.Select(attrs={"class": "input"}),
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
    batch = forms.ModelChoiceField(
        queryset=ProductionBatch.objects.none(),
        label="Batch QC",
        widget=AutocompleteSelect(ac_type="batch"),
    )
    bal_count = forms.IntegerField(min_value=1, max_value=500, label="Jumlah bal", initial=1)
    apply_labels = forms.BooleanField(required=False, label="Pasang pita AVAILABLE otomatis")

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant:
            self.fields["batch"].queryset = ProductionBatch.objects.filter(
                tenant=tenant
            ).order_by("-created_at")
        self.fields["bal_count"].widget.attrs.update({"class": "input"})


class ApplyLabelForm(forms.Form):
    bungkus_qr = forms.CharField(
        max_length=64,
        label="QR bungkus",
        widget=AutocompleteTextInput(
            ac_type="bungkus_qr",
            attrs={**QR_SCAN_INPUT_ATTRS, "placeholder": "Scan atau cari QR bungkus…"},
        ),
    )
    label_seri = forms.CharField(
        max_length=32,
        label="Seri pita cukai",
        widget=AutocompleteTextInput(
            ac_type="label_available",
            attrs=input_attrs({"placeholder": "Pilih pita AVAILABLE…"}),
        ),
    )


class QrScanForm(forms.Form):
    qr_code = forms.CharField(
        max_length=64,
        label="Scan / ketik QR bal",
        widget=forms.TextInput(
            attrs={
                **QR_SCAN_INPUT_ATTRS,
                "placeholder": "Scan QR bal…",
                "aria-label": "QR bal",
            }
        ),
    )
