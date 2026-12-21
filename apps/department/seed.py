from apps.education.models import Discipline

from .models import Teacher

DEMO_TEACHERS = (
    {
        "slug": "skiter-natalia",
        "full_name": "Скитер Наталья Николаевна",
        "position": "Заведующая кафедрой",
        "academic_degree": "д.э.н.",
        "academic_title": "профессор",
        "gender": Teacher.Gender.FEMALE,
        "email": "ise@vstu.ru",
        "bio": (
            "Заведующая кафедрой «Информационные системы в экономике» ВолгГТУ. "
            "Руководит образовательной и научной деятельностью кафедры."
        ),
        "interests": "Информационные системы в экономике, цифровая экономика",
        "order": 1,
        "is_head": True,
        "is_active": True,
    },
    {
        "slug": "sokolov-andrey",
        "full_name": "Соколов Андрей Викторович",
        "position": "Профессор",
        "academic_degree": "д.т.н.",
        "academic_title": "профессор",
        "gender": Teacher.Gender.MALE,
        "email": "sokolov@example.edu",
        "bio": (
            "Руководит научно-исследовательскими проектами кафедры в области "
            "информационных систем и цифрового моделирования."
        ),
        "interests": "Архитектура ИС, системный анализ, моделирование бизнес-процессов",
        "order": 2,
        "is_head": False,
        "is_active": True,
    },
    {
        "slug": "morozova-elena",
        "full_name": "Морозова Елена Дмитриевна",
        "position": "Доцент",
        "academic_degree": "к.э.н.",
        "academic_title": "доцент",
        "gender": Teacher.Gender.FEMALE,
        "email": "morozova@example.edu",
        "bio": (
            "Ведёт курсы по анализу данных и прикладной статистике, "
            "курирует студенческие исследовательские работы."
        ),
        "interests": "Анализ данных, эконометрика, визуализация показателей",
        "order": 3,
        "is_head": False,
        "is_active": True,
    },
    {
        "slug": "kovalev-dmitry",
        "full_name": "Ковалёв Дмитрий Сергеевич",
        "position": "Старший преподаватель",
        "academic_degree": "к.т.н.",
        "academic_title": "",
        "gender": Teacher.Gender.MALE,
        "email": "kovalev@example.edu",
        "bio": (
            "Специализируется на серверной разработке, проектировании баз данных "
            "и современных веб-архитектурах."
        ),
        "interests": "Python, Django, PostgreSQL, REST API, DevOps",
        "order": 4,
        "is_head": False,
        "is_active": True,
    },
    {
        "slug": "novikova-olga",
        "full_name": "Новикова Ольга Павловна",
        "position": "Ассистент",
        "academic_degree": "",
        "academic_title": "",
        "gender": Teacher.Gender.FEMALE,
        "email": "novikova@example.edu",
        "bio": (
            "Проводит практические занятия по программированию и помогает "
            "студенческим командам готовить проекты к защите."
        ),
        "interests": "Фронтенд-разработка, проектирование интерфейсов, UX-исследования",
        "order": 5,
        "is_head": False,
        "is_active": True,
    },
)


def seed_department() -> None:
    """Идемпотентно наполняет базу преподавателями кафедры."""
    teachers: list[Teacher] = []
    for data in DEMO_TEACHERS:
        defaults = {key: value for key, value in data.items() if key != "slug"}
        teacher, _ = Teacher.objects.update_or_create(
            slug=data["slug"],
            defaults=defaults,
        )
        teachers.append(teacher)

    disciplines = list(Discipline.objects.order_by("program_id", "semester", "title"))
    if disciplines:
        for index, teacher in enumerate(teachers):
            assigned = disciplines[index :: len(teachers)]
            if assigned:
                teacher.disciplines.add(*assigned)
