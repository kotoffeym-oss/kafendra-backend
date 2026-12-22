from django.core.files.base import ContentFile

from .models import (
    AdmissionResource,
    Competence,
    Discipline,
    EducationalProgram,
    ProgramProfession,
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
                "прикладных и веб-ориентированных информационных систем на кафедре ВолгГТУ."
            ),
            "career_prospects": (
                "Backend- и frontend-разработчик, fullstack-разработчик, системный аналитик, "
                "инженер по данным, специалист по тестированию ПО."
            ),
            "study_form": "Очная",
            "duration": "4 года",
            "budget_places": 30,
            "admission_year": 2025,
            "is_active": True,
        },
        "disciplines": (
            (
                "Основы программирования",
                1,
                "Алгоритмизация, базовые структуры данных и разработка программ.",
            ),
            (
                "Дискретная математика",
                2,
                "Теория множеств, математическая логика, графы и комбинаторика.",
            ),
            (
                "Объектно-ориентированное программирование",
                3,
                "Инкапсуляция, наследование, полиморфизм и паттерны проектирования.",
            ),
            (
                "Базы данных",
                4,
                "Реляционная модель, проектирование схем, нормализация и SQL.",
            ),
            (
                "Веб-технологии и REST API",
                5,
                "Клиент-серверная архитектура, HTTP, backend-разработка и основы фронтенда.",
            ),
            (
                "Проектирование информационных систем",
                6,
                "Анализ требований, нотации UML и BPMN, архитектура приложений.",
            ),
            (
                "Анализ данных и машинное обучение",
                7,
                "Подготовка данных, задачи классификации и регрессии, оценка моделей.",
            ),
            (
                "Управление ИТ-проектами",
                8,
                "Гибкие методологии разработки, оценка рисков и подготовка к ВКР.",
            ),
        ),
        "competences": (
            (
                "ОПК-1",
                "Применение естественнонаучных и математических знаний в ИТ-задачах.",
            ),
            (
                "ОПК-2",
                "Разработка алгоритмов, программного кода и работа с базами данных.",
            ),
            (
                "ПК-1",
                "Проектирование, разработка и тестирование информационных систем.",
            ),
            (
                "ПК-2",
                "Сбор требований, документирование архитектуры и сопровождение ПО.",
            ),
        ),
    },
    {
        "slug": "biznes-informatika",
        "defaults": {
            "title": "Бизнес-информатика",
            "code": "38.03.05",
            "degree": EducationalProgram.Degree.BACHELOR,
            "description": (
                "Подготовка специалистов на стыке экономики, менеджмента и ИТ: "
                "моделирование бизнес-процессов, архитектура предприятия и внедрение ИС."
            ),
            "career_prospects": (
                "Бизнес-аналитик, системный аналитик, ИТ-консультант, продакт-менеджер, "
                "специалист по внедрению ERP- и CRM-систем."
            ),
            "study_form": "Очная",
            "duration": "4 года",
            "budget_places": 10,
            "admission_year": 2025,
            "is_active": True,
        },
        "disciplines": (
            (
                "Основы бизнес-информатики",
                1,
                "Роль ИТ в бизнесе, цифровая трансформация и архитектура предприятия.",
            ),
            (
                "Экономическая теория и финансы",
                2,
                "Микро- и макроэкономика, базовый управленческий и финансовый учёт.",
            ),
            (
                "Моделирование бизнес-процессов",
                3,
                "Нотации BPMN и IDEF0, анализ и оптимизация регламентов компании.",
            ),
            (
                "Аналитика данных и BI-системы",
                5,
                "Витрины данных, дашборды и поддержка управленческих решений.",
            ),
            (
                "Корпоративные информационные системы",
                6,
                "ERP- и CRM-платформы, внедрение и сопровождение ИТ-решений.",
            ),
            (
                "ИТ-консалтинг и управление продуктом",
                7,
                "Аудит ИТ-ландшафта, продуктовые метрики и оценка эффективности проектов.",
            ),
        ),
        "competences": (
            (
                "ОПК-1",
                "Анализ рынков ИТ-услуг, цифровой экономики и архитектуры предприятия.",
            ),
            (
                "ПК-1",
                "Моделирование, регламентация и оптимизация бизнес-процессов компании.",
            ),
            (
                "ПК-2",
                "Внедрение корпоративных ИС (ERP/CRM) и оценка эффективности ИТ-проектов.",
            ),
        ),
    },
)

