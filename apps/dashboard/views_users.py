from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .decorators import admin_required
from .forms_users import (
    UserManagementForm,
    ManagerPermissionForm,
)
from .models import ManagerPermission


User = get_user_model()


# =========================================================
# SHARED USER LIST
# =========================================================

def _user_list(
    request,
    role,
    page_title,
    template_name,
    extra_context=None,
):
    """
    Shared search, filtering and pagination for:
    - Administrators
    - Managers
    - Customers
    """

    search = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()

    users = User.objects.filter(role=role).order_by("-date_joined")

    # Search by name, email or phone number.
    if search:
        users = users.filter(
            Q(first_name__icontains=search)
            | Q(last_name__icontains=search)
            | Q(email__icontains=search)
            | Q(phone__icontains=search)
        )

    # Filter by account status.
    if status == "active":
        users = users.filter(is_active=True)
    elif status == "inactive":
        users = users.filter(is_active=False)

    # Counts are calculated independently of the filters.
    counts = User.objects.filter(role=role).aggregate(
        total=Count("id"),
        active=Count("id", filter=Q(is_active=True)),
        inactive=Count("id", filter=Q(is_active=False)),
    )

    paginator = Paginator(users, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "page_title": page_title,
        "users": page_obj,
        "page_obj": page_obj,
        "search": search,
        "status": status,
        "counts": counts,
    }

    if extra_context:
        context.update(extra_context)

    return render(request, template_name, context)


# =========================================================
# ADMINISTRATOR MANAGEMENT
# =========================================================

@admin_required
def admin_user_list(request):
    return _user_list(
        request,
        User.Role.ADMIN,
        "Administrator Management",
        "dashboard/users/admin_list.html",
        {
            "create_url": "dashboard:admin_user_create",
            "edit_url": "dashboard:admin_user_edit",
            "toggle_url": "dashboard:admin_user_toggle",
        },
    )


@admin_required
def admin_user_create(request):
    if request.method == "POST":
        form = UserManagementForm(
            request.POST,
            role=User.Role.ADMIN,
        )

        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                user.is_staff = True
                user.save(update_fields=["is_staff"])

            messages.success(
                request,
                "Administrator account created successfully.",
            )
            return redirect("dashboard:admin_user_list")

    else:
        form = UserManagementForm(role=User.Role.ADMIN)

    return render(
        request,
        "dashboard/users/user_form.html",
        {
            "form": form,
            "page_title": "Create Administrator",
            "role_label": "Administrator",
            "cancel_url": "dashboard:admin_user_list",
        },
    )


@admin_required
def admin_user_edit(request, user_id):
    account = get_object_or_404(
        User,
        pk=user_id,
        role=User.Role.ADMIN,
    )

    if request.method == "POST":
        form = UserManagementForm(
            request.POST,
            instance=account,
            role=User.Role.ADMIN,
        )

        if form.is_valid():

            # Prevent an administrator from deactivating
            # their own account.
            if (
                account.pk == request.user.pk
                and not form.cleaned_data["is_active"]
            ):
                messages.error(
                    request,
                    "You cannot deactivate your own administrator account.",
                )

            else:
                with transaction.atomic():

                    # Lock active administrator records before
                    # checking whether this is the last active admin.
                    active_admins = User.objects.select_for_update().filter(
                        role=User.Role.ADMIN,
                        is_active=True,
                    )

                    if (
                        account.is_active
                        and not form.cleaned_data["is_active"]
                        and active_admins.count() <= 1
                    ):
                        messages.error(
                            request,
                            "The last active administrator cannot be deactivated.",
                        )

                    else:
                        form.save()

                        account.is_staff = True
                        account.save(update_fields=["is_staff"])

                        messages.success(
                            request,
                            "Administrator account updated successfully.",
                        )

                        return redirect("dashboard:admin_user_list")

    else:
        form = UserManagementForm(
            instance=account,
            role=User.Role.ADMIN,
        )

    return render(
        request,
        "dashboard/users/user_form.html",
        {
            "form": form,
            "page_title": "Edit Administrator",
            "role_label": "Administrator",
            "cancel_url": "dashboard:admin_user_list",
            "account": account,
        },
    )


@admin_required
@require_POST
def admin_user_toggle(request, user_id):
    with transaction.atomic():

        account = get_object_or_404(
            User.objects.select_for_update(),
            pk=user_id,
            role=User.Role.ADMIN,
        )

        # Prevent self-deactivation.
        if account.pk == request.user.pk:
            messages.error(
                request,
                "You cannot deactivate your own administrator account.",
            )
            return redirect("dashboard:admin_user_list")

        # Prevent deactivating the final active administrator.
        if account.is_active:

            active_admins = User.objects.select_for_update().filter(
                role=User.Role.ADMIN,
                is_active=True,
            )

            if active_admins.count() <= 1:
                messages.error(
                    request,
                    "The last active administrator cannot be deactivated.",
                )
                return redirect("dashboard:admin_user_list")

        account.is_active = not account.is_active
        account.save(update_fields=["is_active"])

    messages.success(
        request,
        "Administrator account status updated successfully.",
    )

    return redirect("dashboard:admin_user_list")


# =========================================================
# MANAGER MANAGEMENT
# =========================================================

