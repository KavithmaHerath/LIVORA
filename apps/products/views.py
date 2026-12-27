
# ==========================================================
# LIVORA - PRODUCT VIEWS
# Public shop, product details and staff product management
# ==========================================================

from datetime import timedelta

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)

from django.contrib import messages

from django.db.models import (
    Q,
    Sum,
    Value,
    IntegerField,
    F,
    Count,
    OuterRef,
    Subquery,
    Exists,
    Avg,
)

from django.db.models.functions import Coalesce

from django.core.paginator import Paginator

from django.utils import timezone

from django.views.decorators.http import require_POST

from .models import Product
from .forms import ProductForm
from .permissions import staff_required

from apps.categories.models import Category
from apps.reviews.models import Review
from apps.reviews.forms import CustomerReviewForm


# ==========================================================
# 1. PUBLIC SHOP PAGE
# ==========================================================

def shop(request):

    products = Product.objects.filter(
        is_active=True,
        category__is_active=True,
    ).select_related(
        "category"
    ).annotate(
        popularity=Coalesce(
            Sum("order_items__quantity"),
            Value(0),
            output_field=IntegerField(),
        )
    )

    approved_review_counts = (
        Review.objects.filter(
            product=OuterRef("pk"),
            status=Review.Status.APPROVED,
        )
        .order_by()
        .values("product")
        .annotate(
            total=Count("id")
        )
        .values("total")[:1]
    )

    products = products.annotate(
        review_count=Coalesce(
            Subquery(
                approved_review_counts,
                output_field=IntegerField(),
            ),
            Value(0),
            output_field=IntegerField(),
        )
    )

    search_query = request.GET.get(
        "q", ""
    ).strip()

    category_slug = request.GET.get(
        "category", ""
    ).strip()

    min_price = request.GET.get(
        "min_price", ""
    ).strip()

    max_price = request.GET.get(
        "max_price", ""
    ).strip()

    sort_by = request.GET.get(
        "sort", "newest"
    ).strip()

    review_filter = request.GET.get(
        "reviews", ""
    ).strip()

    availability = request.GET.get(
        "availability", ""
    ).strip()

    new_arrivals = request.GET.get(
        "new_arrivals", ""
    ).strip()

    discounted = request.GET.get(
        "discounted", ""
    ).strip()

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(short_description__icontains=search_query)
            | Q(sku__icontains=search_query)
            | Q(category__name__icontains=search_query)
        )

    if category_slug:
        products = products.filter(
            category__slug=category_slug
        )

    if min_price:
        try:
            minimum = float(min_price)

            if minimum < 0:
                raise ValueError

            products = products.filter(
                price__gte=minimum
            )

        except (TypeError, ValueError):
            min_price = ""

    if max_price:
        try:
            maximum = float(max_price)

            if maximum < 0:
                raise ValueError

            products = products.filter(
                price__lte=maximum
            )

        except (TypeError, ValueError):
            max_price = ""

    if new_arrivals == "1":
        thirty_days_ago = (
            timezone.now() - timedelta(days=30)
        )

        products = products.filter(
            created_at__gte=thirty_days_ago
        )

    if discounted == "1":
        products = products.filter(
            compare_at_price__gt=F("price")
        )

    review_filter_options = {
        "",
        "with_reviews",
        "5_plus",
        "4_plus",
        "3_plus",
        "2_plus",
        "1_plus",
    }

    if review_filter not in review_filter_options:
        review_filter = ""

    if review_filter == "with_reviews":

        products = products.filter(
            Exists(
                Review.objects.filter(
                    product=OuterRef("pk"),
                    status=Review.Status.APPROVED,
                )
            )
        )

    elif review_filter.endswith("_plus"):

        minimum_rating = int(
            review_filter.split("_")[0]
        )

        matching_reviews = (
            Review.objects.filter(
                product=OuterRef("pk"),
                status=Review.Status.APPROVED,
            )
            .order_by()
            .values("product")
            .annotate(
                average_rating=Sum("rating") * 1.0 / Count("id")
            )
            .filter(
                average_rating__gte=minimum_rating
            )
        )

        products = products.filter(
            Exists(matching_reviews)
        )

    if availability == "in_stock":

        products = products.filter(
            stock_quantity__gt=0
        )

    elif availability == "out_of_stock":

        products = products.filter(
            stock_quantity=0
        )

    sort_options = {
        "newest": "-created_at",
        "price_low": "price",
        "price_high": "-price",
        "popular": "-popularity",
        "name": "name",
    }

    if sort_by not in sort_options:
        sort_by = "newest"

    products = products.order_by(
        sort_options[sort_by],
        "-id",
    ).distinct()

    categories = Category.objects.filter(
        is_active=True
    ).order_by(
        "name"
    )

    paginator = Paginator(
        products,
        9
    )

    page_number = request.GET.get(
        "page"
    )

    page_obj = paginator.get_page(
        page_number
    )

    context = {
        "products": page_obj,
        "page_obj": page_obj,
        "paginator": paginator,
        "categories": categories,
        "search_query": search_query,
        "selected_category": category_slug,
        "min_price": min_price,
        "max_price": max_price,
        "sort_by": sort_by,
        "review_filter": review_filter,
        "availability": availability,
        "new_arrivals": new_arrivals,
        "discounted": discounted,
        "total_products": paginator.count,
    }

    return render(
        request,
        "public/shop.html",
        context,
    )


