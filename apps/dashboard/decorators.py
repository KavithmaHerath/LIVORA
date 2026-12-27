from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def admin_required(view_func):
    """
    Allows only authenticated administrators to open the admin dashboard.

    The role is checked on the server, not merely hidden in the sidebar.
    """

    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not request.user.is_authenticated:
            return redirect("login")

        if getattr(request.user, "role", None) != "ADMIN":
            messages.error(
                request,
                "You do not have permission to access this area."
            )
            return redirect("home")

        return view_func(request, *args, **kwargs)

    return wrapper