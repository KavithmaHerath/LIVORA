from django.urls import path

from . import views
from apps.dashboard import views_manager


urlpatterns = [

    # Authentication
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", views.logout_view, name="logout"),

    # Password reset
    path(
        "password-reset/",
        views.password_reset_view,
        name="password_reset",
    ),

    # Dashboards
    path(
        "admin-dashboard/",
        views.admin_dashboard,
        name="admin_dashboard",
    ),

    path(
        "manager-dashboard/",
        views_manager.manager_dashboard,
        name="manager_dashboard",
    ),

    path(
        "customer-dashboard/",
        views.customer_dashboard,
        name="customer_dashboard",
    ),

    # Manager products
    path(
        "manager-dashboard/products/",
        views_manager.manager_products,
        name="manager_products",
    ),

    path(
        "manager-dashboard/products/create/",
        views_manager.manager_product_create,
        name="manager_product_create",
    ),

    path(
        "manager-dashboard/products/<int:product_id>/edit/",
        views_manager.manager_product_edit,
        name="manager_product_edit",
    ),

    path(
        "manager-dashboard/products/<int:product_id>/delete/",
        views_manager.manager_product_delete,
        name="manager_product_delete",
    ),

    # Manager inventory
    path(
        "manager-dashboard/inventory/",
        views_manager.manager_inventory,
        name="manager_inventory",
    ),

    path(
        "manager-dashboard/inventory/<int:product_id>/update/",
        views_manager.manager_update_stock,
        name="manager_update_stock",
    ),

    # Manager categories
    path(
        "manager-dashboard/categories/",
        views_manager.manager_categories,
        name="manager_categories",
    ),

    path(
        "manager-dashboard/categories/create/",
        views_manager.manager_category_create,
        name="manager_category_create",
    ),

    path(
        "manager-dashboard/categories/<int:category_id>/edit/",
        views_manager.manager_category_edit,
        name="manager_category_edit",
    ),

    path(
        "manager-dashboard/categories/<int:category_id>/delete/",
        views_manager.manager_category_delete,
        name="manager_category_delete",
    ),

    # Manager orders
    path(
        "manager-dashboard/orders/",
        views_manager.manager_orders,
        name="manager_orders",
    ),

    path(
        "manager-dashboard/orders/<int:order_id>/",
        views_manager.manager_order_detail,
        name="manager_order_detail",
    ),

    path(
        "manager-dashboard/orders/<int:order_id>/status/",
        views_manager.manager_update_order_status,
        name="manager_update_order_status",
    ),

    path(
        "manager-dashboard/orders/<int:order_id>/invoice/",
        views_manager.manager_order_invoice,
        name="manager_order_invoice",
    ),

    # Manager customers
    path(
        "manager-dashboard/customers/",
        views_manager.manager_customers,
        name="manager_customers",
    ),

    path(
        "manager-dashboard/customers/<int:customer_id>/",
        views_manager.manager_customer_detail,
        name="manager_customer_detail",
    ),

    path(
        "manager-dashboard/inquiries/",
        views_manager.manager_inquiries,
        name="manager_inquiries",
    ),

    # Manager reports
    path(
        "manager-dashboard/reports/",
        views_manager.manager_reports,
        name="manager_reports",
    ),

    # Manager account
    path(
        "manager-dashboard/profile/",
        views_manager.manager_profile,
        name="manager_profile",
    ),

    path(
        "manager-dashboard/password/",
        views_manager.manager_password,
        name="manager_password",
    ),

    # Existing staff management
    path("staff/", views.staff_list, name="staff_list"),

    path(
        "staff/managers/create/",
        views.manager_create,
        name="manager_create",
    ),

    path(
        "staff/managers/<int:user_id>/toggle-status/",
        views.manager_toggle_status,
        name="manager_toggle_status",
    ),
]