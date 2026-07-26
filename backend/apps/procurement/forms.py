from decimal import Decimal

from django import forms
from django.forms import inlineformset_factory

from apps.operations.form_widgets import AutocompleteSelect, input_attrs
from apps.operations.models import Supplier

from .models import MaterialRequest, MaterialRequestLine, PurchaseOrder, PurchaseOrderLine, RawMaterial


class RawMaterialForm(forms.ModelForm):
    class Meta:
        model = RawMaterial
        fields = ["code", "name", "unit", "is_active"]
        widgets = {
            "code": forms.TextInput(attrs=input_attrs({"placeholder": "RM-TOB-01"})),
            "name": forms.TextInput(attrs=input_attrs()),
            "unit": forms.Select(attrs={"class": "input"}),
        }


class PurchaseOrderForm(forms.ModelForm):
    class Meta:
        model = PurchaseOrder
        fields = ["po_no", "asn_no", "supplier", "expected_date", "notes", "status"]
        widgets = {
            "po_no": forms.TextInput(attrs=input_attrs()),
            "asn_no": forms.TextInput(attrs=input_attrs()),
            "supplier": AutocompleteSelect(ac_type="supplier"),
            "expected_date": forms.DateInput(attrs={"class": "input", "type": "date"}),
            "notes": forms.Textarea(attrs={"class": "input", "rows": 2}),
            "status": forms.Select(attrs={"class": "input"}),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            self.fields["supplier"].queryset = Supplier.objects.filter(tenant=tenant).order_by("name")
        if not self.instance.pk:
            self.fields["status"].initial = PurchaseOrder.Status.DRAFT
            self.fields["status"].widget = forms.HiddenInput()


class PurchaseOrderLineForm(forms.ModelForm):
    class Meta:
        model = PurchaseOrderLine
        fields = ["material", "qty_ordered"]
        widgets = {
            "material": AutocompleteSelect(ac_type="raw_material"),
            "qty_ordered": forms.NumberInput(attrs=input_attrs({"step": "0.001"})),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant:
            self.fields["material"].queryset = RawMaterial.objects.filter(tenant=tenant, is_active=True)


PurchaseOrderLineFormSet = inlineformset_factory(
    PurchaseOrder,
    PurchaseOrderLine,
    form=PurchaseOrderLineForm,
    extra=2,
    can_delete=True,
)


class MaterialRequestForm(forms.ModelForm):
    class Meta:
        model = MaterialRequest
        fields = ["request_no", "notes", "status"]
        widgets = {
            "request_no": forms.TextInput(attrs=input_attrs()),
            "notes": forms.Textarea(attrs={"class": "input", "rows": 2}),
            "status": forms.Select(attrs={"class": "input"}),
        }

    def __init__(self, *args, is_owner=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.fields["status"].initial = MaterialRequest.Status.DRAFT
            self.fields["status"].widget = forms.HiddenInput()
        elif is_owner:
            allowed = {MaterialRequest.Status.DRAFT, MaterialRequest.Status.SUBMITTED}
            self.fields["status"].choices = [
                c for c in MaterialRequest.Status.choices if c[0] in allowed
            ]


class MaterialRequestLineForm(forms.ModelForm):
    class Meta:
        model = MaterialRequestLine
        fields = ["material", "qty_requested"]
        widgets = {
            "material": AutocompleteSelect(ac_type="raw_material"),
            "qty_requested": forms.NumberInput(attrs=input_attrs({"step": "0.001"})),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant:
            self.fields["material"].queryset = RawMaterial.objects.filter(tenant=tenant, is_active=True)


MaterialRequestLineFormSet = inlineformset_factory(
    MaterialRequest,
    MaterialRequestLine,
    form=MaterialRequestLineForm,
    extra=2,
    can_delete=True,
)
