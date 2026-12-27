from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.orders.models import Order
from apps.reviews.models import Review

from .models import AdminNotification


# =========================================================
# NEW ORDER NOTIFICATION
# =========================================================

@receiver(post_save, sender=Order)
def notify_admin_new_order(sender, instance, created, **kwargs):
    """
    Create an admin notification when a customer places
    a new order.
    """

    if not created:
        return

    AdminNotification.objects.create(
        notification_type=AdminNotification.NotificationType.ORDER,
        title="New customer order",
        message=(
            f"Order {instance.order_number} was placed by "
            f"{instance.recipient_name}. "
            f"Order value: LKR {instance.total_amount}."
        ),
        link=f"/dashboard/admin/orders/{instance.pk}/",
    )


# =========================================================
# NEW CUSTOMER REVIEW NOTIFICATION
# =========================================================

@receiver(post_save, sender=Review)
def notify_admin_new_review(sender, instance, created, **kwargs):
    """
    Create an admin notification when a customer submits
    a new product review.
    """

    if not created:
        return

    AdminNotification.objects.create(
        notification_type=AdminNotification.NotificationType.REVIEW,
        title="New product review",
        message=(
            f"{instance.customer.email} submitted a review "
            f"for {instance.product.name} "
            f"({instance.rating}/5 stars)."
        ),
        link="/dashboard/admin/reviews/",
    )