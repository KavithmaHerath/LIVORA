
from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Sum, Q
from django.db.models.deletion import ProtectedError
from django.http import HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import User
from apps.categories.models import Category
from apps.contact.models import ContactMessage
from apps.orders.models import Order, OrderItem
from apps.products.models import Product

from .models import ManagerPermission
from .forms import AdminProductForm, ProductImageFormSet
from .category_forms import AdminCategoryForm


UserModel = get_user_model()


# =========================================================
# PERMISSION HELPERS
# =========================================================

def has_manager_permission(permissions, permission, legacy_permission=None):
    """
    Check an individual permission.

    If the individual field exists, use it.
    Before the individual permission migration is applied,
    fall back to the original section-level permission.
    """

    if permissions is None:
        return False

    if hasattr(permissions, permission):
        return bool(getattr(permissions, permission))

    if legacy_permission:
        return bool(getattr(permissions, legacy_permission, False))

    return False


def manager_required(permission=None, legacy_permission=None):
    """
    Restrict a view to authenticated managers with the
    requested permission.
    """

    def decorator(view_func):

        @login_required
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):

            if request.user.role != User.Role.MANAGER:
                return HttpResponseForbidden(
                    "You do not have permission to access this page."
                )

            permissions = ManagerPermission.objects.filter(
                manager=request.user
            ).first()

            request.manager_permissions = permissions

            if permissions is None:
                messages.error(
                    request,
                    "Your administrator has not assigned manager permissions yet."
                )
                return redirect("manager_dashboard")

            if permission and not has_manager_permission(
                permissions,
                permission,
                legacy_permission,
            ):
                return HttpResponseForbidden(
                    "Your administrator has not assigned this permission."
                )

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def get_manager_permissions(user):
    return ManagerPermission.objects.filter(
        manager=user
    ).first()


# =========================================================
# MANAGER DASHBOARD
# =========================================================

@login_required
def manager_dashboard(request):

    if request.user.role != User.Role.MANAGER:
        return redirect("home")

    permissions = get_manager_permissions(request.user)
    request.manager_permissions = permissions

    context = {
        "permissions": permissions,
        "total_orders": None,
        "pending_orders": None,
        "processing_orders": None,
        "shipped_orders": None,
        "completed_orders": None,
        "total_products": None,
        "low_stock_products": None,
        "out_of_stock_products": None,
        "total_customers": None,
        "sales_total": None,
        "recent_orders": [],
    }

    if permissions:

        can_view_orders = has_manager_permission(
            permissions,
            "can_view_orders",
            "can_manage_orders",
        )

        can_view_products = has_manager_permission(
            permissions,
            "can_view_products",
            "can_manage_products",
        )

        can_view_customers = has_manager_permission(
            permissions,
            "can_view_customers",
            "can_manage_customers",
        )

        can_view_reports = has_manager_permission(
            permissions,
            "can_view_reports",
        )

        if can_view_orders:

            orders = Order.objects.all()

            context.update({
                "total_orders": orders.count(),
                "pending_orders": orders.filter(
                    status=Order.Status.PENDING
                ).count(),
                "processing_orders": orders.filter(
                    status=Order.Status.PROCESSING
                ).count(),
                "shipped_orders": orders.filter(
                    status=Order.Status.SHIPPED
                ).count(),
                "completed_orders": orders.filter(
                    status=Order.Status.DELIVERED
                ).count(),
                "recent_orders": orders.select_related(
                    "customer"
                ).order_by("-created_at")[:8],
            })

        if can_view_products:

            products = Product.objects.all()

            context.update({
                "total_products": products.count(),
                "low_stock_products": products.filter(
                    is_active=True,
                    stock_quantity__lte=5,
                    stock_quantity__gt=0,
                ).count(),
                "out_of_stock_products": products.filter(
                    is_active=True,
                    stock_quantity=0,
                ).count(),
            })

        if can_view_customers:

            context["total_customers"] = UserModel.objects.filter(
                role=User.Role.CUSTOMER
            ).count()

        if can_view_reports:

            context["sales_total"] = (
                Order.objects
                .exclude(status=Order.Status.CANCELLED)
                .aggregate(total=Sum("total_amount"))["total"]
                or 0
            )

    return render(
        request,
        "manager_dashboard/index.html",
        context,
    )


# =========================================================
# PRODUCT LIST
# =========================================================

