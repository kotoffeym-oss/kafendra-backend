from django.contrib import admin
from django.utils import timezone

from apps.core.media import MediaAndPreviewAdminMixin

from .models import ProjectCategory, ProjectMember, StudentProject


@admin.register(ProjectCategory)
class ProjectCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


class ProjectMemberInline(admin.TabularInline):
    model = ProjectMember
    extra = 1


@admin.register(StudentProject)
class StudentProjectAdmin(MediaAndPreviewAdminMixin, admin.ModelAdmin):
    image_field_name = "cover"
    preview_url_path = "/pages/project.html?id={slug}"
    list_display = (
        "image_thumb",
        "title",
        "category",
        "year",
        "client",
        "supervisor",
        "status",
        "published_at",
        "is_featured",
        "is_visible_on_site",
        "preview_link",
    )
    list_display_links = ("title",)
    fieldsets = (
        (
            "Основная информация",
            {
                "fields": (
                    "title",
                    "slug",
                    "category",
                    "year",
                    "client",
                    "supervisor",
                    "is_featured",
                )
            },
        ),
        (
            "Описание и результаты",
            {
                "fields": (
                    "short_description",
                    "description",
                    "results",
                    "tech_stack",
                )
            },
        ),
        (
            "Медиа и ссылки",
            {
                "fields": (
                    "cover",
                    "image_preview",
                    "repository_url",
                    "demo_url",
                )
            },
        ),
        (
            "Публикация",
            {
                "fields": (
                    "status",
                    "published_at",
                    "preview_token",
                    "preview_link",
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )
    list_filter = ("status", "category", "year", "is_featured")
    search_fields = ("title", "short_description", "results", "tech_stack", "client")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("supervisor",)
    readonly_fields = (
        "image_preview",
        "preview_link",
        "preview_token",
        "created_at",
        "updated_at",
    )
    inlines = [ProjectMemberInline]
    actions = ["publish_selected"]

    @admin.display(boolean=True, description="На сайте")
    def is_visible_on_site(self, obj: StudentProject) -> bool:
        return obj.is_published

    @admin.action(description="Опубликовать выбранные")
    def publish_selected(self, request, queryset) -> None:
        queryset.filter(published_at__isnull=True).update(published_at=timezone.now())
        queryset.update(status=StudentProject.Status.PUBLISHED)
