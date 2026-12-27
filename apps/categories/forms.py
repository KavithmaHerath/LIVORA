from django import forms

from .models import Category


class CategoryForm(forms.ModelForm):
    """
    Category form for creating and editing main categories
    and subcategories.
    """

    class Meta:
        model = Category

        fields = [
            "name",
            "parent",
            "description",
            "image",
            "is_active",
        ]

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter category name",
            }),

            "parent": forms.Select(attrs={
                "class": "form-control",
            }),

            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Describe this category",
            }),

            "image": forms.ClearableFileInput(attrs={
                "class": "form-control",
                "accept": "image/*",
            }),

            "is_active": forms.CheckboxInput(attrs={
                "class": "form-check-input",
            }),
        }

        labels = {
            "name": "Category Name",
            "parent": "Parent Category",
            "description": "Description",
            "image": "Category Image",
            "is_active": "Active Category",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Load categories that can be selected as parents.
        categories = Category.objects.all().order_by("name")

        # A category cannot be its own parent.
        if self.instance and self.instance.pk:
            categories = categories.exclude(
                pk=self.instance.pk
            )

        self.fields["parent"].queryset = categories
        self.fields["parent"].required = False
        self.fields["parent"].empty_label = (
            "Main Category — No Parent"
        )

    def clean_name(self):
        name = self.cleaned_data["name"].strip()

        if not name:
            raise forms.ValidationError(
                "Category name cannot be empty."
            )

        return name

    def clean_parent(self):
        """
        Prevent circular parent relationships.

        For example:
        Furniture
            Bedroom
                Beds

        Beds cannot become the parent of Furniture.
        """

        parent = self.cleaned_data.get("parent")

        if parent is None:
            return None

        current = parent

        while current is not None:

            if (
                self.instance
                and self.instance.pk
                and current.pk == self.instance.pk
            ):
                raise forms.ValidationError(
                    "This parent would create a circular category structure."
                )

            current = current.parent

        return parent