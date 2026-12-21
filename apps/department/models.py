from django.db import models

from apps.core.models import TimeStampedModel


class Teacher(TimeStampedModel):
    full_name = models.CharField("ФИО", max_length=255)
    slug = models.SlugField("URL-идентификатор", max_length=255, unique=True)
    photo = models.ImageField(
        "Фотография",
        upload_to="department/teachers/",
        blank=True,
        null=True,
    )
    position = models.CharField("Должность", max_length=255)
    academic_degree = models.CharField("Учёная степень / звание", max_length=255, blank=True)
    email = models.EmailField("Электронная почта", blank=True)
    bio = models.TextField("Краткая биография", blank=True)
    interests = models.TextField("Профессиональные интересы", blank=True)
    order = models.PositiveIntegerField("Порядок сортировки", default=0)
    is_head = models.BooleanField("Заведующий кафедрой", default=False)
    is_active = models.BooleanField("Активен", default=True)
    disciplines = models.ManyToManyField(
        "education.Discipline",
        verbose_name="Дисциплины",
        blank=True,
        related_name="teachers",
    )

    class Meta:
        verbose_name = "Преподаватель"
        verbose_name_plural = "Преподаватели"
        ordering = ["-is_head", "order", "full_name"]

    def __str__(self) -> str:
        return self.full_name
