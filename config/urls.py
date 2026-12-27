
"""
URL configuration for LIVORA.

Main URL configuration:
- Public website
- Authentication and accounts
- Product shop and categories
- Shopping cart and wishlist
- Orders and checkout
- Admin dashboard
- Contact pages
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [

    # ==================================================
    # DJANGO ADMINISTRATION
    # ==================================================

    # Django's built-in administration site.
    path(
        "django-admin/",
        admin.site.urls
    ),


    # ==================================================
    # ADMIN DASHBOARD
    # ==================================================

    # Custom LIVORA administration dashboard.
    # URL: /dashboard/admin/
    path(
        "dashboard/",
        include("apps.dashboard.urls")
    ),


    # ==================================================
    # PUBLIC PRODUCT SHOP
    # ==================================================

    # Product catalogue and product details.
    # URL: /shop/
    # URL: /shop/product/product-slug/
    path(
        "shop/",
        include("apps.products.urls")
    ),


    # ==================================================
    # CATEGORY MANAGEMENT
    # ==================================================

    # Category-related pages.
    # URL: /categories/
    path(
        "categories/",
        include("apps.categories.urls")
    ),


    # ==================================================
    # PUBLIC WEBSITE
    # ==================================================

    # Homepage and About Us.
    # URL: /
    path(
        "",
        include("apps.website.urls")
    ),


    # ==================================================
    # ACCOUNTS AND AUTHENTICATION
    # ==================================================

    # Login, registration, logout and account dashboards.
    path(
        "",
        include("apps.accounts.urls")
    ),


    # ==================================================
    # CONTACT
    # ==================================================

    # Contact page and contact form.
    # URL: /contact/
    path(
        "contact/",
        include(
            ("apps.contact.urls", "contact"),
            namespace="contact"
        )
    ),


    # ==================================================
    # SHOPPING CART
    # ==================================================

    # Customer shopping cart.
    # URL: /cart/
    path(
        "cart/",
        include("apps.cart.urls")
    ),


    # ==================================================
    # CUSTOMER WISHLIST
    # ==================================================

    # Customer saved products.
    # URL: /wishlist/
    path(
        "wishlist/",
        include("apps.wishlist.urls")
    ),


    # ==================================================
    # ORDERS AND CHECKOUT
    # ==================================================

    # Checkout, order history and receipts.
    # URL: /orders/
    path(
        "orders/",
        include("apps.orders.urls")
    ),

]


# ==================================================
# DEVELOPMENT MEDIA FILE SERVING
# ==================================================

# Serve uploaded images and other media during development.
# Do not use this configuration as production media storage.

if settings.DEBUG:

    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
