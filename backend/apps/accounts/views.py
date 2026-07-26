from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render

from .forms import ProfileForm, ProfilePhotoForm


@login_required
def profile_edit(request):
    profile_form = ProfileForm(instance=request.user)
    photo_form = ProfilePhotoForm(instance=request.user)

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "remove_photo":
            if request.user.profile_photo:
                request.user.profile_photo.delete(save=False)
                request.user.profile_photo = None
                request.user.save(update_fields=["profile_photo"])
            messages.success(request, "Foto profil dihapus.")
            return redirect("profile_edit")
        if action == "photo":
            photo_form = ProfilePhotoForm(request.POST, request.FILES, instance=request.user)
            if photo_form.is_valid():
                photo_form.save()
                messages.success(request, "Foto profil berhasil diperbarui.")
                return redirect("profile_edit")
            messages.error(request, "Gagal mengunggah foto. Pastikan format gambar valid.")
        elif action == "profile":
            profile_form = ProfileForm(request.POST, instance=request.user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Profil berhasil diperbarui.")
                return redirect("profile_edit")
            messages.error(request, "Periksa kembali data profil Anda.")

    return render(
        request,
        "accounts/profile_edit.html",
        {
            "profile_form": profile_form,
            "photo_form": photo_form,
        },
    )


@login_required
def profile_settings(request):
    form = PasswordChangeForm(user=request.user)

    if request.method == "POST":
        form = PasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Password berhasil diubah.")
            return redirect("profile_settings")
        messages.error(request, "Gagal mengubah password. Periksa kembali input Anda.")

    return render(request, "accounts/profile_settings.html", {"form": form})
