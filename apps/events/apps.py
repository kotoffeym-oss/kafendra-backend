from django.apps import AppConfig


class EventsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.events"
    verbose_name = "Новости и мероприятия"

    def ready(self):
        from apps.core.media import register_image_field

        from .models import Event, EventMedia, NewsItem, NewsMedia

        register_image_field(NewsItem, "cover", max_width=1600, max_height=1600, quality=82)
        register_image_field(Event, "cover", max_width=1600, max_height=1600, quality=82)
        register_image_field(NewsMedia, "image", max_width=1600, max_height=1600, quality=82)
        register_image_field(EventMedia, "image", max_width=1600, max_height=1600, quality=82)
