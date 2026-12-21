import uuid
from datetime import UTC, timedelta

from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import mixins, viewsets
from rest_framework.decorators import action

from apps.core.models import PublishableModel

from .filters import EventFilter, NewsItemFilter
from .models import Event, NewsCategory, NewsItem
from .serializers import (
    EventSerializer,
    NewsCategorySerializer,
    NewsItemDetailSerializer,
    NewsItemListSerializer,
)

PREVIEW_TOKEN_PARAM = OpenApiParameter(
    name="preview_token",
    type=str,
    location=OpenApiParameter.QUERY,
    required=False,
    description="UUID-токен предпросмотра для черновиков и отложенных публикаций.",
)


def _format_ics_dt(dt) -> str:
    return dt.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def _escape_ics_text(value: str) -> str:
    return (
        (value or "")
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


class PreviewMixin:
    def get_queryset(self):
        qs = super().get_queryset()
        if getattr(self, "swagger_fake_view", False):
            return qs.none()

        published_filter = Q(
            status=PublishableModel.Status.PUBLISHED,
            published_at__isnull=False,
            published_at__lte=timezone.now(),
        )

        if self.action == "retrieve":
            raw_token = self.request.query_params.get("preview_token")
            if raw_token:
                try:
                    token = uuid.UUID(raw_token)
                except ValueError:
                    return qs.filter(published_filter)
                return qs.filter(published_filter | Q(preview_token=token))

        return qs.filter(published_filter)


@extend_schema_view(
    list=extend_schema(
        summary="Список категорий новостей и мероприятий",
        tags=["Новости и мероприятия"],
    ),
)
class NewsCategoryViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = NewsCategory.objects.all()
    serializer_class = NewsCategorySerializer
    pagination_class = None
    filter_backends = ()


@extend_schema_view(
    list=extend_schema(
        summary="Список новостей",
        tags=["Новости и мероприятия"],
    ),
    retrieve=extend_schema(
        summary="Детальная страница новости",
        tags=["Новости и мероприятия"],
        parameters=[PREVIEW_TOKEN_PARAM],
    ),
)
class NewsItemViewSet(PreviewMixin, viewsets.ReadOnlyModelViewSet):
    queryset = (
        NewsItem.objects.select_related("category", "related_project")
        .prefetch_related("media")
        .all()
    )
    lookup_field = "slug"
    filterset_class = NewsItemFilter
    search_fields = ("title", "excerpt", "content")
    ordering_fields = ("published_at", "created_at", "title")
    ordering = ("-published_at",)

    def get_serializer_class(self):
        if self.action == "list":
            return NewsItemListSerializer
        return NewsItemDetailSerializer


@extend_schema_view(
    list=extend_schema(
        summary="Список мероприятий",
        tags=["Новости и мероприятия"],
    ),
    retrieve=extend_schema(
        summary="Детальная страница мероприятия",
        tags=["Новости и мероприятия"],
        parameters=[PREVIEW_TOKEN_PARAM],
    ),
)
class EventViewSet(PreviewMixin, viewsets.ReadOnlyModelViewSet):
    queryset = Event.objects.select_related("category").prefetch_related("media").all()
    serializer_class = EventSerializer
    lookup_field = "slug"
    filterset_class = EventFilter
    search_fields = ("title", "description", "location")
    ordering_fields = ("starts_at", "published_at", "title")
    ordering = ("starts_at",)

    @extend_schema(
        summary="Скачать мероприятие в формате iCalendar (.ics)",
        tags=["Новости и мероприятия"],
        responses={200: bytes},
    )
    @action(detail=True, methods=["get"], url_path="ics")
    def ics(self, request, slug=None):
        event = self.get_object()
        dt_start = _format_ics_dt(event.starts_at)
        dt_end = _format_ics_dt(event.ends_at or (event.starts_at + timedelta(hours=1)))
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//Kafendra//Events//RU",
            "BEGIN:VEVENT",
            f"UID:event-{event.pk}@kafendra",
            f"DTSTAMP:{_format_ics_dt(timezone.now())}",
            f"DTSTART:{dt_start}",
            f"DTEND:{dt_end}",
            f"SUMMARY:{_escape_ics_text(event.title)}",
            f"DESCRIPTION:{_escape_ics_text(event.description)}",
            f"LOCATION:{_escape_ics_text(event.location)}",
            "END:VEVENT",
            "END:VCALENDAR",
        ]
        response = HttpResponse(
            "\r\n".join(lines) + "\r\n",
            content_type="text/calendar; charset=utf-8",
        )
        response["Content-Disposition"] = f'attachment; filename="{event.slug}.ics"'
        return response
