from django.conf import settings
from django.db import models
from django.db.models import UniqueConstraint


class WishlistItem(models.Model):
    """
    Stores products saved by customers.

    A customer can save each product only once.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wishlist_items",
    )

    product = models.ForeignKey(
        "products.Product",
        on_delete=models.CASCADE,
        related_name="wishlist_items",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "livora_wishlist_items"
        ordering = ["-created_at"]

        constraints = [
            UniqueConstraint(
                fields=["user", "product"],
                name="unique_user_wishlist_product",
            ),
        ]

        verbose_name = "Wishlist Item"
        verbose_name_plural = "Wishlist Items"

    def __str__(self):
        return f"{self.user.email} - {self.product.name}"