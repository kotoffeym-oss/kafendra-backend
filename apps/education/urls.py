from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AdmissionView,
    EducationalProgramViewSet,
    StudentDocumentListView,
    StudentAnnouncementViewSet,
    StudentResourceListView,
)

router = DefaultRouter()
router.register("programs", EducationalProgramViewSet, basename="education-program")
router.register("announcements", StudentAnnouncementViewSet, basename="education-announcement")

urlpatterns = [
    path("admission/", AdmissionView.as_view(), name="education-admission"),
    path("documents/", StudentDocumentListView.as_view(), name="education-document-list"),
    path("resources/", StudentResourceListView.as_view(), name="education-resource-list"),
    path("", include(router.urls)),
]
