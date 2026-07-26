from django import forms

from .models import User


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "operator_code"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "input"}),
            "last_name": forms.TextInput(attrs={"class": "input"}),
            "email": forms.EmailInput(attrs={"class": "input"}),
            "operator_code": forms.TextInput(attrs={"class": "input"}),
        }


class ProfilePhotoForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["profile_photo"]
        widgets = {
            "profile_photo": forms.FileInput(attrs={"class": "input", "accept": "image/*"}),
        }
