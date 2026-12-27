from decimal import Decimal, InvalidOperation

from django import template


register = template.Library()


@register.filter
def price_format(value):
    """
    Format prices with LKR-style thousands separators.

    Examples:
    8500       -> 8,500
    500        -> 500
    12750      -> 12,750
    8500.50    -> 8,500.50
    """

    if value is None or value == "":
        return "0"

    try:
        amount = Decimal(str(value))

        if amount == amount.to_integral_value():
            return f"{amount:,.0f}"

        return f"{amount:,.2f}".rstrip("0").rstrip(".")

    except (InvalidOperation, ValueError, TypeError):
        return value