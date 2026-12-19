from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.core.models import PublishableModel

from .models import Event, NewsCategory, NewsItem


class NewsCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsCategory
        fields = ("id", "name", "slug")


class NewsItemShortSerializer(serializers.ModelSerializer):
    category = NewsCategorySerializer(read_only=True)

    class Meta:
        model = NewsItem
        fields = (
            "id",
            "title",
            "slug",
            "category",
            "excerpt",
            "cover",
            "published_at",
            "is_featured",
        )


class NewsItemListSerializer(NewsItemShortSerializer):
    class Meta(NewsItemShortSerializer.Meta):
        fields = (
            "id",
            "title",
            "slug",
            "category",
            "excerpt",
            "cover",
            "published_at",
            "is_featured",
        )


class NewsItemDetailSerializer(NewsItemShortSerializer):
    related = serializers.SerializerMethodField()

    class Meta(NewsItemShortSerializer.Meta):
        fields = (
            "id",
            "title",
            "slug",
            "category",
            "excerpt",
            "content",
            "cover",
            "published_at",
            "is_featured",
            "related",
        )

    @extend_schema_field(NewsItemShortSerializer(many=True))
    def get_related(self, obj):
        qs = (
            NewsItem.objects.filter(
                status=PublishableModel.Status.PUBLISHED,
                published_at__isnull=False,
                published_at__lte=timezone.now(),
            )
            .exclude(pk=obj.pk)
            .select_related("category")
            .order_by("-published_at")[:3]
        )
        return NewsItemShortSerializer(qs, many=True, context=self.context).data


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
            "cover",
            "starts_at",
            "ends_at",
            "location",
            "registration_url",
            "published_at",
        )
