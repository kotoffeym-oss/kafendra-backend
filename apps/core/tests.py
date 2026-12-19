from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.models import DepartmentInfo, FeedbackMessage, Partner, PublishableModel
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
            academic_degree="д.э.н., доцент",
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

    def test_feedback_creates_record(self) -> None:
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
        saved = FeedbackMessage.objects.first()
        self.assertIsNotNone(saved)
        self.assertEqual(saved.name, "Анна")
        self.assertFalse(saved.is_processed)

    def test_feedback_get_not_allowed(self) -> None:
        response = self.client.get(reverse("site-feedback"))
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
