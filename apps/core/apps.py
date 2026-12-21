from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"
    verbose_name = "Общее"

    def ready(self) -> None:
        from apps.core.media import register_image_field
        from apps.core.models import Partner

        register_image_field(Partner, "logo", max_width=800, max_height=800)
