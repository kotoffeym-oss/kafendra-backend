from datetime import UTC, datetime

from apps.department.models import Teacher

from .models import ProjectCategory, ProjectMember, StudentProject

DEMO_CATEGORIES = (
    {"slug": "web", "name": "Веб"},
    {"slug": "mobile", "name": "Мобильные приложения"},
    {"slug": "data-analysis", "name": "Анализ данных"},
    {"slug": "applied-software", "name": "Прикладное ПО"},
)

DEMO_PROJECTS = (
    {
        "slug": "expert-system-enterprise-strategy",
        "title": "Экспертная система разработки стратегии развития предприятия",
        "category_slug": "applied-software",
        "year": 2026,
        "tech_stack": "Java",
        "client": "",
        "short_description": (
            "Экспертная система поддержки принятия решений для формирования "
            "и оценки стратегии развития предприятия."
        ),
        "description": (
            "Прикладная система на Java для анализа показателей деятельности "
            "предприятия, моделирования сценариев и формирования рекомендаций "
            "по стратегическому развитию."
        ),
        "results": "Реализован рабочий прототип экспертной системы для учебных расчётов.",
        "is_featured": True,
        "published_at": datetime(2026, 12, 10, 12, 0, tzinfo=UTC),
        "members": (
            {
                "full_name": "Александров Артём Игоревич",
                "role": "Java-разработчик",
                "study_group": "ЭП-361",
            },
            {
                "full_name": "Белова Мария Сергеевна",
                "role": "Системный аналитик",
                "study_group": "ЭП-361",
            },
        ),
    },
    {
        "slug": "online-game-financial-literacy",
        "title": "Онлайн-игра «Финансовая грамотность»",
        "category_slug": "web",
        "year": 2026,
        "tech_stack": "Python, Django",
        "client": "Волгоградский филиал Банка России",
        "short_description": (
            "Веб-игра для интерактивного изучения основ личного финансового "
            "планирования и безопасного обращения с финансами."
        ),
        "description": (
            "Образовательный веб-сервис на Python и Django с игровыми сценариями, "
            "проверкой финансовых решений и отслеживанием прогресса участников."
        ),
        "results": "Проект подготовлен по запросу Волгоградского филиала Банка России.",
        "is_featured": True,
        "published_at": datetime(2026, 11, 25, 12, 0, tzinfo=UTC),
        "members": (
            {
                "full_name": "Громов Никита Олегович",
                "role": "Бэкенд-разработчик",
                "study_group": "ЭП-361",
            },
            {
                "full_name": "Дмитриева Анна Павловна",
                "role": "Фронтенд-разработчик",
                "study_group": "ЭП-362",
            },
            {
                "full_name": "Егоров Максим Андреевич",
                "role": "Геймдизайнер",
                "study_group": "ЭП-362",
            },
        ),
    },
    {
        "slug": "labor-market-forecast-volgograd",
        "title": "Система прогнозирования развития рынка труда Волгоградской области",
        "category_slug": "data-analysis",
        "year": 2026,
        "tech_stack": "Python, Data Science, машинное обучение",
        "client": "Волгоградский филиал Банка России",
        "short_description": (
            "Аналитическая система прогнозирования спроса и предложения кадров "
            "на региональном рынке труда с применением методов машинного обучения."
        ),
        "description": (
            "Моделирование и прогнозирование динамики рынка труда Волгоградской "
            "области на основе исторических показателей с использованием стека "
            "Python и инструментов Data Science."
        ),
        "results": "Построены прогнозные модели и аналитические отчёты для заказчика.",
        "is_featured": True,
        "published_at": datetime(2026, 11, 10, 12, 0, tzinfo=UTC),
        "members": (
            {
                "full_name": "Жуков Даниил Романович",
                "role": "Аналитик данных",
                "study_group": "ЭП-361",
            },
            {
                "full_name": "Захарова Екатерина Ивановна",
                "role": "ML-инженер",
                "study_group": "ЭП-362",
            },
        ),
    },
    {
        "slug": "old-whale-restaurant-website",
        "title": "Сайт ресторана Old Whale",
        "category_slug": "web",
        "year": 2025,
        "tech_stack": "HTML5, CSS3, JavaScript",
        "client": "Ресторан Old Whale, Санкт-Петербург",
        "short_description": (
            "Веб-сайт ресторана Old Whale с интерактивным меню, презентацией "
            "заведения и информацией для гостей."
        ),
        "description": (
            "Адаптивный фронтенд-проект на HTML5, CSS3 и JavaScript, созданный "
            "для ресторана Old Whale в Санкт-Петербурге."
        ),
        "results": "Сверстан и передан заказчику адаптивный многостраничный сайт.",
        "is_featured": False,
        "published_at": datetime(2026, 10, 20, 12, 0, tzinfo=UTC),
        "members": (
            {
                "full_name": "Крылов Илья Викторович",
                "role": "Фронтенд-разработчик",
                "study_group": "ЭП-351",
            },
            {
                "full_name": "Лебедева Софья Алексеевна",
                "role": "UI/UX-дизайнер",
                "study_group": "ЭП-352",
            },
        ),
    },
    {
        "slug": "daily-lunch-mobile-app",
        "title": "Мобильное приложение для предприятия общепита ООО «ДЕЙЛИ-ЛАНЧ»",
        "category_slug": "mobile",
        "year": 2025,
        "tech_stack": "Java, Android Studio",
        "client": "ООО «ДЕЙЛИ-ЛАНЧ», Санкт-Петербург",
        "short_description": (
            "Android-приложение для ознакомления с меню и взаимодействия клиентов "
            "с предприятием общественного питания."
        ),
        "description": (
            "Мобильный клиент на Java, разработанный в Android Studio по заказу "
            "предприятия общественного питания ООО «ДЕЙЛИ-ЛАНЧ»."
        ),
        "results": "Разработан рабочий прототип приложения для платформы Android.",
        "is_featured": False,
        "published_at": datetime(2026, 10, 5, 12, 0, tzinfo=UTC),
        "members": (
            {
                "full_name": "Орлов Кирилл Евгеньевич",
                "role": "Android-разработчик",
                "study_group": "ЭП-351",
            },
            {
                "full_name": "Павлова Дарья Николаевна",
                "role": "Тестировщик",
                "study_group": "ЭП-352",
            },
        ),
    },
)


def seed_science() -> None:
    """Идемпотентно наполняет базу категориями и реальными проектами кафедры."""
    categories: dict[str, ProjectCategory] = {}
    for cat_data in DEMO_CATEGORIES:
        category, _ = ProjectCategory.objects.update_or_create(
            slug=cat_data["slug"],
            defaults={"name": cat_data["name"]},
        )
        categories[category.slug] = category

    teachers = list(
        Teacher.objects.filter(is_active=True).order_by("-is_head", "order", "full_name")
    )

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
                "tech_stack": proj_data["tech_stack"],
                "client": proj_data["client"],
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
