
from django.db.models import Q, Sum, F, Value, IntegerField
from django.db.models.functions import Coalesce
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone
from django.core.validators import validate_email
from django.core.exceptions import ValidationError

from apps.categories.models import Category
from apps.products.models import Product
from apps.reviews.models import Review

from .models import (
    WebsiteBanner,
    HomePageSection,
    WebsiteContent,
    NewsletterSubscriber,
)


# ==========================================================
# HERO FALLBACK SLIDES
# ==========================================================

DEFAULT_HERO_SLIDES = [
    {
        "eyebrow": "THOUGHTFUL HOME & LIVING",
        "title": "Make Room for Beautiful Living.",
        "subtitle": "Little details. Lovely spaces.",
        "description": (
            "Discover thoughtfully selected pieces that bring "
            "comfort, character and beauty to your everyday spaces."
        ),
        "image_url": (
            "https://images.unsplash.com/photo-1600210492486-724fe5c67fb0"
            "?auto=format&fit=crop&w=1800&q=85"
        ),
        "image_alt": "Warm and elegant contemporary living room",
        "button_text": "Explore Collection",
        "button_url": "",
    },
    {
        "eyebrow": "A MORE BEAUTIFUL EVERYDAY",
        "title": "Details That Make a Difference.",
        "subtitle": "Create a space that feels like you.",
        "description": (
            "Find considered home accents and everyday essentials "
            "to make your surroundings feel more personal."
        ),
        "image_url": (
            "https://images.unsplash.com/photo-1616486338812-3dadae4b4ace"
            "?auto=format&fit=crop&w=1800&q=85"
        ),
        "image_alt": "Soft neutral home interior with carefully chosen decor",
        "button_text": "Discover More",
        "button_url": "",
    },
    {
        "eyebrow": "COMFORT MEETS CHARACTER",
        "title": "A Little More Comfort.",
        "subtitle": "A lot more personality.",
        "description": (
            "Bring warmth and character into the rooms where "
            "your everyday moments happen."
        ),
        "image_url": (
            "https://images.unsplash.com/photo-1600607687939-ce8a6c25118c"
            "?auto=format&fit=crop&w=1800&q=85"
        ),
        "image_alt": "Bright and welcoming modern home interior",
        "button_text": "Shop the Collection",
        "button_url": "",
    },
    {
        "eyebrow": "YOUR HOME, YOUR STORY",
        "title": "Find Your Kind of Beautiful.",
        "subtitle": "Make every corner feel special.",
        "description": (
            "Explore lovely pieces selected to help make "
            "your home feel welcoming, thoughtful and uniquely yours."
        ),
        "image_url": (
            "https://images.unsplash.com/photo-1618221195710-dd6b41faaea6"
            "?auto=format&fit=crop&w=1800&q=85"
        ),
        "image_alt": "Beautifully styled bright home and living space",
        "button_text": "Explore LIVORA",
        "button_url": "",
    },
]


# ==========================================================
# ACTIVE WEBSITE BANNERS
# ==========================================================

def get_active_banners(banner_type=None):
    """
    Return banners that are active and within their scheduled dates.
    """

    now = timezone.now()

    banners = WebsiteBanner.objects.filter(
        is_active=True
    ).filter(
        Q(starts_at__isnull=True) | Q(starts_at__lte=now)
    ).filter(
        Q(ends_at__isnull=True) | Q(ends_at__gte=now)
    )

    if banner_type:
        banners = banners.filter(banner_type=banner_type)

    return banners.order_by(
        "display_order",
        "-created_at",
    )


# ==========================================================
# PREPARE HERO SLIDES
# ==========================================================

