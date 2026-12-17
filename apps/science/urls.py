from rest_framework.routers import DefaultRouter

from .views import ProjectCategoryViewSet, StudentProjectViewSet

router = DefaultRouter()
router.register("categories", ProjectCategoryViewSet, basename="project-category")
router.register("projects", StudentProjectViewSet, basename="student-project")

urlpatterns = router.urls
