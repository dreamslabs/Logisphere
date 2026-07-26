from django import forms
from django.contrib.auth import get_user_model
from django.forms import ModelForm

from .models import OwnerSupplyProfile, Tenant, TenantMembership
from .module_registry import (
    FEATURE_GROUPS,
    group_module_field_enabled,
    set_feature_enabled,
    set_group_enabled,
    tenant_feature_enabled,
)

User = get_user_model()

TENANT_MODULE_LABELS = {
    "module_inbound_enabled": "Inbound FG (produksi → gudang)",
    "module_procurement_enabled": "Procurement (PO / permintaan bahan)",
    "module_inbound_rm_enabled": "Inbound RM (GRN bahan baku)",
    "module_label_inbound_enabled": "Inbound pita cukai (Bea Cukai)",
    "module_material_issue_enabled": "Material issue ke produksi",
}
TENANT_MODULE_HELP = {
    "module_inbound_enabled": "Matikan jika tidak memerlukan receive barang jadi.",
    "module_procurement_enabled": "PO, ASN, permintaan bahan dari owner.",
    "module_inbound_rm_enabled": "Terima bahan baku + variance/karantina.",
    "module_label_inbound_enabled": "Terima label regulasi resmi.",
    "module_material_issue_enabled": "Kurangi stok RM ke batch QC.",
}
TENANT_MODULE_FIELDS = list(TENANT_MODULE_LABELS.keys())


def _toggle_checkbox(label, help_text="", initial=True):
    return forms.BooleanField(
        required=False,
        initial=initial,
        label=label,
        help_text=help_text,
        widget=forms.CheckboxInput(attrs={"class": "toggle-input"}),
    )


GROUP_ICONS = {
    "mes": "✓",
    "wms": "⇢",
    "policy": "⚙",
    "outbound": "≡",
    "finance": "Rp",
    "owner_tools": "🏢",
    "procurement": "⊞",
    "inbound_rm": "↓",
    "label_inbound": "▣",
    "material_issue": "⇢",
}


