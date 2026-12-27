
import secrets
import hashlib
import time
import hmac

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.shortcuts import render, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import (
    LoginForm,
    CustomerRegistrationForm,
    ManagerCreationForm,
    PasswordResetEmailForm,
    PasswordResetOTPForm,
    NewPasswordForm,
    ProfileUpdateForm,
)

from .models import User
from .decorators import role_required


# =========================================================
# PASSWORD RESET SESSION KEYS
# =========================================================

OTP_SESSION_EMAIL = "livora_reset_email"
OTP_SESSION_HASH = "livora_reset_otp_hash"
OTP_SESSION_EXPIRY = "livora_reset_otp_expiry"
OTP_SESSION_ATTEMPTS = "livora_reset_otp_attempts"
OTP_SESSION_VERIFIED = "livora_reset_verified"

# Development-only OTP notification
OTP_SESSION_DEV_CODE = "livora_reset_dev_code"

OTP_VALIDITY_SECONDS = getattr(
    settings,
    "LIVORA_OTP_VALIDITY_SECONDS",
    300,
)

OTP_MAX_ATTEMPTS = getattr(
    settings,
    "LIVORA_OTP_MAX_ATTEMPTS",
    5,
)


# =========================================================
# REDIRECT USERS TO THEIR CORRECT DASHBOARD
# =========================================================

def get_dashboard_url(user):

    if user.role == User.Role.ADMIN:
        return "dashboard:admin_overview"

    if user.role == User.Role.MANAGER:
        return "manager_dashboard"

    return "customer_dashboard"


# =========================================================
# HOME PAGE
# =========================================================

def home(request):

    if request.user.is_authenticated:
        return redirect(get_dashboard_url(request.user))

    return redirect("login")


# =========================================================
# LOGIN
# =========================================================

def login_view(request):

    if request.user.is_authenticated:
        return redirect(get_dashboard_url(request.user))

    form = LoginForm(request.POST or None)

    if request.method == "POST":

        if form.is_valid():

            email = form.cleaned_data["email"]
            password = form.cleaned_data["password"]

            user = authenticate(
                request,
                username=email,
                password=password,
            )

            if user is not None and user.is_active:

                login(request, user)

                messages.success(
                    request,
                    f"Welcome back, {user.first_name}!"
                )

                return redirect(get_dashboard_url(user))

            messages.error(
                request,
                "Invalid email or password, or the account is inactive."
            )

    return render(
        request,
        "accounts/login.html",
        {
            "form": form,
            "reset_step": None,
        },
    )


# =========================================================
# PASSWORD RESET HELPERS
# =========================================================

def clear_password_reset_session(request):

    for key in [
        OTP_SESSION_EMAIL,
        OTP_SESSION_HASH,
        OTP_SESSION_EXPIRY,
        OTP_SESSION_ATTEMPTS,
        OTP_SESSION_VERIFIED,
        OTP_SESSION_DEV_CODE,
    ]:
        request.session.pop(key, None)


def get_otp_hash(otp):

    return hashlib.sha256(
        (settings.SECRET_KEY + otp).encode("utf-8")
    ).hexdigest()


def password_reset_redirect(step):

    return redirect(
        f"{reverse('password_reset')}?step={step}"
    )


def get_reset_context(step, reset_form=None, dev_otp=None):

    context = {
        "form": LoginForm(),
        "reset_step": step,
        "reset_form": reset_form,
        "dev_otp": dev_otp if settings.DEBUG else None,
    }

    return context


# =========================================================
# PASSWORD RESET: EMAIL -> OTP -> NEW PASSWORD
# =========================================================

