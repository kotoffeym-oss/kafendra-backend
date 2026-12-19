from django.core.files.base import ContentFile

from .models import (
    AdmissionResource,
    AdmissionSection,
    Competence,
    Discipline,
    EducationalProgram,
    StudentAnnouncement,
    StudentDocument,
    StudentResource,
)

# Минимальный валидный PDF 1.4 для демо-документов.
MINIMAL_PDF_BYTES = (
    b"%PDF-1.4\n"
    b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
    b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
    b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 300 144] >> endobj\n"
    b"xref\n"
    b"0 4\n"
    b"0000000000 65535 f \n"
    b"0000000009 00000 n \n"
    b"0000000058 00000 n \n"
    b"0000000115 00000 n \n"
    b"trailer << /Size 4 /Root 1 0 R >>\n"
    b"startxref\n"
    b"186\n"
    b"%%EOF\n"
)

PROGRAMS_DATA = (
    {
        "slug": "prikladnaya-informatika",
        "defaults": {
            "title": "Прикладная информатика",
            "code": "09.03.03",
            "degree": EducationalProgram.Degree.BACHELOR,
            "description": (
                "Подготовка специалистов по разработке, внедрению и сопровождению "
                "корпоративных и веб-ориентированных информационных систем."
            ),
            "career_prospects": (
                "Backend- и frontend-разработчик, системный аналитик, инженер по данным, "
                "тестировщик ПО."
            ),
            "study_form": "Очная",
            "duration": "4 года",
            "is_active": True,
        },
        "disciplines": (
            (
                "Программирование на Python",
                1,
                "Основы алгоритмизации, структуры данных и разработка скриптов.",
            ),
            (
                "Базы данных",
                3,
                "Реляционная модель, проектирование схем и запросы на языке SQL.",
            ),
            (
                "Веб-технологии",
                4,
                "Архитектура клиент-серверных приложений, REST API и основы фронтенда.",
            ),
            (
                "Проектирование информационных систем",
                5,
                "Моделирование бизнес-процессов, UML и сбор требований.",
            ),
        ),
        "competences": (
            ("ОПК-1", "Применение естественнонаучных и математических знаний в ИТ-задачах."),
            ("ОПК-2", "Разработка программного кода и работа с базами данных."),
            ("ПК-1", "Проектирование и сопровождение прикладных информационных систем."),
        ),
    },
    {
        "slug": "intellektualnye-informacionnye-sistemy",
        "defaults": {
            "title": "Интеллектуальные информационные системы",
            "code": "09.04.03",
            "degree": EducationalProgram.Degree.MASTER,
            "description": (
                "Магистерская программа, посвящённая машинному обучению, анализу больших "
                "данных и архитектуре распределённых систем."
            ),
            "career_prospects": (
                "ML-инженер, архитектор ПО, тимлид разработки, руководитель ИТ-проектов."
            ),
            "study_form": "Очная",
            "duration": "2 года",
            "is_active": True,
        },
        "disciplines": (
            (
                "Методы машинного обучения",
                1,
                "Классификация, регрессия, ансамбли моделей и оценка качества.",
            ),
            (
                "Архитектура корпоративных систем",
                2,
                "Интеграционные паттерны, микросервисы и обеспечение отказоустойчивости.",
            ),
            (
                "Анализ больших данных",
                3,
                "Конвейеры обработки данных, распределённое хранение и визуализация.",
            ),
        ),
        "competences": (
            ("ОПК-3", "Проектирование сложных программно-информационных комплексов."),
            ("ПК-2", "Применение методов анализа данных и машинного обучения на практике."),
        ),
    },
    {
        "slug": "sistemnyj-analiz-aspirantura",
        "defaults": {
            "title": "Системный анализ, управление и обработка информации",
            "code": "2.3.1",
            "degree": EducationalProgram.Degree.POSTGRADUATE,
            "description": (
                "Подготовка научных и научно-педагогических кадров в области моделирования "
                "сложных систем и обработки информации."
            ),
            "career_prospects": (
                "Научный сотрудник, преподаватель вуза, ведущий системный архитектор."
            ),
            "study_form": "Очная",
            "duration": "4 года",
            "is_active": True,
        },
        "disciplines": (
            (
                "Методология научных исследований",
                1,
                "Постановка научной задачи, планирование эксперимента и публикации.",
            ),
            (
                "Теория сложных систем",
                2,
                "Математическое моделирование, оптимизация и анализ устойчивости систем.",
            ),
        ),
        "competences": (
            ("УК-1", "Критическое осмысление и развитие научных методов исследования."),
            ("ПК-1", "Построение математических моделей и алгоритмов обработки информации."),
        ),
    },
)

