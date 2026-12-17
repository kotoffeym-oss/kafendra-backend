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
    supervisor = TeacherShortSerializer(read_only=True)

    class Meta:
        model = StudentProject
        fields = (
            "id",
            "title",
            "slug",
            "category",
            "year",
            "short_description",
            "cover",
            "repository_url",
            "demo_url",
            "supervisor",
            "is_featured",
            "published_at",
        )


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
