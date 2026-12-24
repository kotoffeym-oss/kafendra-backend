from django.contrib import admin
from django.utils import timezone

from apps.core.media import MediaAndPreviewAdminMixin
from apps.core.models import PublishableModel

from .models import Contest, Event, EventMedia, NewsCategory, NewsItem, NewsMedia


@admin.action(description="Опубликовать выбранные")
def make_published(modeladmin, request, queryset):
    queryset.filter(published_at__isnull=True).update(
        status=PublishableModel.Status.PUBLISHED,
        published_at=timezone.now(),
    )
    queryset.filter(published_at__isnull=False).update(
        status=PublishableModel.Status.PUBLISHED,
    )


def _get_category(slug: str, default_name: str) -> NewsCategory:
    category, _ = NewsCategory.objects.get_or_create(
        slug=slug,
        defaults={"name": default_name},
    )
    return category


class NewsMediaInline(admin.TabularInline):
    model = NewsMedia
    extra = 1
    fields = ("image", "video_url", "caption", "order")


class EventMediaInline(admin.TabularInline):
    model = EventMedia
    extra = 1
    fields = ("image", "video_url", "caption", "order")


@admin.register(NewsItem)
class NewsItemAdmin(MediaAndPreviewAdminMixin, admin.ModelAdmin):
    image_field_name = "cover"
    preview_url_path = "/pages/article.html?id={slug}"
    list_display = (
        "title",
        "image_thumb",
        "status",
        "is_featured",
        "related_project",
        "published_at",
    )
    list_filter = ("status", "is_featured")
    search_fields = ("title", "excerpt", "content")
    prepopulated_fields = {"slug": ("title",)}
    exclude = ("category",)
    readonly_fields = ("image_preview", "preview_link", "preview_token")
    autocomplete_fields = ("related_project",)
    inlines = (NewsMediaInline,)
    actions = (make_published,)

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .exclude(category__slug="contests")
            .select_related("category", "related_project")
        )

    def save_model(self, request, obj, form, change):
        if obj.related_project_id:
            obj.category = _get_category("student-projects", "Студенческие проекты")
        else:
            obj.category = _get_category("news", "Новости")
        super().save_model(request, obj, form, change)


@admin.register(Contest)
class ContestAdmin(MediaAndPreviewAdminMixin, admin.ModelAdmin):
    image_field_name = "cover"
    preview_url_path = "/pages/article.html?id={slug}"
    list_display = ("title", "image_thumb", "status", "is_featured", "published_at")
    list_filter = ("status", "is_featured")
    search_fields = ("title", "excerpt", "content")
    prepopulated_fields = {"slug": ("title",)}
    exclude = ("category",)
    readonly_fields = ("image_preview", "preview_link", "preview_token")
    autocomplete_fields = ("related_project",)
    inlines = (NewsMediaInline,)
    actions = (make_published,)

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .filter(category__slug="contests")
            .select_related("category", "related_project")
        )

    def save_model(self, request, obj, form, change):
        obj.category = _get_category("contests", "Конкурсы")
        super().save_model(request, obj, form, change)


@admin.register(Event)
class EventAdmin(MediaAndPreviewAdminMixin, admin.ModelAdmin):
    image_field_name = "cover"
    preview_url_path = "/pages/article.html?id=event-{slug}"
    list_display = ("title", "image_thumb", "status", "starts_at", "location")
    list_filter = ("status",)
    search_fields = ("title", "description", "location")
    prepopulated_fields = {"slug": ("title",)}
    exclude = ("category",)
    readonly_fields = ("image_preview", "preview_link", "preview_token")
    inlines = (EventMediaInline,)
    actions = (make_published,)

    def save_model(self, request, obj, form, change):
        obj.category = _get_category("events", "Мероприятия")
        super().save_model(request, obj, form, change)


@admin.register(NewsCategory)
class NewsCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}

    def has_module_permission(self, request) -> bool:
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None) -> bool:
        return request.user.is_superuser

    def has_add_permission(self, request) -> bool:
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None) -> bool:
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None) -> bool:
        return request.user.is_superuser