class TenantFeatureForm(forms.Form):
    """Form toggle modul (grup) dan sub-fitur per cabang."""

    def __init__(self, tenant, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        self.module_groups = []

        for group in FEATURE_GROUPS:
            group_field_name = f"grp_{group['key']}"
            group_initial = group_module_field_enabled(tenant, group)
            self.fields[group_field_name] = _toggle_checkbox(
                group["label"],
                group.get("help", ""),
                initial=group_initial,
            )

            feature_fields = []
            for feat in group["features"]:
                field_name = f"feat_{feat['key']}"
                self.fields[field_name] = _toggle_checkbox(
                    feat["label"],
                    feat.get("help", ""),
                    initial=tenant_feature_enabled(tenant, feat["key"]),
                )
                feature_fields.append(self[field_name])

            self.module_groups.append(
                {
                    "key": group["key"],
                    "icon": GROUP_ICONS.get(group["key"], "•"),
                    "label": group["label"],
                    "help": group.get("help", ""),
                    "group_field": self[group_field_name],
                    "feature_fields": feature_fields,
                }
            )

    def save(self, tenant):
        for group in FEATURE_GROUPS:
            group_field_name = f"grp_{group['key']}"
            if group_field_name in self.cleaned_data:
                set_group_enabled(tenant, group, self.cleaned_data[group_field_name])

            for feat in group["features"]:
                field_name = f"feat_{feat['key']}"
                if field_name in self.cleaned_data:
                    set_feature_enabled(tenant, feat["key"], self.cleaned_data[field_name])

        tenant.save()
        return tenant


class TenantPolicyForm(ModelForm):
    """Kebijakan FIFO, putaway, dan rasio packing realistis."""

    class Meta:
        model = Tenant
        fields = [
            "fifo_policy",
            "putaway_required",
            "packing_bungkus_per_slop",
            "packing_slop_per_bal",
            "variance_tolerance_pct",
            "fg_warehouse_scope_separated",
        ]
        labels = {
            "fifo_policy": "Kebijakan FIFO tenant",
            "putaway_required": "Putaway wajib sebelum outbound",
            "packing_bungkus_per_slop": "Bungkus per slop (packing realistis)",
            "packing_slop_per_bal": "Slop per bal (packing realistis)",
            "variance_tolerance_pct": "Toleransi variance inbound (%)",
            "fg_warehouse_scope_separated": "Pisahkan gudang FG dari cabang",
        }
        help_texts = {
            "fifo_policy": "Aktifkan jika ingin FIFO — enforcement juga butuh toggle di modul.",
            "putaway_required": "Wajib lokasi rak — enforcement juga butuh toggle di modul.",
            "fg_warehouse_scope_separated": (
                "Nonaktif (default): cabang aktif otomatis memakai gudang FG utama. "
                "Aktif: tampilkan dropdown gudang terpisah di header."
            ),
        }
        widgets = {
            "packing_bungkus_per_slop": forms.NumberInput(attrs={"class": "input", "min": 1}),
            "packing_slop_per_bal": forms.NumberInput(attrs={"class": "input", "min": 1}),
            "variance_tolerance_pct": forms.NumberInput(attrs={"class": "input", "step": "0.01"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("fifo_policy", "putaway_required", "fg_warehouse_scope_separated"):
            if name in self.fields:
                self.fields[name].widget.attrs.setdefault("class", "toggle-input")


# Alias kompatibilitas — TenantFeatureForm menggantikan TenantModuleForm ModelForm


def _style_module_toggle_fields(form):
    for name in TENANT_MODULE_FIELDS:
        if name in form.fields:
            form.fields[name].label = TENANT_MODULE_LABELS[name]
            form.fields[name].help_text = TENANT_MODULE_HELP[name]
            form.fields[name].widget.attrs.setdefault("class", "toggle-input")


class TenantModuleForm(ModelForm):
    """Legacy — gunakan TenantFeatureForm untuk toggle lengkap."""

    class Meta:
        model = Tenant
        fields = TENANT_MODULE_FIELDS
        labels = TENANT_MODULE_LABELS
        help_texts = TENANT_MODULE_HELP

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style_module_toggle_fields(self)


class TenantCreateForm(ModelForm):
    owner_username = forms.CharField(
        label="Username owner",
        max_length=150,
        required=False,
        help_text="Opsional. Buat akun owner baru untuk pabrik ini.",
    )
    owner_email = forms.EmailField(label="Email owner", required=False)

    class Meta:
        model = Tenant
        fields = ["name", "slug", "industry_profile", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "input", "data-slug-source": "true"}),
            "slug": forms.TextInput(attrs={"class": "input", "data-slug-target": "true"}),
            "industry_profile": forms.TextInput(attrs={"class": "input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["owner_username"].widget.attrs["class"] = "input"
        self.fields["owner_email"].widget.attrs["class"] = "input"

    def clean(self):
        cleaned = super().clean()
        username = (cleaned.get("owner_username") or "").strip()
        email = (cleaned.get("owner_email") or "").strip()
        if username and not email:
            self.add_error("owner_email", "Email wajib diisi jika membuat owner baru.")
        if email and not username:
            self.add_error("owner_username", "Username wajib diisi jika membuat owner baru.")
        if username and User.objects.filter(username=username).exists():
            self.add_error("owner_username", "Username sudah dipakai.")
        return cleaned


class TenantEditForm(ModelForm):
    class Meta:
        model = Tenant
        fields = [
            "name",
            "slug",
            "industry_profile",
            "is_active",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "input"}),
            "slug": forms.TextInput(attrs={"class": "input"}),
            "industry_profile": forms.TextInput(attrs={"class": "input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["is_active"].widget.attrs.setdefault("class", "toggle-input")


class BranchCreateForm(ModelForm):
    class Meta:
        model = Tenant
        fields = ["name", "slug", "industry_profile"]
        labels = {
            "name": "Nama cabang / pabrik",
            "slug": "Kode cabang",
            "industry_profile": "Profil industri",
        }
        help_texts = {
            "slug": "Otomatis dari nama; bisa diedit. Contoh: cabang-surabaya",
            "industry_profile": "Contoh: SKT, FMCG, garmen.",
        }
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "input",
                    "placeholder": "PT Mitra Kretek Cabang Surabaya",
                    "data-slug-source": "true",
                }
            ),
            "slug": forms.TextInput(
                attrs={
                    "class": "input",
                    "placeholder": "cabang-surabaya",
                    "data-slug-target": "true",
                }
            ),
            "industry_profile": forms.TextInput(attrs={"class": "input"}),
        }

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        if owner and owner.tenant_id:
            self.fields["industry_profile"].initial = owner.tenant.industry_profile

    def clean_slug(self):
        slug = self.cleaned_data["slug"].strip().lower()
        if Tenant.objects.filter(slug=slug).exists():
            raise forms.ValidationError("Kode slug sudah dipakai. Gunakan kode lain.")
        return slug


class OwnerBranchEditForm(ModelForm):
    class Meta:
        model = Tenant
        fields = [
            "name",
            "slug",
            "industry_profile",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "input"}),
            "slug": forms.TextInput(attrs={"class": "input"}),
            "industry_profile": forms.TextInput(attrs={"class": "input"}),
        }

    def clean_slug(self):
        slug = self.cleaned_data["slug"].strip().lower()
        qs = Tenant.objects.filter(slug=slug)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Kode slug sudah dipakai.")
        return slug


class AssignOwnerForm(forms.Form):
    username = forms.CharField(
        label="Username owner",
        max_length=150,
        widget=forms.TextInput(attrs={"class": "input"}),
    )
    email = forms.EmailField(
        label="Email",
        required=False,
        widget=forms.EmailInput(attrs={"class": "input"}),
        help_text="Wajib jika membuat akun owner baru.",
    )

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if not username:
            raise forms.ValidationError("Username wajib diisi.")
        return username

    def clean(self):
        cleaned = super().clean()
        username = cleaned.get("username")
        email = (cleaned.get("email") or "").strip()
        if not username:
            return cleaned

        existing = User.objects.filter(username=username).first()
        if existing is None and not email:
            self.add_error("email", "Email wajib untuk akun owner baru.")
        if existing and self.tenant and TenantMembership.objects.filter(user=existing, tenant=self.tenant).exists():
            self.add_error("username", "User sudah terdaftar di pabrik ini.")
        return cleaned


def create_owner_membership(tenant, username, email, password="Logisphere123!"):
    user = User.objects.filter(username=username).first()
    if user is None:
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=User.Role.TENANT_OWNER,
            tenant=tenant,
        )
    else:
        if user.role not in {User.Role.TENANT_OWNER, User.Role.TENANT_ADMIN, User.Role.PLATFORM_ADMIN}:
            user.role = User.Role.TENANT_OWNER
        if user.tenant_id is None:
            user.tenant = tenant
        user.save()

    membership, created = TenantMembership.objects.get_or_create(
        user=user,
        tenant=tenant,
        defaults={"is_owner": True},
    )
    if not membership.is_owner:
        membership.is_owner = True
        membership.save(update_fields=["is_owner"])
    if created and not user.tenant_memberships.filter(is_primary=True).exclude(pk=membership.pk).exists():
        membership.is_primary = True
        membership.save()
        if user.tenant_id is None:
            user.tenant = tenant
            user.save(update_fields=["tenant"])
    return user


