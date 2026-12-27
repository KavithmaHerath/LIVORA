from django import forms

from apps.website.models import (
    WebsiteBanner,
    HomePageSection,
    WebsiteContent,
)


class WebsiteBannerForm(forms.ModelForm):
    """Form for homepage and promotional banners."""

    class Meta:
        model = WebsiteBanner
        fields = [
            "title",
            "subtitle",
            "description",
            "banner_type",
            "image",
            "button_text",
            "button_url",
            "starts_at",
            "ends_at",
            "display_order",
            "is_active",
        ]

        widgets = {
            "title": forms.TextInput(attrs={
                "class": "admin-input",
                "placeholder": "Enter banner title",
            }),
            "subtitle": forms.TextInput(attrs={
                "class": "admin-input",
                "placeholder": "Enter subtitle",
            }),
            "description": forms.Textarea(attrs={
                "class": "admin-textarea",
                "rows": 4,
            }),
            "banner_type": forms.Select(attrs={
                "class": "admin-input",
            }),
            "image": forms.ClearableFileInput(attrs={
                "class": "admin-file-input",
                "accept": "image/*",
            }),
            "button_text": forms.TextInput(attrs={
                "class": "admin-input",
                "placeholder": "Example: Shop Now",
            }),
            "button_url": forms.TextInput(attrs={
                "class": "admin-input",
                "placeholder": "/shop/",
            }),
            "starts_at": forms.DateTimeInput(attrs={
                "class": "admin-input",
                "type": "datetime-local",
            }),
            "ends_at": forms.DateTimeInput(attrs={
                "class": "admin-input",
                "type": "datetime-local",
            }),
            "display_order": forms.NumberInput(attrs={
                "class": "admin-input",
                "min": 0,
            }),
        }

    def clean(self):
        cleaned_data = super().clean()

        starts_at = cleaned_data.get("starts_at")
        ends_at = cleaned_data.get("ends_at")

        if starts_at and ends_at and ends_at <= starts_at:
            self.add_error(
                "ends_at",
                "The ending date must be after the starting date.",
            )

        return cleaned_data


class HomePageSectionForm(forms.ModelForm):
    """Form for editing homepage section content."""

    class Meta:
        model = HomePageSection
        fields = [
            "section_type",
            "heading",
            "subtitle",
            "description",
            "display_order",
            "is_active",
        ]

        widgets = {
            "section_type": forms.Select(attrs={
                "class": "admin-input",
            }),
            "heading": forms.TextInput(attrs={
                "class": "admin-input",
            }),
            "subtitle": forms.TextInput(attrs={
                "class": "admin-input",
            }),
            "description": forms.Textarea(attrs={
                "class": "admin-textarea",
                "rows": 4,
            }),
            "display_order": forms.NumberInput(attrs={
                "class": "admin-input",
                "min": 0,
            }),
        }


class WebsiteContentForm(forms.ModelForm):
    """Form for all editable website information."""

    class Meta:
        model = WebsiteContent

        fields = [
            # Store
            "store_name",
            "store_tagline",
            "store_logo",
            "store_email",
            "store_phone",
            "store_address",
            "business_registration",

            # About
            "about_heading",
            "about_introduction",
            "company_story",
            "mission",
            "vision",
            "why_choose_us",
            "brand_values",
            "team_information",
            "about_image",

            # Contact
            "contact_heading",
            "contact_description",
            "contact_email",
            "contact_phone",
            "contact_address",
            "business_hours",
            "map_embed_url",

            # Footer
            "footer_description",
            "footer_copyright",
            "footer_email",
            "footer_phone",
            "facebook_url",
            "instagram_url",
            "pinterest_url",
            "youtube_url",
        ]

        widgets = {
            "store_name": forms.TextInput(attrs={"class": "admin-input"}),
            "store_tagline": forms.TextInput(attrs={"class": "admin-input"}),
            "store_logo": forms.ClearableFileInput(attrs={
                "class": "admin-file-input",
                "accept": "image/*",
            }),
            "store_email": forms.EmailInput(attrs={"class": "admin-input"}),
            "store_phone": forms.TextInput(attrs={"class": "admin-input"}),
            "store_address": forms.Textarea(attrs={
                "class": "admin-textarea",
                "rows": 3,
            }),
            "business_registration": forms.TextInput(
                attrs={"class": "admin-input"}
            ),

            "about_heading": forms.TextInput(attrs={"class": "admin-input"}),
            "about_introduction": forms.Textarea(attrs={
                "class": "admin-textarea",
                "rows": 5,
            }),
            "company_story": forms.Textarea(attrs={
                "class": "admin-textarea",
                "rows": 5,
            }),
            "mission": forms.Textarea(attrs={
                "class": "admin-textarea",
                "rows": 3,
            }),
            "vision": forms.Textarea(attrs={
                "class": "admin-textarea",
                "rows": 3,
            }),
            "why_choose_us": forms.Textarea(attrs={
                "class": "admin-textarea",
                "rows": 4,
            }),
            "brand_values": forms.Textarea(attrs={
                "class": "admin-textarea",
                "rows": 4,
            }),
            "team_information": forms.Textarea(attrs={
                "class": "admin-textarea",
                "rows": 4,
            }),
            "about_image": forms.ClearableFileInput(attrs={
                "class": "admin-file-input",
                "accept": "image/*",
            }),

            "contact_heading": forms.TextInput(attrs={
                "class": "admin-input",
            }),
            "contact_description": forms.Textarea(attrs={
                "class": "admin-textarea",
                "rows": 3,
            }),
            "contact_email": forms.EmailInput(attrs={
                "class": "admin-input",
            }),
            "contact_phone": forms.TextInput(attrs={
                "class": "admin-input",
            }),
            "contact_address": forms.Textarea(attrs={
                "class": "admin-textarea",
                "rows": 3,
            }),
            "business_hours": forms.Textarea(attrs={
                "class": "admin-textarea",
                "rows": 4,
            }),
            "map_embed_url": forms.URLInput(attrs={
                "class": "admin-input",
                "placeholder": "Map embed URL",
            }),

            "footer_description": forms.Textarea(attrs={
                "class": "admin-textarea",
                "rows": 3,
            }),
            "footer_copyright": forms.TextInput(attrs={
                "class": "admin-input",
            }),
            "footer_email": forms.EmailInput(attrs={
                "class": "admin-input",
            }),
            "footer_phone": forms.TextInput(attrs={
                "class": "admin-input",
            }),
            "facebook_url": forms.URLInput(attrs={
                "class": "admin-input",
            }),
            "instagram_url": forms.URLInput(attrs={
                "class": "admin-input",
            }),
            "pinterest_url": forms.URLInput(attrs={
                "class": "admin-input",
            }),
            "youtube_url": forms.URLInput(attrs={
                "class": "admin-input",
            }),
        }