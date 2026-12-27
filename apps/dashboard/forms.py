
from django import forms
from django.forms import inlineformset_factory

from apps.products.models import Product, ProductImage


class AdminProductForm(forms.ModelForm):

    class Meta:
        model = Product

        fields = [
            "name",
            "sku",
            "category",
            "short_description",
            "description",
            "specifications",
            "price",
            "compare_at_price",
            "image",
            "image_url",
            "stock_quantity",
            "is_active",
            "is_featured",
        ]

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "admin-input",
                "placeholder": "Enter product name",
            }),

            "sku": forms.TextInput(attrs={
                "class": "admin-input",
                "placeholder": "Example: LIV-FUR-001",
            }),

            "category": forms.Select(attrs={
                "class": "admin-input",
            }),

            "short_description": forms.TextInput(attrs={
                "class": "admin-input",
                "placeholder": "A short introduction to the product",
            }),

            "description": forms.Textarea(attrs={
                "class": "admin-input",
                "rows": 5,
                "placeholder": "Write the full product description...",
            }),

            "specifications": forms.Textarea(attrs={
                "class": "admin-input",
                "rows": 5,
                "placeholder": (
                    "Material: Solid wood\n"
                    "Colour: Natural oak\n"
                    "Dimensions: 120 x 60 cm"
                ),
            }),

            "price": forms.NumberInput(attrs={
                "class": "admin-input",
                "step": "0.01",
                "min": "0",
            }),

            "compare_at_price": forms.NumberInput(attrs={
                "class": "admin-input",
                "step": "0.01",
                "min": "0",
                "placeholder": "Optional original price",
            }),

            "image": forms.ClearableFileInput(attrs={
                "class": "admin-input",
                "accept": "image/*",
            }),

            "image_url": forms.URLInput(attrs={
                "class": "admin-input",
                "placeholder": "Optional image URL",
            }),

            "stock_quantity": forms.NumberInput(attrs={
                "class": "admin-input",
                "min": "0",
            }),

            "is_active": forms.CheckboxInput(attrs={
                "class": "admin-checkbox",
            }),

            "is_featured": forms.CheckboxInput(attrs={
                "class": "admin-checkbox",
            }),
        }

        labels = {
            "name": "Product Name",
            "sku": "SKU",
            "category": "Category",
            "short_description": "Short Description",
            "description": "Full Description",
            "specifications": "Product Specifications",
            "price": "Selling Price (LKR)",
            "compare_at_price": "Original Price (LKR)",
            "image": "Upload Main Product Image",
            "image_url": "Alternative Image URL",
            "stock_quantity": "Available Stock",
            "is_active": "Active Product",
            "is_featured": "Featured Product",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["category"].queryset = (
            self.fields["category"].queryset.filter(
                is_active=True
            ).order_by("name")
        )

        self.fields["image"].required = False
        self.fields["image_url"].required = False

    def clean(self):
        cleaned_data = super().clean()

        price = cleaned_data.get("price")
        original_price = cleaned_data.get("compare_at_price")

        if (
            price is not None
            and original_price is not None
            and original_price <= price
        ):
            self.add_error(
                "compare_at_price",
                "The original price must be higher than the selling price."
            )

        return cleaned_data


ProductImageFormSet = inlineformset_factory(
    Product,
    ProductImage,
    fields=("image", "image_url", "alt_text"),
    extra=2,
    can_delete=True,
    max_num=2,
    validate_max=True,
    widgets={
        "image": forms.ClearableFileInput(attrs={
            "class": "admin-input",
            "accept": "image/*",
        }),

        "image_url": forms.URLInput(attrs={
            "class": "admin-input",
            "placeholder": "Optional alternative image URL",
        }),

        "alt_text": forms.TextInput(attrs={
            "class": "admin-input",
            "placeholder": "Describe this image",
        }),
    }
)
