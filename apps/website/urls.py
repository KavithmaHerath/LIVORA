
# ==========================================================
# LIVORA WEBSITE URLS
# ==========================================================

from django.urls import path

from . import views


urlpatterns = [

    # ------------------------------------------------------
    # PUBLIC HOMEPAGE
    # URL: /
    # ------------------------------------------------------

    path(
        "",
        views.home_page,
        name="home",
    ),

    # ------------------------------------------------------
    # ABOUT US PAGE
    # URL: /about/
    # ------------------------------------------------------

    path(
        "about/",
        views.about_page,
        name="about",
    ),

    # ------------------------------------------------------
    # NEWSLETTER SUBSCRIPTION
    # URL: /newsletter/subscribe/
    # ------------------------------------------------------

    path(
        "newsletter/subscribe/",
        views.newsletter_subscribe,
        name="newsletter_subscribe",
    ),

]
