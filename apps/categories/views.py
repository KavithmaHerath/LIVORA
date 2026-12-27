from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)

from django.contrib import messages
from django.views.decorators.http import require_POST

from .models import Category
from .forms import CategoryForm
from .permissions import staff_required
from apps.products.models import Product


# --------------------------------------------------
# CATEGORY LIST
# --------------------------------------------------

@staff_required
def category_list(request):

    categories = Category.objects.all()

    return render(
        request,
        "categories/category_list.html",
        {"categories": categories}
    )


# --------------------------------------------------
# CREATE CATEGORY
# --------------------------------------------------

@staff_required
def category_create(request):

    if request.method == "POST":

        form = CategoryForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Category created successfully."
            )

            return redirect("categories:category_list")

    else:
        form = CategoryForm()

    return render(
        request,
        "categories/category_form.html",
        {
            "form": form,
            "page_title": "Create Category",
        }
    )


# --------------------------------------------------
# EDIT CATEGORY
# --------------------------------------------------

@staff_required
def category_edit(request, category_id):

    category = get_object_or_404(
        Category,
        id=category_id
    )

    if request.method == "POST":

        form = CategoryForm(
            request.POST,
            request.FILES,
            instance=category
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Category updated successfully."
            )

            return redirect("categories:category_list")

    else:
        form = CategoryForm(instance=category)

    return render(
        request,
        "categories/category_form.html",
        {
            "form": form,
            "page_title": "Edit Category",
        }
    )


# --------------------------------------------------
# DELETE CATEGORY
# --------------------------------------------------

@staff_required
@require_POST
def category_delete(request, category_id):

    category = get_object_or_404(
        Category,
        id=category_id
    )

    try:
        category.delete()

        messages.success(
            request,
            "Category deleted successfully."
        )

    except Exception:
        messages.error(
            request,
            "This category cannot be deleted because products are assigned to it."
        )

    return redirect("categories:category_list")

# --------------------------------------------------
# PUBLIC CATEGORY DETAIL
# --------------------------------------------------

def category_detail(request, slug):

    # Find the selected active category.
    category = get_object_or_404(
        Category,
        slug=slug,
        is_active=True
    )

    # Display only active products in this category.
    products = Product.objects.filter(
        category=category,
        is_active=True
    ).select_related("category").order_by("-created_at")

    return render(
        request,
        "categories/category_detail.html",
        {
            "category": category,
            "products": products,
        }
    )