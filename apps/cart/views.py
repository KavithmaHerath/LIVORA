from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction

from .models import CartItem
from apps.products.models import Product


# --------------------------------------------------
# DISPLAY CUSTOMER CART
# --------------------------------------------------

@login_required
def cart_detail(request):

    cart_items = CartItem.objects.filter(
        user=request.user
    ).select_related(
        "product",
        "product__category"
    )

    subtotal = sum(
        (item.total_price for item in cart_items),
        start=0
    )

    context = {
        "cart_items": cart_items,
        "subtotal": subtotal,
        "item_count": sum(item.quantity for item in cart_items),
    }

    return render(
        request,
        "cart/cart_detail.html",
        context
    )


# --------------------------------------------------
# ADD PRODUCT TO CART
# --------------------------------------------------

@login_required
@require_POST
def add_to_cart(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id,
        is_active=True,
        category__is_active=True
    )

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity < 1:
        messages.error(request, "Please select a valid quantity.")
        return redirect("products:product_detail", slug=product.slug)

    if product.stock_quantity < 1:
        messages.error(request, "This product is currently out of stock.")
        return redirect("products:product_detail", slug=product.slug)

    with transaction.atomic():

        cart_item, created = CartItem.objects.select_for_update().get_or_create(
            user=request.user,
            product=product,
            defaults={"quantity": quantity}
        )

        if not created:

            new_quantity = cart_item.quantity + quantity

            if new_quantity > product.stock_quantity:

                messages.error(
                    request,
                    f"Only {product.stock_quantity} units are currently available."
                )

                return redirect("cart:cart_detail")

            cart_item.quantity = new_quantity
            cart_item.save(update_fields=["quantity", "updated_at"])

        elif quantity > product.stock_quantity:

            cart_item.delete()

            messages.error(
                request,
                f"Only {product.stock_quantity} units are currently available."
            )

            return redirect("products:product_detail", slug=product.slug)

    messages.success(
        request,
        f"{product.name} was added to your cart."
    )

    return redirect("cart:cart_detail")


# --------------------------------------------------
# UPDATE CART QUANTITY
# --------------------------------------------------

@login_required
@require_POST
def update_cart(request, item_id):

    cart_item = get_object_or_404(
        CartItem,
        id=item_id,
        user=request.user
    )

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        messages.error(request, "Please enter a valid quantity.")
        return redirect("cart:cart_detail")

    if quantity < 1:
        messages.error(request, "Quantity must be at least one.")

    elif quantity > cart_item.product.stock_quantity:

        messages.error(
            request,
            f"Only {cart_item.product.stock_quantity} units are available."
        )

    else:

        cart_item.quantity = quantity

        cart_item.save(
            update_fields=["quantity", "updated_at"]
        )

        messages.success(
            request,
            "Cart quantity updated."
        )

    return redirect("cart:cart_detail")


# --------------------------------------------------
# REMOVE ITEM FROM CART
# --------------------------------------------------

@login_required
@require_POST
def remove_from_cart(request, item_id):

    cart_item = get_object_or_404(
        CartItem,
        id=item_id,
        user=request.user
    )

    product_name = cart_item.product.name

    cart_item.delete()

    messages.success(
        request,
        f"{product_name} was removed from your cart."
    )

    return redirect("cart:cart_detail")