import os
import re
import zipfile

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator
from django.db import models, transaction
from django.db.models import Max
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from apps.core.models import TimeStampedModel

MAX_DOCUMENT_SIZE_MB = 5
MAX_DOCUMENT_SIZE_BYTES = MAX_DOCUMENT_SIZE_MB * 1024 * 1024
ALLOWED_DOCUMENT_EXTENSIONS = ("pdf", "doc", "docx", "xls", "xlsx", "pptx")
ALLOWED_DOCUMENT_MIME_TYPES = {
    "pdf": {"application/pdf", "application/octet-stream"},
    "doc": {
        "application/msword",
        "application/vnd.ms-office",
        "application/octet-stream",
    },
    "xls": {
        "application/vnd.ms-excel",
        "application/vnd.ms-office",
        "application/octet-stream",
    },
    "docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/octet-stream",
    },
    "xlsx": {
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/octet-stream",
    },
    "pptx": {
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "application/octet-stream",
    },
}
OLE2_SIGNATURE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
PDF_HEADER_RE = re.compile(rb"%PDF-[12]\.\d")
OOXML_REQUIRED_MEMBERS = {
    "docx": "word/document.xml",
    "xlsx": "xl/workbook.xml",
    "pptx": "ppt/presentation.xml",
}


def validate_document_size(value) -> None:
    if value.size > MAX_DOCUMENT_SIZE_BYTES:
        raise ValidationError(f"Размер файла не должен превышать {MAX_DOCUMENT_SIZE_MB} МБ.")


def validate_document_content(value) -> None:
    if not value:
        return

    ext = os.path.splitext(value.name or "")[1].lower().lstrip(".")
    if ext not in ALLOWED_DOCUMENT_EXTENSIONS:
        return

    content_type = getattr(value, "content_type", None) or getattr(
        getattr(value, "file", None), "content_type", None
    )
    if content_type:
        mime = content_type.split(";", 1)[0].strip().lower()
        if mime not in ALLOWED_DOCUMENT_MIME_TYPES[ext]:
            raise ValidationError("Недопустимый MIME-тип загруженного файла.")

    was_closed = getattr(value, "closed", False)
    if was_closed:
        value.open("rb")
    pos = value.tell()
    try:
        value.seek(0)
        header = value.read(1024)
        if not header:
            raise ValidationError("Загруженный файл пуст.")

        if ext == "pdf":
            if not PDF_HEADER_RE.match(header):
                raise ValidationError("Файл не является корректным PDF-документом.")
            value.seek(0, os.SEEK_END)
            end_pos = value.tell()
            value.seek(max(0, end_pos - 1024))
            tail = value.read(1024)
            if b"%%EOF" not in tail:
                raise ValidationError("Файл не является корректным PDF-документом.")
        elif ext in ("doc", "xls"):
            if not header.startswith(OLE2_SIGNATURE):
                raise ValidationError("Файл не является корректным документом Office (DOC/XLS).")
        elif ext in OOXML_REQUIRED_MEMBERS:
            if not header.startswith(b"PK\x03\x04"):
                raise ValidationError(
                    "Файл не является корректным документом Office (DOCX/XLSX/PPTX)."
                )
            value.seek(0)
            try:
                with zipfile.ZipFile(value, "r") as archive:
                    names = set(archive.namelist())
            except (zipfile.BadZipFile, OSError, ValueError) as exc:
                raise ValidationError(
                    "Файл не является корректным документом Office (DOCX/XLSX/PPTX)."
                ) from exc

            required_member = OOXML_REQUIRED_MEMBERS[ext]
            if "[Content_Types].xml" not in names or required_member not in names:
                raise ValidationError(
                    "Файл не является корректным документом Office (DOCX/XLSX/PPTX)."
                )
    finally:
        if was_closed:
            value.close()
        else:
            value.seek(pos)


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


class ProgramProfession(models.Model):
    class Icon(models.TextChoices):
        CODE = "code", "Код / разработка"
        WEB = "web", "Веб / экран"
        MOBILE = "mobile", "Мобильная разработка"
        ANALYTICS = "analytics", "Аналитика / графики"
        DATABASE = "database", "Базы данных / 1С"
        BRIEFCASE = "briefcase", "Бизнес / управление"

    program = models.ForeignKey(
        EducationalProgram,
        on_delete=models.CASCADE,
        related_name="professions",
        verbose_name="Образовательная программа",
    )
    title = models.CharField("Название профессии", max_length=200)
    description = models.TextField("Описание")
    icon = models.CharField(
        "Иконка",
        max_length=32,
        choices=Icon.choices,
        blank=True,
        default="",
    )
    order = models.PositiveIntegerField("Порядок сортировки", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Профессия"
        verbose_name_plural = "Профессии"

    def __str__(self) -> str:
        return f"{self.title} ({self.program})"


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
            validate_document_content,
        ],
        help_text="Форматы: .pdf, .doc, .docx, .xls, .xlsx, .pptx (до 5 МБ)",
    )
    order = models.PositiveIntegerField(
        "Порядок сортировки",
        default=0,
        help_text=(
            "Меньше число — выше в списке. "
            "Если оставить 0 при создании, запись автоматически добавится в конец."
        ),
    )

    class Meta:
        verbose_name = "Документ для студентов"
        verbose_name_plural = "Документы для студентов"
        ordering = ["order", "created_at", "id"]

    def __str__(self) -> str:
        return self.title

    def save(self, *args, **kwargs):
        if self._state.adding and not self.order:
            max_order = StudentDocument.objects.aggregate(max_order=Max("order"))["max_order"]
            self.order = (max_order or 0) + 1
        super().save(*args, **kwargs)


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
    order = models.PositiveIntegerField(
        "Порядок сортировки",
        default=0,
        help_text=(
            "Меньше число — выше в списке. "
            "Если оставить 0 при создании, запись автоматически добавится в конец."
        ),
    )

    class Meta:
        verbose_name = "Учебный ресурс"
        verbose_name_plural = "Учебные ресурсы"
        ordering = ["order", "created_at", "id"]

    def __str__(self) -> str:
        return self.title

    def save(self, *args, **kwargs):
        if self._state.adding and not self.order:
            max_order = StudentResource.objects.aggregate(max_order=Max("order"))["max_order"]
            self.order = (max_order or 0) + 1
        super().save(*args, **kwargs)


@receiver(pre_save, sender=StudentDocument)
def _remember_old_document_file(sender, instance, update_fields=None, **kwargs) -> None:
    if not instance.pk or instance._state.adding:
        return
    if update_fields is not None and "file" not in update_fields:
        return
    old_doc = sender.objects.filter(pk=instance.pk).only("file").first()
    if old_doc and old_doc.file and old_doc.file.name:
        instance._old_document_file = (old_doc.file.storage, old_doc.file.name)


@receiver(post_save, sender=StudentDocument)
def _delete_replaced_document_file(sender, instance, **kwargs) -> None:
    old_info = instance.__dict__.pop("_old_document_file", None)
    if old_info is None:
        return
    storage, old_name = old_info
    current_name = instance.file.name if instance.file else ""
    if old_name != current_name:
        transaction.on_commit(lambda: storage.delete(old_name))


@receiver(post_delete, sender=StudentDocument)
def _delete_document_file_on_delete(sender, instance, **kwargs) -> None:
    if instance.file and instance.file.name:
        storage = instance.file.storage
        name = instance.file.name
        transaction.on_commit(lambda: storage.delete(name))
