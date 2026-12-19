from apps.core.models import DepartmentInfo, Partner

YANDEX_MAP_URL = (
    "https://yandex.ru/maps/?text="
    "%D0%92%D0%BE%D0%BB%D0%B3%D0%BE%D0%B3%D1%80%D0%B0%D0%B4%2C+"
    "%D0%BF%D1%80.+%D0%B8%D0%BC.+%D0%9B%D0%B5%D0%BD%D0%B8%D0%BD%D0%B0%2C+28"
)

PARTNERS_DATA = [
    {
        "name": "Фирма «1С»",
        "description": (
            "Технологическое партнёрство в области корпоративных информационных систем, "
            "практик и сертификации студентов."
        ),
        "url": "https://1c.ru/",
        "order": 1,
        "is_active": True,
    },
    {
        "name": "Сбер",
        "description": (
            "Совместные образовательные инициативы, стажировки и проектная работа "
            "по аналитике данных и цифровой экономике."
        ),
        "url": "https://www.sberbank.ru/",
        "order": 2,
        "is_active": True,
    },
    {
        "name": "СКБ Контур",
        "description": (
            "Практико-ориентированные мастер-классы, стажировки разработчиков и "
            "аналитиков бизнес-систем."
        ),
        "url": "https://kontur.ru/",
        "order": 3,
        "is_active": True,
    },
    {
        "name": "Ростелеком",
        "description": (
            "Производственная практика студентов и совместные задачи в сфере "
            "информационной инфраструктуры."
        ),
        "url": "https://www.company.rt.ru/",
        "order": 4,
        "is_active": True,
    },
]


def seed_core() -> dict[str, int]:
    """Идемпотентно наполняет базовую информацию о кафедре и список партнёров."""
    DepartmentInfo.objects.update_or_create(
        pk=1,
        defaults={
            "name": "Кафедра «Информационные системы в экономике»",
            "short_name": "ИСЭ ВолгГТУ",
            "hero_subtitle": (
                "Подготовка специалистов на стыке информационных технологий, "
                "бизнес-аналитики и цифровой экономики в ВолгГТУ."
            ),
            "about_text": (
                "Кафедра «Информационные системы в экономике» Волгоградского "
                "государственного технического университета готовит специалистов по "
                "проектированию, разработке и внедрению корпоративных информационных "
                "систем, анализу данных и автоматизации бизнес-процессов."
            ),
            "address": "400005, Волгоград, пр. им. Ленина, 28, ауд. В-710",
            "phone": "+7 (8442) 24-84-79",
            "email": "ise@vstu.ru",
            "secondary_email": "ckumep@mail.ru",
            "map_url": YANDEX_MAP_URL,
            "university_url": "https://www.vstu.ru/",
            "admission_phone": "+7 (8442) 23-22-92",
            "admission_email": "prk@vstu.ru",
            "admission_url": "https://welcome.vstu.ru/",
            "tiobe_note": (
                "Учебные планы кафедры опираются на востребованные языки программирования "
                "и стек технологий, отслеживаемые в том числе по рейтингу TIOBE."
            ),
        },
    )

    partners_created = 0
    for item in PARTNERS_DATA:
        _, created = Partner.objects.update_or_create(
            name=item["name"],
            defaults={
                "description": item["description"],
                "url": item["url"],
                "order": item["order"],
                "is_active": item["is_active"],
            },
        )
        if created:
            partners_created += 1

    return {
        "department_info": DepartmentInfo.objects.count(),
        "partners_total": Partner.objects.count(),
        "partners_created": partners_created,
    }
