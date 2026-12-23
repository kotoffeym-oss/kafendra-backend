import uuid
from datetime import timedelta

from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import RequestFactory
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.models import PublishableModel
from apps.science.models import ProjectCategory, StudentProject

from .admin import ContestAdmin, EventAdmin, NewsCategoryAdmin, NewsItemAdmin, make_published
from .models import Contest, Event, EventMedia, NewsCategory, NewsItem, NewsMedia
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


class EventsGalleryContestsTests(APITestCase):
    def setUp(self):
        self.cat_news, _ = NewsCategory.objects.get_or_create(
            slug="news", defaults={"name": "Новости"}
        )
        self.cat_contests, _ = NewsCategory.objects.get_or_create(
            slug="contests", defaults={"name": "Конкурсы"}
        )
        self.cat_events, _ = NewsCategory.objects.get_or_create(
            slug="events", defaults={"name": "Мероприятия"}
        )
        self.cat_projects, _ = NewsCategory.objects.get_or_create(
            slug="student-projects", defaults={"name": "Студенческие проекты"}
        )
        self.now = timezone.now()
        self.site = AdminSite()
        self.factory = RequestFactory()

    def test_admin_news_category_restricted_to_superuser(self):
        from django.contrib import admin

        self.assertIn(Contest, admin.site._registry)
        self.assertIn(NewsCategory, admin.site._registry)

        cat_admin = NewsCategoryAdmin(NewsCategory, self.site)

        staff_user = User.objects.create_user(
            username="events_editor", password="StrongPassword123!", is_staff=True
        )
        staff_request = self.factory.get("/admin/events/newscategory/")
        staff_request.user = staff_user
        self.assertFalse(cat_admin.has_module_permission(staff_request))
        self.assertFalse(cat_admin.has_view_permission(staff_request))
        self.assertFalse(cat_admin.has_add_permission(staff_request))
        self.assertFalse(cat_admin.has_change_permission(staff_request))
        self.assertFalse(cat_admin.has_delete_permission(staff_request))

        superuser = User.objects.create_superuser(
            username="events_admin", password="StrongPassword123!"
        )
        super_request = self.factory.get("/admin/events/newscategory/")
        super_request.user = superuser
        self.assertTrue(cat_admin.has_module_permission(super_request))
        self.assertTrue(cat_admin.has_view_permission(super_request))
        self.assertTrue(cat_admin.has_add_permission(super_request))
        self.assertTrue(cat_admin.has_change_permission(super_request))
        self.assertTrue(cat_admin.has_delete_permission(super_request))

    def test_contest_and_news_admin_queryset_and_auto_category(self):
        news = NewsItem.objects.create(
            title="Обычная новость",
            slug="plain-news",
            category=self.cat_news,
            content="Текст",
            status=PublishableModel.Status.PUBLISHED,
            published_at=self.now - timedelta(hours=1),
        )
        contest = Contest.objects.create(
            title="Новый конкурс",
            slug="new-contest",
            category=self.cat_contests,
            content="Текст конкурса",
            status=PublishableModel.Status.PUBLISHED,
            published_at=self.now - timedelta(hours=1),
        )

        request = self.factory.get("/admin/")
        news_admin = NewsItemAdmin(NewsItem, self.site)
        contest_admin = ContestAdmin(Contest, self.site)

        self.assertIn(news.pk, news_admin.get_queryset(request).values_list("pk", flat=True))
        self.assertNotIn(contest.pk, news_admin.get_queryset(request).values_list("pk", flat=True))
        self.assertIn(contest.pk, contest_admin.get_queryset(request).values_list("pk", flat=True))
        self.assertNotIn(news.pk, contest_admin.get_queryset(request).values_list("pk", flat=True))

        # Автоподстановка категории при сохранении
        new_news = NewsItem(title="Авто новость", slug="auto-news", content="Текст")
        news_admin.save_model(request, new_news, form=None, change=False)
        self.assertEqual(new_news.category.slug, "news")

        new_contest = Contest(title="Авто конкурс", slug="auto-contest", content="Текст")
        contest_admin.save_model(request, new_contest, form=None, change=False)
        self.assertEqual(new_contest.category.slug, "contests")

        new_event = Event(
            title="Авто событие",
            slug="auto-event",
            description="Описание",
            location="Ауд. 101",
            starts_at=self.now + timedelta(days=1),
        )
        event_admin = EventAdmin(Event, self.site)
        event_admin.save_model(request, new_event, form=None, change=False)
        self.assertEqual(new_event.category.slug, "events")

    def test_media_clean_validation(self):
        news = NewsItem.objects.create(
            title="Новость с медиа",
            slug="news-with-media",
            category=self.cat_news,
            content="Текст",
            status=PublishableModel.Status.PUBLISHED,
            published_at=self.now - timedelta(hours=1),
        )
        # Пустые image и video_url
        with self.assertRaises(ValidationError):
            NewsMedia(news_item=news).clean()

            # Запрещённые схемы ссылок (разрешены только http/https)
            expected_error = {
                "video_url": ["Ссылка на видео должна начинаться с http:// или https://."]
            }
            for bad_url in (
                "javascript:alert(1)",
                "JAVASCRIPT:alert(1)",
                " javascript:alert(1)",
                "ftp://example.com/video.mp4",
            ):
                with self.subTest(bad_url=bad_url):
                    with self.assertRaises(ValidationError) as ctx:
                        NewsMedia(news_item=news, video_url=bad_url).clean()
                    self.assertEqual(ctx.exception.message_dict, expected_error)

            # Валидная http-ссылка также проходит проверку
            NewsMedia(news_item=news, video_url="http://rutube.ru/video/123/").clean()

        # Валидная ссылка проходит проверку
        valid_media = NewsMedia(
            news_item=news,
            video_url="https://rutube.ru/video/123/",
            caption="Видеообзор",
            order=1,
        )
        valid_media.clean()
        valid_media.save()

        # Проверяем, что media отдаётся в detail API
        resp = self.client.get(f"/api/v1/events/articles/{news.slug}/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data["media"]), 1)
        self.assertEqual(resp.data["media"][0]["video_url"], "https://rutube.ru/video/123/")
        self.assertIsNone(resp.data["related_project"])

    def test_event_media_and_ics_endpoint(self):
        event = Event.objects.create(
            title="Открытая лекция",
            slug="open-lecture",
            category=self.cat_events,
            description="Описание лекции",
            location="Ауд. 204",
            starts_at=self.now + timedelta(days=2),
            status=PublishableModel.Status.PUBLISHED,
            published_at=self.now - timedelta(hours=1),
        )

        # Запрещённые схемы ссылок для EventMedia
        expected_error = {
            "video_url": ["Ссылка на видео должна начинаться с http:// или https://."]
        }
        for bad_url in (
            "javascript:alert(1)",
            "JAVASCRIPT:alert(1)",
            " javascript:alert(1)",
            "ftp://example.com/video.mp4",
        ):
            with self.subTest(bad_url=bad_url):
                with self.assertRaises(ValidationError) as ctx:
                    EventMedia(event=event, video_url=bad_url).clean()
                self.assertEqual(ctx.exception.message_dict, expected_error)

        EventMedia.objects.create(
            event=event,
            video_url="https://vk.com/video-1_2",
            caption="Тизер",
            order=1,
        )

        # Проверяем media в API мероприятий
        resp = self.client.get(f"/api/v1/events/events/{event.slug}/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data["media"]), 1)
        self.assertEqual(resp.data["media"][0]["video_url"], "https://vk.com/video-1_2")

        # Проверяем скачивание .ics
        ics_resp = self.client.get(f"/api/v1/events/events/{event.slug}/ics/")
        self.assertEqual(ics_resp.status_code, 200)
        self.assertIn("text/calendar", ics_resp["Content-Type"])
        body = ics_resp.content.decode("utf-8")
        self.assertIn("BEGIN:VCALENDAR", body)
        self.assertIn("SUMMARY:Открытая лекция", body)

    def test_related_project_visibility_and_delete(self):
        project_category, _ = ProjectCategory.objects.get_or_create(
            slug="test-web",
            defaults={"name": "Веб-разработка"},
        )
        published_project = StudentProject.objects.create(
            title="Опубликованный проект",
            slug="published-project",
            category=project_category,
            year=2026,
            short_description="Краткое описание",
            description="Полное описание",
            status=PublishableModel.Status.PUBLISHED,
            published_at=self.now - timedelta(hours=1),
        )
        draft_project = StudentProject.objects.create(
            title="Черновик проекта",
            slug="draft-project",
            category=project_category,
            year=2026,
            short_description="Краткое описание",
            description="Полное описание",
            status=PublishableModel.Status.DRAFT,
            published_at=None,
        )
        future_project = StudentProject.objects.create(
            title="Отложенный проект",
            slug="future-project",
            category=project_category,
            year=2026,
            short_description="Краткое описание",
            description="Полное описание",
            status=PublishableModel.Status.PUBLISHED,
            published_at=self.now + timedelta(days=5),
        )

        news_with_published = NewsItem.objects.create(
            title="Новость с опубликованным проектом",
            slug="news-with-published-project",
            category=self.cat_projects,
            content="Текст",
            related_project=published_project,
            status=PublishableModel.Status.PUBLISHED,
            published_at=self.now - timedelta(hours=1),
        )
        news_with_draft = NewsItem.objects.create(
            title="Новость с черновиком проекта",
            slug="news-with-draft-project",
            category=self.cat_projects,
            content="Текст",
            related_project=draft_project,
            status=PublishableModel.Status.PUBLISHED,
            published_at=self.now - timedelta(hours=1),
        )
        news_with_future = NewsItem.objects.create(
            title="Новость с отложенным проектом",
            slug="news-with-future-project",
            category=self.cat_projects,
            content="Текст",
            related_project=future_project,
            status=PublishableModel.Status.PUBLISHED,
            published_at=self.now - timedelta(hours=1),
        )
        news_without_project = NewsItem.objects.create(
            title="Новость без проекта",
            slug="news-without-project",
            category=self.cat_news,
            content="Текст",
            related_project=None,
            status=PublishableModel.Status.PUBLISHED,
            published_at=self.now - timedelta(hours=1),
        )

        expected_project = {
            "id": published_project.id,
            "title": published_project.title,
            "slug": published_project.slug,
        }

        # Проверка списка (list)
        list_resp = self.client.get("/api/v1/events/articles/")
        self.assertEqual(list_resp.status_code, 200)
        by_slug = {item["slug"]: item for item in list_resp.data["results"]}
        self.assertEqual(by_slug[news_with_published.slug]["related_project"], expected_project)
        self.assertIsNone(by_slug[news_with_draft.slug]["related_project"])
        self.assertIsNone(by_slug[news_with_future.slug]["related_project"])
        self.assertIsNone(by_slug[news_without_project.slug]["related_project"])

        # Проверка детальной страницы (detail)
        detail_pub = self.client.get(f"/api/v1/events/articles/{news_with_published.slug}/")
        self.assertEqual(detail_pub.status_code, 200)
        self.assertEqual(detail_pub.data["related_project"], expected_project)

        for item in (news_with_draft, news_with_future, news_without_project):
            detail_resp = self.client.get(f"/api/v1/events/articles/{item.slug}/")
            self.assertEqual(detail_resp.status_code, 200)
            self.assertIsNone(detail_resp.data["related_project"])

        # Удаление StudentProject: новость остаётся, related_project -> None
        published_project.delete()
        news_with_published.refresh_from_db()
        self.assertIsNone(news_with_published.related_project)

        list_after = self.client.get("/api/v1/events/articles/")
        self.assertEqual(list_after.status_code, 200)
        by_slug_after = {item["slug"]: item for item in list_after.data["results"]}
        self.assertIsNone(by_slug_after[news_with_published.slug]["related_project"])

        detail_after = self.client.get(f"/api/v1/events/articles/{news_with_published.slug}/")
        self.assertEqual(detail_after.status_code, 200)
        self.assertIsNone(detail_after.data["related_project"])
