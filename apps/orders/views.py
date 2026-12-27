
from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO
from xml.sax.saxutils import escape

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)

from apps.cart.models import CartItem
from apps.products.models import Product
from apps.dashboard.models import StoreSettings

from .models import Order, OrderItem


# =========================================
# LIVORA BRAND STYLES
# =========================================

LIVORA_DARK = colors.HexColor("#302820")
LIVORA_BROWN = colors.HexColor("#76533F")
LIVORA_COPPER = colors.HexColor("#B78362")
LIVORA_MUTED = colors.HexColor("#82776D")
LIVORA_BORDER = colors.HexColor("#E9E2DA")
LIVORA_SOFT = colors.HexColor("#F1ECE5")
LIVORA_WHITE = colors.white


# =========================================
# SHIPPING RATES
# =========================================

NEGOMBO_SHIPPING = Decimal("350.00")
COLOMBO_KALUTARA_SHIPPING = Decimal("450.00")
REGIONAL_SHIPPING = Decimal("600.00")
OTHER_DISTRICT_SHIPPING = Decimal("750.00")


# =========================================
# STORE HELPERS
# =========================================

def money(value):
    """
    Safely rounds monetary values to two decimal places.
    """

    return Decimal(str(value or 0)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


def get_shipping_fee():
    """
    Returns the default shipping fee configured
    in the LIVORA dashboard.
    """

    store_settings = StoreSettings.get_settings()
    return money(store_settings.shipping_fee)


def get_currency():
    """
    Gets the currency from dashboard settings.
    """

    store_settings = StoreSettings.get_settings()
    return store_settings.currency or "LKR"


# =========================================
# TAX CALCULATION
# =========================================

def calculate_tax(subtotal, shipping_fee, store_settings):
    """
    Calculates tax using the store's dashboard settings.

    Tax is independent of the payment method.

    Both card and COD orders use the same tax calculation.

    Tax is calculated on subtotal plus shipping in this
    example. Confirm the correct taxable value for your
    business with a qualified tax professional.

    If tax_enabled is False, tax is zero.
    """

    if not store_settings.tax_enabled:
        return Decimal("0.00")

    tax_rate = money(store_settings.tax_rate)

    if tax_rate <= 0:
        return Decimal("0.00")

    taxable_amount = money(subtotal) + money(shipping_fee)

    tax_amount = (
        taxable_amount
        * tax_rate
        / Decimal("100")
    )

    return money(tax_amount)


# =========================================
# SHIPPING CALCULATION
# =========================================

def calculate_shipping_fee(
    city,
    district,
    country,
    subtotal,
    store_settings,
):
    """
    Calculates shipping using Sri Lankan delivery zones.

    Negombo / Katunayake / Seeduwa / Gampaha: LKR 350
    Colombo / Kalutara: LKR 450
    Puttalam / Kurunegala / Kegalle: LKR 600
    Other Sri Lankan districts: LKR 750

    International orders use the dashboard default.

    Free shipping applies when the configured threshold
    is reached.
    """

    city_name = (city or "").strip().lower()
    district_name = (district or "").strip().lower()
    country_name = (country or "").strip().lower()

    subtotal = money(subtotal)

    threshold = money(
        store_settings.free_shipping_threshold
    )

    # -------------------------------------
    # FREE SHIPPING
    # -------------------------------------

    if threshold > 0 and subtotal >= threshold:
        return Decimal("0.00")

    # -------------------------------------
    # INTERNATIONAL SHIPPING
    # -------------------------------------

    if country_name not in [
        "sri lanka",
        "srilanka",
        "lk",
    ]:
        return money(store_settings.shipping_fee)

    # -------------------------------------
    # NEGOMBO / GAMPAHA
    # -------------------------------------

    if (
        city_name in [
            "negombo",
            "katunayake",
            "seeduwa",
        ]
        or district_name in [
            "gampaha",
            "gampaha district",
        ]
    ):
        return NEGOMBO_SHIPPING

    # -------------------------------------
    # COLOMBO / KALUTARA
    # -------------------------------------

    if district_name in [
        "colombo",
        "colombo district",
        "kalutara",
        "kalutara district",
    ]:
        return COLOMBO_KALUTARA_SHIPPING

    # -------------------------------------
    # REGIONAL DISTRICTS
    # -------------------------------------

    if district_name in [
        "puttalam",
        "puttalam district",
        "kurunegala",
        "kurunegala district",
        "kegalle",
        "kegalle district",
    ]:
        return REGIONAL_SHIPPING

    # -------------------------------------
    # OTHER SRI LANKAN DISTRICTS
    # -------------------------------------

    return OTHER_DISTRICT_SHIPPING


# =========================================
# ORDER TOTAL CALCULATION
# =========================================

def calculate_order_totals(
    subtotal,
    city,
    district,
    country,
    payment_method,
    store_settings,
):
    """
    Central calculation for all checkout amounts.

    Both card and COD receive the same shipping calculation.

    Both card and COD receive the same applicable tax.

    No bank discount or bank-specific tax is applied.
    """

    subtotal = money(subtotal)

    shipping_fee = calculate_shipping_fee(
        city=city,
        district=district,
        country=country,
        subtotal=subtotal,
        store_settings=store_settings,
    )

    tax_amount = calculate_tax(
        subtotal=subtotal,
        shipping_fee=shipping_fee,
        store_settings=store_settings,
    )

    # No discount is applied.

    discount_amount = Decimal("0.00")

    total = money(
        subtotal
        + shipping_fee
        + tax_amount
    )

    return {
        "subtotal": subtotal,
        "shipping_fee": shipping_fee,
        "discount_amount": discount_amount,
        "tax_amount": tax_amount,
        "total": total,
    }


# =========================================
# PDF HELPERS
# =========================================

def receipt_text(value):
    """
    Safely formats text for ReportLab Paragraph elements.
    """

    return escape(str(value or ""))


def receipt_money(value, currency):
    """
    Formats monetary values consistently.
    """

    return f"{currency} {money(value):,.2f}"


def draw_receipt_footer(canvas, document):
    """
    Draws a subtle footer on every PDF page.
    """

    canvas.saveState()

    page_width, page_height = A4

    canvas.setStrokeColor(LIVORA_BORDER)
    canvas.setLineWidth(0.6)

    canvas.line(
        18 * mm,
        14 * mm,
        page_width - (18 * mm),
        14 * mm,
    )

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(LIVORA_MUTED)

    canvas.drawString(
        18 * mm,
        9 * mm,
        "LIVORA  |  ORDER RECEIPT",
    )

    canvas.drawRightString(
        page_width - (18 * mm),
        9 * mm,
        f"Page {document.page}",
    )

    canvas.restoreState()


# =========================================
# CHECKOUT
# =========================================

@login_required
def checkout(request):
    """
    Displays the checkout page for the signed-in customer.

    Shipping is calculated using the delivery zone.

    Tax is calculated using the dashboard tax settings.

    Tax does not change based on card or COD payment.

    The final amount is recalculated by the server
    when the customer submits the order.
    """

    cart_items = list(
        CartItem.objects.filter(
            user=request.user
        )
        .select_related(
            "product",
            "product__category",
        )
    )

    if not cart_items:
        messages.warning(
            request,
            "Your shopping cart is empty.",
        )

        return redirect("cart:cart_detail")

    subtotal = sum(
        (
            money(item.product.price) * item.quantity
            for item in cart_items
        ),
        Decimal("0.00"),
    )

    subtotal = money(subtotal)

    store_settings = StoreSettings.get_settings()

    # Initial shipping preview.
    # The customer has not entered a delivery address yet.

    shipping_fee = calculate_shipping_fee(
        city="",
        district="",
        country="Sri Lanka",
        subtotal=subtotal,
        store_settings=store_settings,
    )

    # Initial tax preview.

    tax_amount = calculate_tax(
        subtotal=subtotal,
        shipping_fee=shipping_fee,
        store_settings=store_settings,
    )

    total = money(
        subtotal + shipping_fee + tax_amount
    )

    context = {
        "cart_items": cart_items,

        "subtotal": subtotal,

        "shipping_fee": shipping_fee,

        "tax_amount": tax_amount,

        "tax_rate": (
            money(store_settings.tax_rate)
            if store_settings.tax_enabled
            else Decimal("0.00")
        ),

        "tax_enabled": store_settings.tax_enabled,

        "free_shipping_threshold": (
            store_settings.free_shipping_threshold
        ),

        "currency": get_currency(),

        "total": total,

        "customer": request.user,

        "allow_cash_on_delivery": (
            store_settings.allow_cash_on_delivery
        ),

        "allow_demo_card": (
            store_settings.allow_demo_card
        ),
    }

    return render(
        request,
        "orders/checkout.html",
        context,
    )


# =========================================
# PLACE ORDER
# =========================================

@login_required
@require_POST
def place_order(request):
    """
    Creates an order safely.

    The server recalculates subtotal, shipping,
    tax and final total.

    Submitted browser totals are never trusted.

    Card details are not accepted or stored.
    """

    payment_method = request.POST.get(
        "payment_method",
        "",
    ).strip()

    allowed_methods = [
        Order.PaymentMethod.CARD_DEMO,
        Order.PaymentMethod.COD,
    ]

    if payment_method not in allowed_methods:
        messages.error(
            request,
            "Please select a valid payment method.",
        )

        return redirect("orders:checkout")

    store_settings = StoreSettings.get_settings()

    # -------------------------------------
    # PAYMENT AVAILABILITY
    # -------------------------------------

    if (
        payment_method == Order.PaymentMethod.COD
        and not store_settings.allow_cash_on_delivery
    ):
        messages.error(
            request,
            "Cash on Delivery is currently unavailable.",
        )

        return redirect("orders:checkout")

    if (
        payment_method == Order.PaymentMethod.CARD_DEMO
        and not store_settings.allow_demo_card
    ):
        messages.error(
            request,
            "Card payment is currently unavailable.",
        )

        return redirect("orders:checkout")

    # -------------------------------------
    # READ DELIVERY DETAILS
    # -------------------------------------

    recipient_name = request.POST.get(
        "recipient_name",
        "",
    ).strip()

    phone_number = request.POST.get(
        "phone_number",
        "",
    ).strip()

    email = request.POST.get(
        "email",
        "",
    ).strip()

    address_line_1 = request.POST.get(
        "address_line_1",
        "",
    ).strip()

    address_line_2 = request.POST.get(
        "address_line_2",
        "",
    ).strip()

    city = request.POST.get(
        "city",
        "",
    ).strip()

    district = request.POST.get(
        "district",
        "",
    ).strip()

    postal_code = request.POST.get(
        "postal_code",
        "",
    ).strip()

    country = request.POST.get(
        "country",
        "Sri Lanka",
    ).strip()

    customer_note = request.POST.get(
        "customer_note",
        "",
    ).strip()

    # -------------------------------------
    # VALIDATE REQUIRED FIELDS
    # -------------------------------------

    required_fields = [
        recipient_name,
        phone_number,
        email,
        address_line_1,
        city,
        district,
        postal_code,
        country,
    ]

    if not all(required_fields):
        messages.error(
            request,
            "Please complete all required delivery fields.",
        )

        return redirect("orders:checkout")

    if len(recipient_name) > 150:
        messages.error(
            request,
            "Please enter a valid recipient name.",
        )

        return redirect("orders:checkout")

    if len(phone_number) > 25:
        messages.error(
            request,
            "Please enter a valid phone number.",
        )

        return redirect("orders:checkout")

    if len(email) > 254:
        messages.error(
            request,
            "Please enter a valid email address.",
        )

        return redirect("orders:checkout")

    try:
        validate_email(email)

    except ValidationError:
        messages.error(
            request,
            "Please enter a valid email address.",
        )

        return redirect("orders:checkout")

    if len(address_line_1) > 255 or len(address_line_2) > 255:
        messages.error(
            request,
            "Please check your delivery address.",
        )

        return redirect("orders:checkout")

    if len(city) > 100 or len(district) > 100:
        messages.error(
            request,
            "Please enter a valid city and district.",
        )

        return redirect("orders:checkout")

    if len(postal_code) > 20 or len(country) > 100:
        messages.error(
            request,
            "Please check your postal code and country.",
        )

        return redirect("orders:checkout")

    # =====================================
    # DATABASE TRANSACTION
    # =====================================

    try:

        with transaction.atomic():

            # ---------------------------------
            # GET CUSTOMER CART
            # ---------------------------------

            cart_items = list(
                CartItem.objects.filter(
                    user=request.user
                )
                .select_related(
                    "product",
                    "product__category",
                )
                .order_by("id")
            )

            if not cart_items:
                raise ValueError(
                    "Your cart is empty."
                )

            product_ids = [
                item.product_id
                for item in cart_items
            ]

            # ---------------------------------
            # LOCK PRODUCTS
            # ---------------------------------

            locked_products = {
                product.id: product

                for product in (
                    Product.objects
                    .select_for_update()
                    .select_related("category")
                    .filter(id__in=product_ids)
                    .order_by("id")
                )
            }

            subtotal = Decimal("0.00")

            prepared_items = []

            # ---------------------------------
            # VALIDATE PRODUCTS AND STOCK
            # ---------------------------------

            for cart_item in cart_items:

                product = locked_products.get(
                    cart_item.product_id
                )

                if product is None:
                    raise ValueError(
                        "A product in your cart is no longer available."
                    )

                if not product.is_active:
                    raise ValueError(
                        f"{product.name} is no longer available."
                    )

                if (
                    product.category is not None
                    and not product.category.is_active
                ):
                    raise ValueError(
                        f"{product.name} is no longer available."
                    )

                if cart_item.quantity < 1:
                    raise ValueError(
                        "Invalid product quantity."
                    )

                if product.stock_quantity < cart_item.quantity:
                    raise ValueError(
                        f"Only {product.stock_quantity} units of "
                        f"{product.name} are currently available."
                    )

                unit_price = money(product.price)

                line_total = money(
                    unit_price * cart_item.quantity
                )

                subtotal += line_total

                prepared_items.append({
                    "product": product,
                    "quantity": cart_item.quantity,
                    "unit_price": unit_price,
                    "line_total": line_total,
                })

            subtotal = money(subtotal)

            # ---------------------------------
            # CALCULATE ALL ORDER AMOUNTS
            # ---------------------------------

            amounts = calculate_order_totals(
                subtotal=subtotal,
                city=city,
                district=district,
                country=country,
                payment_method=payment_method,
                store_settings=store_settings,
            )

            subtotal = amounts["subtotal"]

            shipping_fee = amounts["shipping_fee"]

            tax_amount = amounts["tax_amount"]

            discount_amount = Decimal("0.00")

            total = amounts["total"]

            # ---------------------------------
            # PAYMENT STATUS
            # ---------------------------------

            if payment_method == Order.PaymentMethod.CARD_DEMO:

                payment_status = (
                    Order.PaymentStatus.DEMO_SUCCESS
                )

            else:

                payment_status = (
                    Order.PaymentStatus.COD_PENDING
                )

            # ---------------------------------
            # CREATE MAIN ORDER
            # ---------------------------------

            order = Order.objects.create(

                customer=request.user,

                recipient_name=recipient_name,

                phone_number=phone_number,

                email=email,

                address_line_1=address_line_1,

                address_line_2=address_line_2,

                city=city,

                district=district,

                postal_code=postal_code,

                country=country,

                subtotal=subtotal,

                shipping_fee=shipping_fee,

                tax_amount=tax_amount,

                discount_amount=discount_amount,

                total_amount=total,

                payment_method=payment_method,

                payment_status=payment_status,

                status=Order.Status.CONFIRMED,

                customer_note=customer_note,
            )

            # ---------------------------------
            # CREATE ORDER ITEMS
            # AND DEDUCT STOCK
            # ---------------------------------

            for prepared in prepared_items:

                product = prepared["product"]

                quantity = prepared["quantity"]

                OrderItem.objects.create(

                    order=order,

                    product=product,

                    product_name=product.name,

                    product_sku=product.sku,

                    unit_price=prepared["unit_price"],

                    quantity=quantity,

                    line_total=prepared["line_total"],
                )

                product.stock_quantity -= quantity

                product.save(
                    update_fields=["stock_quantity"]
                )

            # ---------------------------------
            # CLEAR CUSTOMER CART
            # ---------------------------------

            CartItem.objects.filter(
                user=request.user
            ).delete()

    except ValueError as error:

        messages.error(
            request,
            str(error),
        )

        return redirect("orders:checkout")

    except Exception:

        messages.error(
            request,
            "We could not complete your order. Please try again.",
        )

        return redirect("orders:checkout")

    # -------------------------------------
    # SUCCESS
    # -------------------------------------

    return redirect(
        "orders:order_confirmation",
        order_number=order.order_number,
    )


# =========================================
# ORDER CONFIRMATION
# =========================================

@login_required
def order_confirmation(request, order_number):

    order = get_object_or_404(
        Order.objects.prefetch_related("items"),
        order_number=order_number,
        customer=request.user,
    )

    return render(
        request,
        "orders/order_confirmation.html",
        {
            "order": order,
            "currency": get_currency(),
        },
    )


# =========================================
# CUSTOMER ORDER HISTORY
# =========================================

@login_required
def order_history(request):

    orders = Order.objects.filter(
        customer=request.user
    ).order_by("-created_at")

    return render(
        request,
        "orders/order_history.html",
        {
            "orders": orders,
            "currency": get_currency(),
        },
    )


# =========================================
# CUSTOMER ORDER DETAIL
# =========================================

@login_required
def order_detail(request, order_number):

    order = get_object_or_404(
        Order.objects.prefetch_related("items"),
        order_number=order_number,
        customer=request.user,
    )

    return render(
        request,
        "orders/order_detail.html",
        {
            "order": order,
            "currency": get_currency(),
        },
    )


# =========================================
# DOWNLOAD PDF RECEIPT
# =========================================

@login_required
def download_receipt(request, order_number):
    """
    Generates a professionally styled PDF receipt
    for the signed-in customer's order.
    """

    order = get_object_or_404(
        Order.objects.prefetch_related("items"),
        order_number=order_number,
        customer=request.user,
    )

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=22 * mm,
        title=f"LIVORA Order Receipt - {order.order_number}",
        author="LIVORA",
    )

    styles = getSampleStyleSheet()

    # -------------------------------------
    # PDF TEXT STYLES
    # -------------------------------------

    brand_style = ParagraphStyle(
        "LivoraBrand",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=25,
        leading=29,
        textColor=LIVORA_BROWN,
        alignment=TA_LEFT,
    )

    receipt_title_style = ParagraphStyle(
        "LivoraReceiptTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=LIVORA_DARK,
        alignment=TA_RIGHT,
    )

    section_style = ParagraphStyle(
        "LivoraSection",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=LIVORA_BROWN,
        spaceBefore=3,
        spaceAfter=8,
    )

    normal_style = ParagraphStyle(
        "LivoraNormal",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=14,
        textColor=LIVORA_DARK,
    )

    muted_style = ParagraphStyle(
        "LivoraMuted",
        parent=normal_style,
        fontSize=8,
        leading=12,
        textColor=LIVORA_MUTED,
    )

    label_style = ParagraphStyle(
        "LivoraLabel",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=10,
        textColor=LIVORA_MUTED,
    )

    value_style = ParagraphStyle(
        "LivoraValue",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=13,
        textColor=LIVORA_DARK,
    )

    table_header_style = ParagraphStyle(
        "LivoraTableHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=LIVORA_WHITE,
    )

    table_cell_style = ParagraphStyle(
        "LivoraTableCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=LIVORA_DARK,
    )

    total_label_style = ParagraphStyle(
        "LivoraTotalLabel",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=LIVORA_MUTED,
    )

    grand_total_style = ParagraphStyle(
        "LivoraGrandTotal",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=LIVORA_BROWN,
    )

    footer_thanks_style = ParagraphStyle(
        "LivoraThanks",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=LIVORA_BROWN,
        alignment=TA_CENTER,
    )

    footer_message_style = ParagraphStyle(
        "LivoraFooterMessage",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=12,
        textColor=LIVORA_MUTED,
        alignment=TA_CENTER,
    )

    story = []

    currency = get_currency()

    # -------------------------------------
    # RECEIPT HEADING
    # -------------------------------------

    header_table = Table(
        [[
            Paragraph("LIVORA", brand_style),

            Paragraph(
                "ORDER RECEIPT",
                receipt_title_style,
            ),
        ]],
        colWidths=[87 * mm, 87 * mm],
    )

    header_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ("LINEBELOW", (0, 0), (-1, -1), 1, LIVORA_COPPER),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))

    story.append(header_table)
    story.append(Spacer(1, 13))

    # -------------------------------------
    # ORDER INFORMATION
    # -------------------------------------

    order_info = Table(
        [[
            [
                Paragraph("ORDER NUMBER", label_style),

                Paragraph(
                    receipt_text(order.order_number),
                    value_style,
                ),
            ],
            [
                Paragraph("ORDER DATE", label_style),

                Paragraph(
                    order.created_at.strftime(
                        "%d %B %Y, %I:%M %p"
                    ),
                    value_style,
                ),
            ],
        ]],
        colWidths=[87 * mm, 87 * mm],
    )

    order_info.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, -1), LIVORA_SOFT),
        ("BOX", (0, 0), (-1, -1), 0.5, LIVORA_BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))

    story.append(order_info)
    story.append(Spacer(1, 17))

    # -------------------------------------
    # DELIVERY INFORMATION
    # -------------------------------------

    story.append(
        Paragraph(
            "DELIVERY INFORMATION",
            section_style,
        )
    )

    delivery_contact = [
        Paragraph(
            receipt_text(order.recipient_name),
            value_style,
        ),

        Spacer(1, 3),

        Paragraph(
            receipt_text(order.phone_number),
            normal_style,
        ),

        Paragraph(
            receipt_text(order.email),
            normal_style,
        ),
    ]

    address_lines = [
        order.address_line_1,
        order.address_line_2,
        f"{order.city}, {order.district}",
        order.postal_code,
        order.country,
    ]

    address_paragraphs = []

    for line in address_lines:

        if line:

            address_paragraphs.append(
                Paragraph(
                    receipt_text(line),
                    normal_style,
                )
            )

    delivery_table = Table(
        [[
            delivery_contact,
            address_paragraphs,
        ]],
        colWidths=[87 * mm, 87 * mm],
    )

    delivery_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, -1), LIVORA_WHITE),
        ("BOX", (0, 0), (-1, -1), 0.6, LIVORA_BORDER),
        ("LINEBEFORE", (1, 0), (1, 0), 0.6, LIVORA_BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))

    story.append(delivery_table)
    story.append(Spacer(1, 17))

    # -------------------------------------
    # ORDER ITEMS
    # -------------------------------------

    story.append(
        Paragraph(
            "ORDER SUMMARY",
            section_style,
        )
    )

    table_data = [[
        Paragraph("PRODUCT", table_header_style),
        Paragraph("SKU", table_header_style),
        Paragraph("QTY", table_header_style),
        Paragraph("UNIT PRICE", table_header_style),
        Paragraph("TOTAL", table_header_style),
    ]]

    for item in order.items.all():

        table_data.append([
            Paragraph(
                receipt_text(item.product_name),
                table_cell_style,
            ),

            Paragraph(
                receipt_text(item.product_sku),
                table_cell_style,
            ),

            Paragraph(
                str(item.quantity),
                table_cell_style,
            ),

            Paragraph(
                receipt_money(
                    item.unit_price,
                    currency,
                ),
                table_cell_style,
            ),

            Paragraph(
                receipt_money(
                    item.line_total,
                    currency,
                ),
                table_cell_style,
            ),
        ])

    items_table = Table(
        table_data,
        repeatRows=1,
        colWidths=[
            66 * mm,
            31 * mm,
            14 * mm,
            31 * mm,
            32 * mm,
        ],
    )

    items_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), LIVORA_BROWN),
        ("TEXTCOLOR", (0, 0), (-1, 0), LIVORA_WHITE),
        (
            "ROWBACKGROUNDS",
            (0, 1),
            (-1, -1),
            [LIVORA_WHITE, LIVORA_SOFT],
        ),
        ("GRID", (0, 0), (-1, -1), 0.4, LIVORA_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))

    story.append(items_table)
    story.append(Spacer(1, 14))

    # -------------------------------------
    # ORDER TOTALS
    # -------------------------------------

    totals_data = [
        [
            Paragraph("Subtotal", total_label_style),

            Paragraph(
                receipt_money(order.subtotal, currency),
                normal_style,
            ),
        ],
        [
            Paragraph("Shipping", total_label_style),

            Paragraph(
                receipt_money(order.shipping_fee, currency),
                normal_style,
            ),
        ],
        [
            Paragraph("Tax", total_label_style),

            Paragraph(
                receipt_money(order.tax_amount, currency),
                normal_style,
            ),
        ],
        [
            Paragraph("ORDER TOTAL", grand_total_style),

            Paragraph(
                receipt_money(order.total_amount, currency),
                grand_total_style,
            ),
        ],
    ]

    totals_table = Table(
        totals_data,
        colWidths=[120 * mm, 54 * mm],
        hAlign="RIGHT",
    )

    totals_table.setStyle(TableStyle([
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEABOVE", (0, 3), (-1, 3), 1, LIVORA_COPPER),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 3), (-1, 3), 10),
        ("BOTTOMPADDING", (0, 3), (-1, 3), 10),
    ]))

    story.append(totals_table)
    story.append(Spacer(1, 15))

    # -------------------------------------
    # PAYMENT INFORMATION
    # -------------------------------------

    story.append(
        Paragraph(
            "PAYMENT INFORMATION",
            section_style,
        )
    )

    if order.payment_method == Order.PaymentMethod.CARD_DEMO:

        payment_text = (
            "Card Payment Selected. "
        )

    else:

        payment_text = (
            "Cash on Delivery. "
            "Payment is due when the order is delivered."
        )

    payment_data = [
        [
            Paragraph("PAYMENT METHOD", label_style),

            Paragraph(
                receipt_text(
                    order.get_payment_method_display()
                ),
                value_style,
            ),
        ],
        [
            Paragraph("PAYMENT INFORMATION", label_style),

            Paragraph(
                receipt_text(payment_text),
                normal_style,
            ),
        ],
        [
            Paragraph("ORDER STATUS", label_style),

            Paragraph(
                receipt_text(
                    order.get_status_display()
                ),
                value_style,
            ),
        ],
    ]

    payment_table = Table(
        payment_data,
        colWidths=[48 * mm, 126 * mm],
    )

    payment_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIVORA_SOFT),
        ("BOX", (0, 0), (-1, -1), 0.5, LIVORA_BORDER),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, LIVORA_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))

    story.append(payment_table)
    story.append(Spacer(1, 24))

    # -------------------------------------
    # RECEIPT FOOTER MESSAGE
    # -------------------------------------

    footer_content = [
        Paragraph(
            "Thank you for choosing LIVORA.",
            footer_thanks_style,
        ),

        Spacer(1, 4),

        Paragraph(
            "We appreciate your order. "
            "Please keep this receipt for your records.",
            footer_message_style,
        ),
    ]

    story.append(
        KeepTogether(footer_content)
    )

    # -------------------------------------
    # BUILD PDF
    # -------------------------------------

    document.build(
        story,
        onFirstPage=draw_receipt_footer,
        onLaterPages=draw_receipt_footer,
    )

    pdf = buffer.getvalue()

    buffer.close()

    response = HttpResponse(
        pdf,
        content_type="application/pdf",
    )

    response["Content-Disposition"] = (
        f'attachment; filename="LIVORA-{order.order_number}.pdf"'
    )

    return response
