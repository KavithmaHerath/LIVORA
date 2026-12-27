from django.db import models


class WebsiteBanner(models.Model):
    """Homepage and promotional banners."""

    class BannerType(models.TextChoices):
        HOMEPAGE = "HOMEPAGE", "Homepage Banner"
        PROMOTIONAL = "PROMOTIONAL", "Promotional Banner"

    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)

    banner_type = models.CharField(
        max_length=20,
        choices=BannerType.choices,
        default=BannerType.HOMEPAGE,
        db_index=True,
    )

    image = models.ImageField(
        upload_to="website/banners/"
    )

    button_text = models.CharField(max_length=60, blank=True)
    button_url = models.CharField(max_length=500, blank=True)

    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)

    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "livora_website_banners"
        ordering = ["display_order", "-created_at"]

    def __str__(self):
        return self.title


class HomePageSection(models.Model):
    """Controls homepage section headings and visibility."""

    class SectionType(models.TextChoices):
        FEATURED_PRODUCTS = "FEATURED_PRODUCTS", "Featured Products"
        NEW_ARRIVALS = "NEW_ARRIVALS", "New Arrivals"
        BEST_SELLERS = "BEST_SELLERS", "Best Sellers"
        CATEGORIES = "CATEGORIES", "Featured Categories"
        SPECIAL_OFFERS = "SPECIAL_OFFERS", "Special Offers"
        REVIEWS = "REVIEWS", "Customer Reviews"
        NEWSLETTER = "NEWSLETTER", "Newsletter"

    section_type = models.CharField(
        max_length=30,
        choices=SectionType.choices,
        unique=True,
    )

    heading = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)

    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "livora_homepage_sections"
        ordering = ["display_order"]

    def __str__(self):
        return self.heading


class WebsiteContent(models.Model):
    """
    Stores editable store, About Us, contact and footer information.

    LIVORA uses one website content record.
    """

    # STORE INFORMATION
    store_name = models.CharField(
        max_length=150,
        default="LIVORA",
    )

    store_tagline = models.CharField(
        max_length=255,
        blank=True,
    )

    store_logo = models.ImageField(
        upload_to="website/store/",
        blank=True,
        null=True,
    )

    store_email = models.EmailField(blank=True)
    store_phone = models.CharField(max_length=30, blank=True)
    store_address = models.TextField(blank=True)

    business_registration = models.CharField(
        max_length=100,
        blank=True,
    )

    # ABOUT US
    about_heading = models.CharField(
        max_length=200,
        default="About LIVORA",
    )

    about_introduction = models.TextField(blank=True)
    company_story = models.TextField(blank=True)
    mission = models.TextField(blank=True)
    vision = models.TextField(blank=True)
    why_choose_us = models.TextField(blank=True)

    brand_values = models.TextField(
        blank=True,
        help_text="Enter one value per line.",
    )

    team_information = models.TextField(blank=True)

    about_image = models.ImageField(
        upload_to="website/about/",
        blank=True,
        null=True,
    )

    # CONTACT INFORMATION
    contact_heading = models.CharField(
        max_length=200,
        default="Contact Us",
    )

    contact_description = models.TextField(blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=30, blank=True)
    contact_address = models.TextField(blank=True)

    business_hours = models.TextField(
        blank=True,
        help_text="Enter business hours, one line at a time.",
    )

    map_embed_url = models.URLField(blank=True)

    # FOOTER CONTENT
    footer_description = models.TextField(blank=True)

    footer_copyright = models.CharField(
        max_length=255,
        default="© LIVORA. All rights reserved.",
    )

    footer_email = models.EmailField(blank=True)
    footer_phone = models.CharField(max_length=30, blank=True)

    # SOCIAL MEDIA
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    pinterest_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "livora_website_content"
        verbose_name = "Website Content"
        verbose_name_plural = "Website Content"

    def save(self, *args, **kwargs):
        # Keep only one website content record.
        self.pk = 1
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.store_name} Website Content"

    @classmethod
    def get_content(cls):
        """Return the website content record or create defaults."""
        content, created = cls.objects.get_or_create(pk=1)
        return content


# ==========================================================
# NEWSLETTER SUBSCRIBERS
# ==========================================================

class NewsletterSubscriber(models.Model):
    """
    Stores email addresses submitted through the public
    LIVORA homepage newsletter form.
    """

    email = models.EmailField(
        unique=True,
        db_index=True,
    )

    is_active = models.BooleanField(
        default=True,
    )

    subscribed_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        db_table = "livora_newsletter_subscribers"
        ordering = ["-subscribed_at"]
        verbose_name = "Newsletter Subscriber"
        verbose_name_plural = "Newsletter Subscribers"

    def __str__(self):
        return self.email
