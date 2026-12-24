import html
import io
import sys
import tempfile
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission, User
from django.core import mail
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db.models import ManyToManyField
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.admin import FeedbackMessageAdmin
from apps.core.management.commands.setup_roles import (
    CONTENT_APP_LABELS,
    EDITORS_GROUP_NAME,
)
from apps.core.media import (
    MAX_IMAGE_SIZE_BYTES,
    DraftPreviewAdminMixin,
    ImageThumbnailAdminMixin,
    validate_image_file,
)
from apps.core.models import DepartmentInfo, FeedbackMessage, Partner, PublishableModel
from apps.core.pagination import StandardResultsSetPagination
from apps.core.seed import seed_core
from apps.department.models import Teacher
from apps.education.models import EducationalProgram
from apps.events.models import Event, NewsCategory, NewsItem
from apps.science.models import ProjectCategory, StudentProject


class PublishableModelTests(TestCase):
    def test_is_published_states(self) -> None:
        now = timezone.now()
        draft = NewsItem.objects.create(
            title="Черновик",
            slug="draft-news",
            content="Текст",
            status=PublishableModel.Status.DRAFT,
            published_at=now - timedelta(hours=1),
        )
        no_date = NewsItem.objects.create(
            title="Без даты",
            slug="no-date-news",
            content="Текст",
            status=PublishableModel.Status.PUBLISHED,
            published_at=None,
        )
        scheduled = NewsItem.objects.create(
            title="Отложенная",
            slug="future-news",
            content="Текст",
            status=PublishableModel.Status.PUBLISHED,
            published_at=now + timedelta(hours=2),
        )
        published = NewsItem.objects.create(
            title="Опубликованная",
            slug="published-news",
            content="Текст",
            status=PublishableModel.Status.PUBLISHED,
            published_at=now - timedelta(minutes=10),
        )

        self.assertFalse(draft.is_published)
        self.assertFalse(no_date.is_published)
        self.assertFalse(scheduled.is_published)
        self.assertTrue(published.is_published)


class CoreSystemEndpointsTests(APITestCase):
    def test_health_check_ok(self) -> None:
        response = self.client.get(reverse("health-check"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})

    def test_schema_and_docs_available(self) -> None:
        schema_response = self.client.get(reverse("schema"))
        docs_response = self.client.get(reverse("swagger-ui"))
        self.assertEqual(schema_response.status_code, status.HTTP_200_OK)
        self.assertEqual(docs_response.status_code, status.HTTP_200_OK)


class PaginationTests(TestCase):
    def test_pagination_caps_page_size_at_max(self) -> None:
        pagination = StandardResultsSetPagination()
        factory = RequestFactory()
        request = factory.get("/api/v1/department/teachers/", {"page_size": "999999"})
        request.query_params = request.GET

        self.assertEqual(pagination.get_page_size(request), 100)


class CoreSeedTests(TestCase):
    def test_seed_core_is_idempotent(self) -> None:
        seed_core()
        first_partners_count = Partner.objects.count()
        seed_core()

        self.assertEqual(DepartmentInfo.objects.count(), 1)
        self.assertEqual(Partner.objects.count(), first_partners_count)
        self.assertGreaterEqual(first_partners_count, 1)


