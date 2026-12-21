from django.db import models

from apps.core.media import validate_image_file
from apps.core.models import PublishableModel


class ProjectCategory(models.Model):
    name = models.CharField("Название", max_length=150, unique=True)
    slug = models.SlugField("URL-идентификатор", max_length=150, unique=True)

    class Meta:
        verbose_name = "Категория проекта"
        verbose_name_plural = "Категории проектов"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class StudentProject(PublishableModel):
    title = models.CharField("Название", max_length=255)
    slug = models.SlugField("URL-идентификатор", max_length=255, unique=True)
    category = models.ForeignKey(
        ProjectCategory,
        on_delete=models.PROTECT,
        related_name="projects",
        verbose_name="Категория",
    )
    year = models.PositiveSmallIntegerField("Год")
    short_description = models.TextField("Краткое описание")
    description = models.TextField("Полное описание", blank=True, default="")
    results = models.TextField("Результаты", blank=True)
    tech_stack = models.CharField(
        "Стек технологий",
        max_length=500,
        blank=True,
        default="",
        help_text="Через запятую, например: Python, Django, Vue.js",
    )
    client = models.CharField("Заказчик", max_length=255, blank=True, default="")
    cover = models.ImageField(
        "Обложка",
        upload_to="science/projects/",
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    repository_url = models.URLField("Ссылка на репозиторий", blank=True)
    demo_url = models.URLField("Ссылка на демо", blank=True)
    supervisor = models.ForeignKey(
        "department.Teacher",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="supervised_projects",
        verbose_name="Научный руководитель",
    )
    is_featured = models.BooleanField("Показывать на главной", default=False)

    class Meta:
        verbose_name = "Студенческий проект"
        verbose_name_plural = "Студенческие проекты"
        ordering = ["-year", "-published_at", "title"]

    def __str__(self) -> str:
        return f"{self.title} ({self.year})"


class ProjectMember(models.Model):
    project = models.ForeignKey(
        StudentProject,
        on_delete=models.CASCADE,
        related_name="members",
        verbose_name="Проект",
    )
    full_name = models.CharField("ФИО студента", max_length=255)
    role = models.CharField("Роль в команде", max_length=150, blank=True)
    study_group = models.CharField("Учебная группа", max_length=50, blank=True)

    class Meta:
        verbose_name = "Участник проекта"
        verbose_name_plural = "Участники проекта"
        ordering = ["id"]

    def __str__(self) -> str:
        return self.full_name
