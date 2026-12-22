import csv

from django.contrib import admin
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group, Permission, User
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponse
from django.utils import timezone

from apps.core.management.commands.setup_roles import EDITORS_GROUP_NAME
from apps.core.media import ImageThumbnailAdminMixin
from apps.core.models import DepartmentInfo, FeedbackMessage, Partner

admin.site.site_header = "Кафедра ИСЭ ВолгГТУ — администрирование"
admin.site.site_title = "Админка кафедры ИСЭ"
admin.site.index_title = "Управление контентом сайта"

CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _escape_csv_cell(value: object) -> str:
    text = "" if value is None else str(value)
    if text and text[0] in CSV_FORMULA_PREFIXES:
        return f"'{text}"
    return text


@admin.register(DepartmentInfo)
class DepartmentInfoAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "email", "feedback_email", "updated_at")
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
                    "feedback_email",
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
class PartnerAdmin(ImageThumbnailAdminMixin, admin.ModelAdmin):
    image_field_name = "logo"
    list_display = ("image_thumb", "name", "url", "order", "is_active", "updated_at")
    list_display_links = ("image_thumb", "name")
    list_editable = ("order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "description")
    readonly_fields = ("image_preview", "created_at", "updated_at")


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
    actions = ("mark_as_processed", "export_as_csv")

    @admin.action(description="Отметить выбранные обращения как обработанные")
    def mark_as_processed(self, request: HttpRequest, queryset: QuerySet[FeedbackMessage]) -> None:
        queryset.update(is_processed=True)

    @admin.action(description="Экспортировать выбранные обращения в CSV")
    def export_as_csv(
        self,
        request: HttpRequest,
        queryset: QuerySet[FeedbackMessage],
    ) -> HttpResponse:
        response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
        response["Content-Disposition"] = 'attachment; filename="feedback_messages.csv"'

        writer = csv.writer(response, delimiter=";")
        writer.writerow(
            [
                "ID",
                "Дата создания",
                "Имя",
                "Email",
                "Тема",
                "Сообщение",
                "Согласие ПДн",
                "Обработано",
            ]
        )

        for item in queryset.order_by("-created_at"):
            created_local = timezone.localtime(item.created_at).strftime("%Y-%m-%d %H:%M:%S")
            writer.writerow(
                [
                    item.pk,
                    created_local,
                    _escape_csv_cell(item.name),
                    _escape_csv_cell(item.email),
                    _escape_csv_cell(item.get_topic_display()),
                    _escape_csv_cell(item.message),
                    "Да" if item.is_consent_given else "Нет",
                    "Да" if item.is_processed else "Нет",
                ]
            )

        return response

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False


PERMISSION_ACTION_LABELS: dict[str, str] = {
    "add": "Добавление",
    "change": "Изменение",
    "delete": "Удаление",
    "view": "Просмотр",
}


def _format_permission_label(permission: Permission) -> str:
    action = permission.codename.split("_", 1)[0]
    label = PERMISSION_ACTION_LABELS.get(action)
    if label and permission.codename == f"{action}_{permission.content_type.model}":
        return f"{permission.content_type} | {label}"
    return str(permission)


class LocalizedPermissionsAdminMixin:
    def formfield_for_manytomany(self, db_field, request, **kwargs):
        formfield = super().formfield_for_manytomany(db_field, request, **kwargs)
        if db_field.name in ("user_permissions", "permissions") and formfield is not None:
            formfield.queryset = formfield.queryset.select_related("content_type")
            formfield.label_from_instance = _format_permission_label
        return formfield


class LocalizedUserAdmin(LocalizedPermissionsAdminMixin, UserAdmin):
    def save_model(self, request, obj, form, change) -> None:
        if not change:
            obj.is_staff = True
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change) -> None:
        super().save_related(request, form, formsets, change)
        if not change:
            editors_group = Group.objects.filter(name=EDITORS_GROUP_NAME).first()
            if editors_group is not None:
                form.instance.groups.add(editors_group)


class LocalizedGroupAdmin(LocalizedPermissionsAdminMixin, GroupAdmin):
    pass


class CustomAdminAuthenticationForm(AdminAuthenticationForm):
    error_messages = {
        **AdminAuthenticationForm.error_messages,
        "invalid_login": (
            "Неверный логин или пароль, либо у учётной записи нет доступа к панели управления."
        ),
    }


admin.site.login_form = CustomAdminAuthenticationForm

if admin.site.is_registered(User):
    admin.site.unregister(User)
admin.site.register(User, LocalizedUserAdmin)

if admin.site.is_registered(Group):
    admin.site.unregister(Group)
admin.site.register(Group, LocalizedGroupAdmin)
