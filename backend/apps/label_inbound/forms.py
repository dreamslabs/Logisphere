from django import forms

from apps.operations.forms import QR_SCAN_INPUT_ATTRS


class LabelInboundForm(forms.Form):
    bea_cukai_ref = forms.CharField(
        max_length=64,
        label="No. dokumen Bea Cukai",
        widget=forms.TextInput(attrs={"class": "input"}),
    )
    seri_bulk = forms.CharField(
        label="Seri pita (scan / satu per baris)",
        widget=forms.Textarea(
            attrs={
                "class": "input",
                "rows": 6,
                "placeholder": "Scan atau paste seri label, satu per baris",
            }
        ),
        help_text="Scanner gun: scan berulang lalu Enter. Atau paste daftar seri.",
    )
    seri_scan = forms.CharField(
        required=False,
        label="Scan seri (tambah ke daftar)",
        widget=forms.TextInput(
            attrs={
                **QR_SCAN_INPUT_ATTRS,
                "placeholder": "Scan seri pita…",
                "data-qr-scan-ignore-focus": "true",
            }
        ),
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "input", "rows": 2}),
    )
