from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.db import models

from apps.core.media import validate_image_file
from apps.core.models import PublishableModel


class NewsCategory(models.Model):
    name = models.CharField("Название", max_length=120)
    slug = models.SlugField("Slug", max_length=140, unique=True)

    class Meta:
        verbose_name = "Категория новостей"
        verbose_name_plural = "Категории новостей"
        ordering = ["name"]

    def __str__(self):
        return self.name


class NewsItem(PublishableModel):
    title = models.CharField("Заголовок", max_length=255)
    slug = models.SlugField("Slug", max_length=255, unique=True)
    category = models.ForeignKey(
        NewsCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="articles",
        verbose_name="Категория",
    )
    cover = models.ImageField(
        "Обложка", upload_to="events/news/", blank=True, null=True, validators=[validate_image_file]
    )
    excerpt = models.CharField("Короткий анонс (до 160 символов)", max_length=160, blank=True)
    content = models.TextField("Полный текст")
    is_featured = models.BooleanField("Показывать на главной", default=False)
    related_project = models.ForeignKey(
        "science.StudentProject",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="news_items",
        verbose_name="Связанный студенческий проект",
    )

    class Meta:
        verbose_name = "Новость"
        verbose_name_plural = "Новости"
        ordering = ["-published_at", "-created_at"]

    def __str__(self):
        return self.title


class Event(PublishableModel):
    title = models.CharField("Заголовок", max_length=255)
    slug = models.SlugField("Slug", max_length=255, unique=True)
    category = models.ForeignKey(
        NewsCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="events",
        verbose_name="Категория",
    )
    description = models.TextField("Описание")
    location = models.CharField("Место проведения", max_length=255)
    starts_at = models.DateTimeField("Время начала")
    ends_at = models.DateTimeField("Время окончания", blank=True, null=True)
    registration_url = models.URLField("Ссылка на регистрацию", blank=True)
    cover = models.ImageField(
        "Обложка",
        upload_to="events/covers/",
        blank=True,
        null=True,
        validators=[validate_image_file],
    )

    class Meta:
        verbose_name = "Мероприятие"
        verbose_name_plural = "Мероприятия"
        ordering = ["starts_at"]

    def __str__(self):
        return self.title


class Contest(NewsItem):
    class Meta:
        proxy = True
        verbose_name = "Конкурс"
        verbose_name_plural = "Конкурсы"


class NewsMedia(models.Model):
    news_item = models.ForeignKey(
        NewsItem,
        on_delete=models.CASCADE,
        related_name="media",
        verbose_name="Новость / конкурс",
    )
    image = models.ImageField(
        "Фотография",
        upload_to="events/gallery/",
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    video_url = models.URLField(
        "Ссылка на видео (VK/Rutube/YouTube)",
        blank=True,
        default="",
    )
    caption = models.CharField("Подпись", max_length=255, blank=True, default="")
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "Медиафайл новости"
        verbose_name_plural = "Медиафайлы новости"
        ordering = ["order", "id"]

    def clean(self):
        super().clean()
        if not self.image and not self.video_url:
            raise ValidationError("Укажите фотографию или ссылку на видео.")
        if self.video_url and urlsplit(self.video_url.strip()).scheme.lower() not in (
            "http",
            "https",
        ):
            raise ValidationError(
                {"video_url": ("Ссылка на видео должна начинаться с http:// или https://.")}
            )

    def __str__(self):
        return self.caption or f"Медиа #{self.pk}"


class EventMedia(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="media",
        verbose_name="Мероприятие",
    )
    image = models.ImageField(
        "Фотография",
        upload_to="events/gallery/",
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    video_url = models.URLField(
        "Ссылка на видео (VK/Rutube/YouTube)",
        blank=True,
        default="",
    )
    caption = models.CharField("Подпись", max_length=255, blank=True, default="")
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "Медиафайл мероприятия"
        verbose_name_plural = "Медиафайлы мероприятия"
        ordering = ["order", "id"]

    def clean(self):
        super().clean()
        if not self.image and not self.video_url:
            raise ValidationError("Укажите фотографию или ссылку на видео.")
        if self.video_url and urlsplit(self.video_url.strip()).scheme.lower() not in (
            "http",
            "https",
        ):
            raise ValidationError(
                {"video_url": ("Ссылка на видео должна начинаться с http:// или https://.")}
            )

    def __str__(self):
        return self.caption or f"Медиа #{self.pk}"
