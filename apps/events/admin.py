from django.contrib import admin
from django.utils import timezone

from .models import Event, NewsCategory, NewsItem


@admin.action(description="Опубликовать выбранные")
def make_published(modeladmin, request, queryset):
    queryset.update(status="published", published_at=timezone.now())


@admin.register(NewsCategory)
class NewsCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(NewsItem)
class NewsItemAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "status", "published_at", "is_featured", "is_demo")
    list_filter = ("status", "category", "is_featured", "is_demo")
    search_fields = ("title", "excerpt", "content")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("preview_token", "created_at", "updated_at")
    actions = [make_published]


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "starts_at", "status", "published_at", "is_demo")
    list_filter = ("status", "category", "is_demo")
    search_fields = ("title", "description", "location")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("preview_token", "created_at", "updated_at")
    actions = [make_published]
