from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from apps.website.models import (
    WebsiteBanner,
    HomePageSection,
    WebsiteContent,
)

from .decorators import admin_required
from .forms_website import (
    WebsiteBannerForm,
    HomePageSectionForm,
    WebsiteContentForm,
)


# ==========================================================
# WEBSITE MANAGEMENT DASHBOARD
# ==========================================================

@admin_required
def website_management_home(request):
    """Overview of website content."""

    context = {
        "total_banners": WebsiteBanner.objects.count(),
        "active_banners": WebsiteBanner.objects.filter(
            is_active=True
        ).count(),
        "total_sections": HomePageSection.objects.count(),
        "active_sections": HomePageSection.objects.filter(
            is_active=True
        ).count(),
        "website_content": WebsiteContent.get_content(),
    }

    return render(
        request,
        "dashboard/website/website_home.html",
        context,
    )


# ==========================================================
# BANNER LIST
# ==========================================================

@admin_required
def banner_list(request):
    banners = WebsiteBanner.objects.all()

    banner_type = request.GET.get("type", "")

    if banner_type in WebsiteBanner.BannerType.values:
        banners = banners.filter(banner_type=banner_type)

    context = {
        "banners": banners,
        "selected_type": banner_type,
    }

    return render(
        request,
        "dashboard/website/banner_list.html",
        context,
    )


# ==========================================================
# CREATE BANNER
# ==========================================================

@admin_required
def banner_create(request):

    if request.method == "POST":
        form = WebsiteBannerForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Banner created successfully.",
            )

            return redirect("dashboard:website_banner_list")

    else:
        form = WebsiteBannerForm()

    return render(
        request,
        "dashboard/website/banner_form.html",
        {
            "form": form,
            "page_title": "Create Banner",
        },
    )


# ==========================================================
# EDIT BANNER
# ==========================================================

@admin_required
def banner_edit(request, banner_id):

    banner = get_object_or_404(
        WebsiteBanner,
        pk=banner_id,
    )

    if request.method == "POST":
        form = WebsiteBannerForm(
            request.POST,
            request.FILES,
            instance=banner,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Banner updated successfully.",
            )

            return redirect("dashboard:website_banner_list")

    else:
        form = WebsiteBannerForm(instance=banner)

    return render(
        request,
        "dashboard/website/banner_form.html",
        {
            "form": form,
            "page_title": "Edit Banner",
            "banner": banner,
        },
    )


# ==========================================================
# DELETE BANNER
# ==========================================================

@admin_required
@require_POST
def banner_delete(request, banner_id):

    banner = get_object_or_404(
        WebsiteBanner,
        pk=banner_id,
    )

    banner.delete()

    messages.success(
        request,
        "Banner deleted successfully.",
    )

    return redirect("dashboard:website_banner_list")


# ==========================================================
# HOMEPAGE SECTION LIST
# ==========================================================

@admin_required
def homepage_section_list(request):

    sections = HomePageSection.objects.all()

    return render(
        request,
        "dashboard/website/section_list.html",
        {"sections": sections},
    )


# ==========================================================
# CREATE HOMEPAGE SECTION
# ==========================================================

@admin_required
def homepage_section_create(request):

    if request.method == "POST":
        form = HomePageSectionForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Homepage section created successfully.",
            )

            return redirect(
                "dashboard:website_section_list"
            )

    else:
        form = HomePageSectionForm()

    return render(
        request,
        "dashboard/website/section_form.html",
        {
            "form": form,
            "page_title": "Create Homepage Section",
        },
    )


# ==========================================================
# EDIT HOMEPAGE SECTION
# ==========================================================

@admin_required
def homepage_section_edit(request, section_id):

    section = get_object_or_404(
        HomePageSection,
        pk=section_id,
    )

    if request.method == "POST":
        form = HomePageSectionForm(
            request.POST,
            instance=section,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Homepage section updated successfully.",
            )

            return redirect(
                "dashboard:website_section_list"
            )

    else:
        form = HomePageSectionForm(instance=section)

    return render(
        request,
        "dashboard/website/section_form.html",
        {
            "form": form,
            "page_title": "Edit Homepage Section",
        },
    )


# ==========================================================
# DELETE HOMEPAGE SECTION
# ==========================================================

@admin_required
@require_POST
def homepage_section_delete(request, section_id):

    section = get_object_or_404(
        HomePageSection,
        pk=section_id,
    )

    section.delete()

    messages.success(
        request,
        "Homepage section deleted successfully.",
    )

    return redirect(
        "dashboard:website_section_list"
    )


# ==========================================================
# WEBSITE CONTENT SETTINGS
# ==========================================================

@admin_required
def website_content_edit(request):

    content = WebsiteContent.get_content()

    if request.method == "POST":
        form = WebsiteContentForm(
            request.POST,
            request.FILES,
            instance=content,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Website information updated successfully.",
            )

            return redirect(
                "dashboard:website_content_edit"
            )

    else:
        form = WebsiteContentForm(instance=content)

    return render(
        request,
        "dashboard/website/content_form.html",
        {
            "form": form,
            "page_title": "Website Information",
        },
    )