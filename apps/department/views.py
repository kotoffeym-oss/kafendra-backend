from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets

from .models import Teacher
from .serializers import TeacherDetailSerializer, TeacherListSerializer


@extend_schema_view(
    list=extend_schema(summary="Список преподавателей", tags=["Кафедра"]),
    retrieve=extend_schema(summary="Карточка преподавателя", tags=["Кафедра"]),
)
class TeacherViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Teacher.objects.filter(is_active=True)
    lookup_field = "slug"
    search_fields = ("full_name", "interests")
    ordering_fields = ("order", "full_name")
    ordering = ("order", "full_name")

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action == "retrieve":
            return queryset.prefetch_related("disciplines__program")
        return queryset

    def get_serializer_class(self):
        if self.action == "retrieve":
            return TeacherDetailSerializer
        return TeacherListSerializer
