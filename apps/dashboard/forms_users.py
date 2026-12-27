
from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import ManagerPermission


User = get_user_model()


# =========================================================
# USER MANAGEMENT FORM
# =========================================================

class UserManagementForm(forms.ModelForm):
    """
    Shared form for creating and editing administrators,
    managers and customers.
    """

    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Enter password",
                "autocomplete": "new-password",
            }
        ),
        help_text="Required when creating a new account.",
        label="Password",
    )

    confirm_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Confirm password",
                "autocomplete": "new-password",
            }
        ),
        label="Confirm password",
    )

    class Meta:
        model = User

        fields = [
            "first_name",
            "last_name",
            "email",
            "phone",
            "is_active",
        ]

        labels = {
            "first_name": "First name",
            "last_name": "Last name",
            "email": "Email address",
            "phone": "Phone number",
            "is_active": "Active account",
        }

        widgets = {
            "first_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter first name",
                    "autocomplete": "given-name",
                }
            ),
            "last_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter last name",
                    "autocomplete": "family-name",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "name@example.com",
                    "autocomplete": "email",
                }
            ),
            "phone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "+94 00 000 0000",
                    "autocomplete": "tel",
                }
            ),
            "is_active": forms.CheckboxInput(
                attrs={
                    "class": "form-check-input",
                }
            ),
        }

    # -----------------------------------------------------
    # INITIALIZATION
    # -----------------------------------------------------

    def __init__(self, *args, role, **kwargs):
        self.role = role

        super().__init__(*args, **kwargs)

        if not self.instance.pk:
            self.fields["is_active"].initial = True

    # -----------------------------------------------------
    # EMAIL VALIDATION
    # -----------------------------------------------------

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()

        existing = User.objects.filter(
            email__iexact=email
        )

        if self.instance and self.instance.pk:
            existing = existing.exclude(
                pk=self.instance.pk
            )

        if existing.exists():
            raise ValidationError(
                "An account with this email address already exists."
            )

        return email

    # -----------------------------------------------------
    # PASSWORD VALIDATION
    # -----------------------------------------------------

    def clean(self):
        cleaned_data = super().clean()

        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if not self.instance.pk and not password:
            self.add_error(
                "password",
                "A password is required when creating an account.",
            )

        if password and password != confirm_password:
            self.add_error(
                "confirm_password",
                "The passwords do not match.",
            )

        first_name = cleaned_data.get("first_name")
        last_name = cleaned_data.get("last_name")

        if first_name is not None and not first_name.strip():
            self.add_error(
                "first_name",
                "First name cannot be empty.",
            )

        if last_name is not None and not last_name.strip():
            self.add_error(
                "last_name",
                "Last name cannot be empty.",
            )

        return cleaned_data

    # -----------------------------------------------------
    # SAVE USER
    # -----------------------------------------------------

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)

        user.role = self.role
        user.email = user.email.strip().lower()

        password = self.cleaned_data.get("password")

        if password:
            user.set_password(password)

        elif not user.pk:
            user.set_unusable_password()

        if commit:
            user.save()

        return user


# =========================================================
# MANAGER PERMISSION FORM
# =========================================================

class ManagerPermissionForm(forms.ModelForm):
    """
    Allows administrators to assign individual permissions
    to managers.

    Permissions are checked by the manager views as well
    as being displayed in the manager dashboard.
    """

    class Meta:
        model = ManagerPermission

        fields = [
            # Existing broad permissions
            "can_manage_products",
            "can_manage_categories",
            "can_manage_orders",
            "can_manage_customers",
            "can_view_reports",

            # Product permissions
            "can_view_products",
            "can_add_products",
            "can_edit_products",
            "can_delete_products",

            # Category permissions
            "can_view_categories",
            "can_add_categories",
            "can_edit_categories",
            "can_delete_categories",

            # Inventory permissions
            "can_view_inventory",
            "can_edit_inventory",

            # Order permissions
            "can_view_orders",
            "can_edit_orders",

            # Customer permissions
            "can_view_customers",
            "can_edit_customers",

            # Inquiry permissions
            "can_view_inquiries",
        ]

        labels = {
            "can_manage_products": "Manage All Products",
            "can_manage_categories": "Manage All Categories",
            "can_manage_orders": "Manage All Orders",
            "can_manage_customers": "Manage All Customers",
            "can_view_reports": "View Reports",

            "can_view_products": "View Products",
            "can_add_products": "Add Products",
            "can_edit_products": "Edit Products",
            "can_delete_products": "Delete Products",

            "can_view_categories": "View Categories",
            "can_add_categories": "Add Categories",
            "can_edit_categories": "Edit Categories",
            "can_delete_categories": "Delete Categories",

            "can_view_inventory": "View Inventory",
            "can_edit_inventory": "Update Inventory",

            "can_view_orders": "View Orders",
            "can_edit_orders": "Update Order Status",

            "can_view_customers": "View Customers",
            "can_edit_customers": "Edit Customer Information",

            "can_view_inquiries": "View Customer Inquiries",
        }

        widgets = {
            "can_manage_products": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "can_manage_categories": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "can_manage_orders": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "can_manage_customers": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "can_view_reports": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),

            "can_view_products": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "can_add_products": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "can_edit_products": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "can_delete_products": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),

            "can_view_categories": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "can_add_categories": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "can_edit_categories": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "can_delete_categories": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),

            "can_view_inventory": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "can_edit_inventory": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),

            "can_view_orders": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "can_edit_orders": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),

            "can_view_customers": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "can_edit_customers": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),

            "can_view_inquiries": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }

    # -----------------------------------------------------
    # INITIALIZATION
    # -----------------------------------------------------

    def __init__(self, *args, manager=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.manager = manager

    # -----------------------------------------------------
    # SAVE MANAGER PERMISSIONS
    # -----------------------------------------------------

    @transaction.atomic
    def save(self, commit=True, manager=None):
        permission = super().save(commit=False)

        selected_manager = manager or self.manager

        if selected_manager is None:
            raise ValueError(
                "A manager account must be provided "
                "when saving manager permissions."
            )

        if selected_manager.role != User.Role.MANAGER:
            raise ValidationError(
                "Permissions can only be assigned to manager accounts."
            )

        permission.manager = selected_manager

        # Synchronize the original broad permissions
        # with the individual permissions.
        permission.can_manage_products = any([
            permission.can_view_products,
            permission.can_add_products,
            permission.can_edit_products,
            permission.can_delete_products,
        ])

        permission.can_manage_categories = any([
            permission.can_view_categories,
            permission.can_add_categories,
            permission.can_edit_categories,
            permission.can_delete_categories,
        ])

        permission.can_manage_orders = any([
            permission.can_view_orders,
            permission.can_edit_orders,
        ])

        permission.can_manage_customers = any([
            permission.can_view_customers,
            permission.can_edit_customers,
            permission.can_view_inquiries,
        ])

        if commit:
            permission.save()

        return permission
