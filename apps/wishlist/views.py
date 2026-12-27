from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST

from .models import WishlistItem
from apps.products.models import Product
from apps.cart.models import CartItem


# --------------------------------------------------
# DISPLAY WISHLIST
# --------------------------------------------------

@login_required
def wishlist_detail(request):

    wishlist_items = WishlistItem.objects.filter(
        user=request.user,
        product__is_active=True,
        product__category__is_active=True
    ).select_related(
        "product",
        "product__category"
    )

    return render(
        request,
        "wishlist/wishlist_detail.html",
        {"wishlist_items": wishlist_items}
    )


# --------------------------------------------------
# ADD PRODUCT TO WISHLIST
# --------------------------------------------------

@login_required
@require_POST
def add_to_wishlist(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id,
        is_active=True,
        category__is_active=True
    )

    wishlist_item, created = WishlistItem.objects.get_or_create(
        user=request.user,
        product=product
    )

    if created:

        messages.success(
            request,
            f"{product.name} was added to your wishlist."
        )

    else:

        messages.info(
            request,
            "This product is already in your wishlist."
        )

    return redirect("wishlist:wishlist_detail")


# --------------------------------------------------
# REMOVE PRODUCT FROM WISHLIST
# --------------------------------------------------

@login_required
@require_POST
def remove_from_wishlist(request, item_id):

    wishlist_item = get_object_or_404(
        WishlistItem,
        id=item_id,
        user=request.user
    )

    product_name = wishlist_item.product.name

    wishlist_item.delete()

    messages.success(
        request,
        f"{product_name} was removed from your wishlist."
    )

    return redirect("wishlist:wishlist_detail")


# --------------------------------------------------
# MOVE WISHLIST PRODUCT TO CART
# --------------------------------------------------

@login_required
@require_POST
def move_to_cart(request, item_id):

    wishlist_item = get_object_or_404(
        WishlistItem.objects.select_related("product"),
        id=item_id,
        user=request.user
    )

    product = wishlist_item.product

    if not product.is_active or not product.category.is_active:

        messages.error(
            request,
            "This product is no longer available."
        )

        return redirect("wishlist:wishlist_detail")

    if product.stock_quantity < 1:

        messages.error(
            request,
            "This product is currently out of stock."
        )

        return redirect("wishlist:wishlist_detail")

    cart_item, created = CartItem.objects.get_or_create(
        user=request.user,
        product=product,
        defaults={"quantity": 1}
    )

    if not created:

        if cart_item.quantity + 1 > product.stock_quantity:

            messages.error(
                request,
                "There is not enough stock to add another unit."
            )

            return redirect("wishlist:wishlist_detail")

        cart_item.quantity += 1

        cart_item.save(
            update_fields=["quantity", "updated_at"]
        )

    wishlist_item.delete()

    messages.success(
        request,
        f"{product.name} was moved to your cart."
    )

    return redirect("cart:cart_detail")