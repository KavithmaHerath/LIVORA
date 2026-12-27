def format_sri_lankan_phone(phone):
    """
    Formats a Sri Lankan phone number for display.

    Example:
        0771234567   -> +94 77 123 4567
        94771234567  -> +94 77 123 4567

    This function does not modify the database value.
    """

    if not phone:
        return "Not provided"

    digits = "".join(character for character in str(phone) if character.isdigit())

    if digits.startswith("94") and len(digits) == 11:
        digits = digits[2:]

    elif digits.startswith("0") and len(digits) == 10:
        digits = digits[1:]

    if len(digits) == 9:
        return f"+94 {digits[:2]} {digits[2:5]} {digits[5:]}"

    return str(phone)