import logging
from collections.abc import Iterable

from django.conf import settings
from django.core.mail import send_mail
from django.db import DatabaseError, connection
from django.db.models import Sum
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.models import DepartmentInfo, Partner, PublishableModel
from apps.core.serializers import (
    FeedbackMessageCreateSerializer,
    HealthCheckSerializer,
    SiteHomeSerializer,
    SiteInfoSerializer,
    SiteSearchSerializer,
)
from apps.department.models import Teacher
from apps.education.models import EducationalProgram
from apps.events.models import Event, NewsItem
from apps.science.models import StudentProject

logger = logging.getLogger(__name__)

SEARCH_LIMIT_PER_SECTION = 5


def _has_model_field(model: type, field_name: str) -> bool:
    return any(field.name == field_name for field in model._meta.get_fields())


def _published_queryset(queryset):
    now = timezone.now()
    return queryset.filter(
        status=PublishableModel.Status.PUBLISHED,
        published_at__isnull=False,
        published_at__lte=now,
    )


def _filter_cyrillic_icontains(
    items: Iterable,
    fields: tuple[str, ...],
    query: str,
    limit: int = SEARCH_LIMIT_PER_SECTION,
) -> list:
    needle = query.casefold()
    matched = []
    for item in items:
        if any(needle in (getattr(item, field, "") or "").casefold() for field in fields):
            matched.append(item)
            if len(matched) >= limit:
                break
    return matched


def _build_site_info_data() -> dict[str, object]:
    info = DepartmentInfo.objects.first() or DepartmentInfo()
    partners = list(Partner.objects.filter(is_active=True))

    active_teachers = Teacher.objects.filter(is_active=True)
    head = None
    if _has_model_field(Teacher, "is_head"):
        head = active_teachers.filter(is_head=True).order_by("order", "full_name").first()
    if head is None:
        head = active_teachers.order_by("order", "full_name").first()

    total_budget_places = 0
    if _has_model_field(EducationalProgram, "budget_places"):
        aggregated = EducationalProgram.objects.filter(is_active=True).aggregate(
            total=Sum("budget_places")
        )
        total_budget_places = aggregated["total"] or 0

    return {
        "name": info.name,
        "short_name": info.short_name,
        "hero_subtitle": info.hero_subtitle,
        "about_text": info.about_text,
        "address": info.address,
        "phone": info.phone,
        "email": info.email,
        "secondary_email": info.secondary_email,
        "map_url": info.map_url,
        "university_url": info.university_url,
        "admission_phone": info.admission_phone,
        "admission_email": info.admission_email,
        "admission_url": info.admission_url,
        "tiobe_note": info.tiobe_note,
        "head": head,
        "partners": partners,
        "total_budget_places": total_budget_places,
    }


def _get_feedback_recipients() -> list[str]:
    info = DepartmentInfo.objects.first()
    if info and info.feedback_email:
        return [info.feedback_email.strip()]

    raw = getattr(settings, "FEEDBACK_RECIPIENT_EMAIL", "") or ""
    recipients = [addr.strip() for addr in raw.split(",") if addr.strip()]
    if recipients:
        return recipients

    if info and info.email:
        return [info.email.strip()]
    return []


