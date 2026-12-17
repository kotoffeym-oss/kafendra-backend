from rest_framework import serializers

from .models import Teacher


class TeacherShortSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = (
            "id",
            "full_name",
            "slug",
            "position",
            "academic_degree",
            "photo",
        )


class TeacherListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = (
            "id",
            "full_name",
            "slug",
            "photo",
            "position",
            "academic_degree",
            "interests",
            "order",
        )


class TeacherDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = (
            "id",
            "full_name",
            "slug",
            "photo",
            "position",
            "academic_degree",
            "email",
            "bio",
            "interests",
            "order",
            "created_at",
            "updated_at",
        )
