import html
import io
import tempfile
import uuid
from datetime import timedelta

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.media import validate_image_file
from apps.department.models import Teacher
from apps.department.seed import seed_department

from .admin import ProjectCategoryAdmin, StudentProjectAdmin
from .models import ProjectCategory, ProjectMember, StudentProject
from .seed import seed_science


def _make_test_png(
    name: str = "cover.png",
    size: tuple[int, int] = (200, 200),
) -> SimpleUploadedFile:
    buffer = io.BytesIO()
    Image.new("RGBA", size, color=(40, 120, 80, 180)).save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


class ScienceAPITests(APITestCase):
    def setUp(self):
        now = timezone.now()
        self.cat_web = ProjectCategory.objects.create(name="Веб-разработка", slug="web")
        self.cat_ai = ProjectCategory.objects.create(
            name="Искусственный интеллект",
            slug="ai",
        )
        self.supervisor = Teacher.objects.create(
            full_name="Иванов Иван Иванович",
            slug="ivanov-ivan",
            position="Профессор",
            academic_degree="д.т.н.",
        )

        self.published_2026_new = StudentProject.objects.create(
            title="Портал кафедры",
            slug="department-portal",
            category=self.cat_web,
            year=2026,
            short_description="Краткое описание портала",
            description="Полное описание портала",
            results="Запущен в эксплуатацию",
            tech_stack=" Python , Django, , Vue.js ",
            client="ВолгГТУ",
            supervisor=self.supervisor,
            is_featured=True,
            status=StudentProject.Status.PUBLISHED,
            published_at=now - timedelta(days=1),
        )
        self.member_one = ProjectMember.objects.create(
            project=self.published_2026_new,
            full_name="Студент Первый",
            role="Бэкенд",
            study_group="ЭП-361",
        )
        self.member_two = ProjectMember.objects.create(
            project=self.published_2026_new,
            full_name="Студент Второй",
            role="Фронтенд",
            study_group="ЭП-362",
        )

        self.published_2026_old = StudentProject.objects.create(
            title="Анализ текстов",
            slug="text-analysis",
            category=self.cat_ai,
            year=2026,
            short_description="Краткое описание анализа",
            results="Точность 92%",
            supervisor=None,
            is_featured=False,
            status=StudentProject.Status.PUBLISHED,
            published_at=now - timedelta(days=5),
        )
        self.published_2025 = StudentProject.objects.create(
            title="Бот расписания",
            slug="schedule-bot",
            category=self.cat_web,
            year=2025,
            short_description="Краткое описание бота",
            description="Полное описание бота",
            results="Более 1000 пользователей",
            supervisor=self.supervisor,
            is_featured=False,
            status=StudentProject.Status.PUBLISHED,
            published_at=now - timedelta(days=10),
        )

        self.draft = StudentProject.objects.create(
            title="Секретный черновик",
            slug="secret-draft",
            category=self.cat_web,
            year=2026,
            short_description="Кратко",
            description="Подробно",
            status=StudentProject.Status.DRAFT,
        )
        self.draft_past_date = StudentProject.objects.create(
            title="Черновик с прошлой датой",
            slug="draft-with-past-date",
            category=self.cat_ai,
            year=2026,
            short_description="Кратко",
            description="Подробно",
            status=StudentProject.Status.DRAFT,
            published_at=now - timedelta(days=2),
        )
        self.scheduled = StudentProject.objects.create(
            title="Отложенный релиз",
            slug="scheduled-release",
            category=self.cat_web,
            year=2026,
            short_description="Кратко",
            description="Подробно",
            supervisor=self.supervisor,
            status=StudentProject.Status.PUBLISHED,
            published_at=now + timedelta(days=7),
        )
        self.published_no_date = StudentProject.objects.create(
            title="Без даты публикации",
            slug="published-no-date",
            category=self.cat_ai,
            year=2026,
            short_description="Кратко",
            description="Подробно",
            status=StudentProject.Status.PUBLISHED,
            published_at=None,
        )

    def test_models_str_and_is_published(self):
        self.assertEqual(str(self.cat_web), "Веб-разработка")
        self.assertEqual(str(self.published_2026_new), "Портал кафедры (2026)")
        self.assertEqual(str(self.member_one), "Студент Первый")

        self.assertTrue(self.published_2026_new.is_published)
        self.assertFalse(self.draft.is_published)
        self.assertFalse(self.draft_past_date.is_published)
        self.assertFalse(self.scheduled.is_published)
        self.assertFalse(self.published_no_date.is_published)

    def test_list_returns_only_published_projects_in_default_order(self):
        response = self.client.get("/api/v1/science/projects/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 3)

        slugs = [item["slug"] for item in response.data["results"]]
        self.assertEqual(
            slugs,
            [
                self.published_2026_new.slug,
                self.published_2026_old.slug,
                self.published_2025.slug,
            ],
        )

    def test_list_ignores_preview_token(self):
        response = self.client.get(
            "/api/v1/science/projects/",
            {"preview_token": str(self.draft.preview_token)},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 3)
        slugs = [item["slug"] for item in response.data["results"]]
        self.assertNotIn(self.draft.slug, slugs)

    def test_list_serializer_fields_exclude_detail_and_private_fields(self):
        response = self.client.get("/api/v1/science/projects/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        first = response.data["results"][0]
        self.assertEqual(
            set(first.keys()),
            {
                "id",
                "title",
                "slug",
                "category",
                "year",
                "short_description",
                "tech_stack",
                "client",
                "cover",
                "repository_url",
                "demo_url",
                "supervisor",
                "is_featured",
                "published_at",
            },
        )
        self.assertEqual(first["tech_stack"], ["Python", "Django", "Vue.js"])
        self.assertEqual(first["client"], "ВолгГТУ")
        self.assertNotIn("preview_token", first)
        self.assertNotIn("status", first)

    def test_detail_returns_nested_category_supervisor_and_members(self):
        url = f"/api/v1/science/projects/{self.published_2026_new.slug}/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(
            set(response.data.keys()),
            {
                "id",
                "title",
                "slug",
                "category",
                "year",
                "short_description",
                "tech_stack",
                "client",
                "cover",
                "repository_url",
                "demo_url",
                "supervisor",
                "is_featured",
                "published_at",
                "description",
                "results",
                "members",
                "created_at",
                "updated_at",
            },
        )
        self.assertEqual(response.data["tech_stack"], ["Python", "Django", "Vue.js"])
        self.assertEqual(response.data["client"], "ВолгГТУ")
        self.assertNotIn("preview_token", response.data)
        self.assertNotIn("status", response.data)
        self.assertEqual(
            response.data["category"],
            {"id": self.cat_web.id, "name": self.cat_web.name, "slug": self.cat_web.slug},
        )
        self.assertEqual(
            set(response.data["supervisor"].keys()),
            {
                "id",
                "full_name",
                "slug",
                "position",
                "academic_degree",
                "academic_title",
                "gender",
                "gender_display",
                "photo",
            },
        )
        self.assertEqual(
            [m["full_name"] for m in response.data["members"]],
            [self.member_one.full_name, self.member_two.full_name],
        )

    def test_detail_with_null_supervisor_and_empty_optional_fields(self):
        url = f"/api/v1/science/projects/{self.published_2026_old.slug}/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["supervisor"])
        self.assertEqual(response.data["members"], [])
        self.assertEqual(response.data["description"], "")
        self.assertEqual(response.data["tech_stack"], [])
        self.assertEqual(response.data["client"], "")

    def test_hidden_projects_require_own_valid_preview_token(self):
        hidden_projects = (
            self.draft,
            self.draft_past_date,
            self.scheduled,
            self.published_no_date,
        )
        for project in hidden_projects:
            with self.subTest(slug=project.slug):
                url = f"/api/v1/science/projects/{project.slug}/"

                self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND)
                self.assertEqual(
                    self.client.get(url, {"preview_token": "not-a-uuid"}).status_code,
                    status.HTTP_404_NOT_FOUND,
                )
                self.assertEqual(
                    self.client.get(url, {"preview_token": str(uuid.uuid4())}).status_code,
                    status.HTTP_404_NOT_FOUND,
                )
                other_token = str(self.published_2026_new.preview_token)
                self.assertEqual(
                    self.client.get(url, {"preview_token": other_token}).status_code,
                    status.HTTP_404_NOT_FOUND,
                )

                response = self.client.get(url, {"preview_token": str(project.preview_token)})
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(response.data["slug"], project.slug)
                self.assertNotIn("preview_token", response.data)
                self.assertNotIn("status", response.data)

    def test_filters(self):
        by_category = self.client.get("/api/v1/science/projects/", {"category__slug": "web"})
        self.assertEqual(
            [item["slug"] for item in by_category.data["results"]],
            [self.published_2026_new.slug, self.published_2025.slug],
        )

        by_year = self.client.get("/api/v1/science/projects/", {"year": 2025})
        self.assertEqual(
            [item["slug"] for item in by_year.data["results"]],
            [self.published_2025.slug],
        )

        by_supervisor = self.client.get(
            "/api/v1/science/projects/",
            {"supervisor": self.supervisor.id},
        )
        self.assertEqual(
            [item["slug"] for item in by_supervisor.data["results"]],
            [self.published_2026_new.slug, self.published_2025.slug],
        )

        featured = self.client.get("/api/v1/science/projects/", {"is_featured": "true"})
        self.assertEqual(
            [item["slug"] for item in featured.data["results"]],
            [self.published_2026_new.slug],
        )

        not_featured = self.client.get("/api/v1/science/projects/", {"is_featured": "false"})
        self.assertEqual(
            [item["slug"] for item in not_featured.data["results"]],
            [self.published_2026_old.slug, self.published_2025.slug],
        )

        combined = self.client.get(
            "/api/v1/science/projects/",
            {"category__slug": "web", "year": 2026},
        )
        self.assertEqual(
            [item["slug"] for item in combined.data["results"]],
            [self.published_2026_new.slug],
        )

    def test_search_by_title_and_results(self):
        by_title = self.client.get("/api/v1/science/projects/", {"search": "Портал"})
        self.assertEqual(
            [item["slug"] for item in by_title.data["results"]],
            [self.published_2026_new.slug],
        )

        by_results = self.client.get("/api/v1/science/projects/", {"search": "Точность"})
        self.assertEqual(
            [item["slug"] for item in by_results.data["results"]],
            [self.published_2026_old.slug],
        )

        hidden_search = self.client.get("/api/v1/science/projects/", {"search": "Секретный"})
        self.assertEqual(hidden_search.data["results"], [])

    def test_ordering_param(self):
        by_year_and_title = self.client.get(
            "/api/v1/science/projects/",
            {"ordering": "year,title"},
        )
        self.assertEqual(
            [item["slug"] for item in by_year_and_title.data["results"]],
            [
                self.published_2025.slug,
                self.published_2026_old.slug,
                self.published_2026_new.slug,
            ],
        )

        by_title = self.client.get("/api/v1/science/projects/", {"ordering": "title"})
        self.assertEqual(
            [item["slug"] for item in by_title.data["results"]],
            [
                self.published_2026_old.slug,
                self.published_2025.slug,
                self.published_2026_new.slug,
            ],
        )

    def test_categories_list_without_pagination_and_no_detail_endpoint(self):
        response = self.client.get("/api/v1/science/categories/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertEqual(len(response.data), 2)
        self.assertEqual(
            [item["slug"] for item in response.data],
            [self.cat_web.slug, self.cat_ai.slug],
        )
        self.assertEqual(
            set(response.data[0].keys()),
            {"id", "name", "slug"},
        )

        detail_response = self.client.get(f"/api/v1/science/categories/{self.cat_web.id}/")
        self.assertEqual(detail_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_read_only_for_authenticated_user(self):
        user = get_user_model().objects.create_user(
            username="editor",
            password="safe-password",
        )
        self.client.force_authenticate(user=user)
        response = self.client.post(
            "/api/v1/science/projects/",
            {
                "title": "Новый проект",
                "slug": "new-project",
                "category": self.cat_web.id,
                "year": 2026,
                "short_description": "Кратко",
                "description": "Подробно",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_admin_publish_selected_and_is_visible_on_site(self):
        admin_instance = StudentProjectAdmin(StudentProject, admin.site)
        self.assertTrue(admin_instance.is_visible_on_site(self.published_2026_new))
        self.assertFalse(admin_instance.is_visible_on_site(self.draft))
        self.assertFalse(admin_instance.is_visible_on_site(self.scheduled))

        future_date = timezone.now() + timedelta(days=3)
        future_draft = StudentProject.objects.create(
            title="Будущий черновик",
            slug="future-draft",
            category=self.cat_web,
            year=2026,
            short_description="Кратко",
            description="Подробно",
            status=StudentProject.Status.DRAFT,
            published_at=future_date,
        )

        queryset = StudentProject.objects.filter(
            pk__in=[self.draft.pk, future_draft.pk],
        )
        admin_instance.publish_selected(None, queryset)

        self.draft.refresh_from_db()
        future_draft.refresh_from_db()

        self.assertEqual(self.draft.status, StudentProject.Status.PUBLISHED)
        self.assertIsNotNone(self.draft.published_at)
        self.assertTrue(self.draft.is_published)

        self.assertEqual(future_draft.status, StudentProject.Status.PUBLISHED)
        self.assertEqual(future_draft.published_at, future_date)
        self.assertFalse(future_draft.is_published)

    def test_project_category_admin_keeps_prepopulated_slug(self):
        category_admin = ProjectCategoryAdmin(ProjectCategory, admin.site)
        self.assertEqual(category_admin.prepopulated_fields, {"slug": ("name",)})


class ScienceMediaTests(TestCase):
    def setUp(self):
        self.category = ProjectCategory.objects.create(name="Веб-проекты", slug="web-media")

    def test_cover_field_has_validator_and_rejects_svg(self):
        field = StudentProject._meta.get_field("cover")
        self.assertIn(validate_image_file, field.validators)

        project = StudentProject(
            title="Проект с SVG",
            slug="project-svg",
            category=self.category,
            year=2026,
            short_description="Кратко",
            cover=SimpleUploadedFile(
                "evil.svg",
                b"<svg xmlns='http://www.w3.org/2000/svg'></svg>",
                content_type="image/svg+xml",
            ),
        )
        with self.assertRaises(ValidationError) as ctx:
            project.full_clean()
        self.assertIn("cover", ctx.exception.message_dict)

    def test_cover_converted_to_webp_resized_and_cleaned_up(self):
        with (
            tempfile.TemporaryDirectory() as media_dir,
            override_settings(MEDIA_ROOT=media_dir),
        ):
            project = StudentProject.objects.create(
                title="Проект с обложкой",
                slug="project-media",
                category=self.category,
                year=2026,
                short_description="Кратко",
                cover=_make_test_png("first.png", size=(2000, 1000)),
            )
            first_name = project.cover.name
            self.assertTrue(first_name.endswith(".webp"))
            self.assertTrue(project.cover.storage.exists(first_name))

            with project.cover.storage.open(first_name, "rb") as saved_file:
                with Image.open(saved_file) as saved_img:
                    self.assertEqual(saved_img.format, "WEBP")
                    self.assertEqual(saved_img.mode, "RGBA")
                    self.assertEqual(saved_img.size, (1600, 800))

            project.title = "Обновлённое название"
            project.save(update_fields=["title"])
            project.refresh_from_db()
            self.assertEqual(project.cover.name, first_name)
            self.assertTrue(project.cover.storage.exists(first_name))

            with self.captureOnCommitCallbacks(execute=True):
                project.cover = _make_test_png("second.png")
                project.save()

            second_name = project.cover.name
            self.assertNotEqual(first_name, second_name)
            self.assertTrue(second_name.endswith(".webp"))
            self.assertFalse(project.cover.storage.exists(first_name))
            self.assertTrue(project.cover.storage.exists(second_name))

            with self.captureOnCommitCallbacks(execute=True):
                project.delete()

            self.assertFalse(project.cover.storage.exists(second_name))

    def test_admin_cover_and_preview_link_helpers(self):
        admin_instance = StudentProjectAdmin(StudentProject, admin.site)
        self.assertIn("image_thumb", admin_instance.list_display)
        self.assertIn("preview_link", admin_instance.list_display)
        self.assertIn("image_preview", admin_instance.readonly_fields)
        self.assertIn("preview_link", admin_instance.readonly_fields)
        self.assertEqual(admin_instance.list_display_links, ("title",))

        unsaved = StudentProject(title="Новый", slug="unsaved-project")
        self.assertEqual(admin_instance.preview_link(unsaved), "—")

        with (
            tempfile.TemporaryDirectory() as media_dir,
            override_settings(MEDIA_ROOT=media_dir, FRONTEND_URL="https://example.com"),
        ):
            project = StudentProject.objects.create(
                title="Черновик с обложкой",
                slug="draft-with-cover",
                category=self.category,
                year=2026,
                short_description="Кратко",
                status=StudentProject.Status.DRAFT,
                cover=_make_test_png("cover.png"),
            )
            self.assertIn("<img ", admin_instance.image_thumb(project))
            self.assertIn(project.cover.url, admin_instance.image_preview(project))

            link = admin_instance.preview_link(project)
            expected_url = (
                f"https://example.com/pages/project.html"
                f"?id={project.slug}&preview_token={project.preview_token}"
            )
            self.assertIn(expected_url, html.unescape(link))
            self.assertIn('rel="noopener noreferrer"', link)

            with override_settings(FRONTEND_URL=""):
                self.assertEqual(admin_instance.preview_link(project), "—")


class ScienceSeedTests(TestCase):
    def test_seed_science_is_idempotent(self):
        seed_department()
        seed_science()
        seed_science()

        categories = dict(ProjectCategory.objects.values_list("slug", "name"))
        self.assertEqual(
            categories,
            {
                "web": "Веб",
                "mobile": "Мобильные приложения",
                "data-analysis": "Анализ данных",
                "applied-software": "Прикладное ПО",
            },
        )
        self.assertEqual(StudentProject.objects.count(), 5)
        self.assertEqual(ProjectMember.objects.count(), 11)
        self.assertEqual(StudentProject.objects.filter(is_featured=True).count(), 3)
        self.assertTrue(
            all(project.supervisor is not None for project in StudentProject.objects.all())
        )

        expert = StudentProject.objects.get(slug="expert-system-enterprise-strategy")
        self.assertEqual(expert.tech_stack, "Java")
        self.assertEqual(expert.client, "")

        labor = StudentProject.objects.get(slug="labor-market-forecast-volgograd")
        self.assertEqual(labor.tech_stack, "Python, Data Science, машинное обучение")
        self.assertEqual(labor.client, "Волгоградский филиал Банка России")

        daily = StudentProject.objects.get(slug="daily-lunch-mobile-app")
        self.assertEqual(daily.tech_stack, "Java, Android Studio")
        self.assertEqual(daily.client, "ООО «ДЕЙЛИ-ЛАНЧ», Санкт-Петербург")

        response = self.client.get("/api/v1/science/projects/labor-market-forecast-volgograd/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["tech_stack"],
            ["Python", "Data Science", "машинное обучение"],
        )
