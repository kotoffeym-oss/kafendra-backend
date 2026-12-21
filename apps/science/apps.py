from django.apps import AppConfig


class ScienceConfig(AppConfig):
    name = "apps.science"
    verbose_name = "Наука"

    def ready(self) -> None:
        from apps.core.media import register_image_field

        from .models import StudentProject

        register_image_field(StudentProject, "cover")
