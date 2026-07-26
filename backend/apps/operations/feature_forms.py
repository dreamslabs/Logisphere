"""Form fitur POD, retur, opname, karantina."""

from django import forms

from .form_widgets import input_attrs
from .models import DeliveryOrder, ProofOfDelivery, ReturnOrder

QR_SCAN = {
    "class": "input qr-scan-input",
    "autocomplete": "off",
    "spellcheck": "false",
    "data-qr-scan": "true",
}


class ProofOfDeliveryForm(forms.ModelForm):
    class Meta:
        model = ProofOfDelivery
        fields = ["delivery_order", "received_at", "receiver_name", "notes", "status"]
        widgets = {
            "delivery_order": forms.Select(attrs={"class": "input"}),
            "received_at": forms.DateTimeInput(
                attrs={"class": "input", "type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
            "receiver_name": forms.TextInput(attrs=input_attrs({"placeholder": "Nama penerima"})),
            "notes": forms.Textarea(attrs={"class": "input", "rows": 2}),
            "status": forms.Select(attrs={"class": "input"}),
        }

    def __init__(self, tenant, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["delivery_order"].queryset = DeliveryOrder.objects.filter(
            tenant=tenant,
            status=DeliveryOrder.Status.SHIPPED,
        ).exclude(pod__isnull=False).order_by("-shipped_at")


class ReturnOrderForm(forms.ModelForm):
    class Meta:
        model = ReturnOrder
        fields = ["delivery_order", "reason"]
        widgets = {
            "delivery_order": forms.Select(attrs={"class": "input"}),
            "reason": forms.TextInput(attrs=input_attrs({"placeholder": "Alasan retur"})),
        }

    def __init__(self, tenant, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["delivery_order"].queryset = DeliveryOrder.objects.filter(
            tenant=tenant,
            status=DeliveryOrder.Status.SHIPPED,
        ).order_by("-shipped_at")


class ReturnScanForm(forms.Form):
    qr_code = forms.CharField(
        label="Scan QR bal",
        widget=forms.TextInput(attrs={**QR_SCAN, "placeholder": "Scan bal retur"}),
    )
    condition = forms.ChoiceField(
        label="Kondisi",
        choices=[("GOOD", "Baik"), ("DAMAGED", "Rusak")],
        widget=forms.Select(attrs={"class": "input"}),
    )


class StockOpnameForm(forms.Form):
    ADJUSTMENT_CHOICES = [
        ("count", "Catatan saja (tidak ubah status)"),
        ("missing", "Hilang / tidak ditemukan → karantina"),
        ("found_ok", "Ditemukan → AVAILABLE"),
        ("hold", "Hold karantina"),
    ]

    qr_code = forms.CharField(
        label="Scan unit",
        widget=forms.TextInput(attrs={**QR_SCAN, "placeholder": "Scan QR bal"}),
    )
    adjustment_type = forms.ChoiceField(
        label="Tindakan",
        choices=ADJUSTMENT_CHOICES,
        widget=forms.Select(attrs={"class": "input"}),
    )
    reason = forms.CharField(
        label="Alasan",
        max_length=120,
        widget=forms.TextInput(attrs=input_attrs({"placeholder": "Opname / koreksi"})),
    )
    notes = forms.CharField(
        label="Catatan",
        required=False,
        widget=forms.Textarea(attrs={"class": "input", "rows": 2}),
    )


class WavePickScanForm(forms.Form):
    do_id = forms.IntegerField(widget=forms.HiddenInput())
    qr_code = forms.CharField(
        label="Scan pick wave",
        widget=forms.TextInput(attrs={**QR_SCAN, "placeholder": "Scan QR bal"}),
    )


class QuarantineForm(forms.Form):
    qr_code = forms.CharField(
        label="Scan QR",
        widget=forms.TextInput(attrs={**QR_SCAN, "placeholder": "Scan unit"}),
    )
    reason = forms.CharField(
        label="Alasan karantina",
        max_length=200,
        widget=forms.TextInput(attrs=input_attrs({"placeholder": "QC reject / hold"})),
    )


class QuarantineReleaseForm(forms.Form):
    qr_code = forms.CharField(
        label="Scan QR release",
        widget=forms.TextInput(attrs={**QR_SCAN, "placeholder": "Scan unit karantina"}),
    )
