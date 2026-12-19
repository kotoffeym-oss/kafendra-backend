from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import filters, generics, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    AdmissionResource,
    AdmissionSection,
    EducationalProgram,
    StudentAnnouncement,
    StudentDocument,
    StudentResource,
)
from .serializers import (
    AdmissionResponseSerializer,
    EducationalProgramDetailSerializer,
    EducationalProgramListSerializer,
    StudentAnnouncementSerializer,
    StudentDocumentSerializer,
    StudentResourceSerializer,
)


@extend_schema_view(
    list=extend_schema(
        tags=["Образование"],
        summary="Список образовательных программ",
        description="Активные программы. Доступны фильтр degree, поиск и сортировка.",
    ),
    retrieve=extend_schema(
        tags=["Образование"],
        summary="Карточка образовательной программы",
        description="Возвращает программу вместе со списком её дисциплин и компетенций.",
    ),
)
class EducationalProgramViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = EducationalProgram.objects.filter(is_active=True)
    serializer_class = EducationalProgramListSerializer
    lookup_field = "slug"
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["degree"]
    search_fields = ["title", "code", "description"]
    ordering_fields = ["degree", "code", "title", "created_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.action == "retrieve":
            return qs.prefetch_related("disciplines", "competences")
        return qs

    def get_serializer_class(self):
        if self.action == "retrieve":
            return EducationalProgramDetailSerializer
        return EducationalProgramListSerializer


class AdmissionView(APIView):
    @extend_schema(
        tags=["Образование"],
        summary="Материалы для абитуриентов",
        description="Возвращает активные текстовые блоки (sections) и ссылки (resources).",
        responses=AdmissionResponseSerializer,
    )
    def get(self, request):
        sections = AdmissionSection.objects.filter(is_active=True)
        resources = AdmissionResource.objects.filter(is_active=True)
        serializer = AdmissionResponseSerializer(
            {"sections": sections, "resources": resources},
            context={"request": request},
        )
        return Response(serializer.data)


@extend_schema_view(
    get=extend_schema(
        tags=["Образование"],
        summary="Документы для студентов",
        description="Документы с фильтром по category, поиском по названию и сортировкой.",
    ),
)
class StudentDocumentListView(generics.ListAPIView):
    queryset = StudentDocument.objects.all()
    serializer_class = StudentDocumentSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["category"]
    search_fields = ["title"]
    ordering_fields = ["category", "title", "created_at"]


@extend_schema_view(
    list=extend_schema(
        tags=["Образование"],
        summary="Объявления для студентов",
        description="Активные объявления (по умолчанию сначала закреплённые, затем свежие).",
    ),
    retrieve=extend_schema(
        tags=["Образование"],
        summary="Детали объявления",
        description="Возвращает одно активное объявление по его id.",
    ),
)
class StudentAnnouncementViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StudentAnnouncement.objects.filter(is_active=True)
    serializer_class = StudentAnnouncementSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["is_pinned"]
    search_fields = ["title", "content"]
    ordering_fields = ["is_pinned", "created_at"]


@extend_schema_view(
    get=extend_schema(
        tags=["Образование"],
        summary="Учебные ресурсы для студентов",
        description="Полезные ссылки с фильтром по category, поиском и сортировкой.",
    ),
)
class StudentResourceListView(generics.ListAPIView):
    queryset = StudentResource.objects.all()
    serializer_class = StudentResourceSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["category"]
    search_fields = ["title", "description"]
    ordering_fields = ["category", "title", "created_at"]
