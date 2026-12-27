from django import forms
from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError

from .models import StoreSettings

User = get_user_model()


class StoreSettingsForm(forms.ModelForm):

    class Meta:
        model = StoreSettings
        exclude = ["updated_by", "updated_at"]

        widgets = {
            "store_name": forms.TextInput(attrs={"class": "admin-input"}),
            "support_email": forms.EmailInput(attrs={"class": "admin-input"}),
            "support_phone": forms.TextInput(attrs={"class": "admin-input"}),
            "currency": forms.TextInput(attrs={"class": "admin-input"}),
            "shipping_fee": forms.NumberInput(attrs={
                "class": "admin-input", "min": "0", "step": "0.01"
            }),
            "free_shipping_threshold": forms.NumberInput(attrs={
                "class": "admin-input", "min": "0", "step": "0.01"
            }),
            "tax_rate": forms.NumberInput(attrs={
                "class": "admin-input", "min": "0", "max": "100", "step": "0.01"
            }),
            "low_stock_threshold": forms.NumberInput(attrs={
                "class": "admin-input", "min": "0"
            }),
        }

    def clean(self):
        data = super().clean()

        shipping = data.get("shipping_fee")
        threshold = data.get("free_shipping_threshold")
        tax_rate = data.get("tax_rate")

        if shipping is not None and shipping < 0:
            self.add_error("shipping_fee", "Shipping cannot be negative.")

        if threshold is not None and threshold < 0:
            self.add_error(
                "free_shipping_threshold",
                "The free-shipping threshold cannot be negative.",
            )

        if tax_rate is not None and not 0 <= tax_rate <= 100:
            self.add_error("tax_rate", "Enter a tax rate between 0 and 100.")

        return data


class AdminProfileForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "admin-input"}),
            "last_name": forms.TextInput(attrs={"class": "admin-input"}),
            "email": forms.EmailInput(attrs={"class": "admin-input"}),
            "phone": forms.TextInput(attrs={"class": "admin-input"}),
        }

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        existing = User.objects.filter(email__iexact=email).exclude(
            pk=self.instance.pk
        )

        if existing.exists():
            raise ValidationError("This email address is already in use.")

        return email


class AdminPasswordForm(forms.Form):
    current_password = forms.CharField(
        label="Current password",
        widget=forms.PasswordInput(attrs={
            "class": "admin-input",
            "autocomplete": "current-password",
        }),
    )
    new_password1 = forms.CharField(
        label="New password",
        widget=forms.PasswordInput(attrs={
            "class": "admin-input",
            "autocomplete": "new-password",
        }),
    )
    new_password2 = forms.CharField(
        label="Confirm new password",
        widget=forms.PasswordInput(attrs={
            "class": "admin-input",
            "autocomplete": "new-password",
        }),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_current_password(self):
        password = self.cleaned_data["current_password"]

        if not self.user.check_password(password):
            raise ValidationError("Your current password is incorrect.")

        return password

    def clean(self):
        data = super().clean()
        password1 = data.get("new_password1")
        password2 = data.get("new_password2")

        if password1 and password2 and password1 != password2:
            self.add_error("new_password2", "The new passwords do not match.")

        if password1:
            password_validation.validate_password(password1, self.user)

        return data