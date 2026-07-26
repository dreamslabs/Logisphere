from decimal import Decimal

from django import forms

from apps.operations.forms import QR_SCAN_INPUT_ATTRS


class ReceiveRMForm(forms.Form):
    po_id = forms.IntegerField(widget=forms.HiddenInput())
    po_line_id = forms.IntegerField(widget=forms.HiddenInput())
    lot_no = forms.CharField(
        max_length=32,
        label="Lot / batch RM",
        widget=forms.TextInput(attrs={**QR_SCAN_INPUT_ATTRS, "placeholder": "LOT-…"}),
    )
    qty_received = forms.DecimalField(
        max_digits=12,
        decimal_places=3,
        min_value=Decimal("0.001"),
        label="Qty diterima",
        widget=forms.NumberInput(attrs={"class": "input", "step": "0.001"}),
    )
    location_code = forms.CharField(
        max_length=32,
        required=False,
        label="Kode lokasi RM",
        widget=forms.TextInput(attrs={**QR_SCAN_INPUT_ATTRS, "data-qr-scan-location": "true", "placeholder": "RM-A01"}),
    )


class QuarantineReleaseForm(forms.Form):
    lot_id = forms.IntegerField(widget=forms.HiddenInput())
    note = forms.CharField(
        required=False,
        label="Catatan release",
        widget=forms.Textarea(attrs={"class": "input", "rows": 2}),
    )
