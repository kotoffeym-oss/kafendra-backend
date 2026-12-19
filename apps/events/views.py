import uuid

from django.db.models import Q
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import mixins, viewsets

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
    queryset = NewsItem.objects.select_related("category").all()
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
    queryset = Event.objects.select_related("category").all()
    serializer_class = EventSerializer
    lookup_field = "slug"
    filterset_class = EventFilter
    search_fields = ("title", "description", "location")
    ordering_fields = ("starts_at", "published_at", "title")
    ordering = ("starts_at",)