# ==========================================================
# 2. PUBLIC PRODUCT DETAILS PAGE
# ==========================================================

def product_detail(request, slug):

    product = get_object_or_404(
        Product.objects.select_related(
            "category"
        ).prefetch_related(
            "gallery_images"
        ),
        slug=slug,
        is_active=True,
        category__is_active=True,
    )

    existing_review = None

    if request.user.is_authenticated:

        existing_review = Review.objects.filter(
            customer=request.user,
            product=product,
        ).first()

    if request.method == "POST":

        if not request.user.is_authenticated:

            messages.error(
                request,
                "Please sign in to submit a review.",
            )

            return redirect("login")

        if existing_review:

            messages.info(
                request,
                "You have already submitted a review for this product.",
            )

            return redirect(
                "products:product_detail",
                slug=product.slug,
            )

        review_form = CustomerReviewForm(
            request.POST
        )

        if review_form.is_valid():

            review = review_form.save(
                commit=False
            )

            review.customer = request.user
            review.product = product
            review.status = Review.Status.PENDING

            review.save()

            messages.success(
                request,
                "Thank you! Your review is awaiting approval.",
            )

            return redirect(
                "products:product_detail",
                slug=product.slug,
            )

    else:

        review_form = CustomerReviewForm()

    approved_reviews = Review.objects.filter(
        product=product,
        status=Review.Status.APPROVED,
    ).select_related(
        "customer"
    ).order_by(
        "-created_at"
    )

    review_summary = approved_reviews.aggregate(
        average_rating=Avg("rating"),
        total_reviews=Count("id"),
    )

    average_rating = (
        review_summary["average_rating"] or 0
    )

    review_count = (
        review_summary["total_reviews"] or 0
    )

    related_products = Product.objects.filter(
        category=product.category,
        is_active=True,
        category__is_active=True,
    ).exclude(
        id=product.id
    ).select_related(
        "category"
    ).order_by(
        "-is_featured",
        "-created_at",
    )[:4]

    context = {
        "product": product,
        "related_products": related_products,
        "approved_reviews": approved_reviews,
        "average_rating": average_rating,
        "review_count": review_count,
        "review_form": review_form,
        "existing_review": existing_review,
    }

    return render(
        request,
        "public/product_detail.html",
        context,
    )


# ==========================================================
# 3. STAFF PRODUCT LIST PAGE
# ==========================================================

@staff_required
def product_list(request):

    products = Product.objects.select_related(
        "category"
    ).all()

    search_query = request.GET.get(
        "q", ""
    ).strip()

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query)
            | Q(sku__icontains=search_query)
        )

    context = {
        "products": products,
        "search_query": search_query,
    }

    return render(
        request,
        "products/product_list.html",
        context,
    )


# ==========================================================
# 4. STAFF CREATE PRODUCT
# ==========================================================

@staff_required
def product_create(request):

    if request.method == "POST":

        form = ProductForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Product created successfully.",
            )

            return redirect(
                "products:product_list"
            )

    else:

        form = ProductForm()

    context = {
        "form": form,
        "page_title": "Add New Product",
    }

    return render(
        request,
        "products/product_form.html",
        context,
    )


# ==========================================================
# 5. STAFF EDIT PRODUCT
# ==========================================================

@staff_required
def product_edit(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id,
    )

    if request.method == "POST":

        form = ProductForm(
            request.POST,
            request.FILES,
            instance=product,
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Product updated successfully.",
            )

            return redirect(
                "products:product_list"
            )

    else:

        form = ProductForm(
            instance=product
        )

    context = {
        "form": form,
        "page_title": "Edit Product",
    }

    return render(
        request,
        "products/product_form.html",
        context,
    )


# ==========================================================
# 6. STAFF DELETE PRODUCT
# ==========================================================

@staff_required
@require_POST
def product_delete(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id,
    )

    product.delete()

    messages.success(
        request,
        "Product deleted successfully.",
    )

    return redirect(
        "products:product_list"
    )
