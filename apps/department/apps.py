from django.apps import AppConfig


class DepartmentConfig(AppConfig):
    name = "apps.department"
    verbose_name = "Кафедра"

    def ready(self) -> None:
        from apps.core.media import register_image_field

        from .models import Teacher

        register_image_field(Teacher, "photo")