def password_reset_view(request):

    if request.user.is_authenticated:
        return redirect(get_dashboard_url(request.user))

    step = request.GET.get("step", "email")

    if step not in [
        "email",
        "verify",
        "new-password",
        "complete",
    ]:
        step = "email"

    # -----------------------------------------------------
    # STEP 1: ENTER EMAIL AND SEND OTP
    # -----------------------------------------------------

    if step == "email":

        form = PasswordResetEmailForm(request.POST or None)

        if request.method == "POST" and form.is_valid():

            email = form.cleaned_data["email"].strip()

            clear_password_reset_session(request)

            request.session[OTP_SESSION_EMAIL] = email
            request.session[OTP_SESSION_ATTEMPTS] = 0

            user = User.objects.filter(
                email__iexact=email,
                is_active=True,
            ).first()

            if user:

                # Generate a six-digit OTP.
                otp = f"{secrets.randbelow(1000000):06d}"

                # Store the OTP in the session for the
                # development popup only.
                if settings.DEBUG:
                    request.session[OTP_SESSION_DEV_CODE] = otp
                else:
                    request.session.pop(
                        OTP_SESSION_DEV_CODE,
                        None,
                    )

                # Store the hashed OTP.
                request.session[OTP_SESSION_HASH] = get_otp_hash(
                    otp
                )

                request.session[OTP_SESSION_EXPIRY] = (
                    int(time.time()) + OTP_VALIDITY_SECONDS
                )

                subject = "Your LIVORA password reset code"

                message = (
                    f"Hello {user.first_name or 'Customer'},\n\n"
                    f"Your LIVORA password reset verification code is: "
                    f"{otp}\n\n"
                    "This code expires in 5 minutes.\n"
                    "If you did not request a password reset, "
                    "you can ignore this email.\n\n"
                    "LIVORA"
                )

                try:

                    send_mail(
                        subject,
                        message,
                        settings.DEFAULT_FROM_EMAIL,
                        [user.email],
                        fail_silently=False,
                    )

                except Exception:

                    clear_password_reset_session(request)

                    form.add_error(
                        None,
                        "We could not send the verification email. "
                        "Please try again later."
                    )

                    return render(
                        request,
                        "accounts/login.html",
                        get_reset_context(
                            "email",
                            reset_form=form,
                        ),
                    )

            # Same message whether or not the email exists.
            messages.info(
                request,
                "If an active account exists for that email, "
                "a verification code has been sent."
            )

            return password_reset_redirect("verify")

        return render(
            request,
            "accounts/login.html",
            get_reset_context(
                "email",
                reset_form=form,
            ),
        )

    # -----------------------------------------------------
    # STEP 2: VERIFY SIX-DIGIT OTP
    # -----------------------------------------------------

    if step == "verify":

        if not request.session.get(OTP_SESSION_EMAIL):
            return password_reset_redirect("email")

        form = PasswordResetOTPForm(request.POST or None)

        if request.method == "POST" and form.is_valid():

            if not request.session.get(OTP_SESSION_HASH):

                form.add_error(
                    None,
                    "The verification code is unavailable. "
                    "Please request a new code."
                )

            elif int(time.time()) > request.session.get(
                OTP_SESSION_EXPIRY,
                0,
            ):

                clear_password_reset_session(request)

                form.add_error(
                    None,
                    "Your verification code has expired. "
                    "Please request a new one."
                )

            else:

                attempts = request.session.get(
                    OTP_SESSION_ATTEMPTS,
                    0,
                )

                if attempts >= OTP_MAX_ATTEMPTS:

                    clear_password_reset_session(request)

                    form.add_error(
                        None,
                        "Too many attempts. Please request a new code."
                    )

                else:

                    submitted_hash = get_otp_hash(
                        form.cleaned_data["otp"]
                    )

                    saved_hash = request.session.get(
                        OTP_SESSION_HASH,
                        "",
                    )

                    if hmac.compare_digest(
                        submitted_hash,
                        saved_hash,
                    ):

                        email = request.session.get(
                            OTP_SESSION_EMAIL
                        )

                        user_exists = User.objects.filter(
                            email__iexact=email,
                            is_active=True,
                        ).exists()

                        if user_exists:

                            request.session[OTP_SESSION_VERIFIED] = True

                            request.session.pop(
                                OTP_SESSION_HASH,
                                None,
                            )

                            request.session.pop(
                                OTP_SESSION_EXPIRY,
                                None,
                            )

                            request.session.pop(
                                OTP_SESSION_DEV_CODE,
                                None,
                            )

                            return password_reset_redirect(
                                "new-password"
                            )

                    request.session[OTP_SESSION_ATTEMPTS] = (
                        attempts + 1
                    )

                    form.add_error(
                        "otp",
                        "Invalid verification code."
                    )

        return render(
            request,
            "accounts/login.html",
            get_reset_context(
                "verify",
                reset_form=form,
                dev_otp=request.session.get(OTP_SESSION_DEV_CODE)
                if settings.DEBUG else None,
            ),
        )

    # -----------------------------------------------------
    # STEP 3: SET NEW PASSWORD
    # -----------------------------------------------------

    if step == "new-password":

        if not request.session.get(OTP_SESSION_VERIFIED):
            return password_reset_redirect("email")

        email = request.session.get(OTP_SESSION_EMAIL)

        user = User.objects.filter(
            email__iexact=email,
            is_active=True,
        ).first()

        if user is None:

            clear_password_reset_session(request)

            return password_reset_redirect("email")

        form = NewPasswordForm(request.POST or None)

        if request.method == "POST" and form.is_valid():

            new_password = form.cleaned_data["password1"]

            try:

                validate_password(
                    new_password,
                    user,
                )

            except ValidationError as error:

                form.add_error(
                    "password1",
                    error,
                )

            else:

                user.set_password(new_password)

                user.save(
                    update_fields=["password"]
                )

                clear_password_reset_session(request)

                messages.success(
                    request,
                    "Your password has been changed successfully. "
                    "You can now sign in."
                )

                return redirect("login")

        return render(
            request,
            "accounts/login.html",
            get_reset_context(
                "new-password",
                reset_form=form,
            ),
        )

    return password_reset_redirect("email")


