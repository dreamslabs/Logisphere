from django import forms


class AutocompleteSelect(forms.Select):
    """Select dengan filter teks — di-enhance oleh field-forms.js."""

    def __init__(self, ac_type=None, attrs=None, choices=()):
        self.ac_type = ac_type
        base = {"class": "ac-select"}
        if attrs:
            base.update(attrs)
        if ac_type:
            base["data-ac"] = ac_type
        super().__init__(attrs=base, choices=choices)


class AutocompleteTextInput(forms.TextInput):
    def __init__(self, ac_type=None, attrs=None):
        base = {"class": "input ac-input", "autocomplete": "off", "spellcheck": "false"}
        if attrs:
            base.update(attrs)
        if ac_type:
            base["data-ac"] = ac_type
        super().__init__(attrs=base)


def input_attrs(extra=None):
    attrs = {"class": "input"}
    if extra:
        attrs.update(extra)
    return attrs
