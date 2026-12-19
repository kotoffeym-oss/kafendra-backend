from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction

EDITORS_GROUP_NAME = "Редакторы кафедры"
CONTENT_APP_LABELS = ("core", "department", "education", "events", "science")


class Command(BaseCommand):
    help = "Создаёт или обновляет группу «Редакторы кафедры» с правами на контент сайта."

    def handle(self, *args, **options) -> None:
        with transaction.atomic():
            group, created = Group.objects.get_or_create(name=EDITORS_GROUP_NAME)
            permissions = list(
                Permission.objects.filter(
                    content_type__app_label__in=CONTENT_APP_LABELS,
                ).select_related("content_type")
            )
            group.permissions.set(permissions)

        action = "Создана" if created else "Обновлена"
        self.stdout.write(
            self.style.SUCCESS(
                f"{action} группа «{group.name}»: назначено прав — {len(permissions)}."
            )
        )
