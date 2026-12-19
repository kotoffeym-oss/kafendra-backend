from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator
from django.db import models

from apps.core.models import TimeStampedModel

MAX_DOCUMENT_SIZE_MB = 5
MAX_DOCUMENT_SIZE_BYTES = MAX_DOCUMENT_SIZE_MB * 1024 * 1024
ALLOWED_DOCUMENT_EXTENSIONS = ("pdf", "doc", "docx", "xls", "xlsx", "pptx")


def validate_document_size(value) -> None:
    if value.size > MAX_DOCUMENT_SIZE_BYTES:
        raise ValidationError(f"Размер файла не должен превышать {MAX_DOCUMENT_SIZE_MB} МБ.")


class EducationalProgram(TimeStampedModel):
    class Degree(models.TextChoices):
        BACHELOR = "bachelor", "Бакалавриат"
        MASTER = "master", "Магистратура"
        POSTGRADUATE = "postgraduate", "Аспирантура"

    title = models.CharField("Название программы", max_length=255)
    slug = models.SlugField("URL-идентификатор", max_length=255, unique=True)
    code = models.CharField(
        "Код направления",
        max_length=50,
        help_text="Например: 09.03.03",
    )
    degree = models.CharField(
        "Уровень образования",
        max_length=20,
        choices=Degree.choices,
        default=Degree.BACHELOR,
        db_index=True,
    )
    description = models.TextField("Описание программы", blank=True)
    career_prospects = models.TextField("Карьерные перспективы", blank=True)
    study_form = models.CharField(
        "Форма обучения",
        max_length=100,
        help_text="Например: Очная",
    )
    duration = models.CharField(
        "Срок обучения",
        max_length=100,
        help_text="Например: 4 года",
    )
    budget_places = models.PositiveSmallIntegerField("Бюджетных мест", null=True, blank=True)
    admission_year = models.PositiveSmallIntegerField("Год приёма", null=True, blank=True)
    is_active = models.BooleanField("Активна", default=True)

    class Meta:
        verbose_name = "Образовательная программа"
        verbose_name_plural = "Образовательные программы"
        ordering = ["degree", "code", "title"]

    def __str__(self) -> str:
        return f"{self.code} {self.title} ({self.get_degree_display()})"


class Discipline(TimeStampedModel):
    program = models.ForeignKey(
        EducationalProgram,
        verbose_name="Образовательная программа",
        on_delete=models.CASCADE,
        related_name="disciplines",
    )
    title = models.CharField("Название дисциплины", max_length=255)
    semester = models.PositiveSmallIntegerField(
        "Семестр",
        validators=[MinValueValidator(1), MaxValueValidator(12)],
        help_text="Номер семестра (например, от 1 до 8)",
    )
    short_description = models.TextField("Краткое описание", blank=True)

    class Meta:
        verbose_name = "Дисциплина"
        verbose_name_plural = "Дисциплины"
        ordering = ["program", "semester", "title"]

    def __str__(self) -> str:
        return f"{self.title} ({self.program.get_degree_display()}, {self.semester} сем.)"


class Competence(TimeStampedModel):
    program = models.ForeignKey(
        EducationalProgram,
        verbose_name="Образовательная программа",
        on_delete=models.CASCADE,
        related_name="competences",
    )
    code = models.CharField(
        "Код компетенции",
        max_length=50,
        help_text="Например: ОПК-1",
    )
    description = models.TextField("Описание компетенции")

    class Meta:
        verbose_name = "Компетенция"
        verbose_name_plural = "Компетенции"
        ordering = ["program", "code"]

    def __str__(self) -> str:
        return f"{self.code} ({self.program.code})"


class AdmissionSection(TimeStampedModel):
    title = models.CharField("Заголовок блока", max_length=255)
    content = models.TextField("Текст блока")
    order = models.PositiveIntegerField("Порядок сортировки", default=0)
    is_active = models.BooleanField("Активен", default=True)

    class Meta:
        verbose_name = "Блок для абитуриентов"
        verbose_name_plural = "Блоки для абитуриентов"
        ordering = ["order", "id"]

    def __str__(self) -> str:
        return self.title


class AdmissionResource(TimeStampedModel):
    title = models.CharField("Название ссылки", max_length=255)
    url = models.URLField("Ссылка")
    description = models.TextField("Описание", blank=True)
    order = models.PositiveIntegerField("Порядок сортировки", default=0)
    is_active = models.BooleanField("Активен", default=True)

    class Meta:
        verbose_name = "Ресурс для абитуриентов"
        verbose_name_plural = "Ресурсы для абитуриентов"
        ordering = ["order", "title"]

    def __str__(self) -> str:
        return self.title


class StudentDocument(TimeStampedModel):
    class Category(models.TextChoices):
        SCHEDULE = "schedule", "Расписание"
        TEMPLATES = "templates", "Бланки и заявления"
        METHODICAL = "methodical", "Методические материалы"
        PRACTICE = "practice", "Практика и ВКР"
        REGULATIONS = "regulations", "Нормативные документы"
        OTHER = "other", "Другое"

    title = models.CharField("Название документа", max_length=255)
    category = models.CharField(
        "Категория",
        max_length=32,
        choices=Category.choices,
        default=Category.OTHER,
        db_index=True,
    )
    file = models.FileField(
        "Файл",
        upload_to="education/documents/",
        validators=[
            FileExtensionValidator(allowed_extensions=ALLOWED_DOCUMENT_EXTENSIONS),
            validate_document_size,
        ],
        help_text="Форматы: .pdf, .doc, .docx, .xls, .xlsx, .pptx (до 5 МБ)",
    )

    class Meta:
        verbose_name = "Документ для студентов"
        verbose_name_plural = "Документы для студентов"
        ordering = ["category", "title"]

    def __str__(self) -> str:
        return self.title


class StudentAnnouncement(TimeStampedModel):
    title = models.CharField("Заголовок", max_length=255)
    content = models.TextField("Текст объявления")
    is_pinned = models.BooleanField("Закреплено", default=False, db_index=True)
    is_active = models.BooleanField("Активно", default=True, db_index=True)

    class Meta:
        verbose_name = "Объявление для студентов"
        verbose_name_plural = "Объявления для студентов"
        ordering = ["-is_pinned", "-created_at"]

    def __str__(self) -> str:
        return self.title


class StudentResource(TimeStampedModel):
    class Category(models.TextChoices):
        LMS = "lms", "Учебные порталы и СДО"
        LIBRARY = "library", "Библиотеки и базы знаний"
        TOOLS = "tools", "Сервисы и инструменты"
        CAREER = "career", "Стажировки и карьера"
        OTHER = "other", "Другое"

    title = models.CharField("Название ресурса", max_length=255)
    description = models.TextField("Описание", blank=True)
    url = models.URLField("Ссылка")
    category = models.CharField(
        "Категория",
        max_length=32,
        choices=Category.choices,
        default=Category.OTHER,
        db_index=True,
    )

    class Meta:
        verbose_name = "Учебный ресурс"
        verbose_name_plural = "Учебные ресурсы"
        ordering = ["category", "title"]

    def __str__(self) -> str:
        return self.title
