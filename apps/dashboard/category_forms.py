
from django import forms

from apps.categories.models import Category


class AdminCategoryForm(forms.ModelForm):

    class Meta:
        model = Category

        fields = [
            "name",
            "parent",
            "description",
            "image",
            "image_url",
            "is_active",
        ]

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "admin-input",
                "placeholder": "Enter category name",
            }),

            "parent": forms.Select(attrs={
                "class": "admin-input",
            }),

            "description": forms.Textarea(attrs={
                "class": "admin-input",
                "rows": 5,
                "placeholder": "Describe this category...",
            }),

            "image": forms.ClearableFileInput(attrs={
                "class": "admin-input",
                "accept": "image/*",
            }),

            "image_url": forms.URLInput(attrs={
                "class": "admin-input",
                "placeholder": "Optional alternative image URL",
            }),

            "is_active": forms.CheckboxInput(attrs={
                "class": "editor-checkbox",
            }),
        }

        labels = {
            "name": "Category Name",
            "parent": "Parent Category",
            "description": "Description",
            "image": "Upload Category Image",
            "image_url": "Alternative Image URL",
            "is_active": "Active Category",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        queryset = Category.objects.all().order_by("name")

        if self.instance and self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)

        self.fields["parent"].queryset = queryset
        self.fields["parent"].required = False
        self.fields["parent"].empty_label = "Main Category (No Parent)"

        self.fields["image"].required = False
        self.fields["image_url"].required = False

    def clean_name(self):
        name = self.cleaned_data["name"].strip()

        if not name:
            raise forms.ValidationError(
                "Category name cannot be empty."
            )

        return name

    def clean_parent(self):
        parent = self.cleaned_data.get("parent")

        if not parent:
            return None

        if self.instance and self.instance.pk == parent.pk:
            raise forms.ValidationError(
                "A category cannot be its own parent."
            )

        current = parent

        while current is not None:
            if self.instance and current.pk == self.instance.pk:
                raise forms.ValidationError(
                    "This parent would create a circular category structure."
                )

            current = current.parent

        return parent
