from django.db import models, transaction

from apps.core.media import validate_image_file
from apps.core.models import TimeStampedModel


class Teacher(TimeStampedModel):
    class Gender(models.TextChoices):
        MALE = "male", "Мужской"
        FEMALE = "female", "Женский"

    full_name = models.CharField("ФИО", max_length=255)
    slug = models.SlugField("URL-идентификатор", max_length=255, unique=True)
    photo = models.ImageField(
        "Фотография",
        upload_to="department/teachers/",
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    position = models.CharField("Должность", max_length=255)
    academic_degree = models.CharField("Учёная степень", max_length=255, blank=True)
    academic_title = models.CharField("Учёное звание", max_length=255, blank=True, default="")
    gender = models.CharField(
        "Пол",
        max_length=10,
        choices=Gender.choices,
        blank=True,
        default="",
    )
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

    def save(self, *args, **kwargs) -> None:
        update_fields = kwargs.get("update_fields")
        should_clear_other_heads = self.is_head and (
            update_fields is None or "is_head" in update_fields
        )
        with transaction.atomic():
            if should_clear_other_heads:
                qs = Teacher.objects.filter(is_head=True)
                if self.pk is not None:
                    qs = qs.exclude(pk=self.pk)
                qs.update(is_head=False)
            super().save(*args, **kwargs)
