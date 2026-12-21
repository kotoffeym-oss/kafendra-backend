from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q

EDITORS_GROUP_NAME = "Редакторы кафедры"
CONTENT_APP_LABELS = ("core", "department", "education", "events", "science")
RESTRICTED_CATEGORY_MODELS = (
    ("events", "newscategory"),
    ("science", "projectcategory"),
)


class Command(BaseCommand):
    help = "Создаёт или обновляет группу «Редакторы кафедры» с правами на контент сайта."

    def handle(self, *args, **options) -> None:
        excluded_permissions = Q()
        for app_label, model_name in RESTRICTED_CATEGORY_MODELS:
            excluded_permissions |= Q(
                content_type__app_label=app_label,
                content_type__model=model_name,
                codename__in=(f"add_{model_name}", f"delete_{model_name}"),
            )

        with transaction.atomic():
            group, created = Group.objects.get_or_create(name=EDITORS_GROUP_NAME)
            permissions = list(
                Permission.objects.filter(
                    content_type__app_label__in=CONTENT_APP_LABELS,
                )
                .exclude(excluded_permissions)
                .select_related("content_type")
            )
            group.permissions.set(permissions)

        action = "Создана" if created else "Обновлена"
        self.stdout.write(
            self.style.SUCCESS(
                f"{action} группа «{group.name}»: назначено прав — {len(permissions)}."
            )
        )
