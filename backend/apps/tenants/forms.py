from django import forms
from django.contrib.auth import get_user_model
from django.forms import ModelForm

from .models import OwnerSupplyProfile, Tenant, TenantMembership

User = get_user_model()


class TenantModuleForm(ModelForm):
    class Meta:
        model = Tenant
        fields = ["module_inbound_enabled"]
        labels = {
            "module_inbound_enabled": "Aktifkan modul Inbound FG",
        }
        help_texts = {
            "module_inbound_enabled": "Matikan jika pabrik tidak memerlukan proses receive barang jadi dari produksi ke gudang.",
        }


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
            "name": forms.TextInput(attrs={"class": "input"}),
            "slug": forms.TextInput(attrs={"class": "input"}),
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
        fields = ["name", "slug", "industry_profile", "is_active", "module_inbound_enabled"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "input"}),
            "slug": forms.TextInput(attrs={"class": "input"}),
            "industry_profile": forms.TextInput(attrs={"class": "input"}),
        }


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
            "slug": "Identitas unik cabang, contoh: cabang-surabaya (huruf kecil, tanpa spasi).",
            "industry_profile": "Contoh: SKT, FMCG, garmen.",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "input", "placeholder": "PT Mitra Kretek Cabang Surabaya"}),
            "slug": forms.TextInput(attrs={"class": "input", "placeholder": "cabang-surabaya"}),
            "industry_profile": forms.TextInput(attrs={"class": "input"}),
        }

    def clean_slug(self):
        slug = self.cleaned_data["slug"].strip().lower()
        if Tenant.objects.filter(slug=slug).exists():
            raise forms.ValidationError("Kode slug sudah dipakai. Gunakan kode lain.")
        return slug


class OwnerBranchEditForm(ModelForm):
    class Meta:
        model = Tenant
        fields = ["name", "slug", "industry_profile", "module_inbound_enabled"]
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