ADMISSION_SECTIONS_DATA = (
    {
        "title": "Правила приёма и бюджетные места",
        "content": (
            "Приём на программы бакалавриата кафедры проводится на конкурсной основе "
            "по результатам ЕГЭ или вступительных испытаний. На 2025 год приёма: "
            "«Прикладная информатика» (09.03.03) — 30 бюджетных мест, "
            "«Бизнес-информатика» (38.03.05) — 10 бюджетных мест. "
            "Актуальный перечень вступительных испытаний, минимальные баллы и сроки подачи "
            "документов публикуются на портале приёмной комиссии ВолгГТУ."
        ),
        "order": 1,
    },
    {
        "title": "Как подать документы",
        "content": (
            "Подать документы можно очно в приёмной комиссии ВолгГТУ, "
            "через электронную информационную систему вуза или через портал Госуслуг "
            "(суперсервис «Поступление в вуз онлайн»)."
        ),
        "order": 2,
    },
)

ADMISSION_RESOURCES_DATA = (
    {
        "title": "Приёмная комиссия ВолгГТУ",
        "url": "https://welcome.vstu.ru/",
        "description": "Правила приёма, направления подготовки, сроки и списки поступающих.",
        "order": 1,
    },
    {
        "title": "Официальный сайт ВолгГТУ",
        "url": "https://www.vstu.ru/",
        "description": "Общая информация об университете, факультетах и контактах.",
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
            "График дополнительных консультаций преподавателей кафедры "
            "доступен в расписании и на информационном стенде."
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
        "title": "Личный кабинет",
        "description": "Личный кабинет студента ВолгГТУ (проверьте точную ссылку в админке).",
        "url": "https://www.vstu.ru/",
        "category": StudentResource.Category.TOOLS,
    },
    {
        "title": "ЭИОС",
        "description": "Электронная информационно-образовательная среда с учебными курсами.",
        "url": "https://www.vstu.ru/",
        "category": StudentResource.Category.LMS,
    },
    {
        "title": "Расписание",
        "description": "Актуальное расписание занятий и экзаменационной сессии.",
        "url": "https://www.vstu.ru/",
        "category": StudentResource.Category.TOOLS,
    },
)

PROFESSIONS_BY_PROGRAM = {
    "09.03.03": (
        {
            "title": "Разработчик программного обеспечения",
            "description": (
                "Проектирует и пишет программы, проверяет их работу и устраняет ошибки. "
                "После выпуска добавляет новые функции и поддерживает существующие."
            ),
            "icon": ProgramProfession.Icon.CODE,
            "order": 1,
        },
        {
            "title": "Веб-разработчик",
            "description": (
                "Создаёт и развивает сайты и веб-приложения: клиентскую и серверную "
                "логику, API и интеграции с внешними сервисами."
            ),
            "icon": ProgramProfession.Icon.WEB,
            "order": 2,
        },
        {
            "title": "Разработчик мобильных приложений",
            "description": (
                "Проектирует и разрабатывает приложения для смартфонов и планшетов, "
                "настраивает интерфейсы и обмен данными с сервером."
            ),
            "icon": ProgramProfession.Icon.MOBILE,
            "order": 3,
        },
        {
            "title": "Аналитик данных",
            "description": (
                "Собирает, очищает и анализирует данные, строит отчёты и модели, "
                "помогая принимать обоснованные бизнес-решения."
            ),
            "icon": ProgramProfession.Icon.ANALYTICS,
            "order": 4,
        },
        {
            "title": "Специалист по базам данных и системам 1С",
            "description": (
                "Проектирует и администрирует базы данных, настраивает и дорабатывает "
                "корпоративные системы учёта и автоматизации на платформе 1С."
            ),
            "icon": ProgramProfession.Icon.DATABASE,
            "order": 5,
        },
    ),
    "38.03.05": (
        # Сюда добавь профессии из старого поля career_prospects
        # программы «Бизнес-информатика» (38.03.05) в том же формате, например:
        {
            "title": "Бизнес-аналитик",
            "description": (
                "Анализирует бизнес-процессы компании, собирает требования и "
                "переводит задачи бизнеса в понятные спецификации для IT-команды."
            ),
            "icon": ProgramProfession.Icon.BRIEFCASE,
            "order": 1,
        },
        # ... скопируй этот словарь для остальных профессий из твоего career_prospects ...
    ),
}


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
        # Создаём PDF только при отсутствии записи, чтобы повторный запуск не плодил дубли файлов.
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

    for code, professions in PROFESSIONS_BY_PROGRAM.items():
        program = EducationalProgram.objects.filter(code=code).first()
        if program is None:
            continue
        for profession in professions:
            ProgramProfession.objects.update_or_create(
                program=program,
                title=profession["title"],
                defaults={
                    "description": profession["description"],
                    "icon": profession["icon"],
                    "order": profession["order"],
                },
            )
