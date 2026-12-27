
from django.urls import path

from . import views


app_name = "products"


urlpatterns = [

    path(
        "",
        views.shop,
        name="shop",
    ),

    path(
        "product/<slug:slug>/",
        views.product_detail,
        name="product_detail",
    ),

    path(
        "manage/",
        views.product_list,
        name="product_list",
    ),

    path(
        "manage/create/",
        views.product_create,
        name="product_create",
    ),

    path(
        "manage/<int:product_id>/edit/",
        views.product_edit,
        name="product_edit",
    ),

    path(
        "manage/<int:product_id>/delete/",
        views.product_delete,
        name="product_delete",
    ),

]
