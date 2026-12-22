import uuid

from django.db import models
from django.utils import timezone

from apps.core.media import validate_image_file


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)

    class Meta:
        abstract = True


class PublishableModel(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Черновик"
        PUBLISHED = "published", "Опубликовано"

    status = models.CharField(
        "Статус",
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    published_at = models.DateTimeField(
        "Дата публикации",
        null=True,
        blank=True,
        db_index=True,
    )
    preview_token = models.UUIDField(
        "Токен предпросмотра",
        default=uuid.uuid4,
        editable=False,
        unique=True,
    )

    class Meta:
        abstract = True

    @property
    def is_published(self) -> bool:
        return (
            self.status == self.Status.PUBLISHED
            and self.published_at is not None
            and self.published_at <= timezone.now()
        )


class DepartmentInfo(TimeStampedModel):
    name = models.CharField(
        "Название кафедры",
        max_length=255,
        default="Кафедра «Информационные системы в экономике»",
    )
    short_name = models.CharField(
        "Краткое название",
        max_length=100,
        blank=True,
        default="ИСЭ ВолгГТУ",
    )
    hero_subtitle = models.TextField("Подзаголовок на главной", blank=True, default="")
    about_text = models.TextField("О кафедре", blank=True, default="")
    address = models.CharField("Адрес", max_length=255, blank=True, default="")
    phone = models.CharField("Телефон кафедры", max_length=50, blank=True, default="")
    email = models.EmailField("Основная почта", blank=True, default="")
    secondary_email = models.EmailField("Дополнительная почта", blank=True, default="")
    map_url = models.URLField("Ссылка на карту", max_length=500, blank=True, default="")
    university_url = models.URLField("Сайт университета", blank=True, default="")
    admission_phone = models.CharField(
        "Телефон приёмной комиссии",
        max_length=50,
        blank=True,
        default="",
    )
    admission_email = models.EmailField("Почта приёмной комиссии", blank=True, default="")
    admission_url = models.URLField("Сайт приёмной комиссии", blank=True, default="")
    tiobe_note = models.TextField("Примечание по рейтингу TIOBE", blank=True, default="")

    feedback_email = models.EmailField(
        "Email для заявок с формы обратной связи",
        blank=True,
        default="",
        help_text=(
            "Куда отправлять уведомления с формы обратной связи. "
            "Если оставить пустым — используется переменная окружения "
            "FEEDBACK_RECIPIENT_EMAIL или основная почта кафедры."
        ),
    )

    class Meta:
        verbose_name = "Информация о кафедре"
        verbose_name_plural = "Информация о кафедре"
        ordering = ["id"]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs) -> None:
        self.pk = 1
        super().save(*args, **kwargs)


class Partner(TimeStampedModel):
    name = models.CharField("Название", max_length=255)
    description = models.TextField("Описание", blank=True, default="")
    logo = models.ImageField(
        "Логотип",
        upload_to="core/partners/",
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    url = models.URLField("Сайт партнёра", blank=True, default="")
    order = models.PositiveIntegerField("Порядок сортировки", default=0)
    is_active = models.BooleanField("Активен", default=True, db_index=True)

    class Meta:
        verbose_name = "Партнёр"
        verbose_name_plural = "Партнёры"
        ordering = ["order", "name"]

    def __str__(self) -> str:
        return self.name


class FeedbackMessage(TimeStampedModel):
    class Topic(models.TextChoices):
        ADMISSION = "admission", "Поступление"
        STUDY = "study", "Обучение"
        COOPERATION = "cooperation", "Сотрудничество"
        OTHER = "other", "Другое"

    name = models.CharField("Имя", max_length=150)
    email = models.EmailField("Электронная почта")
    topic = models.CharField(
        "Тема обращения",
        max_length=32,
        choices=Topic.choices,
        default=Topic.OTHER,
        db_index=True,
    )
    message = models.TextField("Сообщение")
    is_consent_given = models.BooleanField("Согласие на обработку ПДн", default=False)
    is_processed = models.BooleanField("Обработано", default=False, db_index=True)

    class Meta:
        verbose_name = "Обращение с сайта"
        verbose_name_plural = "Обращения с сайта"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_topic_display()})"