def attach_owner_to_branch(user, tenant, make_active=False):
    membership, _ = TenantMembership.objects.get_or_create(
        user=user,
        tenant=tenant,
        defaults={"is_owner": True},
    )
    if not membership.is_owner:
        membership.is_owner = True
        membership.save(update_fields=["is_owner"])
    if user.role != User.Role.TENANT_OWNER:
        user.role = User.Role.TENANT_OWNER
        user.save(update_fields=["role"])
    if user.tenant_id is None:
        user.tenant = tenant
        user.save(update_fields=["tenant"])
    elif not user.tenant_memberships.filter(is_primary=True).exists():
        membership.is_primary = True
        membership.save()
    return membership


class OwnerSupplyProfileForm(ModelForm):
    class Meta:
        model = OwnerSupplyProfile
        fields = ["acts_as_supplier", "supply_name", "supply_code"]
        labels = {
            "acts_as_supplier": "Owner memasok bahan baku ke cabang",
            "supply_name": "Nama supplier (tampilan di cabang)",
            "supply_code": "Kode supplier di master cabang",
        }
        help_texts = {
            "acts_as_supplier": "Aktifkan jika Anda (owner) yang menyediakan bahan baku ke cabang, bukan supplier eksternal.",
            "supply_code": "Contoh: OWNER-SUPPLY — otomatis dibuat di cabang yang diaktifkan.",
        }
        widgets = {
            "supply_name": forms.TextInput(attrs={"class": "input"}),
            "supply_code": forms.TextInput(attrs={"class": "input"}),
        }