@manager_required(
    "can_view_products",
    "can_manage_products",
)
def manager_products(request):

    products = Product.objects.select_related(
        "category"
    ).order_by("-created_at")

    search = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()

    if search:
        products = products.filter(
            Q(name__icontains=search)
            | Q(sku__icontains=search)
            | Q(category__name__icontains=search)
        )

    if status == "active":
        products = products.filter(is_active=True)

    elif status == "inactive":
        products = products.filter(is_active=False)

    elif status == "low_stock":
        products = products.filter(
            stock_quantity__lte=5,
            stock_quantity__gt=0,
        )

    elif status == "out_of_stock":
        products = products.filter(stock_quantity=0)

    page_obj = Paginator(products, 12).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "manager_dashboard/section.html",
        {
            "section": "products",
            "page_title": "Product Management",
            "products": page_obj.object_list,
            "page_obj": page_obj,
            "search": search,
            "selected_status": status,
        },
    )


# =========================================================
# PRODUCT CREATE
# =========================================================

@manager_required(
    "can_add_products",
    "can_manage_products",
)
def manager_product_create(request):

    form = AdminProductForm(
        request.POST or None,
        request.FILES or None,
    )

    image_formset = ProductImageFormSet(
        request.POST or None,
        request.FILES or None,
        instance=Product(),
    )

    if request.method == "POST":

        if form.is_valid() and image_formset.is_valid():

            with transaction.atomic():

                product = form.save()

                image_formset.instance = product
                image_formset.save()

            messages.success(
                request,
                "Product created successfully."
            )

            return redirect("manager_products")

    return render(
        request,
        "manager_dashboard/form.html",
        {
            "page_title": "Add Product",
            "form": form,
            "image_formset": image_formset,
            "submit_label": "Create Product",
        },
    )


# =========================================================
# PRODUCT EDIT
# =========================================================

@manager_required(
    "can_edit_products",
    "can_manage_products",
)
def manager_product_edit(request, product_id):

    product = get_object_or_404(
        Product,
        pk=product_id,
    )

    form = AdminProductForm(
        request.POST or None,
        request.FILES or None,
        instance=product,
    )

    image_formset = ProductImageFormSet(
        request.POST or None,
        request.FILES or None,
        instance=product,
    )

    if request.method == "POST":

        if form.is_valid() and image_formset.is_valid():

            with transaction.atomic():

                form.save()
                image_formset.save()

            messages.success(
                request,
                "Product updated successfully."
            )

            return redirect("manager_products")

    return render(
        request,
        "manager_dashboard/form.html",
        {
            "page_title": "Edit Product",
            "form": form,
            "image_formset": image_formset,
            "submit_label": "Save Changes",
        },
    )


# =========================================================
# PRODUCT DELETE
# =========================================================

@manager_required(
    "can_delete_products",
    "can_manage_products",
)
@require_POST
def manager_product_delete(request, product_id):

    product = get_object_or_404(
        Product,
        pk=product_id,
    )

    name = product.name

    try:
        product.delete()

        messages.success(
            request,
            f"{name} was deleted successfully."
        )

    except ProtectedError:
        messages.error(
            request,
            "This product cannot be deleted because it is linked to existing records."
        )

    return redirect("manager_products")


# =========================================================
# INVENTORY
# =========================================================

@manager_required(
    "can_view_inventory",
    "can_manage_products",
)
def manager_inventory(request):

    products = Product.objects.select_related(
        "category"
    ).order_by("stock_quantity", "name")

    return render(
        request,
        "manager_dashboard/section.html",
        {
            "section": "inventory",
            "page_title": "Inventory Management",
            "products": products,
            "low_stock_count": products.filter(
                stock_quantity__lte=5,
                stock_quantity__gt=0,
            ).count(),
            "out_of_stock_count": products.filter(
                stock_quantity=0,
            ).count(),
        },
    )


@manager_required(
    "can_edit_inventory",
    "can_manage_products",
)
@require_POST
def manager_update_stock(request, product_id):

    product = get_object_or_404(
        Product,
        pk=product_id,
    )

    try:
        quantity = int(
            request.POST.get("stock_quantity", "")
        )

        if quantity < 0:
            raise ValueError

    except (TypeError, ValueError):

        messages.error(
            request,
            "Enter a valid stock quantity."
        )

        return redirect("manager_inventory")

    product.stock_quantity = quantity

    product.save(
        update_fields=["stock_quantity", "updated_at"]
    )

    messages.success(
        request,
        f"Stock updated for {product.name}."
    )

    return redirect("manager_inventory")


# =========================================================
# CATEGORY LIST
# =========================================================

@manager_required(
    "can_view_categories",
    "can_manage_categories",
)
def manager_categories(request):

    categories = Category.objects.annotate(
        product_count=Count("products", distinct=True)
    ).select_related(
        "parent"
    ).order_by("name")

    return render(
        request,
        "manager_dashboard/section.html",
        {
            "section": "categories",
            "page_title": "Category Management",
            "categories": categories,
        },
    )