@admin_required
def admin_manager_list(request):
    return _user_list(
        request,
        User.Role.MANAGER,
        "Manager Management",
        "dashboard/users/manager_list.html",
        {
            "create_url": "dashboard:admin_manager_create",
            "edit_url": "dashboard:admin_manager_edit",
            "toggle_url": "dashboard:admin_manager_toggle",
        },
    )


@admin_required
def admin_manager_create(request):
    if request.method == "POST":

        form = UserManagementForm(
            request.POST,
            role=User.Role.MANAGER,
        )

        permission_form = ManagerPermissionForm(request.POST)

        if form.is_valid() and permission_form.is_valid():

            with transaction.atomic():
                manager = form.save()

                # Explicitly associate permissions with the new manager.
                permission_form.save(manager=manager)

            messages.success(
                request,
                "Manager account and permissions created successfully.",
            )

            return redirect("dashboard:admin_manager_list")

    else:
        form = UserManagementForm(role=User.Role.MANAGER)
        permission_form = ManagerPermissionForm()

    return render(
        request,
        "dashboard/users/manager_form.html",
        {
            "form": form,
            "permission_form": permission_form,
            "page_title": "Create Manager",
            "cancel_url": "dashboard:admin_manager_list",
        },
    )


@admin_required
def admin_manager_edit(request, user_id):
    manager = get_object_or_404(
        User,
        pk=user_id,
        role=User.Role.MANAGER,
    )

    permission, _ = ManagerPermission.objects.get_or_create(
        manager=manager
    )

    if request.method == "POST":

        form = UserManagementForm(
            request.POST,
            instance=manager,
            role=User.Role.MANAGER,
        )

        permission_form = ManagerPermissionForm(
            request.POST,
            instance=permission,
            manager=manager,
        )

        if form.is_valid() and permission_form.is_valid():

            with transaction.atomic():
                form.save()

                # Explicitly associate the permission record
                # with the manager being edited.
                permission_form.save(manager=manager)

            messages.success(
                request,
                "Manager details and permissions updated successfully.",
            )

            return redirect("dashboard:admin_manager_list")

    else:
        form = UserManagementForm(
            instance=manager,
            role=User.Role.MANAGER,
        )

        permission_form = ManagerPermissionForm(
            instance=permission,
            manager=manager,
        )

    return render(
        request,
        "dashboard/users/manager_form.html",
        {
            "form": form,
            "permission_form": permission_form,
            "page_title": "Edit Manager",
            "cancel_url": "dashboard:admin_manager_list",
            "account": manager,
        },
    )


@admin_required
@require_POST
def admin_manager_toggle(request, user_id):
    with transaction.atomic():

        manager = get_object_or_404(
            User.objects.select_for_update(),
            pk=user_id,
            role=User.Role.MANAGER,
        )

        manager.is_active = not manager.is_active
        manager.save(update_fields=["is_active"])

    messages.success(
        request,
        "Manager account status updated successfully.",
    )

    return redirect("dashboard:admin_manager_list")


# =========================================================
# CUSTOMER MANAGEMENT
# =========================================================

@admin_required
def admin_customer_list(request):
    return _user_list(
        request,
        User.Role.CUSTOMER,
        "Customer Management",
        "dashboard/users/customer_list.html",
        {
            "create_url": None,
            "edit_url": "dashboard:admin_customer_edit",
            "toggle_url": "dashboard:admin_customer_toggle",
            "account_detail_url": "dashboard:admin_customer_detail",
        },
    )


@admin_required
def admin_customer_detail(request, user_id):
    customer = get_object_or_404(
        User,
        pk=user_id,
        role=User.Role.CUSTOMER,
    )

    orders = customer.orders.all().order_by("-created_at")

    paginator = Paginator(orders, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "dashboard/users/customer_detail.html",
        {
            "customer": customer,
            "orders": page_obj,
            "page_obj": page_obj,
            "order_count": customer.orders.count(),
        },
    )


@admin_required
def admin_customer_edit(request, user_id):
    customer = get_object_or_404(
        User,
        pk=user_id,
        role=User.Role.CUSTOMER,
    )

    if request.method == "POST":

        form = UserManagementForm(
            request.POST,
            instance=customer,
            role=User.Role.CUSTOMER,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Customer details updated successfully.",
            )

            return redirect(
                "dashboard:admin_customer_detail",
                user_id=customer.pk,
            )

    else:
        form = UserManagementForm(
            instance=customer,
            role=User.Role.CUSTOMER,
        )

    return render(
        request,
        "dashboard/users/user_form.html",
        {
            "form": form,
            "page_title": "Edit Customer",
            "role_label": "Customer",
            "cancel_url": "dashboard:admin_customer_list",
            "account": customer,
        },
    )


@admin_required
@require_POST
def admin_customer_toggle(request, user_id):
    with transaction.atomic():

        customer = get_object_or_404(
            User.objects.select_for_update(),
            pk=user_id,
            role=User.Role.CUSTOMER,
        )

        customer.is_active = not customer.is_active
        customer.save(update_fields=["is_active"])

    messages.success(
        request,
        "Customer account status updated successfully.",
    )

    return redirect("dashboard:admin_customer_list")