# =========================================================
# CUSTOMER REGISTRATION
# =========================================================

def register_view(request):

    if request.user.is_authenticated:
        return redirect(get_dashboard_url(request.user))

    form = CustomerRegistrationForm(request.POST or None)

    if request.method == "POST":

        if form.is_valid():

            user = form.save()

            login(
                request,
                user,
                backend="django.contrib.auth.backends.ModelBackend",
            )

            messages.success(
                request,
                "Your LIVORA customer account has been created."
            )

            return redirect("customer_dashboard")

    return render(
        request,
        "accounts/register.html",
        {
            "form": form,
        },
    )


# =========================================================
# LOGOUT
# =========================================================

@require_POST
@login_required
def logout_view(request):

    logout(request)

    messages.success(
        request,
        "You have successfully logged out."
    )

    return redirect("login")


# =========================================================
# OLD ADMIN DASHBOARD
# =========================================================

@login_required
@role_required(User.Role.ADMIN)
def admin_dashboard(request):

    context = {
        "total_users": User.objects.count(),

        "total_managers": User.objects.filter(
            role=User.Role.MANAGER
        ).count(),

        "total_customers": User.objects.filter(
            role=User.Role.CUSTOMER
        ).count(),

        "total_admins": User.objects.filter(
            role=User.Role.ADMIN
        ).count(),
    }

    return render(
        request,
        "admin_dashboard/index.html",
        context,
    )


# =========================================================
# MANAGER DASHBOARD
# =========================================================

@login_required
@role_required(User.Role.MANAGER)
def manager_dashboard(request):

    context = {
        "total_customers": User.objects.filter(
            role=User.Role.CUSTOMER
        ).count(),
    }

    return render(
        request,
        "manager_dashboard/index.html",
        context,
    )


# =========================================================
# CUSTOMER DASHBOARD AND EDIT PROFILE
# =========================================================

@login_required
@role_required(User.Role.CUSTOMER)
def customer_dashboard(request):

    if request.method == "POST":

        profile_form = ProfileUpdateForm(
            request.POST,
            instance=request.user,
        )

        if profile_form.is_valid():

            profile_form.save()

            messages.success(
                request,
                "Your profile has been updated successfully."
            )

            return redirect("customer_dashboard")

        messages.error(
            request,
            "Please correct the errors below."
        )

    else:

        profile_form = ProfileUpdateForm(
            instance=request.user,
        )

    return render(
        request,
        "customer_dashboard/index.html",
        {
            "profile_form": profile_form,
        },
    )


# =========================================================
# STAFF LIST
# =========================================================

@role_required(User.Role.ADMIN)
def staff_list(request):

    staff_members = User.objects.filter(
        role__in=[
            User.Role.ADMIN,
            User.Role.MANAGER,
        ]
    ).order_by(
        "role",
        "first_name",
    )

    return render(
        request,
        "accounts/staff_list.html",
        {
            "staff_members": staff_members,
        },
    )


# =========================================================
# CREATE MANAGER
# =========================================================

@role_required(User.Role.ADMIN)
def manager_create(request):

    if request.method == "POST":

        form = ManagerCreationForm(request.POST)

        if form.is_valid():

            manager = form.save()

            messages.success(
                request,
                f"Manager account for {manager.first_name} "
                "was created successfully."
            )

            return redirect("staff_list")

    else:

        form = ManagerCreationForm()

    return render(
        request,
        "accounts/manager_create.html",
        {
            "form": form,
        },
    )


# =========================================================
# ACTIVATE / DEACTIVATE MANAGER
# =========================================================

@role_required(User.Role.ADMIN)
def manager_toggle_status(request, user_id):

    if request.method != "POST":
        return redirect("staff_list")

    manager = User.objects.filter(
        id=user_id,
        role=User.Role.MANAGER,
    ).first()

    if manager is None:

        messages.error(
            request,
            "Manager account not found."
        )

        return redirect("staff_list")

    manager.is_active = not manager.is_active

    manager.save(
        update_fields=["is_active"]
    )

    messages.success(
        request,
        "Manager account status updated."
    )

    return redirect("staff_list")
