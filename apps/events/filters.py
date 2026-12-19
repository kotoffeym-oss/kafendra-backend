import django_filters
from django.utils import timezone

from .models import Event, NewsItem


class NewsItemFilter(django_filters.FilterSet):
    category__slug = django_filters.CharFilter(field_name="category__slug", lookup_expr="exact")

    class Meta:
        model = NewsItem
        fields = ("category__slug", "is_featured")


class EventFilter(django_filters.FilterSet):
    category__slug = django_filters.CharFilter(field_name="category__slug", lookup_expr="exact")
    date_from = django_filters.DateFilter(field_name="starts_at", lookup_expr="date__gte")
    date_to = django_filters.DateFilter(field_name="starts_at", lookup_expr="date__lte")
    upcoming = django_filters.BooleanFilter(method="filter_upcoming")

    class Meta:
        model = Event
        fields = ("category__slug", "date_from", "date_to", "upcoming")

    def filter_upcoming(self, queryset, name, value):
        if value:
            return queryset.filter(starts_at__gte=timezone.now())
        return queryset
