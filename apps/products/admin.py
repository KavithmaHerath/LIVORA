from django.contrib import admin

from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "sku",
        "category",
        "formatted_price",
        "stock_quantity",
        "is_active",
        "is_featured",
    )

    list_filter = (
        "category",
        "is_active",
        "is_featured",
    )

    search_fields = (
        "name",
        "sku",
        "description",
    )

    list_editable = (
        "stock_quantity",
        "is_active",
        "is_featured",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    @admin.display(description="Price", ordering="price")
    def formatted_price(self, obj):
        return f"LKR {obj.price:,.2f}".rstrip("0").rstrip(".")