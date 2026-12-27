from django.apps import AppConfig


class DashboardConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"

    name = "apps.dashboard"

    label = "dashboard"

    def ready(self):
        """
        Import signal handlers when Django starts.

        This ensures new orders and reviews can create
        admin notifications automatically.
        """
        from . import signals  # noqa: F401