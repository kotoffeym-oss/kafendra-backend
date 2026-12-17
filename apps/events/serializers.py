from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Event, NewsCategory, NewsItem


class NewsCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsCategory
        fields = ("id", "name", "slug")


class NewsItemShortSerializer(serializers.ModelSerializer):
    """Урезанный вид новости для блока «Читайте также»."""

    category = NewsCategorySerializer(read_only=True)

    class Meta:
        model = NewsItem
        fields = ("id", "title", "slug", "category", "excerpt", "published_at", "is_demo")


class NewsItemSerializer(serializers.ModelSerializer):
    category = NewsCategorySerializer(read_only=True)
    related = serializers.SerializerMethodField()

    class Meta:
        model = NewsItem
        fields = (
            "id",
            "title",
            "slug",
            "category",
            "cover",
            "excerpt",
            "content",
            "is_featured",
            "is_demo",
            "status",
            "published_at",
            "related",
        )

    @extend_schema_field(NewsItemShortSerializer(many=True))
    def get_related(self, obj):
        # Отдаём блок «Читайте также» только на детальной странице новости
        view = self.context.get("view")
        if view and view.action != "retrieve":
            return None

        qs = (
            NewsItem.objects.select_related("category")
            .filter(status="published", published_at__lte=timezone.now())
            .exclude(pk=obj.pk)[:2]
        )
        return NewsItemShortSerializer(qs, many=True).data


class EventSerializer(serializers.ModelSerializer):
    category = NewsCategorySerializer(read_only=True)

    class Meta:
        model = Event
        fields = (
            "id",
            "title",
            "slug",
            "category",
            "description",
            "location",
            "starts_at",
            "ends_at",
            "registration_url",
            "cover",
            "is_demo",
            "status",
            "published_at",
        )
