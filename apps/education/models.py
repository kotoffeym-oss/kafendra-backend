from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.core.models import TimeStampedModel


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
