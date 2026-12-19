from django.urls import path

from apps.core.views import (
    FeedbackMessageCreateView,
    SiteHomeView,
    SiteInfoView,
    SiteSearchView,
)

urlpatterns = [
    path("info/", SiteInfoView.as_view(), name="site-info"),
    path("home/", SiteHomeView.as_view(), name="site-home"),
    path("search/", SiteSearchView.as_view(), name="site-search"),
    path("feedback/", FeedbackMessageCreateView.as_view(), name="site-feedback"),
]
