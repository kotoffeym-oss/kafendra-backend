import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import RequestFactory
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.models import PublishableModel

from .admin import make_published
from .models import Event, NewsCategory, NewsItem
from .seed import seed_events

User = get_user_model()


class EventsAPITestCase(APITestCase):
    def setUp(self):
        self.now = timezone.now()
        self.cat_news = NewsCategory.objects.create(name="Новости", slug="news")
        self.cat_events = NewsCategory.objects.create(name="Мероприятия", slug="events")

        self.pub_news = NewsItem.objects.create(
            title="Опубликованная новость",
            slug="pub-news",
            category=self.cat_news,
            excerpt="Короткий анонс",
            content="Полный текст новости",
            is_featured=True,
            status=PublishableModel.Status.PUBLISHED,
            published_at=self.now - timedelta(days=1),
        )
        self.draft_news = NewsItem.objects.create(
            title="Черновик новости",
            slug="draft-news",
            category=self.cat_news,
            excerpt="Анонс черновика",
            content="Текст черновика",
            status=PublishableModel.Status.DRAFT,
            published_at=None,
        )
        self.future_news = NewsItem.objects.create(
            title="Будущая новость",
            slug="future-news",
            category=self.cat_news,
            excerpt="Анонс из будущего",
            content="Текст из будущего",
            status=PublishableModel.Status.PUBLISHED,
            published_at=self.now + timedelta(days=5),
        )

        self.upcoming_event = Event.objects.create(
            title="Будущее мероприятие",
            slug="upcoming-event",
            category=self.cat_events,
            description="Описание будущего",
            location="Ауд. 101",
            starts_at=self.now + timedelta(days=3),
            status=PublishableModel.Status.PUBLISHED,
            published_at=self.now - timedelta(days=1),
        )
        self.past_event = Event.objects.create(
            title="Прошедшее мероприятие",
            slug="past-event",
            category=self.cat_events,
            description="Описание прошедшего",
            location="Ауд. 102",
            starts_at=self.now - timedelta(days=5),
            status=PublishableModel.Status.PUBLISHED,
            published_at=self.now - timedelta(days=10),
        )

    def test_categories_no_pagination(self):
        response = self.client.get("/api/v1/events/categories/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertEqual(len(response.data), 2)

    def test_news_hides_draft_and_future(self):
        response = self.client.get("/api/v1/events/articles/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        slugs = [item["slug"] for item in response.data["results"]]
        self.assertEqual(slugs, ["pub-news"])

    def test_news_list_vs_detail_and_hidden_fields(self):
        list_resp = self.client.get("/api/v1/events/articles/")
        item_list = list_resp.data["results"][0]
        self.assertNotIn("content", item_list)
        self.assertNotIn("related", item_list)
        self.assertNotIn("status", item_list)
        self.assertNotIn("preview_token", item_list)

        detail_resp = self.client.get(f"/api/v1/events/articles/{self.pub_news.slug}/")
        self.assertEqual(detail_resp.status_code, status.HTTP_200_OK)
        self.assertIn("content", detail_resp.data)
        self.assertIn("related", detail_resp.data)
        self.assertNotIn("status", detail_resp.data)
        self.assertNotIn("preview_token", detail_resp.data)

    def test_preview_token_valid_invalid_and_foreign(self):
        # Валидный токен открывает черновик
        ok_resp = self.client.get(
            f"/api/v1/events/articles/{self.draft_news.slug}/",
            {"preview_token": str(self.draft_news.preview_token)},
        )
        self.assertEqual(ok_resp.status_code, status.HTTP_200_OK)

        # Кривой токен не даёт 500
        bad_resp = self.client.get(
            f"/api/v1/events/articles/{self.draft_news.slug}/",
            {"preview_token": "not-a-uuid"},
        )
        self.assertEqual(bad_resp.status_code, status.HTTP_404_NOT_FOUND)

        # Чужой UUID на опубликованной новости всё равно её открывает
        foreign_resp = self.client.get(
            f"/api/v1/events/articles/{self.pub_news.slug}/",
            {"preview_token": str(uuid.uuid4())},
        )
        self.assertEqual(foreign_resp.status_code, status.HTTP_200_OK)

    def test_filters_search_ordering_and_invalid_date(self):
        # Фильтр upcoming
        resp = self.client.get("/api/v1/events/events/", {"upcoming": "true"})
        slugs = [e["slug"] for e in resp.data["results"]]
        self.assertEqual(slugs, ["upcoming-event"])

        # Кривая дата даёт 400
        bad_date = self.client.get("/api/v1/events/events/", {"date_from": "not-a-date"})
        self.assertEqual(bad_date.status_code, status.HTTP_400_BAD_REQUEST)

        # Поиск и сортировка
        search_resp = self.client.get("/api/v1/events/articles/", {"search": "Опубликованная"})
        self.assertEqual(len(search_resp.data["results"]), 1)

        order_resp = self.client.get("/api/v1/events/events/", {"ordering": "-starts_at"})
        self.assertEqual(order_resp.data["results"][0]["slug"], "upcoming-event")

    def test_read_only_405(self):
        user = User.objects.create_user(username="tester", password="password123")
        self.client.force_authenticate(user=user)
        resp = self.client.post("/api/v1/events/articles/", {"title": "Test"})
        self.assertEqual(resp.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_admin_make_published_preserves_future_date(self):
        request = RequestFactory().get("/")
        qs = NewsItem.objects.filter(pk__in=[self.draft_news.pk, self.future_news.pk])
        future_date_before = self.future_news.published_at

        make_published(None, request, qs)

        self.draft_news.refresh_from_db()
        self.future_news.refresh_from_db()
        self.assertEqual(self.draft_news.status, PublishableModel.Status.PUBLISHED)
        self.assertIsNotNone(self.draft_news.published_at)
        self.assertEqual(self.future_news.published_at, future_date_before)

    def test_seed_events_idempotent(self):
        seed_events()
        cats_count = NewsCategory.objects.count()
        news_count = NewsItem.objects.count()
        events_count = Event.objects.count()

        seed_events()
        self.assertEqual(NewsCategory.objects.count(), cats_count)
        self.assertEqual(NewsItem.objects.count(), news_count)
        self.assertEqual(Event.objects.count(), events_count)
