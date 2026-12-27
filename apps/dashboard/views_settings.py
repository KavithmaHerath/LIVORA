from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.core.paginator import Paginator
from django.shortcuts import redirect, render

from .decorators import admin_required
from .forms_settings import (
    StoreSettingsForm,
    AdminProfileForm,
    AdminPasswordForm,
)
from .models import StoreSettings, ActivityLog


@admin_required
def settings_home(request):
    settings_obj = StoreSettings.get_settings()

    if request.method == "POST":
        form = StoreSettingsForm(request.POST, instance=settings_obj)

        if form.is_valid():
            saved = form.save(commit=False)
            saved.updated_by = request.user
            saved.save()

            ActivityLog.objects.create(
                actor=request.user,
                action="Store settings updated",
                details="Updated store, shipping, tax, payment or notification settings.",
            )

            messages.success(request, "System settings saved successfully.")
            return redirect("dashboard:system_settings")
    else:
        form = StoreSettingsForm(instance=settings_obj)

    return render(request, "dashboard/settings/settings_home.html", {
        "form": form,
    })


@admin_required
def admin_profile(request):
    if request.method == "POST":
        form = AdminProfileForm(request.POST, instance=request.user)

        if form.is_valid():
            form.save()

            ActivityLog.objects.create(
                actor=request.user,
                action="Administrator profile updated",
                details="Updated administrator profile information.",
            )

            messages.success(request, "Profile updated successfully.")
            return redirect("dashboard:admin_profile")
    else:
        form = AdminProfileForm(instance=request.user)

    return render(request, "dashboard/settings/admin_profile.html", {
        "form": form,
    })


@admin_required
def admin_password(request):
    if request.method == "POST":
        form = AdminPasswordForm(request.user, request.POST)

        if form.is_valid():
            request.user.set_password(form.cleaned_data["new_password1"])
            request.user.save(update_fields=["password"])
            update_session_auth_hash(request, request.user)

            ActivityLog.objects.create(
                actor=request.user,
                action="Administrator password changed",
                details="Administrator changed their own password.",
            )

            messages.success(request, "Password changed successfully.")
            return redirect("dashboard:admin_password")
    else:
        form = AdminPasswordForm(request.user)

    return render(request, "dashboard/settings/admin_password.html", {
        "form": form,
    })


@admin_required
def activity_log(request):
    logs = ActivityLog.objects.select_related("actor").all()
    page_obj = Paginator(logs, 20).get_page(request.GET.get("page"))

    return render(request, "dashboard/settings/activity_log.html", {
        "page_obj": page_obj,
        "logs": page_obj.object_list,
    })