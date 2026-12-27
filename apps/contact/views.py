from django.contrib import messages
from django.shortcuts import render, redirect

from .forms import ContactForm
from apps.website.models import WebsiteContent


def contact_page(request):

    if request.method == "POST":
        form = ContactForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Thank you. Your message has been submitted."
            )

            return redirect("contact:contact")

    else:
        form = ContactForm()

    context = {
        "form": form,
        "website_content": WebsiteContent.get_content(),
    }

    return render(
        request,
        "public/contact.html",
        context,
    )