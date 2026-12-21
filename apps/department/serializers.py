from rest_framework import serializers

from apps.education.models import Discipline

from .models import Teacher


class TeacherDisciplineSerializer(serializers.ModelSerializer):
    program_title = serializers.CharField(source="program.title", read_only=True)
    program_slug = serializers.CharField(source="program.slug", read_only=True)

    class Meta:
        model = Discipline
        fields = (
            "id",
            "title",
            "semester",
            "program_title",
            "program_slug",
        )


class TeacherShortSerializer(serializers.ModelSerializer):
    gender_display = serializers.CharField(source="get_gender_display", read_only=True)

    class Meta:
        model = Teacher
        fields = (
            "id",
            "full_name",
            "slug",
            "position",
            "academic_degree",
            "academic_title",
            "gender",
            "gender_display",
            "photo",
        )


class TeacherListSerializer(serializers.ModelSerializer):
    gender_display = serializers.CharField(source="get_gender_display", read_only=True)
    disciplines = TeacherDisciplineSerializer(many=True, read_only=True)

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
            "interests",
            "is_head",
            "disciplines",
            "order",
        )


class TeacherDetailSerializer(serializers.ModelSerializer):
    gender_display = serializers.CharField(source="get_gender_display", read_only=True)
    disciplines = TeacherDisciplineSerializer(many=True, read_only=True)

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
            "bio",
            "interests",
            "is_head",
            "disciplines",
            "order",
            "created_at",
            "updated_at",
        )
