from django import forms

from .models import Product


class ProductForm(forms.ModelForm):

    class Meta:
        model = Product

        fields = [
            "name",
            "sku",
            "category",
            "short_description",
            "description",
            "price",
            "compare_at_price",
            "image",
            "stock_quantity",
            "is_active",
            "is_featured",
        ]

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Product name",
            }),

            "sku": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Example: LIV-FUR-001",
            }),

            "category": forms.Select(attrs={
                "class": "form-control",
            }),

            "short_description": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "A short product introduction",
            }),

            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
            }),

            "price": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01",
                "min": "0",
            }),

            "compare_at_price": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01",
                "min": "0",
            }),

            "image": forms.ClearableFileInput(attrs={
                "class": "form-control",
            }),

            "stock_quantity": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
            }),

            "is_active": forms.CheckboxInput(attrs={
                "class": "form-check-input",
            }),

            "is_featured": forms.CheckboxInput(attrs={
                "class": "form-check-input",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Only active categories can be assigned to new products.
        self.fields["category"].queryset = (
            self.fields["category"].queryset.filter(
                is_active=True
            )
        )

    def clean(self):
        cleaned_data = super().clean()

        price = cleaned_data.get("price")
        compare_at_price = cleaned_data.get("compare_at_price")

        if (
            price is not None
            and compare_at_price is not None
            and compare_at_price <= price
        ):
            self.add_error(
                "compare_at_price",
                "The original price must be higher than the selling price."
            )

        return cleaned_data