ADMISSION_SECTIONS_DATA = (
    {
        "title": "Как поступить на кафедру",
        "content": (
            "Поступление проходит на конкурсной основе по результатам ЕГЭ (для бакалавриата) "
            "или вступительных испытаний (для магистратуры и аспирантуры)."
        ),
        "order": 1,
    },
    {
        "title": "Вступительные испытания",
        "content": (
            "Для направления 09.03.03 учитываются профильная математика, русский язык "
            "и информатика или физика по выбору абитуриента."
        ),
        "order": 2,
    },
    {
        "title": "Контакты для абитуриентов",
        "content": (
            "Консультации по приёму документов, срокам и количеству бюджетных мест "
            "проводятся в приёмной комиссии университета."
        ),
        "order": 3,
    },
)

ADMISSION_RESOURCES_DATA = (
    {
        "title": "Официальный сайт ВолГТУ",
        "url": "https://www.vstu.ru/",
        "description": "Новости университета, структура факультетов и контакты.",
        "order": 1,
    },
    {
        "title": "Портал Госуслуг",
        "url": "https://www.gosuslugi.ru/",
        "description": "Онлайн-подача документов через суперсервис «Поступление в вуз онлайн».",
        "order": 2,
    },
)

DOCUMENTS_DATA = (
    {
        "title": "Образец расписания занятий (демо)",
        "category": StudentDocument.Category.SCHEDULE,
        "filename": "demo_schedule.pdf",
    },
    {
        "title": "Памятка по оформлению отчёта по практике (демо)",
        "category": StudentDocument.Category.PRACTICE,
        "filename": "demo_practice_guide.pdf",
    },
)

ANNOUNCEMENTS_DATA = (
    {
        "title": "Начался приём тем курсовых работ",
        "content": (
            "Студентам 2–3 курсов необходимо согласовать тему курсовой работы "
            "с научным руководителем и передать заявку старосте группы."
        ),
        "is_pinned": True,
    },
    {
        "title": "Консультации перед зачётной неделей",
        "content": (
            "Актуальное расписание дополнительных консультаций преподавателей "
            "размещено на информационном стенде кафедры."
        ),
        "is_pinned": False,
    },
    {
        "title": "Открыта регистрация на студенческий хакатон",
        "content": (
            "Команды от 2 до 4 человек могут подать заявку для участия "
            "в отборочном туре кафедры по веб-разработке и анализу данных."
        ),
        "is_pinned": False,
    },
)

RESOURCES_DATA = (
    {
        "title": "Портал ВолГТУ",
        "description": "Официальная информация университета и электронные сервисы.",
        "url": "https://www.vstu.ru/",
        "category": StudentResource.Category.LMS,
    },
    {
        "title": "Документация Python 3",
        "description": "Официальный справочник и руководство по стандартной библиотеке Python.",
        "url": "https://docs.python.org/3/",
        "category": StudentResource.Category.LIBRARY,
    },
    {
        "title": "Git — система контроля версий",
        "description": "Справочник команд и бесплатная книга Pro Git.",
        "url": "https://git-scm.com/",
        "category": StudentResource.Category.TOOLS,
    },
)


def seed_education() -> None:
    for prog_data in PROGRAMS_DATA:
        program, _ = EducationalProgram.objects.update_or_create(
            slug=prog_data["slug"],
            defaults=prog_data["defaults"],
        )
        for title, semester, short_description in prog_data["disciplines"]:
            Discipline.objects.update_or_create(
                program=program,
                title=title,
                defaults={
                    "semester": semester,
                    "short_description": short_description,
                },
            )
        for code, description in prog_data["competences"]:
            Competence.objects.update_or_create(
                program=program,
                code=code,
                defaults={"description": description},
            )

    for section in ADMISSION_SECTIONS_DATA:
        AdmissionSection.objects.update_or_create(
            title=section["title"],
            defaults={
                "content": section["content"],
                "order": section["order"],
                "is_active": True,
            },
        )

    for resource in ADMISSION_RESOURCES_DATA:
        AdmissionResource.objects.update_or_create(
            title=resource["title"],
            defaults={
                "url": resource["url"],
                "description": resource["description"],
                "order": resource["order"],
                "is_active": True,
            },
        )

    for doc_data in DOCUMENTS_DATA:
        # Создаём PDF только если записи ещё нет, чтобы повторный запуск не плодил дубли файлов.
        existing = StudentDocument.objects.filter(title=doc_data["title"]).first()
        if existing is None:
            doc = StudentDocument(
                title=doc_data["title"],
                category=doc_data["category"],
                file=ContentFile(MINIMAL_PDF_BYTES, name=doc_data["filename"]),
            )
            doc.full_clean()
            doc.save()
        elif existing.category != doc_data["category"]:
            existing.category = doc_data["category"]
            existing.save(update_fields=["category", "updated_at"])

    for announcement in ANNOUNCEMENTS_DATA:
        StudentAnnouncement.objects.update_or_create(
            title=announcement["title"],
            defaults={
                "content": announcement["content"],
                "is_pinned": announcement["is_pinned"],
                "is_active": True,
            },
        )

    for student_resource in RESOURCES_DATA:
        StudentResource.objects.update_or_create(
            title=student_resource["title"],
            defaults={
                "description": student_resource["description"],
                "url": student_resource["url"],
                "category": student_resource["category"],
            },
        )
