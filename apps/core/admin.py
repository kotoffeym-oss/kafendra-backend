from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest

from apps.core.models import DepartmentInfo, FeedbackMessage, Partner

admin.site.site_header = "Кафедра ИСЭ ВолгГТУ — администрирование"
admin.site.site_title = "Админка кафедры ИСЭ"
admin.site.index_title = "Управление контентом сайта"


@admin.register(DepartmentInfo)
class DepartmentInfoAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "email", "updated_at")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Основное", {"fields": ("name", "short_name", "hero_subtitle", "about_text")}),
        (
            "Контакты кафедры",
            {
                "fields": (
                    "address",
                    "phone",
                    "email",
                    "secondary_email",
                    "map_url",
                    "university_url",
                )
            },
        ),
        (
            "Приёмная комиссия",
            {"fields": ("admission_phone", "admission_email", "admission_url")},
        ),
        ("Дополнительно", {"fields": ("tiobe_note", "created_at", "updated_at")}),
    )

    def has_add_permission(self, request: HttpRequest) -> bool:
        if DepartmentInfo.objects.exists():
            return False
        return super().has_add_permission(request)

    def has_delete_permission(self, request: HttpRequest, obj=None) -> bool:
        return False


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ("name", "url", "order", "is_active", "updated_at")
    list_editable = ("order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "description")
    readonly_fields = ("created_at", "updated_at")


@admin.register(FeedbackMessage)
class FeedbackMessageAdmin(admin.ModelAdmin):
    list_display = ("created_at", "name", "email", "topic", "is_processed")
    list_editable = ("is_processed",)
    list_filter = ("is_processed", "topic", "created_at")
    search_fields = ("name", "email", "message")
    readonly_fields = (
        "name",
        "email",
        "topic",
        "message",
        "is_consent_given",
        "created_at",
        "updated_at",
    )
    actions = ("mark_as_processed",)

    @admin.action(description="Отметить выбранные обращения как обработанные")
    def mark_as_processed(self, request: HttpRequest, queryset: QuerySet[FeedbackMessage]) -> None:
        queryset.update(is_processed=True)

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False
