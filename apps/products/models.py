
from django.db import models
from django.core.validators import MinValueValidator

from django.utils.text import slugify

from apps.categories.models import Category


class Product(models.Model):

    name = models.CharField(max_length=200)

    slug = models.SlugField(
        max_length=220,
        unique=True,
        blank=True
    )

    sku = models.CharField(
        max_length=60,
        unique=True
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products"
    )

    short_description = models.CharField(
        max_length=300,
        blank=True
    )

    description = models.TextField()

    specifications = models.TextField(
        blank=True,
        help_text="Enter one specification per line."
    )

    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    compare_at_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)]
    )

    # Main uploaded product image.
    image = models.ImageField(
        upload_to="products/",
        blank=True,
        null=True
    )

    # Optional alternative image URL.
    image_url = models.URLField(
        max_length=1000,
        blank=True,
        null=True
    )

    stock_quantity = models.PositiveIntegerField(
        default=0
    )

    is_active = models.BooleanField(
        default=True
    )

    is_featured = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        db_table = "livora_products"
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):

        if not self.slug:
            base_slug = slugify(self.name) or "product"
            slug = base_slug
            counter = 1

            while Product.objects.filter(
                slug=slug
            ).exclude(pk=self.pk).exists():

                slug = f"{base_slug}-{counter}"
                counter += 1

            self.slug = slug

        super().save(*args, **kwargs)

    @property
    def display_image_url(self):
        """
        Uploaded image takes priority.
        Falls back to the saved image URL.
        """

        if self.image:
            try:
                return self.image.url
            except ValueError:
                pass

        return self.image_url or ""

    @property
    def is_in_stock(self):
        return self.stock_quantity > 0

    @property
    def discount_percentage(self):

        if (
            self.compare_at_price
            and self.compare_at_price > self.price
        ):
            discount = (
                (self.compare_at_price - self.price)
                / self.compare_at_price
            ) * 100

            return round(discount)

        return 0

    def __str__(self):
        return self.name


class ProductImage(models.Model):
    """
    Additional product gallery images.

    Supports direct image uploads and optional
    external image URLs.
    """

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="gallery_images"
    )

    # Additional uploaded image.
    image = models.ImageField(
        upload_to="products/gallery/",
        blank=True,
        null=True
    )

    # Optional alternative image URL.
    image_url = models.URLField(
        max_length=1000,
        blank=True,
        null=True
    )

    alt_text = models.CharField(
        max_length=200,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        db_table = "livora_product_images"
        ordering = ["created_at"]

    @property
    def display_image_url(self):
        """
        Uploaded image takes priority.
        Falls back to the saved image URL.
        """

        if self.image:
            try:
                return self.image.url
            except ValueError:
                pass

        return self.image_url or ""

    def __str__(self):
        return f"Image for {self.product.name}"
