from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db.models import Sum, Count
from django.db.models.functions import TruncDate
from django.shortcuts import render
from django.utils import timezone

from apps.orders.models import Order, OrderItem
from apps.products.models import Product

from .decorators import admin_required


User = get_user_model()


@admin_required
def admin_overview(request):
    """
    Main LIVORA administrator dashboard.

    All business information is fetched from the database.
    No sample revenue or product information is hardcoded.
    """

    today = timezone.localdate()
    month_start = today.replace(day=1)

    # ------------------------------------------
    # CUSTOMER AND PRODUCT COUNTS
    # ------------------------------------------

    total_customers = User.objects.filter(
        role="CUSTOMER"
    ).count()

    total_products = Product.objects.count()

    # ------------------------------------------
    # ORDER COUNTS
    # ------------------------------------------

    total_orders = Order.objects.count()

    pending_orders = Order.objects.filter(
        status=Order.Status.PENDING
    ).count()

    completed_orders = Order.objects.filter(
        status=Order.Status.DELIVERED
    ).count()

    cancelled_orders = Order.objects.filter(
        status=Order.Status.CANCELLED
    ).count()

    # ------------------------------------------
    # REVENUE
    # Excludes cancelled orders.
    # This is order value, not verified bank receipts.
    # ------------------------------------------

    revenue_data = Order.objects.exclude(
        status=Order.Status.CANCELLED
    ).aggregate(
        total=Sum("total_amount")
    )

    total_revenue = revenue_data["total"] or Decimal("0.00")

    monthly_revenue_data = Order.objects.filter(
        created_at__date__gte=month_start,
        created_at__date__lte=today,
    ).exclude(
        status=Order.Status.CANCELLED
    ).aggregate(
        total=Sum("total_amount")
    )

    monthly_revenue = (
        monthly_revenue_data["total"] or Decimal("0.00")
    )

    # ------------------------------------------
    # LOW-STOCK PRODUCTS
    # Uses a threshold of 5 for the initial view.
    # Later this will become a configurable setting.
    # ------------------------------------------

    low_stock_products = Product.objects.filter(
        is_active=True,
        stock_quantity__lte=5
    ).order_by("stock_quantity", "name")

    low_stock_count = low_stock_products.count()

    # ------------------------------------------
    # RECENT ORDERS
    # ------------------------------------------

    recent_orders = Order.objects.select_related(
        "customer"
    ).order_by("-created_at")[:5]

    # ------------------------------------------
    # BEST-SELLING PRODUCTS
    # ------------------------------------------

    best_selling_products = (
        OrderItem.objects
        .filter(
            order__status__in=[
                Order.Status.CONFIRMED,
                Order.Status.PROCESSING,
                Order.Status.SHIPPED,
                Order.Status.DELIVERED,
            ]
        )
        .values("product_name")
        .annotate(
            units_sold=Sum("quantity"),
            revenue=Sum("line_total")
        )
        .order_by("-units_sold")[:5]
    )

    # ------------------------------------------
    # LATEST CUSTOMER REGISTRATIONS
    # ------------------------------------------

    latest_customers = User.objects.filter(
        role="CUSTOMER"
    ).order_by("-date_joined")[:6]

    # ------------------------------------------
    # DAILY REVENUE CHART
    # Last 7 calendar days, including days with zero revenue.
    # ------------------------------------------

    start_date = today - timedelta(days=6)

    revenue_by_date = (
        Order.objects
        .filter(
            created_at__date__gte=start_date,
            created_at__date__lte=today,
        )
        .exclude(status=Order.Status.CANCELLED)
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(revenue=Sum("total_amount"))
        .order_by("day")
    )

    revenue_lookup = {
        item["day"]: float(item["revenue"] or 0)
        for item in revenue_by_date
    }

    chart_labels = []
    chart_values = []

    for offset in range(7):
        chart_date = start_date + timedelta(days=offset)

        chart_labels.append(chart_date.strftime("%d %b"))
        chart_values.append(revenue_lookup.get(chart_date, 0))

    context = {
        "total_revenue": total_revenue,
        "monthly_revenue": monthly_revenue,
        "total_orders": total_orders,
        "total_customers": total_customers,
        "total_products": total_products,
        "pending_orders": pending_orders,
        "completed_orders": completed_orders,
        "cancelled_orders": cancelled_orders,
        "low_stock_count": low_stock_count,
        "low_stock_products": low_stock_products[:5],
        "recent_orders": recent_orders,
        "best_selling_products": best_selling_products,
        "latest_customers": latest_customers,
        "chart_labels": chart_labels,
        "chart_values": chart_values,
    }

    return render(
        request,
        "dashboard/admin_overview.html",
        context
    )