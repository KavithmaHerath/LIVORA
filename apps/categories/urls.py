from django.urls import path
from . import views

app_name = "categories"

urlpatterns = [

    # --------------------------------------------------
    # PUBLIC CATEGORY PAGE
    # --------------------------------------------------

    path(
        "<slug:slug>/",
        views.category_detail,
        name="category_detail"
    ),

    # --------------------------------------------------
    # STAFF CATEGORY MANAGEMENT
    # --------------------------------------------------

    path(
        "manage/",
        views.category_list,
        name="category_list"
    ),

    path(
        "manage/create/",
        views.category_create,
        name="category_create"
    ),

    path(
        "manage/<int:category_id>/edit/",
        views.category_edit,
        name="category_edit"
    ),

    path(
        "manage/<int:category_id>/delete/",
        views.category_delete,
        name="category_delete"
    ),
]