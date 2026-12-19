import importlib
from collections.abc import Callable

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.core.seed import seed_core
from apps.department.seed import seed_department
from apps.education.seed import seed_education
from apps.science.seed import seed_science


def _load_optional_seed(module_path: str, func_name: str) -> Callable[[], object] | None:
    try:
        module = importlib.import_module(module_path)
    except ModuleNotFoundError as exc:
        if exc.name == module_path:
            return None
        raise
    return getattr(module, func_name, None)


class Command(BaseCommand):
    help = "Идемпотентно наполняет базу данных демо-данными всех приложений проекта."

    def handle(self, *args, **options) -> None:
        steps: list[tuple[str, Callable[[], object] | None]] = [
            ("education", seed_education),
            ("department", seed_department),
            ("science", seed_science),
            ("events", _load_optional_seed("apps.events.seed", "seed_events")),
            ("core", seed_core),
        ]

        with transaction.atomic():
            for app_name, seed_func in steps:
                if seed_func is None:
                    self.stdout.write(
                        self.style.WARNING(
                            f"[{app_name}] Пропущено: apps.{app_name}.seed.seed_{app_name} "
                            "ещё не реализован."
                        )
                    )
                    continue

                self.stdout.write(f"[{app_name}] Загрузка данных...")
                seed_func()
                self.stdout.write(self.style.SUCCESS(f"[{app_name}] Готово."))

        self.stdout.write(self.style.SUCCESS("Наполнение демо-данными завершено."))
