import uuid

from django.db.models import Q
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import mixins, viewsets

from .models import ProjectCategory, StudentProject
from .serializers import (
    ProjectCategorySerializer,
    StudentProjectDetailSerializer,
    StudentProjectListSerializer,
)


@extend_schema_view(
    list=extend_schema(summary="Список категорий проектов", tags=["Проекты"]),
)
class ProjectCategoryViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = ProjectCategory.objects.all()
    serializer_class = ProjectCategorySerializer
    pagination_class = None
    filter_backends = ()


@extend_schema_view(
    list=extend_schema(summary="Список студенческих проектов", tags=["Проекты"]),
    retrieve=extend_schema(
        summary="Карточка студенческого проекта",
        tags=["Проекты"],
        parameters=[
            OpenApiParameter(
                name="preview_token",
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
                description=(
                    "Токен предпросмотра из админки для просмотра "
                    "черновика или отложенного проекта."
                ),
            )
        ],
    ),
)
class StudentProjectViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StudentProject.objects.all()
    lookup_field = "slug"
    filterset_fields = ("category__slug", "year", "supervisor", "is_featured")
    search_fields = ("title", "results")
    ordering_fields = ("year", "published_at", "title")
    ordering = ("-year", "-published_at", "title")

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return StudentProject.objects.none()

        published_filter = Q(
            status=StudentProject.Status.PUBLISHED,
            published_at__isnull=False,
            published_at__lte=timezone.now(),
        )
        queryset = StudentProject.objects.select_related("category", "supervisor")

        if self.action == "retrieve":
            queryset = queryset.prefetch_related("members")
            raw_token = self.request.query_params.get("preview_token")
            if raw_token:
                try:
                    token = uuid.UUID(raw_token)
                except ValueError:
                    return queryset.filter(published_filter)
                return queryset.filter(published_filter | Q(preview_token=token))

        return queryset.filter(published_filter)

    def get_serializer_class(self):
        if self.action == "retrieve":
            return StudentProjectDetailSerializer
        return StudentProjectListSerializer
