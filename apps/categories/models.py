
from django.db import models
from django.utils.text import slugify


class Category(models.Model):

    name = models.CharField(
        max_length=120,
        unique=True
    )

    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        related_name="subcategories",
        blank=True,
        null=True
    )

    slug = models.SlugField(
        max_length=140,
        unique=True,
        blank=True
    )

    description = models.TextField(
        blank=True
    )

    # Existing uploaded image field - retained for old records.
    image = models.ImageField(
        upload_to="categories/",
        blank=True,
        null=True
    )

    # New image URL field.
    image_url = models.URLField(
        max_length=1000,
        blank=True,
        null=True
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "livora_categories"
        ordering = ["name"]
        verbose_name_plural = "Categories"

    def save(self, *args, **kwargs):

        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1

            while Category.objects.filter(
                slug=slug
            ).exclude(pk=self.pk).exists():

                slug = f"{base_slug}-{counter}"
                counter += 1

            self.slug = slug

        super().save(*args, **kwargs)

    @property
    def display_image_url(self):
        if self.image_url:
            return self.image_url

        if self.image:
            try:
                return self.image.url
            except ValueError:
                return ""

        return ""

    def __str__(self):
        return self.name
