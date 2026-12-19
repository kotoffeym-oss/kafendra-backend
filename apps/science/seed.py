from datetime import UTC, datetime

from apps.department.models import Teacher

from .models import ProjectCategory, ProjectMember, StudentProject

DEMO_CATEGORIES = (
    {"slug": "web", "name": "Веб-разработка"},
    {"slug": "data-analysis", "name": "Анализ данных"},
    {"slug": "mobile", "name": "Мобильные приложения"},
)

DEMO_PROJECTS = (
    {
        "slug": "department-web-portal",
        "title": "Веб-портал кафедры",
        "category_slug": "web",
        "year": 2026,
        "short_description": (
            "Информационный портал кафедры с каталогом образовательных программ, "
            "преподавателей, новостей и студенческих проектов."
        ),
        "description": (
            "Командная разработка современного веб-портала на базе Django REST Framework "
            "с раздельной административной панелью, предпросмотром черновиков и "
            "открытой OpenAPI-документацией."
        ),
        "results": "Реализованы REST API и панель редактирования контента, пройдено тестирование.",
        "is_featured": True,
        "published_at": datetime(2026, 12, 10, 12, 0, tzinfo=UTC),
        "members": (
            {
                "full_name": "Александров Артём Игоревич",
                "role": "Бэкенд-разработчик",
                "study_group": "ЭП-361",
            },
            {
                "full_name": "Белова Мария Сергеевна",
                "role": "Фронтенд-разработчик",
                "study_group": "ЭП-361",
            },
            {
                "full_name": "Громов Никита Олегович",
                "role": "UI/UX-дизайнер",
                "study_group": "ЭП-362",
            },
        ),
    },
    {
        "slug": "student-analytics-dashboard",
        "title": "Аналитика успеваемости и прогнозирование рисков",
        "category_slug": "data-analysis",
        "year": 2026,
        "short_description": (
            "Интерактивная панель для анализа динамики посещаемости и успеваемости "
            "студенческих групп по семестрам."
        ),
        "description": (
            "Сервис собирает обезличенные учебные показатели, строит сводные графики "
            "и выделяет дисциплины с повышенной долей академических задолженностей."
        ),
        "results": "Подготовлен прототип дашборда и проверен на учебных наборах данных за 3 года.",
        "is_featured": False,
        "published_at": datetime(2026, 11, 25, 12, 0, tzinfo=UTC),
        "members": (
            {
                "full_name": "Дмитриева Анна Павловна",
                "role": "Аналитик данных",
                "study_group": "ЭП-362",
            },
            {
                "full_name": "Егоров Максим Андреевич",
                "role": "Python-разработчик",
                "study_group": "ЭП-361",
            },
        ),
    },
    {
        "slug": "mobile-schedule-app",
        "title": "Мобильное расписание занятий",
        "category_slug": "mobile",
        "year": 2025,
        "short_description": (
            "Мобильное приложение для быстрого просмотра расписания, аудиторий и "
            "изменений в графике занятий с офлайн-кешированием."
        ),
        "description": (
            "Приложение синхронизируется с открытым API расписания, сохраняет данные "
            "локально и отправляет уведомления о переносе пар или смене аудитории."
        ),
        "results": "Собрана рабочая версия для Android и проведено тестирование в учебных группах.",
        "is_featured": False,
        "published_at": datetime(2026, 10, 15, 12, 0, tzinfo=UTC),
        "members": (
            {
                "full_name": "Жуков Даниил Романович",
                "role": "Мобильный разработчик",
                "study_group": "ЭП-351",
            },
            {
                "full_name": "Захарова Екатерина Ивановна",
                "role": "Тестировщик",
                "study_group": "ЭП-352",
            },
            {
                "full_name": "Крылов Илья Викторович",
                "role": "Бэкенд-интеграция",
                "study_group": "ЭП-351",
            },
        ),
    },
)


def seed_science() -> None:
    """Идемпотентно наполняет базу демо-категориями и студенческими проектами."""
    categories: dict[str, ProjectCategory] = {}
    for cat_data in DEMO_CATEGORIES:
        category, _ = ProjectCategory.objects.update_or_create(
            slug=cat_data["slug"],
            defaults={"name": cat_data["name"]},
        )
        categories[category.slug] = category

    teachers = list(Teacher.objects.filter(is_active=True).order_by("order", "full_name"))

    for index, proj_data in enumerate(DEMO_PROJECTS):
        supervisor = teachers[index % len(teachers)] if teachers else None
        project, _ = StudentProject.objects.update_or_create(
            slug=proj_data["slug"],
            defaults={
                "title": proj_data["title"],
                "category": categories[proj_data["category_slug"]],
                "year": proj_data["year"],
                "short_description": proj_data["short_description"],
                "description": proj_data["description"],
                "results": proj_data["results"],
                "repository_url": "",
                "demo_url": "",
                "supervisor": supervisor,
                "is_featured": proj_data["is_featured"],
                "status": StudentProject.Status.PUBLISHED,
                "published_at": proj_data["published_at"],
            },
        )

        for member_data in proj_data["members"]:
            ProjectMember.objects.update_or_create(
                project=project,
                full_name=member_data["full_name"],
                defaults={
                    "role": member_data["role"],
                    "study_group": member_data["study_group"],
                },
            )