class HealthCheckView(APIView):
    """Проверка доступности сервиса и базы данных."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Проверка работоспособности сервиса",
        tags=["system"],
        responses={
            200: OpenApiResponse(
                response=HealthCheckSerializer,
                description="Сервис и база данных работают штатно",
            ),
            503: OpenApiResponse(
                response=HealthCheckSerializer,
                description="Ошибка подключения к базе данных",
            ),
        },
    )
    def get(self, request: Request) -> Response:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except DatabaseError:
            return Response(
                {"status": "error", "database": "error"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(
            {"status": "ok", "database": "ok"},
            status=status.HTTP_200_OK,
        )


class SiteInfoView(APIView):
    """Общая информация о кафедре, контакты, партнёры и руководитель."""

    permission_classes = [AllowAny]

    @extend_schema(
        summary="Информация о кафедре и контакты",
        tags=["site"],
        responses={200: SiteInfoSerializer},
    )
    def get(self, request: Request) -> Response:
        serializer = SiteInfoSerializer(
            _build_site_info_data(),
            context={"request": request},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class SiteHomeView(APIView):
    """Сводные данные для главной страницы сайта кафедры."""

    permission_classes = [AllowAny]

    @extend_schema(
        summary="Данные для главной страницы",
        tags=["site"],
        responses={200: SiteHomeSerializer},
    )
    def get(self, request: Request) -> Response:
        now = timezone.now()
        programs = EducationalProgram.objects.filter(is_active=True)
        featured_projects = (
            _published_queryset(StudentProject.objects.select_related("category"))
            .filter(is_featured=True)
            .order_by("-year", "-published_at", "title")[:6]
        )
        latest_news = _published_queryset(NewsItem.objects.select_related("category")).order_by(
            "-published_at", "-created_at"
        )[:3]
        upcoming_events = (
            _published_queryset(Event.objects.select_related("category"))
            .filter(starts_at__gte=now)
            .order_by("starts_at")[:3]
        )

        payload = {
            "info": _build_site_info_data(),
            "programs": programs,
            "featured_projects": featured_projects,
            "latest_news": latest_news,
            "upcoming_events": upcoming_events,
        }
        serializer = SiteHomeSerializer(payload, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class SiteSearchView(APIView):
    """Сквозной поиск по основным разделам сайта (до 5 результатов на раздел)."""

    permission_classes = [AllowAny]

    @extend_schema(
        summary="Сквозной поиск по сайту",
        tags=["site"],
        parameters=[
            OpenApiParameter(
                name="q",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                description="Поисковый запрос",
            ),
        ],
        responses={200: SiteSearchSerializer},
    )
    def get(self, request: Request) -> Response:
        query = request.query_params.get("q", "").strip()[:100]
        if not query:
            payload = {
                "query": "",
                "programs": [],
                "teachers": [],
                "news": [],
                "events": [],
                "projects": [],
            }
            serializer = SiteSearchSerializer(payload, context={"request": request})
            return Response(serializer.data, status=status.HTTP_200_OK)

        programs = _filter_cyrillic_icontains(
            EducationalProgram.objects.filter(is_active=True),
            ("title", "code", "description"),
            query,
        )
        teachers = _filter_cyrillic_icontains(
            Teacher.objects.filter(is_active=True),
            ("full_name", "position", "academic_degree", "academic_title", "interests"),
            query,
        )
        news = _filter_cyrillic_icontains(
            _published_queryset(NewsItem.objects.all()),
            ("title", "excerpt", "content"),
            query,
        )
        events = _filter_cyrillic_icontains(
            _published_queryset(Event.objects.all()),
            ("title", "description", "location"),
            query,
        )
        projects = _filter_cyrillic_icontains(
            _published_queryset(StudentProject.objects.select_related("category")),
            ("title", "short_description", "description"),
            query,
        )

        payload = {
            "query": query,
            "programs": programs,
            "teachers": teachers,
            "news": news,
            "events": events,
            "projects": projects,
        }
        serializer = SiteSearchSerializer(payload, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class FeedbackMessageCreateView(APIView):
    """Отправка обращения через форму обратной связи."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "feedback"

    @extend_schema(
        summary="Отправить обращение обратной связи",
        tags=["site"],
        request=FeedbackMessageCreateSerializer,
        responses={201: FeedbackMessageCreateSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = FeedbackMessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        feedback = serializer.save()

        recipients = _get_feedback_recipients()
        if recipients:
            subject = f"[Сайт кафедры ИСЭ] Новое обращение: {feedback.get_topic_display()}"
            body = (
                f"Имя: {feedback.name}\n"
                f"Email: {feedback.email}\n"
                f"Тема: {feedback.get_topic_display()}\n\n"
                f"Сообщение:\n{feedback.message}\n"
            )
            try:
                send_mail(
                    subject=subject,
                    message=body,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=recipients,
                    fail_silently=False,
                )
            except Exception:
                logger.exception(
                    "Не удалось отправить email-уведомление по обращению #%s",
                    feedback.pk,
                )

        return Response(
            FeedbackMessageCreateSerializer(feedback).data,
            status=status.HTTP_201_CREATED,
        )
