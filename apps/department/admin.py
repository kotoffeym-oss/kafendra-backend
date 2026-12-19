from django.contrib import admin

from .models import Teacher


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ("full_name", "position", "academic_degree", "order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("full_name", "email", "interests")
    list_editable = ("order", "is_active")
    prepopulated_fields = {"slug": ("full_name",)}
    filter_horizontal = ("disciplines",)
    readonly_fields = ("created_at", "updated_at")
