from django import forms
from django.contrib.auth import get_user_model

from apps.accounts.models import User
from apps.tenants.models import Tenant, TenantMembership

UserModel = get_user_model()

WORKER_ROLE_CHOICES = [
    (User.Role.TENANT_ADMIN, "Tenant Admin"),
    (User.Role.QC_OFFICER, "QC Officer"),
    (User.Role.PACKING_OPERATOR, "Packing Operator"),
    (User.Role.WAREHOUSE, "Warehouse"),
    (User.Role.LOGISTICS, "Logistics"),
    (User.Role.AUDITOR, "Auditor"),
]


class WorkerCreateForm(forms.Form):
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "input"}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={"class": "input"}))
    password = forms.CharField(
        min_length=10,
        widget=forms.PasswordInput(attrs={"class": "input"}),
        help_text="Minimal 10 karakter.",
    )
    role = forms.ChoiceField(choices=WORKER_ROLE_CHOICES, widget=forms.Select(attrs={"class": "input"}))
    branches = forms.ModelMultipleChoiceField(
        label="Cabang penempatan",
        queryset=Tenant.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        help_text="Pekerja hanya bisa akses cabang yang dipilih — tidak bocor ke owner lain.",
    )
    operator_code = forms.CharField(
        max_length=32,
        required=False,
        widget=forms.TextInput(attrs={"class": "input"}),
    )

    def __init__(self, *args, owner_branches=None, **kwargs):
        super().__init__(*args, **kwargs)
        if owner_branches is not None:
            self.fields["branches"].queryset = owner_branches

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if UserModel.objects.filter(username=username).exists():
            raise forms.ValidationError("Username sudah dipakai.")
        return username

    def save(self):
        branches = list(self.cleaned_data["branches"])
        if not branches:
            raise forms.ValidationError("Pilih minimal satu cabang.")

        user = UserModel.objects.create_user(
            username=self.cleaned_data["username"],
            email=self.cleaned_data["email"],
            password=self.cleaned_data["password"],
            role=self.cleaned_data["role"],
            tenant=branches[0],
            operator_code=self.cleaned_data.get("operator_code", ""),
        )
        for i, branch in enumerate(branches):
            TenantMembership.objects.create(user=user, tenant=branch, is_primary=(i == 0))
        return user


class WorkerBranchForm(forms.Form):
    branches = forms.ModelMultipleChoiceField(
        label="Cabang penempatan",
        queryset=Tenant.objects.none(),
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, worker=None, owner_branches=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.worker = worker
        if owner_branches is not None:
            self.fields["branches"].queryset = owner_branches
        if worker:
            self.fields["branches"].initial = worker.tenant_memberships.filter(
                tenant__in=owner_branches
            ).values_list("tenant_id", flat=True)

    def save(self):
        branches = list(self.cleaned_data["branches"])
        if not branches:
            raise forms.ValidationError("Pilih minimal satu cabang.")

        allowed_ids = set(self.fields["branches"].queryset.values_list("pk", flat=True))
        self.worker.tenant_memberships.filter(tenant_id__in=allowed_ids).delete()
        for i, branch in enumerate(branches):
            TenantMembership.objects.update_or_create(
                user=self.worker,
                tenant=branch,
                defaults={"is_primary": i == 0},
            )
        self.worker.tenant = branches[0]
        self.worker.save(update_fields=["tenant"])
        return self.worker