def get_homepage_hero_slides(homepage_banners):
    """
    Prepare up to four homepage slides.

    Active homepage banners are used first.
    Default slides fill any remaining spaces.
    """

    hero_slides = []

    for banner in homepage_banners[:4]:

        image_url = ""

        if banner.image:
            try:
                image_url = banner.image.url
            except (ValueError, AttributeError):
                image_url = ""

        hero_slides.append({
            "eyebrow": "THE LIVORA COLLECTION",
            "title": banner.title or "Make Room for Beautiful Living.",
            "subtitle": banner.subtitle or "",
            "description": banner.description or "",
            "image": None,
            "image_url": image_url,
            "image_alt": banner.title or "LIVORA home and living collection",
            "button_text": banner.button_text or "Explore Collection",
            "button_url": banner.button_url or "",
        })

    for default_slide in DEFAULT_HERO_SLIDES:

        if len(hero_slides) >= 4:
            break

        hero_slides.append(default_slide.copy())

    return hero_slides[:4]


# ==========================================================
# HOMEPAGE SECTION SETTINGS
# ==========================================================

def get_homepage_sections():
    """
    Prepare homepage section settings.

    If no homepage sections have been configured in the admin,
    all homepage sections are displayed by default.

    Once sections are configured, their active status controls
    which sections appear.
    """

    section_definitions = {
        "CATEGORIES": {
            "heading": "Explore by Category",
            "subtitle": (
                "Find the little details that make a house feel like home."
            ),
        },

        "FEATURED_PRODUCTS": {
            "heading": "Our Thoughtful Selection",
            "subtitle": (
                "Beautiful pieces chosen to make everyday living special."
            ),
        },

        "NEW_ARRIVALS": {
            "heading": "Fresh Finds for Your Home",
            "subtitle": "Discover the latest additions to LIVORA.",
        },

        "BEST_SELLERS": {
            "heading": "Our Bestselling Pieces",
            "subtitle": (
                "Discover the products customers are choosing and loving."
            ),
        },

        "SPECIAL_OFFERS": {
            "heading": "A Little Something Special",
            "subtitle": "Explore selected pieces at special prices.",
        },

        "REVIEWS": {
            "heading": "Kind Words from Our Customers",
            "subtitle": (
                "A little inspiration from homes in our community."
            ),
        },
    }

    all_sections = HomePageSection.objects.all()
    configured_sections = all_sections.exists()

    active_sections = {
        section.section_type: section
        for section in all_sections.filter(is_active=True)
    }

    result = {}

    for section_type, defaults in section_definitions.items():

        section = active_sections.get(section_type)

        result[section_type.lower()] = {
            "show": not configured_sections or section is not None,

            "heading": (
                section.heading
                if section and section.heading
                else defaults["heading"]
            ),

            "subtitle": (
                section.subtitle
                if section and section.subtitle
                else defaults["subtitle"]
            ),
        }

    return result


# ==========================================================
# HOMEPAGE
# ==========================================================

