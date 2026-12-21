from django.contrib import admin

from .models import Teacher


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "position",
        "academic_degree",
        "academic_title",
        "gender",
        "is_head",
        "order",
        "is_active",
    )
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
    readonly_fields = ("created_at", "updated_at")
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
            {"fields": ("photo",)},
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