# =========================================================
# CATEGORY CREATE
# =========================================================

@manager_required(
    "can_add_categories",
    "can_manage_categories",
)
def manager_category_create(request):

    form = AdminCategoryForm(
        request.POST or None,
        request.FILES or None,
    )

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Category created successfully."
        )

        return redirect("manager_categories")

    return render(
        request,
        "manager_dashboard/form.html",
        {
            "page_title": "Add Category",
            "form": form,
            "submit_label": "Create Category",
        },
    )


# =========================================================
# CATEGORY EDIT
# =========================================================

@manager_required(
    "can_edit_categories",
    "can_manage_categories",
)
def manager_category_edit(request, category_id):

    category = get_object_or_404(
        Category,
        pk=category_id,
    )

    form = AdminCategoryForm(
        request.POST or None,
        request.FILES or None,
        instance=category,
    )

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Category updated successfully."
        )

        return redirect("manager_categories")

    return render(
        request,
        "manager_dashboard/form.html",
        {
            "page_title": "Edit Category",
            "form": form,
            "submit_label": "Save Changes",
        },
    )


# =========================================================
# CATEGORY DELETE
# =========================================================

@manager_required(
    "can_delete_categories",
    "can_manage_categories",
)
@require_POST
def manager_category_delete(request, category_id):

    category = get_object_or_404(
        Category,
        pk=category_id,
    )

    name = category.name

    try:
        category.delete()

        messages.success(
            request,
            f"{name} was deleted successfully."
        )

    except ProtectedError:
        messages.error(
            request,
            "This category cannot be deleted while products or subcategories are linked to it."
        )

    return redirect("manager_categories")


# =========================================================
# ORDER LIST
# =========================================================

@manager_required(
    "can_view_orders",
    "can_manage_orders",
)
def manager_orders(request):

    orders = Order.objects.select_related(
        "customer"
    ).order_by("-created_at")

    search = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()

    if search:
        orders = orders.filter(
            Q(order_number__icontains=search)
            | Q(recipient_name__icontains=search)
            | Q(email__icontains=search)
            | Q(customer__email__icontains=search)
        )

    if status in dict(Order.Status.choices):
        orders = orders.filter(status=status)

    page_obj = Paginator(orders, 12).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "manager_dashboard/section.html",
        {
            "section": "orders",
            "page_title": "Order Management",
            "orders": page_obj.object_list,
            "page_obj": page_obj,
            "status_choices": Order.Status.choices,
            "selected_status": status,
            "search": search,
        },
    )


# =========================================================
# ORDER DETAIL
# =========================================================

@manager_required(
    "can_view_orders",
    "can_manage_orders",
)
def manager_order_detail(request, order_id):

    order = get_object_or_404(
        Order.objects.select_related(
            "customer"
        ).prefetch_related("items"),
        pk=order_id,
    )

    return render(
        request,
        "manager_dashboard/section.html",
        {
            "section": "order_detail",
            "page_title": f"Order {order.order_number}",
            "order": order,
            "items": order.items.all(),
            "status_choices": Order.Status.choices,
        },
    )


# =========================================================
# ORDER STATUS UPDATE
# =========================================================

@manager_required(
    "can_edit_orders",
    "can_manage_orders",
)
@require_POST
@transaction.atomic
def manager_update_order_status(request, order_id):

    order = get_object_or_404(
        Order.objects.select_for_update(),
        pk=order_id,
    )

    new_status = request.POST.get("status", "")

    if new_status not in dict(Order.Status.choices):

        messages.error(
            request,
            "Please select a valid order status."
        )

        return redirect(
            "manager_order_detail",
            order_id=order.pk,
        )

    if order.status in [
        Order.Status.CANCELLED,
        Order.Status.DELIVERED,
    ]:

        messages.error(
            request,
            "This order is already in a final status."
        )

        return redirect(
            "manager_order_detail",
            order_id=order.pk,
        )

    order.status = new_status

    order.save(
        update_fields=["status", "updated_at"]
    )

    messages.success(
        request,
        "Order status updated successfully."
    )

    return redirect(
        "manager_order_detail",
        order_id=order.pk,
    )


# =========================================================
# ORDER INVOICE
# =========================================================

@manager_required(
    "can_view_orders",
    "can_manage_orders",
)
def manager_order_invoice(request, order_id):

    order = get_object_or_404(
        Order.objects.select_related(
            "customer"
        ).prefetch_related("items"),
        pk=order_id,
    )

    return render(
        request,
        "dashboard/orders/order_invoice.html",
        {
            "order": order,
            "items": order.items.all(),
            "printed_at": timezone.now(),
        },
    )


