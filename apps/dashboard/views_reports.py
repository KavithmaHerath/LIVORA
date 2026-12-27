import csv
from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.db.models import Sum, Count
from django.db.models.functions import TruncDate, TruncWeek, TruncMonth, TruncYear
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from apps.orders.models import Order, OrderItem
from .decorators import admin_required


def get_report_period(period):
    today = timezone.localdate()

    if period == "weekly":
        return today - timedelta(days=55), today, TruncWeek("created_at")

    if period == "monthly":
        return today - timedelta(days=365), today, TruncMonth("created_at")

    if period == "yearly":
        return today.replace(year=today.year - 4, month=1, day=1), today, TruncYear("created_at")

    return today - timedelta(days=6), today, TruncDate("created_at")


def report_orders(start_date, end_date):
    return Order.objects.filter(
        created_at__date__gte=start_date,
        created_at__date__lte=end_date,
    ).select_related("customer").order_by("-created_at")


@admin_required
def reports_home(request):
    period = request.GET.get("period", "daily")

    if period not in ["daily", "weekly", "monthly", "yearly"]:
        period = "daily"

    start_date, end_date, trunc_function = get_report_period(period)

    orders = report_orders(start_date, end_date)
    valid_orders = orders.exclude(status=Order.Status.CANCELLED)

    totals = valid_orders.aggregate(
        revenue=Sum("total_amount"),
        order_count=Count("id"),
    )

    revenue = totals["revenue"] or Decimal("0.00")

    # Revenue chart
    trend = (
        valid_orders
        .annotate(period=trunc_function)
        .values("period")
        .annotate(revenue=Sum("total_amount"), orders=Count("id"))
        .order_by("period")
    )

    chart_labels = []
    chart_revenue = []
    chart_orders = []

    for item in trend:
        chart_labels.append(item["period"].strftime("%d %b %Y"))
        chart_revenue.append(float(item["revenue"] or 0))
        chart_orders.append(item["orders"])

    # Product performance
    products = (
        OrderItem.objects
        .filter(
            order__in=valid_orders,
            product__isnull=False,
        )
        .values("product__name")
        .annotate(
            units=Sum("quantity"),
            revenue=Sum("line_total"),
        )
        .order_by("-revenue")[:10]
    )

    # Category performance
    categories = (
        OrderItem.objects
        .filter(
            order__in=valid_orders,
            product__isnull=False,
        )
        .values("product__category__name")
        .annotate(
            units=Sum("quantity"),
            revenue=Sum("line_total"),
        )
        .order_by("-revenue")[:10]
    )

    # Customer purchase performance
    customers = (
        valid_orders
        .values(
            "customer__email",
            "customer__first_name",
            "customer__last_name",
        )
        .annotate(
            order_count=Count("id"),
            total_spent=Sum("total_amount"),
        )
        .order_by("-total_spent")[:10]
    )

    status_summary = (
        orders.values("status")
        .annotate(total=Count("id"))
        .order_by("status")
    )

    recent_orders = orders[:50]

    # CSV downloads
    export_type = request.GET.get("export")

    if export_type:
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = (
            f'attachment; filename="livora-{export_type}-report.csv"'
        )
        writer = csv.writer(response)

        if export_type == "orders":
            writer.writerow([
                "Order Number", "Customer", "Date",
                "Status", "Payment Method", "Total",
            ])
            for order in orders:
                writer.writerow([
                    order.order_number,
                    order.customer.email,
                    order.created_at.strftime("%Y-%m-%d %H:%M"),
                    order.get_status_display(),
                    order.get_payment_method_display(),
                    order.total_amount,
                ])

        elif export_type == "products":
            writer.writerow(["Product", "Units Sold", "Revenue"])
            for item in products:
                writer.writerow([
                    item["product__name"],
                    item["units"],
                    item["revenue"],
                ])

        elif export_type == "customers":
            writer.writerow([
                "Customer Email", "First Name", "Last Name",
                "Orders", "Total Spent",
            ])
            for item in customers:
                writer.writerow([
                    item["customer__email"],
                    item["customer__first_name"],
                    item["customer__last_name"],
                    item["order_count"],
                    item["total_spent"],
                ])
        else:
            messages.error(request, "Unknown report export.")
            return render(request, "dashboard/reports/reports_home.html", {})

        return response

    return render(request, "dashboard/reports/reports_home.html", {
        "period": period,
        "start_date": start_date,
        "end_date": end_date,
        "revenue": revenue,
        "order_count": totals["order_count"] or 0,
        "cancelled_count": orders.filter(
            status=Order.Status.CANCELLED
        ).count(),
        "chart_labels": chart_labels,
        "chart_revenue": chart_revenue,
        "chart_orders": chart_orders,
        "products": products,
        "categories": categories,
        "customers": customers,
        "status_summary": status_summary,
        "recent_orders": recent_orders,
    })