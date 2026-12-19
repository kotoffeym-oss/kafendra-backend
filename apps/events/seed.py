from datetime import timedelta

from django.utils import timezone

from apps.core.models import PublishableModel

from .models import Event, NewsCategory, NewsItem


def seed_events() -> None:
    categories_data = [
        ("news", "Новости"),
        ("events", "Мероприятия"),
        ("contests", "Конкурсы"),
        ("student-projects", "Студенческие проекты"),
    ]
    categories = {}
    for slug, name in categories_data:
        category, _ = NewsCategory.objects.update_or_create(
            slug=slug,
            defaults={"name": name},
        )
        categories[slug] = category

    now = timezone.now()

    news_data = [
        {
            "slug": "zapusk-novogo-sajta-kafedry",
            "title": "Запуск обновлённого сайта кафедры",
            "category": categories["news"],
            "excerpt": "Обновили портал кафедры: новости, события и проекты в одном месте.",
            "content": "Подробное описание запуска обновлённого портала кафедры.",
            "is_featured": True,
            "published_at": now - timedelta(days=2),
        },
        {
            "slug": "itogi-zimnego-hakatona-2026",
            "title": "Итоги зимнего хакатона 2026",
            "category": categories["contests"],
            "excerpt": "Студенты заняли призовые места на хакатоне по веб-разработке.",
            "content": "Команды представили рабочие прототипы за 48 часов.",
            "is_featured": False,
            "published_at": now - timedelta(days=4),
        },
        {
            "slug": "novye-studencheskie-proekty-semestra",
            "title": "Открыт набор в студенческие проекты",
            "category": categories["student-projects"],
            "excerpt": "Приглашаем студентов 2–4 курсов в проектные команды на новый семестр.",
            "content": "Запись открыта у руководителей направлений до конца месяца.",
            "is_featured": False,
            "published_at": now - timedelta(days=6),
        },
        {
            "slug": "anons-vstrechi-s-vypusknikami",
            "title": "Анонс встречи с выпускниками кафедры",
            "category": categories["events"],
            "excerpt": "Выпускники расскажут о карьере в IT и ответят на вопросы о стажировках.",
            "content": "Встреча пройдёт в главном корпусе в очном формате.",
            "is_featured": False,
            "published_at": now - timedelta(days=1),
        },
    ]

    for item in news_data:
        NewsItem.objects.update_or_create(
            slug=item["slug"],
            defaults={
                "title": item["title"],
                "category": item["category"],
                "excerpt": item["excerpt"],
                "content": item["content"],
                "is_featured": item["is_featured"],
                "status": PublishableModel.Status.PUBLISHED,
                "published_at": item["published_at"],
            },
        )

    events_data = [
        {
            "slug": "den-otkrytyh-dverej-2026",
            "title": "День открытых дверей кафедры",
            "category": categories["events"],
            "description": "Знакомство с программами, преподавателями и лабораториями кафедры.",
            "location": "Главный корпус, ауд. 305",
            "starts_at": now + timedelta(days=3),
            "ends_at": now + timedelta(days=3, hours=2),
            "registration_url": "",
            "published_at": now - timedelta(days=3),
        },
        {
            "slug": "master-klass-po-django-rest",
            "title": "Мастер-класс по Django REST Framework",
            "category": categories["events"],
            "description": "Практический воркшоп по созданию REST API и документации в Swagger.",
            "location": "Компьютерный класс 214",
            "starts_at": now + timedelta(days=7),
            "ends_at": now + timedelta(days=7, hours=2),
            "registration_url": "",
            "published_at": now - timedelta(days=2),
        },
        {
            "slug": "konkurs-kursovyh-proektov",
            "title": "Конкурс лучших курсовых проектов",
            "category": categories["contests"],
            "description": "Публичная защита лучших студенческих работ осеннего семестра.",
            "location": "Актовый зал",
            "starts_at": now + timedelta(days=14),
            "ends_at": now + timedelta(days=14, hours=3),
            "registration_url": "",
            "published_at": now - timedelta(days=1),
        },
    ]

    for event in events_data:
        Event.objects.update_or_create(
            slug=event["slug"],
            defaults={
                "title": event["title"],
                "category": event["category"],
                "description": event["description"],
                "location": event["location"],
                "starts_at": event["starts_at"],
                "ends_at": event["ends_at"],
                "registration_url": event["registration_url"],
                "status": PublishableModel.Status.PUBLISHED,
                "published_at": event["published_at"],
            },
        )