# =========================================================
# CUSTOMER LIST
# =========================================================

@manager_required(
    "can_view_customers",
    "can_manage_customers",
)
def manager_customers(request):

    customers = UserModel.objects.filter(
        role=User.Role.CUSTOMER
    ).annotate(
        order_count=Count("orders")
    ).order_by("-date_joined")

    search = request.GET.get("q", "").strip()

    if search:
        customers = customers.filter(
            Q(first_name__icontains=search)
            | Q(last_name__icontains=search)
            | Q(email__icontains=search)
            | Q(phone__icontains=search)
        )

    page_obj = Paginator(customers, 12).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "manager_dashboard/section.html",
        {
            "section": "customers",
            "page_title": "Customer Management",
            "customers": page_obj.object_list,
            "page_obj": page_obj,
            "search": search,
        },
    )


# =========================================================
# CUSTOMER DETAIL AND ORDER HISTORY
# =========================================================

@manager_required(
    "can_view_customers",
    "can_manage_customers",
)
def manager_customer_detail(request, customer_id):

    customer = get_object_or_404(
        UserModel,
        pk=customer_id,
        role=User.Role.CUSTOMER,
    )

    orders = Order.objects.filter(
        customer=customer
    ).order_by("-created_at")

    return render(
        request,
        "manager_dashboard/section.html",
        {
            "section": "customer_detail",
            "page_title": "Customer Details",
            "customer": customer,
            "orders": orders,
        },
    )


# =========================================================
# CUSTOMER INQUIRIES
# =========================================================

@manager_required(
    "can_view_inquiries",
    "can_manage_customers",
)
def manager_inquiries(request):

    inquiries = ContactMessage.objects.order_by(
        "-created_at"
    )

    page_obj = Paginator(inquiries, 12).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "manager_dashboard/section.html",
        {
            "section": "inquiries",
            "page_title": "Customer Inquiries",
            "inquiries": page_obj.object_list,
            "page_obj": page_obj,
        },
    )


# =========================================================
# REPORTS
# =========================================================

@manager_required("can_view_reports")
def manager_reports(request):

    today = timezone.localdate()

    today_orders = Order.objects.filter(
        created_at__date=today
    )

    valid_orders = Order.objects.exclude(
        status=Order.Status.CANCELLED
    )

    revenue = valid_orders.aggregate(
        total=Sum("total_amount")
    )["total"] or 0

    best_sellers = (
        OrderItem.objects
        .filter(order__in=valid_orders)
        .values("product_name")
        .annotate(
            units_sold=Sum("quantity"),
            revenue=Sum("line_total"),
        )
        .order_by("-units_sold")[:10]
    )

    return render(
        request,
        "manager_dashboard/section.html",
        {
            "section": "reports",
            "page_title": "Sales & Performance Reports",
            "today_order_count": today_orders.count(),
            "total_orders": valid_orders.count(),
            "revenue": revenue,
            "best_sellers": best_sellers,
        },
    )


# =========================================================
# MANAGER PROFILE
# =========================================================

@login_required
def manager_profile(request):

    if request.user.role != User.Role.MANAGER:
        return redirect("home")

    permissions = get_manager_permissions(request.user)
    request.manager_permissions = permissions

    if request.method == "POST":

        request.user.first_name = request.POST.get(
            "first_name",
            request.user.first_name,
        ).strip()

        request.user.last_name = request.POST.get(
            "last_name",
            request.user.last_name,
        ).strip()

        request.user.phone = request.POST.get(
            "phone",
            request.user.phone,
        ).strip()

        request.user.save(
            update_fields=[
                "first_name",
                "last_name",
                "phone",
            ]
        )

        messages.success(
            request,
            "Profile updated successfully."
        )

        return redirect("manager_profile")

    return render(
        request,
        "manager_dashboard/section.html",
        {
            "section": "profile",
            "page_title": "My Manager Account",
            "permissions": permissions,
        },
    )


# =========================================================
# CHANGE PASSWORD
# =========================================================

@login_required
def manager_password(request):

    if request.user.role != User.Role.MANAGER:
        return redirect("home")

    form = PasswordChangeForm(
        user=request.user,
        data=request.POST or None,
    )

    if request.method == "POST" and form.is_valid():

        user = form.save()
        update_session_auth_hash(request, user)

        messages.success(
            request,
            "Password changed successfully."
        )

        return redirect("manager_profile")

    return render(
        request,
        "manager_dashboard/form.html",
        {
            "page_title": "Change Password",
            "form": form,
            "submit_label": "Update Password",
        },
    )
