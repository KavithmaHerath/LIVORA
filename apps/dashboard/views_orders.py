
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.orders.models import Order
from .decorators import admin_required


@login_required
@admin_required
def admin_order_list(request):
    orders = Order.objects.select_related("customer").order_by("-created_at")

    # Search
    search = request.GET.get("search", "").strip()

    if search:
        orders = orders.filter(
            order_number__icontains=search
        ) | orders.filter(
            recipient_name__icontains=search
        ) | orders.filter(
            email__icontains=search
        ) | orders.filter(
            phone_number__icontains=search
        ) | orders.filter(
            customer__email__icontains=search
        )

    # Status filter
    selected_status = request.GET.get("status", "").strip()

    if selected_status in dict(Order.Status.choices):
        orders = orders.filter(status=selected_status)

    # Payment method filter
    selected_payment = request.GET.get("payment", "").strip()

    if selected_payment in dict(Order.PaymentMethod.choices):
        orders = orders.filter(payment_method=selected_payment)

    # Summary counts
    all_orders = Order.objects.all()

    summary = {
        "total": all_orders.count(),
        "pending": all_orders.filter(
            status=Order.Status.PENDING
        ).count(),
        "processing": all_orders.filter(
            status=Order.Status.PROCESSING
        ).count(),
        "shipped": all_orders.filter(
            status=Order.Status.SHIPPED
        ).count(),
        "delivered": all_orders.filter(
            status=Order.Status.DELIVERED
        ).count(),
        "cancelled": all_orders.filter(
            status=Order.Status.CANCELLED
        ).count(),
    }

    paginator = Paginator(orders, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page_obj,
        "orders": page_obj.object_list,
        "search": search,
        "selected_status": selected_status,
        "selected_payment": selected_payment,
        "status_choices": Order.Status.choices,
        "payment_choices": Order.PaymentMethod.choices,
        "summary": summary,
    }

    return render(
        request,
        "dashboard/orders/order_list.html",
        context
    )


@login_required
@admin_required
def admin_order_detail(request, order_id):
    order = get_object_or_404(
        Order.objects.select_related("customer").prefetch_related("items"),
        pk=order_id
    )

    progress_statuses = [
        Order.Status.PENDING,
        Order.Status.CONFIRMED,
        Order.Status.PROCESSING,
        Order.Status.SHIPPED,
        Order.Status.DELIVERED,
    ]

    current_index = (
        progress_statuses.index(order.status)
        if order.status in progress_statuses
        else -1
    )

    context = {
        "order": order,
        "items": order.items.all(),
        "progress_statuses": progress_statuses,
        "current_index": current_index,
        "status_choices": Order.Status.choices,
        "payment_status_choices": Order.PaymentStatus.choices,
    }

    return render(
        request,
        "dashboard/orders/order_detail.html",
        context
    )


@login_required
@admin_required
@require_POST
@transaction.atomic
def admin_update_order_status(request, order_id):
    order = get_object_or_404(
        Order.objects.select_for_update(),
        pk=order_id
    )

    new_status = request.POST.get("status", "").strip()

    valid_statuses = dict(Order.Status.choices)

    if new_status not in valid_statuses:
        messages.error(request, "Please select a valid order status.")
        return redirect(
            "dashboard:admin_order_detail",
            order_id=order.id
        )

    if order.status == Order.Status.CANCELLED:
        messages.error(
            request,
            "A cancelled order cannot be changed."
        )
        return redirect(
            "dashboard:admin_order_detail",
            order_id=order.id
        )

    if order.status == Order.Status.DELIVERED:
        messages.error(
            request,
            "A delivered order cannot be changed."
        )
        return redirect(
            "dashboard:admin_order_detail",
            order_id=order.id
        )

    order.status = new_status
    order.save(update_fields=["status", "updated_at"])

    messages.success(
        request,
        f"Order {order.order_number} status updated to {valid_statuses[new_status]}."
    )

    return redirect(
        "dashboard:admin_order_detail",
        order_id=order.id
    )


@login_required
@admin_required
@require_POST
@transaction.atomic
def admin_record_refund(request, order_id):
    order = get_object_or_404(
        Order.objects.select_for_update(),
        pk=order_id
    )

    if order.payment_method != Order.PaymentMethod.CARD_DEMO:
        messages.error(
            request,
            "Only demo card payments can be marked as refunded."
        )
        return redirect(
            "dashboard:admin_order_detail",
            order_id=order.id
        )

    if order.payment_status != Order.PaymentStatus.DEMO_SUCCESS:
        messages.error(
            request,
            "This order does not have a successful demo payment to refund."
        )
        return redirect(
            "dashboard:admin_order_detail",
            order_id=order.id
        )

    order.payment_status = Order.PaymentStatus.REFUNDED
    order.save(update_fields=["payment_status", "updated_at"])

    messages.success(
        request,
        "The demo payment has been marked as refunded. No real money was transferred."
    )

    return redirect(
        "dashboard:admin_order_detail",
        order_id=order.id
    )


@login_required
@admin_required
def admin_order_invoice(request, order_id):
    order = get_object_or_404(
        Order.objects.select_related("customer").prefetch_related("items"),
        pk=order_id
    )

    context = {
        "order": order,
        "items": order.items.all(),
        "printed_at": timezone.now(),
    }

    return render(
        request,
        "dashboard/orders/order_invoice.html",
        context
    )
