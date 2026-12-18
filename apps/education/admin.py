from django.contrib import admin

from .models import Discipline, EducationalProgram


class DisciplineInline(admin.TabularInline):
    model = Discipline
    extra = 1
    fields = ("title", "semester", "short_description")


@admin.register(EducationalProgram)
class EducationalProgramAdmin(admin.ModelAdmin):
    list_display = ("title", "code", "degree", "study_form", "duration", "is_active")
    list_filter = ("degree", "is_active", "study_form")
    search_fields = ("title", "code", "description")
    list_editable = ("is_active",)
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at")
    inlines = (DisciplineInline,)


@admin.register(Discipline)
class DisciplineAdmin(admin.ModelAdmin):
    list_display = ("title", "program", "semester")
    list_filter = ("program", "semester")
    search_fields = ("title", "short_description", "program__title")
    list_select_related = ("program",)
    readonly_fields = ("created_at", "updated_at")