class SiteAPITests(APITestCase):
    def setUp(self) -> None:
        cache.clear()
        seed_core()
        Partner.objects.create(name="Неактивный партнёр", order=99, is_active=False)

        self.head_teacher = Teacher.objects.create(
            full_name="Скитер Наталья Николаевна",
            slug="skiter-natalia",
            position="Заведующий кафедрой",
            academic_degree="д.э.н.",
            academic_title="профессор",
            gender="female",
            is_head=True,
            order=1,
            is_active=True,
        )
        Teacher.objects.create(
            full_name="Иванов Пётр Сергеевич",
            slug="ivanov-petr",
            position="Доцент",
            order=2,
            is_active=True,
        )
        Teacher.objects.create(
            full_name="Скрытый Преподаватель",
            slug="hidden-teacher",
            position="Ассистент",
            order=0,
            is_active=False,
        )

        self.program = EducationalProgram.objects.create(
            title="Прикладная информатика в экономике",
            slug="applied-informatics",
            code="09.03.03",
            degree=EducationalProgram.Degree.BACHELOR,
            study_form="Очная",
            duration="4 года",
            is_active=True,
        )
        EducationalProgram.objects.create(
            title="Архивная программа",
            slug="archived-program",
            code="09.03.99",
            degree=EducationalProgram.Degree.BACHELOR,
            study_form="Очная",
            duration="4 года",
            is_active=False,
        )

        now = timezone.now()
        news_cat = NewsCategory.objects.create(name="Кафедра", slug="department")
        for idx in range(4):
            NewsItem.objects.create(
                title=f"Опубликованная новость {idx + 1}",
                slug=f"pub-news-{idx + 1}",
                category=news_cat,
                excerpt="Анонс",
                content="Текст новости про экономику",
                status=PublishableModel.Status.PUBLISHED,
                published_at=now - timedelta(hours=idx + 1),
            )
        NewsItem.objects.create(
            title="Черновик новости",
            slug="draft-news-hidden",
            content="Скрытый текст",
            status=PublishableModel.Status.DRAFT,
            published_at=now - timedelta(minutes=5),
        )

        for idx in range(4):
            Event.objects.create(
                title=f"Предстоящее событие {idx + 1}",
                slug=f"upcoming-event-{idx + 1}",
                category=news_cat,
                description="Описание хакатона",
                location="Ауд. В-710",
                starts_at=now + timedelta(days=idx + 1),
                status=PublishableModel.Status.PUBLISHED,
                published_at=now - timedelta(days=1),
            )
        Event.objects.create(
            title="Прошедшее событие",
            slug="past-event",
            description="Уже прошло",
            location="Ауд. В-710",
            starts_at=now - timedelta(days=2),
            status=PublishableModel.Status.PUBLISHED,
            published_at=now - timedelta(days=5),
        )

        proj_cat = ProjectCategory.objects.create(name="Веб-разработка", slug="web")
        StudentProject.objects.create(
            title="Портал кафедры ИСЭ",
            slug="kafedra-portal",
            category=proj_cat,
            year=2026,
            short_description="Сайт для студентов и абитуриентов",
            description="Полное описание проекта",
            status=PublishableModel.Status.PUBLISHED,
            published_at=now - timedelta(days=1),
            is_featured=True,
        )
        StudentProject.objects.create(
            title="Обычный проект",
            slug="regular-project",
            category=proj_cat,
            year=2025,
            short_description="Не на главной",
            description="Описание",
            status=PublishableModel.Status.PUBLISHED,
            published_at=now - timedelta(days=2),
            is_featured=False,
        )

    def test_site_info_returns_department_partners_and_head(self) -> None:
        response = self.client.get(reverse("site-info"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()
        self.assertEqual(data["email"], "ise@vstu.ru")
        self.assertEqual(data["secondary_email"], "ckumep@mail.ru")
        self.assertEqual(data["head"]["slug"], self.head_teacher.slug)
        self.assertEqual(data["head"]["academic_title"], "профессор")
        self.assertEqual(data["head"]["gender"], "female")
        self.assertTrue(data["head"]["gender_display"])
        self.assertIsInstance(data["total_budget_places"], int)
        partner_names = [partner["name"] for partner in data["partners"]]
        self.assertNotIn("Неактивный партнёр", partner_names)
        self.assertGreaterEqual(len(partner_names), 1)

    def test_site_info_works_on_empty_db(self) -> None:
        DepartmentInfo.objects.all().delete()
        Partner.objects.all().delete()
        Teacher.objects.all().delete()

        response = self.client.get(reverse("site-info"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertIsNone(data["head"])
        self.assertEqual(data["partners"], [])

    def test_site_home_returns_aggregates_without_internal_fields(self) -> None:
        response = self.client.get(reverse("site-home"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()
        self.assertEqual(len(data["programs"]), 1)
        self.assertEqual(len(data["featured_projects"]), 1)
        self.assertEqual(len(data["latest_news"]), 3)
        self.assertEqual(len(data["upcoming_events"]), 3)

        for section in ("featured_projects", "latest_news", "upcoming_events"):
            for item in data[section]:
                self.assertNotIn("status", item)
                self.assertNotIn("preview_token", item)

        self.assertEqual(data["upcoming_events"][0]["slug"], "upcoming-event-1")

    def test_site_search_empty_query(self) -> None:
        response = self.client.get(reverse("site-search"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.json(),
            {
                "query": "",
                "programs": [],
                "teachers": [],
                "news": [],
                "events": [],
                "projects": [],
            },
        )

    def test_site_search_cyrillic_case_insensitive_and_limits(self) -> None:
        response = self.client.get(reverse("site-search"), {"q": "скитер"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(len(data["teachers"]), 1)
        self.assertEqual(data["teachers"][0]["slug"], "skiter-natalia")

        response_hidden = self.client.get(reverse("site-search"), {"q": "скрытый"})
        self.assertEqual(response_hidden.json()["teachers"], [])
        self.assertEqual(response_hidden.json()["news"], [])

    def test_site_search_truncates_long_query_to_100_chars(self) -> None:
        long_query = "а" * 550
        response = self.client.get(reverse("site-search"), {"q": long_query})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(len(data["query"]), 100)
        self.assertEqual(data["query"], long_query[:100])

    def test_feedback_requires_consent(self) -> None:
        payload = {
            "name": "Абитуриент",
            "email": "student@example.com",
            "topic": "admission",
            "message": "Как подать документы?",
            "is_consent_given": False,
        }
        response = self.client.post(reverse("site-feedback"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(FeedbackMessage.objects.count(), 0)

    def test_feedback_rejects_message_over_5000_chars(self) -> None:
        payload = {
            "name": "Абитуриент",
            "email": "student@example.com",
            "topic": "other",
            "message": "а" * 5001,
            "is_consent_given": True,
        }
        response = self.client.post(reverse("site-feedback"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("message", response.json())
        self.assertEqual(FeedbackMessage.objects.count(), 0)

    def test_feedback_throttle_ignores_spoofed_left_x_forwarded_for(self) -> None:
        cache.clear()
        self.assertIn("NUM_PROXIES", settings.REST_FRAMEWORK)
        payload = {
            "name": "Проверка",
            "email": "check@example.com",
            "topic": "other",
            "message": "Тестовое обращение.",
            "is_consent_given": True,
        }
        with override_settings(
            REST_FRAMEWORK={**settings.REST_FRAMEWORK, "NUM_PROXIES": 1},
            FEEDBACK_RECIPIENT_EMAIL="",
        ):
            for idx in range(5):
                response = self.client.post(
                    reverse("site-feedback"),
                    payload,
                    format="json",
                    HTTP_X_FORWARDED_FOR=f"1.1.1.{idx + 1}, 203.0.113.10",
                )
                self.assertEqual(response.status_code, status.HTTP_201_CREATED)

            blocked = self.client.post(
                reverse("site-feedback"),
                payload,
                format="json",
                HTTP_X_FORWARDED_FOR="2.2.2.2, 203.0.113.10",
            )
            self.assertEqual(blocked.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

            other_ip = self.client.post(
                reverse("site-feedback"),
                payload,
                format="json",
                HTTP_X_FORWARDED_FOR="2.2.2.2, 203.0.113.11",
            )
            self.assertEqual(other_ip.status_code, status.HTTP_201_CREATED)

    @override_settings(FEEDBACK_RECIPIENT_EMAIL="")
    def test_feedback_creates_record_and_falls_back_to_department_email(self) -> None:
        payload = {
            "name": "Анна",
            "email": "anna@example.com",
            "topic": "admission",
            "message": "Подскажите проходные баллы.",
            "is_consent_given": True,
        }
        response = self.client.post(reverse("site-feedback"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(FeedbackMessage.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["ise@vstu.ru"])
        self.assertIn("Поступление", mail.outbox[0].subject)
        self.assertIn("Анна", mail.outbox[0].body)

    @override_settings(FEEDBACK_RECIPIENT_EMAIL="custom@vstu.ru")
    def test_feedback_sends_to_configured_recipient(self) -> None:
        payload = {
            "name": "Олег",
            "email": "oleg@example.com",
            "topic": "study",
            "message": "Вопрос по расписанию.",
            "is_consent_given": True,
        }
        response = self.client.post(reverse("site-feedback"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["custom@vstu.ru"])

    @override_settings(FEEDBACK_RECIPIENT_EMAIL="env@vstu.ru")
    def test_feedback_prefers_department_feedback_email(self) -> None:
        info = DepartmentInfo.objects.get(pk=1)
        info.feedback_email = "admin-feedback@vstu.ru"
        info.save(update_fields=["feedback_email"])

        payload = {
            "name": "Мария",
            "email": "maria@example.com",
            "topic": "other",
            "message": "Проверка приоритета почты из админки.",
            "is_consent_given": True,
        }
        response = self.client.post(reverse("site-feedback"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["admin-feedback@vstu.ru"])

    def test_site_info_does_not_expose_feedback_email(self) -> None:
        info = DepartmentInfo.objects.get(pk=1)
        info.feedback_email = "private-feedback@vstu.ru"
        info.save(update_fields=["feedback_email"])

        response = self.client.get(reverse("site-info"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("feedback_email", response.json())

    @override_settings(FEEDBACK_RECIPIENT_EMAIL="custom@vstu.ru")
    def test_feedback_returns_201_when_smtp_fails(self) -> None:
        payload = {
            "name": "Игорь",
            "email": "igor@example.com",
            "topic": "cooperation",
            "message": "Хотим обсудить практику студентов.",
            "is_consent_given": True,
        }
        with (
            patch("apps.core.views.send_mail", side_effect=OSError("SMTP unavailable")),
            self.assertLogs("apps.core.views", level="ERROR") as logs,
        ):
            response = self.client.post(reverse("site-feedback"), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(FeedbackMessage.objects.count(), 1)
        self.assertTrue(any("email-уведомление" in line for line in logs.output))

    def test_feedback_get_not_allowed(self) -> None:
        response = self.client.get(reverse("site-feedback"))
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)


class CoreAdminTests(TestCase):
    def test_feedback_csv_export_escapes_formulas_and_uses_bom(self) -> None:
        FeedbackMessage.objects.create(
            name="=CMD|' /C calc'!A0",
            email="attacker@example.com",
            topic=FeedbackMessage.Topic.OTHER,
            message="+1+2",
            is_consent_given=True,
        )
        model_admin = FeedbackMessageAdmin(FeedbackMessage, admin.site)
        request = RequestFactory().post("/admin/core/feedbackmessage/")
        response = model_admin.export_as_csv(request, FeedbackMessage.objects.all())

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("text/csv", response["Content-Type"])
        self.assertTrue(response.content.startswith(b"\xef\xbb\xbf"))
        decoded = response.content.decode("utf-8-sig")
        self.assertIn("'=CMD|' /C calc'!A0", decoded)
        self.assertIn("'+1+2", decoded)

    def test_admin_permission_labels_are_localized_to_russian(self) -> None:
        perm = Permission.objects.select_related("content_type").get(codename="add_group")
        request = RequestFactory().get("/admin/auth/user/add/")
        request.user = User(username="admin", is_superuser=True, is_active=True, is_staff=True)

        user_perm_field = User._meta.get_field("user_permissions")
        assert isinstance(user_perm_field, ManyToManyField)
        user_admin = admin.site._registry[User]
        user_field = user_admin.formfield_for_manytomany(user_perm_field, request)
        assert user_field is not None
        label = user_field.label_from_instance(perm)
        self.assertIn("Добавление", label)
        self.assertNotIn("Can add", label)

        group_perm_field = Group._meta.get_field("permissions")
        assert isinstance(group_perm_field, ManyToManyField)
        group_admin = admin.site._registry[Group]
        group_field = group_admin.formfield_for_manytomany(group_perm_field, request)
        assert group_field is not None
        self.assertEqual(group_field.label_from_instance(perm), label)


class ManagementCommandsTests(TestCase):
    def test_seed_demo_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_media, override_settings(MEDIA_ROOT=tmp_media):
            first_out = io.StringIO()
            call_command("seed_demo", stdout=first_out)

            counts_after_first = (
                EducationalProgram.objects.count(),
                Teacher.objects.count(),
                StudentProject.objects.count(),
                DepartmentInfo.objects.count(),
                Partner.objects.count(),
            )
            self.assertTrue(all(count > 0 for count in counts_after_first))

            second_out = io.StringIO()
            call_command("seed_demo", stdout=second_out)

            counts_after_second = (
                EducationalProgram.objects.count(),
                Teacher.objects.count(),
                StudentProject.objects.count(),
                DepartmentInfo.objects.count(),
                Partner.objects.count(),
            )
            self.assertEqual(counts_after_first, counts_after_second)

    def test_seed_demo_invokes_events_seed_when_available(self) -> None:
        fake_seed_events = MagicMock()
        fake_module = SimpleNamespace(seed_events=fake_seed_events)

        with (
            tempfile.TemporaryDirectory() as tmp_media,
            override_settings(MEDIA_ROOT=tmp_media),
            patch.dict(sys.modules, {"apps.events.seed": fake_module}),
        ):
            call_command("seed_demo", stdout=io.StringIO())

        fake_seed_events.assert_called_once_with()

    def test_setup_roles_creates_editors_group_with_content_permissions_only(self) -> None:
        call_command("setup_roles", stdout=io.StringIO())
        call_command("setup_roles", stdout=io.StringIO())

        group = Group.objects.get(name=EDITORS_GROUP_NAME)
        app_labels = set(group.permissions.values_list("content_type__app_label", flat=True))

        self.assertEqual(app_labels, set(CONTENT_APP_LABELS))
        self.assertNotIn("auth", app_labels)
        self.assertNotIn("admin", app_labels)
        self.assertNotIn("sessions", app_labels)
        self.assertNotIn("contenttypes", app_labels)

        User = get_user_model()
        editor = User.objects.create_user(
            username="editor_test", password="StrongPassword123!", is_staff=True
        )
        editor.groups.add(group)

        self.assertTrue(editor.has_perm("core.change_departmentinfo"))
        self.assertTrue(editor.has_perm("education.change_educationalprogram"))
        self.assertTrue(editor.has_perm("events.view_newscategory"))
        self.assertFalse(editor.has_perm("events.add_newscategory"))
        self.assertFalse(editor.has_perm("events.delete_newscategory"))
        self.assertTrue(editor.has_perm("science.view_projectcategory"))
        self.assertTrue(editor.has_perm("science.add_projectcategory"))
        self.assertTrue(editor.has_perm("science.change_projectcategory"))
        self.assertTrue(editor.has_perm("science.delete_projectcategory"))
        self.assertFalse(editor.has_perm("auth.add_user"))
        self.assertFalse(editor.has_perm("auth.change_group"))


def _make_image_bytes(
    fmt: str = "PNG",
    size: tuple[int, int] = (200, 100),
    mode: str = "RGBA",
) -> bytes:
    buf = io.BytesIO()
    color = (20, 60, 120, 128) if "A" in mode else (20, 60, 120)
    Image.new(mode, size, color=color).save(buf, format=fmt)
    return buf.getvalue()


class CoreMediaTests(TestCase):
    def test_validate_image_file_accepts_valid_png(self) -> None:
        uploaded = SimpleUploadedFile(
            "logo.png", _make_image_bytes("PNG"), content_type="image/png"
        )
        validate_image_file(uploaded)

    def test_validate_image_file_blocks_svg_and_corrupted(self) -> None:
        svg_ext = SimpleUploadedFile(
            "icon.svg",
            b"<svg xmlns='http://www.w3.org/2000/svg'></svg>",
            content_type="image/png",
        )
        svg_disguised = SimpleUploadedFile(
            "icon.png",
            b'<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg"></svg>',
            content_type="image/png",
        )
        empty = SimpleUploadedFile("empty.png", b"", content_type="image/png")
        broken = SimpleUploadedFile("broken.png", b"not-an-image", content_type="image/png")
        oversized = SimpleUploadedFile(
            "big.png", b"x" * (MAX_IMAGE_SIZE_BYTES + 1), content_type="image/png"
        )

        for bad_file in (svg_ext, svg_disguised, empty, broken, oversized):
            with self.assertRaises(ValidationError):
                validate_image_file(bad_file)

    def test_partner_logo_optimizes_to_webp_keeps_alpha_and_cleans_old_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_media, override_settings(MEDIA_ROOT=tmp_media):
            first_upload = SimpleUploadedFile(
                "brand.png",
                _make_image_bytes("PNG", size=(1200, 600), mode="RGBA"),
                content_type="image/png",
            )
            partner = Partner.objects.create(name="WebP Партнёр", logo=first_upload)
            first_name = partner.logo.name
            self.assertTrue(first_name.endswith(".webp"))

            with Image.open(partner.logo.path) as saved_img:
                self.assertEqual(saved_img.format, "WEBP")
                self.assertEqual(saved_img.mode, "RGBA")
                self.assertLessEqual(saved_img.width, 800)

            partner.name = "WebP Партнёр Обновлённый"
            partner.save()
            self.assertEqual(partner.logo.name, first_name)

            second_upload = SimpleUploadedFile(
                "brand2.jpg",
                _make_image_bytes("JPEG", size=(400, 400), mode="RGB"),
                content_type="image/jpeg",
            )
            with self.captureOnCommitCallbacks(execute=True):
                partner.logo = second_upload
                partner.save()

            second_name = partner.logo.name
            self.assertNotEqual(first_name, second_name)
            self.assertFalse(partner.logo.storage.exists(first_name))
            self.assertTrue(partner.logo.storage.exists(second_name))

            storage = partner.logo.storage
            with self.captureOnCommitCallbacks(execute=True):
                partner.delete()
            self.assertFalse(storage.exists(second_name))

    @override_settings(FRONTEND_URL="https://ise.vstu.ru/")
    def test_admin_mixins_render_safe_thumbnail_and_preview_link(self) -> None:
        class DummyPreviewAdmin(DraftPreviewAdminMixin):
            preview_url_path = "/news/{slug}"

        dummy_obj = SimpleNamespace(pk=1, slug="новость-дня", preview_token="abc-123")
        link_html = DummyPreviewAdmin().preview_link(dummy_obj)
        self.assertIn("https://ise.vstu.ru/news/", link_html)
        self.assertIn("?preview_token=abc-123", link_html)
        self.assertIn('rel="noopener noreferrer"', link_html)

        with override_settings(FRONTEND_URL=""):
            self.assertEqual(DummyPreviewAdmin().preview_link(dummy_obj), "—")

        class DummyThumbAdmin(ImageThumbnailAdminMixin):
            image_field_name = "logo"

        unsafe_obj = SimpleNamespace(logo=SimpleNamespace(name="x.webp", url="javascript:alert(1)"))
        self.assertEqual(DummyThumbAdmin().image_thumb(unsafe_obj), "—")

        with override_settings(FRONTEND_URL="https://vstu-ise.github.io/demo-repository/"):

            class EventPreviewAdmin(DraftPreviewAdminMixin):
                preview_url_path = "/pages/article.html?id=event-{slug}"

            event_obj = SimpleNamespace(pk=2, slug="open-day", preview_token="tok-42")
            event_link = html.unescape(EventPreviewAdmin().preview_link(event_obj))
            self.assertIn(
                "https://vstu-ise.github.io/demo-repository/pages/article.html"
                "?id=event-open-day&preview_token=tok-42",
                event_link,
            )
