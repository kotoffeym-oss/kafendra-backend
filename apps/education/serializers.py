from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import (
    AdmissionResource,
    Competence,
    Discipline,
    EducationalProgram,
    ProgramProfession,
    StudentAnnouncement,
    StudentDocument,
    StudentResource,
)


class DisciplineSerializer(serializers.ModelSerializer):
    course = serializers.SerializerMethodField()

    class Meta:
        model = Discipline
        fields = ("id", "title", "semester", "course", "short_description")

    @extend_schema_field(serializers.IntegerField())
    def get_course(self, obj) -> int:
        return (obj.semester + 1) // 2


class CompetenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Competence
        fields = ("id", "code", "description")


class EducationalProgramListSerializer(serializers.ModelSerializer):
    degree_display = serializers.CharField(source="get_degree_display", read_only=True)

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
            "admission_year",
        )


class ProgramProfessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProgramProfession
        fields = ("id", "title", "description", "icon", "order")


class EducationalProgramDetailSerializer(EducationalProgramListSerializer):
    disciplines = DisciplineSerializer(many=True, read_only=True)
    competences = CompetenceSerializer(many=True, read_only=True)
    professions = ProgramProfessionSerializer(many=True, read_only=True)

    class Meta(EducationalProgramListSerializer.Meta):
        fields = EducationalProgramListSerializer.Meta.fields + (
            "description",
            "career_prospects",
            "disciplines",
            "competences",
            "professions",
            "created_at",
            "updated_at",
        )


class AdmissionResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdmissionResource
        fields = ("id", "title", "url", "description", "order")


class AdmissionResponseSerializer(serializers.Serializer):
    resources = AdmissionResourceSerializer(many=True)


class StudentDocumentSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source="get_category_display", read_only=True)

    class Meta:
        model = StudentDocument
        fields = (
            "id",
            "title",
            "category",
            "category_display",
            "file",
            "created_at",
            "updated_at",
            "order",
        )


class StudentAnnouncementSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentAnnouncement
        fields = (
            "id",
            "title",
            "content",
            "is_pinned",
            "created_at",
            "updated_at",
        )


class StudentResourceSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source="get_category_display", read_only=True)

    class Meta:
        model = StudentResource
        fields = (
            "id",
            "title",
            "description",
            "url",
            "category",
            "category_display",
            "created_at",
            "updated_at",
            "order",
        )
