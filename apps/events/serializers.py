from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.core.models import PublishableModel
from apps.science.models import StudentProject

from .models import Event, EventMedia, NewsCategory, NewsItem, NewsMedia


class NewsCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsCategory
        fields = ("id", "name", "slug")


class RelatedProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentProject
        fields = ("id", "title", "slug")


class NewsMediaSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsMedia
        fields = ("id", "image", "video_url", "caption", "order")


class EventMediaSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventMedia
        fields = ("id", "image", "video_url", "caption", "order")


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
    related_project = serializers.SerializerMethodField()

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
            "related_project",
        )

    @extend_schema_field(RelatedProjectSerializer(allow_null=True))
    def get_related_project(self, obj):
        if obj.related_project is not None and obj.related_project.is_published:
            return RelatedProjectSerializer(obj.related_project).data
        return None


class NewsItemDetailSerializer(NewsItemShortSerializer):
    related_project = serializers.SerializerMethodField()
    media = NewsMediaSerializer(many=True, read_only=True)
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
            "related_project",
            "media",
            "related",
        )

    @extend_schema_field(RelatedProjectSerializer(allow_null=True))
    def get_related_project(self, obj):
        if obj.related_project is not None and obj.related_project.is_published:
            return RelatedProjectSerializer(obj.related_project).data
        return None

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
    media = EventMediaSerializer(many=True, read_only=True)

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
            "media",
        )