def home_page(request):
    """
    Display the LIVORA public homepage.
    """

    content = WebsiteContent.get_content()

    # ------------------------------------------------------
    # Homepage banners and hero slides
    # ------------------------------------------------------

    homepage_banners = get_active_banners(
        WebsiteBanner.BannerType.HOMEPAGE
    )

    hero_slides = get_homepage_hero_slides(
        homepage_banners
    )

    # ------------------------------------------------------
    # Promotional banners
    # ------------------------------------------------------

    promotional_banners = get_active_banners(
        WebsiteBanner.BannerType.PROMOTIONAL
    )

    # ------------------------------------------------------
    # Homepage section settings
    # ------------------------------------------------------

    home_sections = get_homepage_sections()

    # ------------------------------------------------------
    # Active categories - display up to 5
    # ------------------------------------------------------

    featured_categories = Category.objects.filter(
        is_active=True
    ).order_by(
        "name"
    )[:5]

    # ------------------------------------------------------
    # Featured products - display up to 4
    # ------------------------------------------------------

    featured_products = Product.objects.filter(
        is_active=True,
        is_featured=True,
        stock_quantity__gt=0,
    ).select_related(
        "category"
    ).order_by(
        "-created_at"
    )[:4]

    # ------------------------------------------------------
    # New arrivals - display up to 4
    # ------------------------------------------------------

    new_arrivals = Product.objects.filter(
        is_active=True,
        stock_quantity__gt=0,
    ).select_related(
        "category"
    ).order_by(
        "-created_at"
    )[:4]

    # ------------------------------------------------------
    # Bestsellers - display up to 4
    # ------------------------------------------------------

    best_sellers = Product.objects.filter(
        is_active=True,
        stock_quantity__gt=0,
    ).annotate(
        total_sold=Coalesce(
            Sum("order_items__quantity"),
            Value(0),
            output_field=IntegerField(),
        )
    ).select_related(
        "category"
    ).order_by(
        "-total_sold",
        "-created_at",
    )[:4]

    # ------------------------------------------------------
    # Special offers - display up to 4
    # ------------------------------------------------------

    special_offers = Product.objects.filter(
        is_active=True,
        stock_quantity__gt=0,
        compare_at_price__isnull=False,
        compare_at_price__gt=F("price"),
    ).select_related(
        "category"
    ).order_by(
        "-created_at"
    )[:4]

    # ------------------------------------------------------
    # Approved customer reviews - display up to 6
    # ------------------------------------------------------

    customer_reviews = Review.objects.filter(
        status=Review.Status.APPROVED
    ).select_related(
        "customer",
        "product",
    ).order_by(
        "-created_at"
    )[:6]

    # ------------------------------------------------------
    # Homepage context
    # ------------------------------------------------------

    context = {
        "website_content": content,

        # Hero banners and slides
        "homepage_banners": homepage_banners,
        "hero_slides": hero_slides,

        # Promotional banners
        "promotional_banners": promotional_banners,
        "promo_banners": promotional_banners,

        # Homepage section settings
        "home_sections": home_sections,

        # Categories
        "featured_categories": featured_categories,
        "categories": featured_categories,

        # Products
        "featured_products": featured_products,
        "new_arrivals": new_arrivals,
        "best_sellers": best_sellers,
        "special_offers": special_offers,

        # Customer reviews
        "customer_reviews": customer_reviews,
    }

    return render(
        request,
        "public/home.html",
        context,
    )


# ==========================================================
# ABOUT PAGE
# ==========================================================

def about_page(request):
    """
    Public About Us page.
    """

    return render(
        request,
        "public/about.html",
        {
            "website_content": WebsiteContent.get_content(),
        },
    )


# ==========================================================
# NEWSLETTER SUBSCRIPTION
# ==========================================================

def newsletter_subscribe(request):
    """
    Save a newsletter subscription.

    Accepts POST requests only.
    Validates and normalizes the submitted email address.
    Reactivates an existing inactive subscriber.
    """

    if request.method != "POST":
        return redirect("home")

    email = request.POST.get(
        "email",
        ""
    ).strip().lower()

    # Check that an email address was entered.
    if not email:
        messages.error(
            request,
            "Please enter your email address."
        )
        return redirect("home")

    # Validate the email address.
    try:
        validate_email(email)

    except ValidationError:
        messages.error(
            request,
            "Please enter a valid email address."
        )
        return redirect("home")

    # Find or create the subscriber.
    subscriber, created = NewsletterSubscriber.objects.get_or_create(
        email=email,
        defaults={
            "is_active": True,
        },
    )

    if created:
        messages.success(
            request,
            "Thank you for subscribing to the LIVORA newsletter!"
        )

    elif not subscriber.is_active:

        # Reactivate a previously inactive subscriber.
        subscriber.is_active = True

        subscriber.save(
            update_fields=["is_active"]
        )

        messages.success(
            request,
            "Your LIVORA newsletter subscription has been reactivated!"
        )

    else:
        messages.info(
            request,
            "This email address is already subscribed to the LIVORA newsletter."
        )

    return redirect("home")
