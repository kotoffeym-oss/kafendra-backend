from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.department.serializers import TeacherShortSerializer

from .models import ProjectCategory, ProjectMember, StudentProject


class ProjectCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectCategory
        fields = ("id", "name", "slug")


class ProjectMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectMember
        fields = ("id", "full_name", "role", "study_group")


class StudentProjectListSerializer(serializers.ModelSerializer):
    category = ProjectCategorySerializer(read_only=True)
    supervisor = TeacherShortSerializer(read_only=True, allow_null=True)
    tech_stack = serializers.SerializerMethodField()

    class Meta:
        model = StudentProject
        fields = (
            "id",
            "title",
            "slug",
            "category",
            "year",
            "short_description",
            "tech_stack",
            "client",
            "cover",
            "repository_url",
            "demo_url",
            "supervisor",
            "is_featured",
            "published_at",
        )

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_tech_stack(self, obj: StudentProject) -> list[str]:
        return [item.strip() for item in obj.tech_stack.split(",") if item.strip()]


class StudentProjectDetailSerializer(StudentProjectListSerializer):
    members = ProjectMemberSerializer(many=True, read_only=True)

    class Meta(StudentProjectListSerializer.Meta):
        fields = (
            *StudentProjectListSerializer.Meta.fields,
            "description",
            "results",
            "members",
            "created_at",
            "updated_at",
        )
