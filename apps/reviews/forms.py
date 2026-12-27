
from django import forms

from .models import Review


class ReviewAdminForm(forms.ModelForm):

    class Meta:
        model = Review
        fields = ["rating", "title", "comment", "status"]

        widgets = {
            "rating": forms.Select(
                choices=[
                    (i, f"{i} Star{'s' if i != 1 else ''}")
                    for i in range(1, 6)
                ],
                attrs={"class": "admin-input"},
            ),
            "title": forms.TextInput(
                attrs={"class": "admin-input"}
            ),
            "comment": forms.Textarea(
                attrs={
                    "class": "admin-input",
                    "rows": 5,
                }
            ),
            "status": forms.Select(
                attrs={"class": "admin-input"}
            ),
        }


class CustomerReviewForm(forms.ModelForm):

    class Meta:
        model = Review
        fields = ["rating", "title", "comment"]

        widgets = {
            "rating": forms.Select(
                choices=[
                    (i, f"{i} Star{'s' if i != 1 else ''}")
                    for i in range(1, 6)
                ],
                attrs={"class": "review-form-control"},
            ),
            "title": forms.TextInput(
                attrs={
                    "class": "review-form-control",
                    "placeholder": "Give your review a title",
                    "maxlength": 150,
                }
            ),
            "comment": forms.Textarea(
                attrs={
                    "class": "review-form-control",
                    "placeholder": "Share your experience with this product...",
                    "rows": 5,
                }
            ),
        }
