from django import forms
from django.contrib import admin
from django.db import models

from .models import (
    AdmissionResource,
    Competence,
    Discipline,
    EducationalProgram,
    ProgramProfession,
    StudentAnnouncement,
    StudentDocument,
    StudentResource,
)


class DisciplineInline(admin.TabularInline):
    model = Discipline
    extra = 1
    fields = ("title", "semester", "short_description")


class CompetenceInline(admin.TabularInline):
    model = Competence
    extra = 1
    fields = ("code", "description")


class ProgramProfessionInline(admin.TabularInline):
    model = ProgramProfession
    extra = 0
    fields = ("title", "icon", "description", "order")
    formfield_overrides = {
        models.TextField: {"widget": forms.Textarea(attrs={"rows": 2, "cols": 45})}
    }


@admin.register(EducationalProgram)
class EducationalProgramAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "code",
        "degree",
        "study_form",
        "duration",
        "is_active",
        "budget_places",
        "admission_year",
    )
    list_filter = ("degree", "is_active", "study_form")
    search_fields = ("title", "code", "description")
    list_editable = ("is_active",)
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (
            "Основная информация",
            {
                "fields": ("title", "slug", "code", "degree", "is_active"),
            },
        ),
        (
            "Описание и обучение",
            {
                "fields": (
                    "description",
                    "study_form",
                    "duration",
                    "budget_places",
                    "admission_year",
                ),
            },
        ),
        (
            "Служебные данные",
            {
                "fields": ("created_at", "updated_at"),
            },
        ),
    )
    inlines = (DisciplineInline, CompetenceInline, ProgramProfessionInline)


@admin.register(Discipline)
class DisciplineAdmin(admin.ModelAdmin):
    list_display = ("title", "program", "semester")
    list_filter = ("program", "semester")
    search_fields = ("title", "short_description", "program__title")
    list_select_related = ("program",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(Competence)
class CompetenceAdmin(admin.ModelAdmin):
    list_display = ("code", "program", "description")
    list_filter = ("program",)
    search_fields = ("code", "description", "program__title")
    list_select_related = ("program",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(AdmissionResource)
class AdmissionResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "url", "order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title", "description", "url")
    list_editable = ("order", "is_active")
    readonly_fields = ("created_at", "updated_at")


@admin.register(StudentDocument)
class StudentDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "file", "order", "updated_at")
    list_editable = ("order",)
    list_filter = ("category",)
    search_fields = ("title",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(StudentAnnouncement)
class StudentAnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "is_pinned", "is_active", "created_at", "updated_at")
    list_filter = ("is_pinned", "is_active")
    search_fields = ("title", "content")
    list_editable = ("is_pinned", "is_active")
    readonly_fields = ("created_at", "updated_at")


@admin.register(StudentResource)
class StudentResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "url", "order", "updated_at")
    list_filter = ("category",)
    search_fields = ("title", "description", "url")
    list_editable = ("order",)
    readonly_fields = ("created_at", "updated_at")
