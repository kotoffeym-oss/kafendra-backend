from django.contrib import admin

from apps.core.media import ImageThumbnailAdminMixin

from .models import Teacher


@admin.register(Teacher)
class TeacherAdmin(ImageThumbnailAdminMixin, admin.ModelAdmin):
    image_field_name = "photo"
    list_display = (
        "image_thumb",
        "full_name",
        "position",
        "academic_degree",
        "academic_title",
        "gender",
        "is_head",
        "order",
        "is_active",
    )
    list_display_links = ("full_name",)
    list_filter = ("is_active", "is_head", "gender")
    search_fields = (
        "full_name",
        "position",
        "academic_degree",
        "academic_title",
        "email",
        "interests",
    )
    list_editable = ("order", "is_active")
    prepopulated_fields = {"slug": ("full_name",)}
    filter_horizontal = ("disciplines",)
    readonly_fields = ("image_preview", "created_at", "updated_at")
    fieldsets = (
        (
            "Основная информация",
            {
                "fields": (
                    "full_name",
                    "slug",
                    "gender",
                    "position",
                    "academic_degree",
                    "academic_title",
                    "is_head",
                    "order",
                    "is_active",
                )
            },
        ),
        (
            "Фотография",
            {"fields": ("photo", "image_preview")},
        ),
        (
            "Контакты и описание",
            {"fields": ("email", "bio", "interests")},
        ),
        (
            "Преподаваемые дисциплины",
            {"fields": ("disciplines",)},
        ),
        (
            "Служебная информация",
            {
                "classes": ("collapse",),
                "fields": ("created_at", "updated_at"),
            },
        ),
    )
