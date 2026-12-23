import io
import os
import tempfile
import zipfile

from django.contrib import admin
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import (
    MAX_DOCUMENT_SIZE_BYTES,
    OLE2_SIGNATURE,
    AdmissionResource,
    Competence,
    Discipline,
    EducationalProgram,
    ProgramProfession,
    StudentAnnouncement,
    StudentDocument,
    StudentResource,
)
from .seed import MINIMAL_PDF_BYTES, seed_education
from .serializers import DisciplineSerializer


def _make_ooxml_bytes(required_member: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr(required_member, "<root/>")
    return buffer.getvalue()


class EducationApiTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.bachelor = EducationalProgram.objects.create(
            title="Прикладная информатика",
            slug="prikladnaya-informatika",
            code="09.03.03",
            degree=EducationalProgram.Degree.BACHELOR,
            description="Разработка информационных систем",
            career_prospects="Backend- и frontend-разработчик",
            study_form="Очная",
            duration="4 года",
            budget_places=30,
            admission_year=2025,
            is_active=True,
        )
        self.master = EducationalProgram.objects.create(
            title="Магистр ПИ",
            slug="magistr-pi",
            code="09.04.03",
            degree=EducationalProgram.Degree.MASTER,
            study_form="Очная",
            duration="2 года",
            is_active=True,
        )
        self.inactive_program = EducationalProgram.objects.create(
            title="Архивная программа",
            slug="archive-program",
            code="09.03.99",
            degree=EducationalProgram.Degree.BACHELOR,
            study_form="Очная",
            duration="4 года",
            is_active=False,
        )
        Discipline.objects.create(
            program=self.bachelor,
            title="Базы данных",
            semester=4,
            short_description="Проектирование и SQL",
        )
        Competence.objects.create(
            program=self.bachelor,
            code="ОПК-1",
            description="Применение естественнонаучных и математических знаний",
        )

    def test_programs_list_filters_and_hides_inactive(self) -> None:
        response = self.client.get("/api/v1/education/programs/")
        self.assertEqual(response.status_code, 200)
        results = response.data["results"]
        slugs = [item["slug"] for item in results]
        self.assertEqual(slugs, [self.bachelor.slug, self.master.slug])

        bachelor_item = results[0]
        self.assertEqual(bachelor_item["budget_places"], 30)
        self.assertEqual(bachelor_item["admission_year"], 2025)
        master_item = results[1]
        self.assertIsNone(master_item["budget_places"])
        self.assertIsNone(master_item["admission_year"])

        filtered = self.client.get("/api/v1/education/programs/?degree=master")
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(filtered.data["count"], 1)
        self.assertEqual(filtered.data["results"][0]["slug"], self.master.slug)

        searched = self.client.get("/api/v1/education/programs/?search=информационных")
        self.assertEqual(searched.status_code, 200)
        self.assertEqual(searched.data["count"], 1)
        self.assertEqual(searched.data["results"][0]["slug"], self.bachelor.slug)

    def test_programs_ordering(self) -> None:
        desc = self.client.get("/api/v1/education/programs/?ordering=-code")
        self.assertEqual(desc.status_code, 200)
        self.assertEqual(
            [item["slug"] for item in desc.data["results"]],
            [self.master.slug, self.bachelor.slug],
        )

        asc = self.client.get("/api/v1/education/programs/?ordering=code")
        self.assertEqual(asc.status_code, 200)
        self.assertEqual(
            [item["slug"] for item in asc.data["results"]],
            [self.bachelor.slug, self.master.slug],
        )

    def test_program_detail_includes_nested_data_and_course(self) -> None:
        response = self.client.get(f"/api/v1/education/programs/{self.bachelor.slug}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["degree_display"], "Бакалавриат")
        self.assertEqual(response.data["budget_places"], 30)
        self.assertEqual(response.data["admission_year"], 2025)
        self.assertEqual(len(response.data["disciplines"]), 1)
        self.assertEqual(response.data["disciplines"][0]["title"], "Базы данных")
        self.assertEqual(response.data["disciplines"][0]["course"], 2)
        self.assertEqual(len(response.data["competences"]), 1)
        self.assertEqual(response.data["competences"][0]["code"], "ОПК-1")

        inactive_response = self.client.get(
            f"/api/v1/education/programs/{self.inactive_program.slug}/"
        )
        self.assertEqual(inactive_response.status_code, 404)

    def test_program_professions_ordering_and_empty_icon(self) -> None:
        second = ProgramProfession.objects.create(
            program=self.bachelor,
            title="Аналитик данных",
            description="Описание 2",
            icon="",
            order=2,
        )
        first = ProgramProfession.objects.create(
            program=self.bachelor,
            title="Разработчик ПО",
            description="Описание 1",
            icon=ProgramProfession.Icon.CODE,
            order=1,
        )

        response = self.client.get(f"/api/v1/education/programs/{self.bachelor.slug}/")
        self.assertEqual(response.status_code, 200)
        professions = response.data["professions"]
        self.assertEqual([item["id"] for item in professions], [first.id, second.id])
        self.assertEqual(professions[0]["icon"], "code")
        self.assertEqual(professions[1]["icon"], "")

    def test_program_admin_hides_career_prospects(self) -> None:
        model_admin = admin.site._registry[EducationalProgram]
        admin_fields: list[str] = []
        for _, options in model_admin.fieldsets or ():
            for field in options.get("fields", ()):
                if isinstance(field, (list, tuple)):
                    admin_fields.extend(field)
                else:
                    admin_fields.append(field)
        self.assertNotIn("career_prospects", admin_fields)

    def test_discipline_course_calculation(self) -> None:
        expected = {1: 1, 2: 1, 3: 2, 4: 2, 5: 3, 6: 3, 7: 4, 8: 4}
        for semester, course in expected.items():
            discipline = Discipline(
                program=self.bachelor,
                title=f"Дисциплина {semester}",
                semester=semester,
            )
            data = DisciplineSerializer(discipline).data
            self.assertEqual(data["course"], course)

    def test_programs_endpoint_is_read_only(self) -> None:
        response = self.client.post("/api/v1/education/programs/", {"title": "Test"})
        self.assertIn(response.status_code, (401, 403))

    def test_admission_returns_active_resources_ordered(self) -> None:
        AdmissionResource.objects.create(
            title="Вторая ссылка", url="https://example.com/second", order=2
        )
        AdmissionResource.objects.create(
            title="Первая ссылка", url="https://example.com/first", order=1
        )
        AdmissionResource.objects.create(
            title="Скрытая ссылка",
            url="https://example.com/hidden",
            order=0,
            is_active=False,
        )

        response = self.client.get("/api/v1/education/admission/")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("sections", response.data)
        resource_titles = [item["title"] for item in response.data["resources"]]
        self.assertEqual(resource_titles, ["Первая ссылка", "Вторая ссылка"])

    def test_documents_api_and_file_validation(self) -> None:
        with tempfile.TemporaryDirectory() as media_dir:
            with override_settings(MEDIA_ROOT=media_dir):
                valid_file = SimpleUploadedFile(
                    "schedule.pdf",
                    MINIMAL_PDF_BYTES,
                    content_type="application/pdf",
                )
                doc = StudentDocument(
                    title="Расписание 1 курс",
                    category=StudentDocument.Category.SCHEDULE,
                    file=valid_file,
                )
                doc.full_clean()
                doc.save()

                response = self.client.get("/api/v1/education/documents/?category=schedule")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.data["count"], 1)
                self.assertEqual(response.data["results"][0]["category_display"], "Расписание")
                self.assertTrue(response.data["results"][0]["file"].endswith(".pdf"))

                bad_ext_doc = StudentDocument(
                    title="Запрещённый файл",
                    category=StudentDocument.Category.OTHER,
                    file=SimpleUploadedFile("notes.txt", b"text", content_type="text/plain"),
                )
                with self.assertRaises(ValidationError):
                    bad_ext_doc.full_clean()

                oversized_doc = StudentDocument(
                    title="Слишком большой файл",
                    category=StudentDocument.Category.OTHER,
                    file=SimpleUploadedFile(
                        "big.pdf",
                        MINIMAL_PDF_BYTES + b"0" * MAX_DOCUMENT_SIZE_BYTES,
                        content_type="application/pdf",
                    ),
                )
                with self.assertRaises(ValidationError):
                    oversized_doc.full_clean()

    def test_document_rejects_spoofed_and_accepts_valid_formats(self) -> None:
        docx_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        xlsx_mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        pptx_mime = "application/vnd.openxmlformats-officedocument.presentationml.presentation"

        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as archive:
            archive.writestr("notes.txt", "not an office file")
        plain_zip_bytes = zip_buffer.getvalue()

        invalid_files = [
            SimpleUploadedFile(
                "evil.pdf",
                b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>",
                content_type="application/pdf",
            ),
            SimpleUploadedFile(
                "script.pdf",
                b"<script>alert(1)</script>",
                content_type="application/pdf",
            ),
            SimpleUploadedFile(
                "truncated.pdf",
                b"%PDF-1.4 no eof marker",
                content_type="application/pdf",
            ),
            SimpleUploadedFile(
                "svg_mime.pdf",
                MINIMAL_PDF_BYTES,
                content_type="image/svg+xml",
            ),
            SimpleUploadedFile(
                "html_mime.pdf",
                MINIMAL_PDF_BYTES,
                content_type="text/html",
            ),
            SimpleUploadedFile("empty.pdf", b"", content_type="application/pdf"),
            SimpleUploadedFile(
                "fake.doc",
                b"#!/bin/sh\necho pwned\n",
                content_type="application/msword",
            ),
            SimpleUploadedFile(
                "fake.xls",
                b"<html>not excel</html>",
                content_type="application/vnd.ms-excel",
            ),
            SimpleUploadedFile(
                "fake.docx",
                b"<script>alert(1)</script>",
                content_type=docx_mime,
            ),
            SimpleUploadedFile(
                "plain_zip.docx",
                plain_zip_bytes,
                content_type=docx_mime,
            ),
            SimpleUploadedFile(
                "wrong_ooxml.docx",
                _make_ooxml_bytes("xl/workbook.xml"),
                content_type=docx_mime,
            ),
        ]
        for uploaded in invalid_files:
            with self.subTest(filename=uploaded.name):
                doc = StudentDocument(
                    title="Поддельный файл",
                    category=StudentDocument.Category.OTHER,
                    file=uploaded,
                )
                with self.assertRaises(ValidationError):
                    doc.full_clean()

        valid_files = [
            SimpleUploadedFile("UPPER.PDF", MINIMAL_PDF_BYTES, content_type="application/pdf"),
            SimpleUploadedFile(
                "valid.doc",
                OLE2_SIGNATURE + b"\x00" * 16,
                content_type="application/msword",
            ),
            SimpleUploadedFile(
                "valid.docx",
                _make_ooxml_bytes("word/document.xml"),
                content_type=docx_mime,
            ),
            SimpleUploadedFile(
                "valid.xlsx",
                _make_ooxml_bytes("xl/workbook.xml"),
                content_type=xlsx_mime,
            ),
            SimpleUploadedFile(
                "valid.pptx",
                _make_ooxml_bytes("ppt/presentation.xml"),
                content_type=pptx_mime,
            ),
        ]
        for uploaded in valid_files:
            with self.subTest(filename=uploaded.name):
                doc = StudentDocument(
                    title="Валидный файл",
                    category=StudentDocument.Category.OTHER,
                    file=uploaded,
                )
                doc.full_clean()

    def test_document_replace_and_delete_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as media_dir:
            with override_settings(MEDIA_ROOT=media_dir):
                doc = StudentDocument(
                    title="Расписание v1",
                    category=StudentDocument.Category.SCHEDULE,
                    file=SimpleUploadedFile(
                        "schedule_v1.pdf",
                        MINIMAL_PDF_BYTES,
                        content_type="application/pdf",
                    ),
                )
                doc.full_clean()
                doc.save()
                first_path = doc.file.path
                self.assertTrue(os.path.exists(first_path))

                # Правка заголовка без замены файла не должна удалять документ.
                doc.title = "Расписание v1 (ред.)"
                with self.captureOnCommitCallbacks(execute=True):
                    doc.save()
                self.assertTrue(os.path.exists(first_path))

                # Замена на файл с другим именем удаляет старый файл с диска.
                doc.file = SimpleUploadedFile(
                    "schedule_v2.pdf",
                    MINIMAL_PDF_BYTES,
                    content_type="application/pdf",
                )
                doc.full_clean()
                with self.captureOnCommitCallbacks(execute=True):
                    doc.save()
                second_path = doc.file.path
                self.assertFalse(os.path.exists(first_path))
                self.assertTrue(os.path.exists(second_path))

                # Замена на файл с тем же именем также удаляет предыдущий файл.
                doc.file = SimpleUploadedFile(
                    "schedule_v2.pdf",
                    MINIMAL_PDF_BYTES,
                    content_type="application/pdf",
                )
                doc.full_clean()
                with self.captureOnCommitCallbacks(execute=True):
                    doc.save()
                third_path = doc.file.path
                self.assertNotEqual(third_path, second_path)
                self.assertFalse(os.path.exists(second_path))
                self.assertTrue(os.path.exists(third_path))

                # Одиночное удаление записи удаляет файл.
                with self.captureOnCommitCallbacks(execute=True):
                    doc.delete()
                self.assertFalse(os.path.exists(third_path))

                # Массовое удаление (как через чекбоксы в админке) тоже удаляет файлы.
                doc2 = StudentDocument(
                    title="Бланк 1",
                    category=StudentDocument.Category.TEMPLATES,
                    file=SimpleUploadedFile(
                        "blank_1.pdf",
                        MINIMAL_PDF_BYTES,
                        content_type="application/pdf",
                    ),
                )
                doc2.full_clean()
                doc2.save()
                doc3 = StudentDocument(
                    title="Бланк 2",
                    category=StudentDocument.Category.TEMPLATES,
                    file=SimpleUploadedFile(
                        "blank_2.pdf",
                        MINIMAL_PDF_BYTES,
                        content_type="application/pdf",
                    ),
                )
                doc3.full_clean()
                doc3.save()
                path2, path3 = doc2.file.path, doc3.file.path
                with self.captureOnCommitCallbacks(execute=True):
                    StudentDocument.objects.filter(pk__in=[doc2.pk, doc3.pk]).delete()
                self.assertFalse(os.path.exists(path2))
                self.assertFalse(os.path.exists(path3))

    def test_announcements_ordering_visibility_and_filter(self) -> None:
        regular = StudentAnnouncement.objects.create(
            title="Обычное объявление", content="Текст", is_pinned=False, is_active=True
        )
        pinned = StudentAnnouncement.objects.create(
            title="Важное закреплённое", content="Текст", is_pinned=True, is_active=True
        )
        inactive = StudentAnnouncement.objects.create(
            title="Скрытое", content="Текст", is_pinned=True, is_active=False
        )

        response = self.client.get("/api/v1/education/announcements/")
        self.assertEqual(response.status_code, 200)
        ids = [item["id"] for item in response.data["results"]]
        self.assertEqual(ids, [pinned.id, regular.id])

        pinned_response = self.client.get("/api/v1/education/announcements/?is_pinned=true")
        self.assertEqual(pinned_response.data["count"], 1)
        self.assertEqual(pinned_response.data["results"][0]["id"], pinned.id)

        inactive_detail = self.client.get(f"/api/v1/education/announcements/{inactive.id}/")
        self.assertEqual(inactive_detail.status_code, 404)

    def test_resources_filter_and_search(self) -> None:
        StudentResource.objects.create(
            title="СДО ВолГТУ",
            description="Электронные курсы",
            url="https://example.com/lms",
            category=StudentResource.Category.LMS,
        )
        StudentResource.objects.create(
            title="Электронная библиотека",
            description="Учебники и статьи",
            url="https://example.com/lib",
            category=StudentResource.Category.LIBRARY,
        )

        by_category = self.client.get("/api/v1/education/resources/?category=lms")
        self.assertEqual(by_category.status_code, 200)
        self.assertEqual(by_category.data["count"], 1)
        self.assertEqual(by_category.data["results"][0]["title"], "СДО ВолГТУ")

        by_search = self.client.get("/api/v1/education/resources/?search=статьи")
        self.assertEqual(by_search.status_code, 200)
        self.assertEqual(by_search.data["count"], 1)
        self.assertEqual(by_search.data["results"][0]["title"], "Электронная библиотека")


class EducationSeedTests(TestCase):
    def test_seed_education_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as media_dir:
            with override_settings(MEDIA_ROOT=media_dir):
                seed_education()
                seed_education()

                self.assertEqual(EducationalProgram.objects.count(), 2)
                pi = EducationalProgram.objects.get(slug="prikladnaya-informatika")
                self.assertEqual(pi.code, "09.03.03")
                self.assertEqual(pi.budget_places, 30)
                self.assertEqual(pi.admission_year, 2025)
                pi_semesters = list(
                    pi.disciplines.order_by("semester").values_list("semester", flat=True)
                )
                self.assertEqual(pi_semesters, list(range(1, 9)))

                bi = EducationalProgram.objects.get(slug="biznes-informatika")
                self.assertEqual(bi.code, "38.03.05")
                self.assertEqual(bi.budget_places, 10)
                self.assertEqual(bi.admission_year, 2025)

                self.assertEqual(Discipline.objects.count(), 14)
                self.assertEqual(Competence.objects.count(), 7)
                self.assertEqual(AdmissionResource.objects.count(), 2)
                welcome_exists = AdmissionResource.objects.filter(
                    url="https://welcome.vstu.ru/"
                ).exists()
                self.assertTrue(welcome_exists)
                self.assertEqual(StudentDocument.objects.count(), 2)
                self.assertEqual(StudentAnnouncement.objects.count(), 3)
                self.assertEqual(StudentAnnouncement.objects.filter(is_pinned=True).count(), 1)
                self.assertEqual(StudentResource.objects.count(), 3)
                self.assertEqual(
                    ProgramProfession.objects.filter(program__code="09.03.03").count(),
                    5,
                )

                docs_dir = os.path.join(media_dir, "education", "documents")
                self.assertEqual(len(os.listdir(docs_dir)), 2)
