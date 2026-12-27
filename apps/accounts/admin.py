from django.contrib import admin
from .models import User


@admin.register(User)
class LivoraUserAdmin(admin.ModelAdmin):

    list_display = (
        "email",
        "first_name",
        "last_name",
        "role",
        "is_active",
        "date_joined",
    )

    list_filter = (
        "role",
        "is_active",
        "date_joined",
    )

    search_fields = (
        "email",
        "first_name",
        "last_name",
        "phone",
    )

    ordering = ("-date_joined",)

    readonly_fields = (
        "email",
        "first_name",
        "last_name",
        "phone",
        "role",
        "is_active",
        "is_staff",
        "is_superuser",
        "date_joined",
        "last_login",
    )

    # Staff account creation and editing will be
    # implemented through LIVORA's own staff interface.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False