
import csv
import io
import logging
import os

from decimal import Decimal, InvalidOperation

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction, IntegrityError
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from apps.products.models import Product
from apps.categories.models import Category

from .decorators import admin_required
from .forms import AdminProductForm, ProductImageFormSet


logger = logging.getLogger(__name__)


# ==========================================================
# PRODUCT LIST
# ==========================================================

@admin_required
def admin_product_list(request):

    products = Product.objects.select_related("category").all()

    search_query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()
    category_filter = request.GET.get("category", "").strip()

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query)
            | Q(sku__icontains=search_query)
            | Q(category__name__icontains=search_query)
        )

    if status_filter == "active":
        products = products.filter(is_active=True)

    elif status_filter == "inactive":
        products = products.filter(is_active=False)

    elif status_filter == "featured":
        products = products.filter(is_featured=True)

    elif status_filter == "low_stock":
        products = products.filter(stock_quantity__lte=5)

    if category_filter.isdigit():
        products = products.filter(category_id=int(category_filter))

    paginator = Paginator(products, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    categories = (
        Product.objects
        .select_related("category")
        .values_list("category_id", "category__name")
        .distinct()
        .order_by("category__name")
    )

    context = {
        "page_obj": page_obj,
        "products": page_obj.object_list,
        "search_query": search_query,
        "status_filter": status_filter,
        "category_filter": category_filter,
        "categories": categories,
        "total_products": Product.objects.count(),
        "active_products": Product.objects.filter(
            is_active=True
        ).count(),
        "inactive_products": Product.objects.filter(
            is_active=False
        ).count(),
        "low_stock_products": Product.objects.filter(
            is_active=True,
            stock_quantity__lte=5
        ).count(),
    }

    return render(
        request,
        "dashboard/products/product_list.html",
        context
    )


# ==========================================================
# CREATE PRODUCT
# ==========================================================

@admin_required
def admin_product_create(request):

    if request.method == "POST":

        form = AdminProductForm(
            request.POST,
            request.FILES
        )

        image_formset = ProductImageFormSet(
            request.POST,
            request.FILES,
            instance=Product()
        )

        if form.is_valid() and image_formset.is_valid():

            with transaction.atomic():

                product = form.save()

                image_formset.instance = product
                image_formset.save()

            messages.success(
                request,
                f'"{product.name}" was created successfully.'
            )

            return redirect("dashboard:admin_product_list")

        messages.error(
            request,
            "Please correct the errors shown below."
        )

    else:

        form = AdminProductForm()

        image_formset = ProductImageFormSet(
            instance=Product()
        )

    return render(
        request,
        "dashboard/products/product_form.html",
        {
            "form": form,
            "image_formset": image_formset,
            "page_title": "Add New Product",
            "submit_label": "Create Product",
            "product": None,
        }
    )


# ==========================================================
# EDIT PRODUCT
# ==========================================================

@admin_required
def admin_product_edit(request, product_id):

    product = get_object_or_404(
        Product.objects.prefetch_related("gallery_images"),
        pk=product_id
    )

    if request.method == "POST":

        form = AdminProductForm(
            request.POST,
            request.FILES,
            instance=product
        )

        image_formset = ProductImageFormSet(
            request.POST,
            request.FILES,
            instance=product
        )

        if form.is_valid() and image_formset.is_valid():

            with transaction.atomic():

                form.save()
                image_formset.save()

            messages.success(
                request,
                f'"{product.name}" was updated successfully.'
            )

            return redirect("dashboard:admin_product_list")

        messages.error(
            request,
            "Please correct the errors shown below."
        )

    else:

        form = AdminProductForm(instance=product)

        image_formset = ProductImageFormSet(
            instance=product
        )

    return render(
        request,
        "dashboard/products/product_form.html",
        {
            "form": form,
            "image_formset": image_formset,
            "page_title": "Edit Product",
            "submit_label": "Save Changes",
            "product": product,
        }
    )


# ==========================================================
# DELETE PRODUCT
# ==========================================================

@admin_required
@require_POST
def admin_product_delete(request, product_id):

    product = get_object_or_404(
        Product,
        pk=product_id
    )

    product_name = product.name

    try:

        product.delete()

        messages.success(
            request,
            f'"{product_name}" was deleted successfully.'
        )

    except Exception:

        logger.exception(
            "Could not delete product %s",
            product_id
        )

        messages.error(
            request,
            "This product could not be deleted. "
            "It may be linked to existing orders."
        )

    return redirect("dashboard:admin_product_list")


# ==========================================================
# CSV PRICE PARSER
# ==========================================================

def parse_import_price(
    value,
    field_name,
    row_number,
    required=False
):

    value = (
        (value or "")
        .strip()
        .replace(",", "")
        .replace(" ", "")
    )

    if not value:

        if required:
            raise ValueError(
                f"Row {row_number}: {field_name} is required."
            )

        return None

    try:

        amount = Decimal(value)

    except InvalidOperation:

        raise ValueError(
            f"Row {row_number}: {field_name} must be a valid number."
        )

    if not amount.is_finite() or amount < 0:

        raise ValueError(
            f"Row {row_number}: {field_name} must be zero or greater."
        )

    if amount.as_tuple().exponent < -2:

        raise ValueError(
            f"Row {row_number}: {field_name} can have "
            "a maximum of 2 decimal places."
        )

    if amount >= Decimal("10000000000"):

        raise ValueError(
            f"Row {row_number}: {field_name} is too large."
        )

    return amount


# ==========================================================
# CSV BOOLEAN PARSER
# ==========================================================

def parse_import_boolean(
    value,
    default,
    field_name,
    row_number
):

    value = (value or "").strip().lower()

    if not value:
        return default

    if value in ("yes", "true", "1", "active"):
        return True

    if value in ("no", "false", "0", "inactive"):
        return False

    raise ValueError(
        f"Row {row_number}: {field_name} must be yes or no."
    )


# ==========================================================
# CSV PRODUCT IMPORT
# ==========================================================

@admin_required
def admin_product_import(request):

    template_name = "dashboard/products/product_import.html"

    if request.method != "POST":

        return render(request, template_name)

    csv_file = request.FILES.get("csv_file")

    uploaded_images = request.FILES.getlist("product_images")

    errors = []
    prepared_products = []

    # ------------------------------------------------------
    # CHECK CSV FILE
    # ------------------------------------------------------

    if not csv_file:

        messages.error(
            request,
            "Please select a CSV file."
        )

        return render(request, template_name)

    if not csv_file.name.lower().endswith(".csv"):

        messages.error(
            request,
            "Please upload a CSV file."
        )

        return render(request, template_name)

    if csv_file.size > 2 * 1024 * 1024:

        messages.error(
            request,
            "The CSV file must be 2 MB or smaller."
        )

        return render(request, template_name)

    # ------------------------------------------------------
    # READ CSV
    # ------------------------------------------------------

    try:

        decoded_file = csv_file.read().decode("utf-8-sig")

        reader = csv.DictReader(
            io.StringIO(decoded_file)
        )

        if not reader.fieldnames:

            messages.error(
                request,
                "The CSV file is empty or has no column headings."
            )

            return render(request, template_name)

        # Normalize column headings.
        headers = {
            (header or "").strip().lower()
            for header in reader.fieldnames
        }

        required_headers = {
            "name",
            "sku",
            "category",
            "description",
            "price",
        }

        missing_headers = required_headers - headers

        if missing_headers:

            messages.error(
                request,
                "Missing CSV columns: "
                + ", ".join(sorted(missing_headers))
            )

            return render(request, template_name)

        normalized_rows = []

        for row in reader:

            normalized_row = {
                (key or "").strip().lower(): (
                    value or ""
                ).strip()

                for key, value in row.items()
            }

            # Ignore completely empty spreadsheet rows.
            if not any(normalized_row.values()):
                continue

            normalized_rows.append(normalized_row)

        if not normalized_rows:

            messages.error(
                request,
                "There are no product rows in the CSV file."
            )

            return render(request, template_name)

        if len(normalized_rows) > 500:

            messages.error(
                request,
                "You can import a maximum of 500 products at a time."
            )

            return render(request, template_name)

    except UnicodeDecodeError:

        messages.error(
            request,
            "Please save your spreadsheet as CSV UTF-8 and upload it again."
        )

        return render(request, template_name)

    except csv.Error:

        messages.error(
            request,
            "The CSV file could not be read. Please check its format."
        )

        return render(request, template_name)

    # ------------------------------------------------------
    # VALIDATE UPLOADED IMAGES
    # ------------------------------------------------------

    image_map = {}

    image_validator = forms.ImageField(required=False)

    for uploaded_image in uploaded_images:

        filename = os.path.basename(
            uploaded_image.name
        ).lower()

        if filename in image_map:

            errors.append(
                f"Duplicate uploaded image filename: {filename}"
            )

            continue

        try:

            uploaded_image.seek(0)

            cleaned_image = image_validator.clean(
                uploaded_image
            )

            cleaned_image.seek(0)

            image_map[filename] = cleaned_image

        except ValidationError as error:

            errors.append(
                f"Invalid image '{filename}': "
                + "; ".join(error.messages)
            )

    # ------------------------------------------------------
    # GET ACTIVE CATEGORIES
    # ------------------------------------------------------

    categories = {
        category.name.strip().lower(): category

        for category in Category.objects.filter(
            is_active=True
        )
    }

    # ------------------------------------------------------
    # VALIDATE EACH PRODUCT ROW
    # ------------------------------------------------------

    seen_skus = set()

    for row_number, row in enumerate(
        normalized_rows,
        start=2
    ):

        try:

            name = row.get("name", "").strip()

            sku = row.get("sku", "").strip()

            category_name = row.get(
                "category",
                ""
            ).strip()

            description = row.get(
                "description",
                ""
            ).strip()

            if not name:

                raise ValueError(
                    f"Row {row_number}: Product name is required."
                )

            if not sku:

                raise ValueError(
                    f"Row {row_number}: SKU is required."
                )

            if not category_name:

                raise ValueError(
                    f"Row {row_number}: Category is required."
                )

            if not description:

                raise ValueError(
                    f"Row {row_number}: Description is required."
                )

            # Check duplicate SKUs in the uploaded file.
            sku_key = sku.lower()

            if sku_key in seen_skus:

                raise ValueError(
                    f"Row {row_number}: Duplicate SKU '{sku}' "
                    "in the uploaded CSV."
                )

            # Check existing database SKUs.
            if Product.objects.filter(
                sku__iexact=sku
            ).exists():

                raise ValueError(
                    f"Row {row_number}: SKU '{sku}' "
                    "already exists in your products."
                )

            seen_skus.add(sku_key)

            # Match existing active category.
            category = categories.get(
                category_name.lower()
            )

            if not category:

                raise ValueError(
                    f"Row {row_number}: Active category "
                    f"'{category_name}' was not found. "
                    "Check the category name in your dashboard."
                )

            # Parse selling price.
            price = parse_import_price(
                row.get("price"),
                "price",
                row_number,
                required=True
            )

            # Parse optional original price.
            compare_at_price = parse_import_price(
                row.get("compare_at_price"),
                "compare_at_price",
                row_number
            )

            if (
                compare_at_price is not None
                and compare_at_price <= price
            ):

                raise ValueError(
                    f"Row {row_number}: Original price must be "
                    "higher than the selling price."
                )

            # Parse stock.
            stock_text = row.get(
                "stock_quantity",
                ""
            ).strip()

            if stock_text:

                if not stock_text.isdigit():

                    raise ValueError(
                        f"Row {row_number}: Stock quantity "
                        "must be a whole number."
                    )

                stock_quantity = int(stock_text)

            else:

                stock_quantity = 0

            # Parse visibility.
            is_active = parse_import_boolean(
                row.get("is_active"),
                True,
                "is_active",
                row_number
            )

            # Parse featured status.
            is_featured = parse_import_boolean(
                row.get("is_featured"),
                False,
                "is_featured",
                row_number
            )

            # Match optional uploaded image.
            image_filename = os.path.basename(
                row.get("image_filename", "").strip()
            ).lower()

            image = None

            if image_filename:

                image = image_map.get(image_filename)

                if image is None:

                    raise ValueError(
                        f"Row {row_number}: Image "
                        f"'{image_filename}' was not uploaded."
                    )

                image.seek(0)

            # Build product instance.
            product = Product(
                name=name,
                sku=sku,
                category=category,
                short_description=row.get(
                    "short_description",
                    ""
                )[:300],
                description=description,
                specifications=row.get(
                    "specifications",
                    ""
                ),
                price=price,
                compare_at_price=compare_at_price,
                stock_quantity=stock_quantity,
                is_active=is_active,
                is_featured=is_featured,
                image=image,
            )

            # Validate model fields.
            # Slug is excluded because Product.save()
            # automatically generates it.
            product.full_clean(
                exclude=["slug"]
            )

            prepared_products.append(product)

        except (ValueError, ValidationError) as error:

            if isinstance(error, ValidationError):

                error_text = "; ".join(
                    error.messages
                )

            else:

                error_text = str(error)

            errors.append(error_text)

    # ------------------------------------------------------
    # STOP IF ANY VALIDATION ERRORS EXIST
    # ------------------------------------------------------

    if errors:

        for error in errors[:30]:

            messages.error(
                request,
                error
            )

        if len(errors) > 30:

            messages.error(
                request,
                f"{len(errors) - 30} additional errors were found."
            )

        return render(request, template_name)

    # ------------------------------------------------------
    # SAVE PRODUCTS
    # ------------------------------------------------------

    try:

        with transaction.atomic():

            for product in prepared_products:

                # IMPORTANT:
                # Do not use bulk_create().
                # Product.save() generates the unique slug.
                product.save()

        messages.success(
            request,
            f"Successfully imported {len(prepared_products)} products."
        )

        return redirect(
            "dashboard:admin_product_list"
        )

    except IntegrityError as error:

        logger.exception(
            "Database integrity error during product CSV import."
        )

        messages.error(
            request,
            "The import was stopped because of a database conflict. "
            f"Details: {str(error)}"
        )

    except Exception as error:

        logger.exception(
            "Unexpected error during product CSV import."
        )

        messages.error(
            request,
            "The products could not be imported. "
            f"Error details: {str(error)}"
        )

    return render(request, template_name)
