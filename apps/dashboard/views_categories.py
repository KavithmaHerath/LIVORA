
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from apps.categories.models import Category

from .category_forms import AdminCategoryForm
from .decorators import admin_required


@admin_required
def admin_category_list(request):

    categories = Category.objects.annotate(
        product_count=Count("products", distinct=True),
        subcategory_count=Count("subcategories", distinct=True),
    ).select_related("parent").order_by("name")

    search_query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "")
    type_filter = request.GET.get("type", "")

    # Search
    if search_query:
        categories = categories.filter(
            Q(name__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(slug__icontains=search_query)
        )

    # Active / inactive filter
    if status_filter == "active":
        categories = categories.filter(is_active=True)

    elif status_filter == "inactive":
        categories = categories.filter(is_active=False)

    # Main category / subcategory filter
    if type_filter == "main":
        categories = categories.filter(parent__isnull=True)

    elif type_filter == "sub":
        categories = categories.filter(parent__isnull=False)

    # Statistics
    total_categories = Category.objects.count()
    active_categories = Category.objects.filter(is_active=True).count()
    inactive_categories = Category.objects.filter(is_active=False).count()
    main_categories = Category.objects.filter(parent__isnull=True).count()
    subcategories = Category.objects.filter(parent__isnull=False).count()

    # Pagination: 10 categories per page
    paginator = Paginator(categories, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "page_obj": page_obj,
        "categories": page_obj.object_list,

        "search_query": search_query,
        "status_filter": status_filter,
        "type_filter": type_filter,

        "total_categories": total_categories,
        "active_categories": active_categories,
        "inactive_categories": inactive_categories,
        "main_categories": main_categories,
        "subcategory_count": subcategories,
    }

    return render(
        request,
        "dashboard/categories/category_list.html",
        context,
    )


@admin_required
def admin_category_create(request):

    if request.method == "POST":
        form = AdminCategoryForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():
            category = form.save()

            messages.success(
                request,
                f'"{category.name}" was created successfully.',
            )

            return redirect("dashboard:admin_category_list")

        messages.error(
            request,
            "Please correct the errors in the form.",
        )

    else:
        form = AdminCategoryForm()

    return render(
        request,
        "dashboard/categories/category_form.html",
        {
            "form": form,
            "page_title": "Create Category",
            "button_text": "Create Category",
            "is_edit": False,
        },
    )


@admin_required
def admin_category_edit(request, category_id):

    category = get_object_or_404(
        Category,
        pk=category_id,
    )

    if request.method == "POST":
        form = AdminCategoryForm(
            request.POST,
            request.FILES,
            instance=category,
        )

        if form.is_valid():
            updated_category = form.save()

            messages.success(
                request,
                f'"{updated_category.name}" was updated successfully.',
            )

            return redirect("dashboard:admin_category_list")

        messages.error(
            request,
            "Please correct the errors in the form.",
        )

    else:
        form = AdminCategoryForm(instance=category)

    return render(
        request,
        "dashboard/categories/category_form.html",
        {
            "form": form,
            "category": category,
            "page_title": "Edit Category",
            "button_text": "Save Changes",
            "is_edit": True,
        },
    )


@admin_required
@require_POST
def admin_category_delete(request, category_id):

    category = get_object_or_404(
        Category,
        pk=category_id,
    )

    category_name = category.name

    try:
        category.delete()

        messages.success(
            request,
            f'"{category_name}" was deleted successfully.',
        )

    except ProtectedError:
        messages.error(
            request,
            (
                f'"{category_name}" cannot be deleted because it '
                "contains products or subcategories. Remove or "
                "reassign those items first."
            ),
        )

    return redirect("dashboard:admin_category_list")
