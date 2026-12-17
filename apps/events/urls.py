from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import EventViewSet, NewsCategoryViewSet, NewsItemViewSet

router = DefaultRouter()
router.register("categories", NewsCategoryViewSet, basename="category")
router.register("articles", NewsItemViewSet, basename="article")
router.register("events", EventViewSet, basename="event")

urlpatterns = [
    path("", include(router.urls)),
]
