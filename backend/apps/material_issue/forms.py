from decimal import Decimal

from django import forms
from django.forms import inlineformset_factory

from apps.inbound_rm.models import RawMaterialLot
from apps.operations.models import ProductionBatch

from .models import MaterialIssue, MaterialIssueLine


class MaterialIssueForm(forms.ModelForm):
    class Meta:
        model = MaterialIssue
        fields = ["issue_no", "batch", "notes"]
        widgets = {
            "issue_no": forms.TextInput(attrs={"class": "input"}),
            "batch": forms.Select(attrs={"class": "input"}),
            "notes": forms.Textarea(attrs={"class": "input", "rows": 2}),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant:
            self.fields["batch"].queryset = ProductionBatch.objects.filter(tenant=tenant).order_by("-created_at")


class MaterialIssueLineForm(forms.ModelForm):
    class Meta:
        model = MaterialIssueLine
        fields = ["lot", "qty_issued"]
        widgets = {
            "lot": forms.Select(attrs={"class": "input"}),
            "qty_issued": forms.NumberInput(attrs={"class": "input", "step": "0.001"}),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant:
            self.fields["lot"].queryset = RawMaterialLot.objects.filter(
                tenant=tenant,
                status=RawMaterialLot.Status.AVAILABLE,
            ).select_related("material")


MaterialIssueLineFormSet = inlineformset_factory(
    MaterialIssue,
    MaterialIssueLine,
    form=MaterialIssueLineForm,
    extra=2,
    can_delete=True,
)
