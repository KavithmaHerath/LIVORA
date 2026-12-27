from django.contrib import admin

from .models import CartItem


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "product",
        "quantity",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "user__email",
        "product__name",
        "product__sku",
    )

    list_filter = (
        "created_at",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )