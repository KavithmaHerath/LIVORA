
# ============================================================
# LIVORA - ADMIN NOTIFICATION VIEWS
# ============================================================

from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .decorators import admin_required
from .models import AdminNotification


# ============================================================
# ADMIN NOTIFICATION LIST
# ============================================================

@admin_required
def admin_notification_list(request):
    """
    Display all admin notifications.

    Features:
    - Filter by notification type.
    - Filter read and unread notifications.
    - Show notification statistics.
    - Display 10 notifications per page.
    """

    notifications = AdminNotification.objects.all()

    # Read filters from the URL.
    selected_type = request.GET.get("type", "").strip()
    selected_status = request.GET.get("status", "").strip()

    # Filter by notification type.
    if selected_type in AdminNotification.NotificationType.values:
        notifications = notifications.filter(
            notification_type=selected_type
        )

    # Filter by read/unread status.
    if selected_status == "unread":
        notifications = notifications.filter(is_read=False)

    elif selected_status == "read":
        notifications = notifications.filter(is_read=True)

    # Calculate notification statistics.
    total_count = AdminNotification.objects.count()

    unread_count = AdminNotification.objects.filter(
        is_read=False
    ).count()

    read_count = AdminNotification.objects.filter(
        is_read=True
    ).count()

    # Paginate notifications: 10 per page.
    paginator = Paginator(notifications, 10)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    # Information passed to the notification template.
    context = {
        "page_obj": page_obj,
        "notifications": page_obj.object_list,

        "selected_type": selected_type,
        "selected_status": selected_status,

        "notification_types": (
            AdminNotification.NotificationType.choices
        ),

        "total_count": total_count,
        "unread_count": unread_count,
        "read_count": read_count,
    }

    return render(
        request,
        "dashboard/notifications/notification_list.html",
        context,
    )


# ============================================================
# MARK ONE NOTIFICATION AS READ
# ============================================================

@admin_required
@require_POST
def admin_notification_mark_read(request, notification_id):
    """
    Mark one notification as read.
    """

    notification = get_object_or_404(
        AdminNotification,
        pk=notification_id,
    )

    if not notification.is_read:
        notification.is_read = True

        notification.save(
            update_fields=["is_read"]
        )

        messages.success(
            request,
            "Notification marked as read.",
        )

    return redirect("dashboard:admin_notification_list")


# ============================================================
# DELETE ALL NOTIFICATIONS
# ============================================================

@admin_required
@require_POST
def admin_notification_clear_all(request):
    """
    Delete all admin notifications.

    POST is required to prevent accidental deletion
    through a normal browser link.
    """

    deleted_count, _ = AdminNotification.objects.all().delete()

    if deleted_count:
        messages.success(
            request,
            "All notifications have been cleared successfully.",
        )
    else:
        messages.info(
            request,
            "There are no notifications to clear.",
        )

    return redirect("dashboard:admin_notification_list")


# ============================================================
# DELETE ONE NOTIFICATION
# ============================================================

@admin_required
@require_POST
def admin_notification_delete(request, notification_id):
    """
    Delete one notification.

    POST is required so notifications cannot be deleted
    accidentally through a normal link.
    """

    notification = get_object_or_404(
        AdminNotification,
        pk=notification_id,
    )

    notification.delete()

    messages.success(
        request,
        "Notification deleted successfully.",
    )

    return redirect("dashboard:admin_notification_list")


# ============================================================
# OPTIONAL FUNCTION ALIASES
# ============================================================
# These aliases allow older code that uses notification_list
# or notification_delete to continue importing the views.
# The URL configuration uses the admin-prefixed names above.

notification_list = admin_notification_list

notification_delete = admin_notification_delete