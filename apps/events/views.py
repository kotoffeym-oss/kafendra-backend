# Create your views here.
from django.utils import timezone
from rest_framework import filters, viewsets

from .models import Event, NewsCategory, NewsItem
from .serializers import (
    EventSerializer,
    NewsCategorySerializer,
    NewsItemSerializer,
)


class NewsCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = NewsCategory.objects.all()
    serializer_class = NewsCategorySerializer
    lookup_field = "slug"


class PreviewMixin:
    """Общая логика: отложенная публикация + предпросмотр по preview_token."""

    def get_queryset(self):
        qs = super().get_queryset()

        # Если открыта детальная страница и есть preview_token — ищем среди всех записей
        if self.action == "retrieve":
            token = self.request.query_params.get("preview_token")
            if token:
                return qs.filter(preview_token=token)

        # Во всех остальных случаях отдаем только опубликованные и не отложенные в будущее
        return qs.filter(status="published", published_at__lte=timezone.now())


class NewsItemViewSet(PreviewMixin, viewsets.ReadOnlyModelViewSet):
    queryset = NewsItem.objects.select_related("category").all()
    serializer_class = NewsItemSerializer
    lookup_field = "slug"
    filter_backends = [filters.SearchFilter]
    search_fields = ["title", "excerpt", "content"]

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params

        category_slug = params.get("category__slug")
        if category_slug:
            qs = qs.filter(category__slug=category_slug)

        if params.get("is_featured") == "true":
            qs = qs.filter(is_featured=True)

        return qs


class EventViewSet(PreviewMixin, viewsets.ReadOnlyModelViewSet):
    queryset = Event.objects.select_related("category").all()
    serializer_class = EventSerializer
    lookup_field = "slug"
    filter_backends = [filters.SearchFilter]
    search_fields = ["title", "description", "location"]

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params

        category_slug = params.get("category__slug")
        if category_slug:
            qs = qs.filter(category__slug=category_slug)

        date_from = params.get("date_from")
        if date_from:
            qs = qs.filter(starts_at__date__gte=date_from)

        date_to = params.get("date_to")
        if date_to:
            qs = qs.filter(starts_at__date__lte=date_to)

        if params.get("upcoming") == "true":
            qs = qs.filter(starts_at__gte=timezone.now())

        return qs
