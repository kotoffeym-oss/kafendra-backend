from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.core.models import FeedbackMessage, Partner
from apps.department.models import Teacher
from apps.education.models import EducationalProgram
from apps.events.models import Event, NewsItem
from apps.science.models import StudentProject


class HealthCheckSerializer(serializers.Serializer):
    status = serializers.CharField()
    database = serializers.CharField()


class PartnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Partner
        fields = ("id", "name", "description", "logo", "url", "order")


class DepartmentHeadSerializer(serializers.ModelSerializer):
    gender_display = serializers.CharField(source="get_gender_display", read_only=True)

    class Meta:
        model = Teacher
        fields = (
            "id",
            "full_name",
            "slug",
            "photo",
            "position",
            "academic_degree",
            "academic_title",
            "gender",
            "gender_display",
            "email",
        )


class SiteInfoSerializer(serializers.Serializer):
    name = serializers.CharField()
    short_name = serializers.CharField()
    hero_subtitle = serializers.CharField()
    about_text = serializers.CharField()
    address = serializers.CharField()
    phone = serializers.CharField()
    email = serializers.EmailField(allow_blank=True)
    secondary_email = serializers.EmailField(allow_blank=True)
    map_url = serializers.URLField(allow_blank=True)
    university_url = serializers.URLField(allow_blank=True)
    admission_phone = serializers.CharField()
    admission_email = serializers.EmailField(allow_blank=True)
    admission_url = serializers.URLField(allow_blank=True)
    tiobe_note = serializers.CharField()
    head = DepartmentHeadSerializer(allow_null=True)
    partners = PartnerSerializer(many=True)
    total_budget_places = serializers.IntegerField()


class HomeProgramSerializer(serializers.ModelSerializer):
    degree_display = serializers.CharField(source="get_degree_display", read_only=True)
    budget_places = serializers.SerializerMethodField()

    class Meta:
        model = EducationalProgram
        fields = (
            "id",
            "title",
            "slug",
            "code",
            "degree",
            "degree_display",
            "study_form",
            "duration",
            "budget_places",
        )

    @extend_schema_field(OpenApiTypes.INT)
    def get_budget_places(self, obj: EducationalProgram) -> int | None:
        return getattr(obj, "budget_places", None)


class HomeProjectSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = StudentProject
        fields = (
            "id",
            "title",
            "slug",
            "category_name",
            "year",
            "short_description",
            "cover",
            "is_featured",
        )


class HomeNewsSerializer(serializers.ModelSerializer):
    category_name = serializers.SerializerMethodField()

    class Meta:
        model = NewsItem
        fields = (
            "id",
            "title",
            "slug",
            "category_name",
            "cover",
            "excerpt",
            "published_at",
            "is_featured",
        )

    @extend_schema_field(OpenApiTypes.STR)
    def get_category_name(self, obj: NewsItem) -> str | None:
        return obj.category.name if obj.category else None


class HomeEventSerializer(serializers.ModelSerializer):
    category_name = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = (
            "id",
            "title",
            "slug",
            "category_name",
            "location",
            "starts_at",
            "ends_at",
            "registration_url",
            "cover",
        )

    @extend_schema_field(OpenApiTypes.STR)
    def get_category_name(self, obj: Event) -> str | None:
        return obj.category.name if obj.category else None


class SiteHomeSerializer(serializers.Serializer):
    info = SiteInfoSerializer()
    programs = HomeProgramSerializer(many=True)
    featured_projects = HomeProjectSerializer(many=True)
    latest_news = HomeNewsSerializer(many=True)
    upcoming_events = HomeEventSerializer(many=True)


class SearchProgramSerializer(serializers.ModelSerializer):
    degree_display = serializers.CharField(source="get_degree_display", read_only=True)

    class Meta:
        model = EducationalProgram
        fields = ("id", "title", "slug", "code", "degree", "degree_display")


class SearchTeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = (
            "id",
            "full_name",
            "slug",
            "position",
            "academic_degree",
            "academic_title",
            "photo",
        )


class SearchNewsSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsItem
        fields = ("id", "title", "slug", "excerpt", "published_at", "cover")


class SearchEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ("id", "title", "slug", "location", "starts_at", "cover")


class SearchProjectSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = StudentProject
        fields = ("id", "title", "slug", "category_name", "year", "short_description", "cover")


class SiteSearchSerializer(serializers.Serializer):
    query = serializers.CharField()
    programs = SearchProgramSerializer(many=True)
    teachers = SearchTeacherSerializer(many=True)
    news = SearchNewsSerializer(many=True)
    events = SearchEventSerializer(many=True)
    projects = SearchProjectSerializer(many=True)


class FeedbackMessageCreateSerializer(serializers.ModelSerializer):
    is_consent_given = serializers.BooleanField(required=True)
    message = serializers.CharField(max_length=5000, trim_whitespace=True)

    class Meta:
        model = FeedbackMessage
        fields = ("id", "name", "email", "topic", "message", "is_consent_given", "created_at")
        read_only_fields = ("id", "created_at")

    def validate_is_consent_given(self, value: bool) -> bool:
        if value is not True:
            raise serializers.ValidationError(
                "Необходимо подтвердить согласие на обработку персональных данных."
            )
        return value
