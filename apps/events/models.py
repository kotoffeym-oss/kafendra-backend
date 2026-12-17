from django.db import models

from apps.core.models import PublishableModel


class NewsCategory(models.Model):
    name = models.CharField("Название", max_length=120)
    slug = models.SlugField("Slug", max_length=140, unique=True)

    class Meta:
        verbose_name = "Категория новостей"
        verbose_name_plural = "Категории новостей"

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
    cover = models.ImageField("Обложка", upload_to="events/news/", blank=True, null=True)
    excerpt = models.CharField("Короткий анонс (до 160 символов)", max_length=160, blank=True)
    content = models.TextField("Полный текст")
    is_featured = models.BooleanField("Показывать на главной", default=False)
    is_demo = models.BooleanField("Демо-материал", default=False)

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
    cover = models.ImageField("Обложка", upload_to="events/covers/", blank=True, null=True)
    is_demo = models.BooleanField("Демо-материал", default=False)

    class Meta:
        verbose_name = "Мероприятие"
        verbose_name_plural = "Мероприятия"
        ordering = ["starts_at"]

    def __str__(self):
        return self.title
