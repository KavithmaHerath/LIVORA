
from django.urls import path

from . import views
from . import views_products
from . import views_categories
from . import views_orders
from . import views_users
from . import views_website
from . import views_reviews
from . import views_reports
from . import views_settings
from . import views_notifications


app_name = "dashboard"


urlpatterns = [
    # ADMIN DASHBOARD
    path(
        "admin/",
        views.admin_overview,
        name="admin_overview",
    ),

    # PRODUCT MANAGEMENT
    path(
        "admin/products/",
        views_products.admin_product_list,
        name="admin_product_list",
    ),
    path(
        "admin/products/create/",
        views_products.admin_product_create,
        name="admin_product_create",
    ),
    path(
        "admin/products/import/",
        views_products.admin_product_import,
        name="admin_product_import",
    ),
    path(
        "admin/products/<int:product_id>/edit/",
        views_products.admin_product_edit,
        name="admin_product_edit",
    ),
    path(
        "admin/products/<int:product_id>/delete/",
        views_products.admin_product_delete,
        name="admin_product_delete",
    ),

    # CATEGORY MANAGEMENT
    path(
        "admin/categories/",
        views_categories.admin_category_list,
        name="admin_category_list",
    ),
    path(
        "admin/categories/create/",
        views_categories.admin_category_create,
        name="admin_category_create",
    ),
    path(
        "admin/categories/<int:category_id>/edit/",
        views_categories.admin_category_edit,
        name="admin_category_edit",
    ),
    path(
        "admin/categories/<int:category_id>/delete/",
        views_categories.admin_category_delete,
        name="admin_category_delete",
    ),

    # ORDER MANAGEMENT
    path(
        "admin/orders/",
        views_orders.admin_order_list,
        name="admin_order_list",
    ),
    path(
        "admin/orders/<int:order_id>/",
        views_orders.admin_order_detail,
        name="admin_order_detail",
    ),
    path(
        "admin/orders/<int:order_id>/update-status/",
        views_orders.admin_update_order_status,
        name="admin_update_order_status",
    ),
    path(
        "admin/orders/<int:order_id>/record-refund/",
        views_orders.admin_record_refund,
        name="admin_record_refund",
    ),
    path(
        "admin/orders/<int:order_id>/invoice/",
        views_orders.admin_order_invoice,
        name="admin_order_invoice",
    ),

    # ADMINISTRATOR MANAGEMENT
    path(
        "admin/administrators/",
        views_users.admin_user_list,
        name="admin_user_list",
    ),
    path(
        "admin/administrators/create/",
        views_users.admin_user_create,
        name="admin_user_create",
    ),
    path(
        "admin/administrators/<int:user_id>/edit/",
        views_users.admin_user_edit,
        name="admin_user_edit",
    ),
    path(
        "admin/administrators/<int:user_id>/toggle/",
        views_users.admin_user_toggle,
        name="admin_user_toggle",
    ),

    # MANAGER MANAGEMENT
    path(
        "admin/managers/",
        views_users.admin_manager_list,
        name="admin_manager_list",
    ),
    path(
        "admin/managers/create/",
        views_users.admin_manager_create,
        name="admin_manager_create",
    ),
    path(
        "admin/managers/<int:user_id>/edit/",
        views_users.admin_manager_edit,
        name="admin_manager_edit",
    ),
    path(
        "admin/managers/<int:user_id>/toggle/",
        views_users.admin_manager_toggle,
        name="admin_manager_toggle",
    ),

    # CUSTOMER MANAGEMENT
    path(
        "admin/customers/",
        views_users.admin_customer_list,
        name="admin_customer_list",
    ),
    path(
        "admin/customers/<int:user_id>/",
        views_users.admin_customer_detail,
        name="admin_customer_detail",
    ),
    path(
        "admin/customers/<int:user_id>/edit/",
        views_users.admin_customer_edit,
        name="admin_customer_edit",
    ),
    path(
        "admin/customers/<int:user_id>/toggle/",
        views_users.admin_customer_toggle,
        name="admin_customer_toggle",
    ),

    # WEBSITE MANAGEMENT
    path(
        "admin/website/",
        views_website.website_management_home,
        name="website_management_home",
    ),
    path(
        "admin/website/banners/",
        views_website.banner_list,
        name="website_banner_list",
    ),
    path(
        "admin/website/banners/create/",
        views_website.banner_create,
        name="website_banner_create",
    ),
    path(
        "admin/website/banners/<int:banner_id>/edit/",
        views_website.banner_edit,
        name="website_banner_edit",
    ),
    path(
        "admin/website/banners/<int:banner_id>/delete/",
        views_website.banner_delete,
        name="website_banner_delete",
    ),
    path(
        "admin/website/sections/",
        views_website.homepage_section_list,
        name="website_section_list",
    ),
    path(
        "admin/website/sections/create/",
        views_website.homepage_section_create,
        name="website_section_create",
    ),
    path(
        "admin/website/sections/<int:section_id>/edit/",
        views_website.homepage_section_edit,
        name="website_section_edit",
    ),
    path(
        "admin/website/sections/<int:section_id>/delete/",
        views_website.homepage_section_delete,
        name="website_section_delete",
    ),
    path(
        "admin/website/content/",
        views_website.website_content_edit,
        name="website_content_edit",
    ),

    # REVIEWS MANAGEMENT
    path(
        "admin/reviews/",
        views_reviews.review_list,
        name="review_list",
    ),
    path(
        "admin/reviews/<int:review_id>/edit/",
        views_reviews.review_edit,
        name="review_edit",
    ),
    path(
        "admin/reviews/<int:review_id>/status/<str:status>/",
        views_reviews.review_set_status,
        name="review_set_status",
    ),
    path(
        "admin/reviews/<int:review_id>/delete/",
        views_reviews.review_delete,
        name="review_delete",
    ),

    # REPORTS AND ANALYTICS
    path(
        "admin/reports/",
        views_reports.reports_home,
        name="reports_home",
    ),

    # SYSTEM SETTINGS
    path(
        "admin/settings/",
        views_settings.settings_home,
        name="system_settings",
    ),
    path(
        "admin/settings/profile/",
        views_settings.admin_profile,
        name="admin_profile",
    ),
    path(
        "admin/settings/password/",
        views_settings.admin_password,
        name="admin_password",
    ),
    path(
        "admin/settings/activity/",
        views_settings.activity_log,
        name="activity_log",
    ),

    # ADMIN NOTIFICATIONS
    path(
        "admin/notifications/",
        views_notifications.admin_notification_list,
        name="admin_notification_list",
    ),
    path(
        "admin/notifications/clear-all/",
        views_notifications.admin_notification_clear_all,
        name="notification_clear_all",
    ),
    path(
        "admin/notifications/<int:notification_id>/read/",
        views_notifications.admin_notification_mark_read,
        name="notification_mark_read",
    ),
    path(
        "admin/notifications/<int:notification_id>/delete/",
        views_notifications.admin_notification_delete,
        name="notification_delete",
    ),
]
