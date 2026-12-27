
from .models import WebsiteContent


def website_content(request):
    """
    Make editable website information available
    to all Django templates.
    """

    return {
        "website_content": WebsiteContent.get_content(),
    }
