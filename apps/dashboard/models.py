
# ============================================================
# LIVORA - DASHBOARD MODELS
# ============================================================

from django.conf import settings
from django.db import models


# ============================================================
# MANAGER PERMISSIONS
# ============================================================

class ManagerPermission(models.Model):

    manager = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="dashboard_permissions",
        limit_choices_to={"role": "MANAGER"},
    )

    can_manage_products = models.BooleanField(default=False)
    can_manage_categories = models.BooleanField(default=False)
    can_manage_orders = models.BooleanField(default=False)
    can_manage_customers = models.BooleanField(default=False)
    can_view_reports = models.BooleanField(default=False)

    can_view_products = models.BooleanField(default=False)
    can_add_products = models.BooleanField(default=False)
    can_edit_products = models.BooleanField(default=False)
    can_delete_products = models.BooleanField(default=False)

    can_view_categories = models.BooleanField(default=False)
    can_add_categories = models.BooleanField(default=False)
    can_edit_categories = models.BooleanField(default=False)
    can_delete_categories = models.BooleanField(default=False)

    can_view_inventory = models.BooleanField(default=False)
    can_edit_inventory = models.BooleanField(default=False)

    can_view_orders = models.BooleanField(default=False)
    can_edit_orders = models.BooleanField(default=False)

    can_view_customers = models.BooleanField(default=False)
    can_edit_customers = models.BooleanField(default=False)

    can_view_inquiries = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "livora_manager_permissions"
        verbose_name = "Manager Permission"
        verbose_name_plural = "Manager Permissions"

    def __str__(self):
        return f"Permissions for {self.manager.email}"


# ============================================================
# STORE SETTINGS
# ============================================================

class StoreSettings(models.Model):

    store_name = models.CharField(
        max_length=150,
        default="LIVORA",
    )

    support_email = models.EmailField(blank=True)

    support_phone = models.CharField(
        max_length=30,
        blank=True,
    )

    currency = models.CharField(
        max_length=10,
        default="LKR",
    )

    # --------------------------------------------------------
    # SHIPPING SETTINGS
    # --------------------------------------------------------

    shipping_fee = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
    )

    free_shipping_threshold = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
    )

    # --------------------------------------------------------
    # TAX SETTINGS
    # --------------------------------------------------------

    # Enabled by default for the LIVORA demonstration.
    tax_enabled = models.BooleanField(default=True)

    # Demonstration rate: 5%.
    tax_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=5.00,
    )

    # --------------------------------------------------------
    # PAYMENT SETTINGS
    # --------------------------------------------------------

    allow_cash_on_delivery = models.BooleanField(default=True)

    # Demo card option only. This does not process real payments.
    allow_demo_card = models.BooleanField(default=True)

    # --------------------------------------------------------
    # NOTIFICATION SETTINGS
    # --------------------------------------------------------

    notify_new_orders = models.BooleanField(default=True)

    notify_low_stock = models.BooleanField(default=True)

    notify_new_reviews = models.BooleanField(default=True)

    low_stock_threshold = models.PositiveIntegerField(default=5)

    # --------------------------------------------------------
    # RECORD INFORMATION
    # --------------------------------------------------------

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="livora_settings_updates",
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "livora_store_settings"
        verbose_name = "Store Settings"
        verbose_name_plural = "Store Settings"

    def save(self, *args, **kwargs):
        # Keep a single settings record with primary key 1.
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_settings(cls):
        # Return the existing settings or create default settings.
        settings_obj, _ = cls.objects.get_or_create(pk=1)
        return settings_obj

    def __str__(self):
        return f"{self.store_name} Settings"


# ============================================================
# ACTIVITY LOG
# ============================================================

class ActivityLog(models.Model):

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="livora_activity_logs",
    )

    action = models.CharField(max_length=100)

    details = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "livora_activity_logs"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} - {self.created_at:%Y-%m-%d %H:%M}"


# ============================================================
# ADMIN NOTIFICATIONS
# ============================================================

class AdminNotification(models.Model):

    class NotificationType(models.TextChoices):
        ORDER = "ORDER", "New Order"
        REVIEW = "REVIEW", "New Review"
        STOCK = "STOCK", "Low Stock"
        CUSTOMER = "CUSTOMER", "New Customer"
        GENERAL = "GENERAL", "General"

    title = models.CharField(max_length=200)

    message = models.TextField()

    notification_type = models.CharField(
        max_length=20,
        choices=NotificationType.choices,
        default=NotificationType.GENERAL,
    )

    link = models.CharField(
        max_length=500,
        blank=True,
    )

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "livora_admin_notifications"
        ordering = ["-created_at"]
        verbose_name = "Admin Notification"
        verbose_name_plural = "Admin Notifications"

    def __str__(self):
        return self.title
