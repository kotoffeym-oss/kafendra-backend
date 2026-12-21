import io
import tempfile

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.media import validate_image_file
from apps.education.models import Discipline, EducationalProgram
from apps.education.seed import seed_education

from .admin import TeacherAdmin
from .models import Teacher
from .seed import seed_department


def _make_test_png(
    name: str = "avatar.png",
    size: tuple[int, int] = (200, 200),
) -> SimpleUploadedFile:
    buffer = io.BytesIO()
    Image.new("RGBA", size, color=(20, 100, 200, 180)).save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


class TeacherAPITests(APITestCase):
    def setUp(self):
        self.ivanov = Teacher.objects.create(
            full_name="Иванов Иван Иванович",
            slug="ivanov-ivan",
            position="Профессор",
            academic_degree="д.т.н.",
            academic_title="профессор",
            gender=Teacher.Gender.MALE,
            email="ivanov@example.com",
            bio="Биография Иванова",
            interests="Нейросети, машинное обучение",
            order=2,
            is_head=False,
            is_active=True,
        )
        self.petrov = Teacher.objects.create(
            full_name="Петров Пётр Петрович",
            slug="petrov-petr",
            position="Доцент",
            academic_degree="к.т.н.",
            academic_title="доцент",
            gender=Teacher.Gender.MALE,
            email="petrov@example.com",
            bio="Биография Петрова",
            interests="Базы данных, SQL",
            order=1,
            is_head=False,
            is_active=True,
        )
        self.andreev = Teacher.objects.create(
            full_name="Андреев Андрей Андреевич",
            slug="andreev-andrey",
            position="Старший преподаватель",
            order=1,
            is_head=False,
            is_active=True,
        )
        self.inactive = Teacher.objects.create(
            full_name="Скрытый Преподаватель",
            slug="hidden-teacher",
            position="Ассистент",
            order=0,
            is_head=True,
            is_active=False,
        )

    def test_model_str(self):
        self.assertEqual(str(self.ivanov), "Иванов Иван Иванович")

    def test_list_returns_only_active_teachers_in_default_order(self):
        response = self.client.get("/api/v1/department/teachers/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 3)

        slugs = [item["slug"] for item in response.data["results"]]
        self.assertEqual(
            slugs,
            [self.andreev.slug, self.petrov.slug, self.ivanov.slug],
        )

    def test_head_teacher_appears_first_and_unsets_previous_head(self):
        self.ivanov.is_head = True
        self.ivanov.save(update_fields=["is_head"])

        self.inactive.refresh_from_db()
        self.assertFalse(self.inactive.is_head)
        self.assertEqual(Teacher.objects.filter(is_head=True).count(), 1)

        response = self.client.get("/api/v1/department/teachers/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        slugs = [item["slug"] for item in response.data["results"]]
        self.assertEqual(
            slugs,
            [self.ivanov.slug, self.andreev.slug, self.petrov.slug],
        )
        self.assertTrue(response.data["results"][0]["is_head"])

    def test_saving_non_head_field_keeps_current_head(self):
        self.ivanov.is_head = True
        self.ivanov.save()

        self.petrov.order = 10
        self.petrov.save(update_fields=["order"])

        self.ivanov.refresh_from_db()
        self.assertTrue(self.ivanov.is_head)
        self.assertEqual(Teacher.objects.filter(is_head=True).count(), 1)

    def test_list_serializer_fields(self):
        response = self.client.get("/api/v1/department/teachers/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        by_slug = {item["slug"]: item for item in response.data["results"]}
        first = by_slug[self.ivanov.slug]
        self.assertEqual(
            set(first.keys()),
            {
                "id",
                "full_name",
                "slug",
                "photo",
                "position",
                "academic_degree",
                "academic_title",
                "gender",
                "gender_display",
                "interests",
                "is_head",
                "disciplines",
                "order",
            },
        )
        self.assertEqual(first["academic_title"], "профессор")
        self.assertEqual(first["gender"], "male")
        self.assertEqual(first["gender_display"], "Мужской")
        self.assertEqual(first["disciplines"], [])
        self.assertEqual(by_slug[self.andreev.slug]["gender_display"], "")

    def test_detail_returns_full_fields(self):
        response = self.client.get(f"/api/v1/department/teachers/{self.ivanov.slug}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            set(response.data.keys()),
            {
                "id",
                "full_name",
                "slug",
                "photo",
                "position",
                "academic_degree",
                "academic_title",
                "gender",
                "gender_display",
                "email",
                "bio",
                "interests",
                "is_head",
                "disciplines",
                "order",
                "created_at",
                "updated_at",
            },
        )
        self.assertEqual(response.data["email"], "ivanov@example.com")
        self.assertEqual(response.data["bio"], "Биография Иванова")
        self.assertEqual(response.data["academic_degree"], "д.т.н.")
        self.assertEqual(response.data["academic_title"], "профессор")
        self.assertEqual(response.data["gender"], "male")
        self.assertEqual(response.data["gender_display"], "Мужской")
        self.assertFalse(response.data["is_head"])
        self.assertEqual(response.data["disciplines"], [])

    def test_list_and_detail_include_disciplines(self):
        program = EducationalProgram.objects.create(
            title="Прикладная информатика",
            slug="prikladnaya-informatika",
            code="09.03.03",
            degree=EducationalProgram.Degree.BACHELOR,
            study_form="Очная",
            duration="4 года",
        )
        discipline = Discipline.objects.create(
            program=program,
            title="Машинное обучение",
            semester=6,
            short_description="Основы анализа данных",
        )
        self.ivanov.disciplines.add(discipline)

        expected = [
            {
                "id": discipline.id,
                "title": "Машинное обучение",
                "semester": 6,
                "program_title": "Прикладная информатика",
                "program_slug": "prikladnaya-informatika",
            }
        ]

        list_response = self.client.get("/api/v1/department/teachers/")
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        by_slug = {item["slug"]: item for item in list_response.data["results"]}
        self.assertEqual(by_slug[self.ivanov.slug]["disciplines"], expected)
        self.assertEqual(by_slug[self.petrov.slug]["disciplines"], [])

        detail_response = self.client.get(f"/api/v1/department/teachers/{self.ivanov.slug}/")
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_response.data["disciplines"], expected)

    def test_inactive_teacher_detail_returns_404(self):
        response = self.client.get(f"/api/v1/department/teachers/{self.inactive.slug}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_search_by_full_name_and_interests(self):
        by_name = self.client.get("/api/v1/department/teachers/", {"search": "Петров"})
        self.assertEqual(by_name.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [item["slug"] for item in by_name.data["results"]],
            [self.petrov.slug],
        )

        by_interests = self.client.get("/api/v1/department/teachers/", {"search": "Нейросети"})
        self.assertEqual(by_interests.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [item["slug"] for item in by_interests.data["results"]],
            [self.ivanov.slug],
        )

    def test_ordering_param(self):
        response = self.client.get(
            "/api/v1/department/teachers/",
            {"ordering": "-order,-full_name"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        slugs = [item["slug"] for item in response.data["results"]]
        self.assertEqual(
            slugs,
            [self.ivanov.slug, self.petrov.slug, self.andreev.slug],
        )

    def test_read_only_for_authenticated_user(self):
        user = get_user_model().objects.create_user(
            username="editor",
            password="safe-password",
        )
        self.client.force_authenticate(user=user)
        response = self.client.post(
            "/api/v1/department/teachers/",
            {"full_name": "Новый", "slug": "new", "position": "Доцент"},
        )
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)


class TeacherMediaTests(TestCase):
    def test_photo_field_has_validator_and_rejects_svg(self):
        field = Teacher._meta.get_field("photo")
        self.assertIn(validate_image_file, field.validators)

        teacher = Teacher(
            full_name="Тестов Тест Тестович",
            slug="testov-svg",
            position="Доцент",
            photo=SimpleUploadedFile(
                "evil.svg",
                b"<svg xmlns='http://www.w3.org/2000/svg'></svg>",
                content_type="image/svg+xml",
            ),
        )
        with self.assertRaises(ValidationError) as ctx:
            teacher.full_clean()
        self.assertIn("photo", ctx.exception.message_dict)

    def test_photo_converted_to_webp_resized_and_cleaned_up(self):
        with (
            tempfile.TemporaryDirectory() as media_dir,
            override_settings(MEDIA_ROOT=media_dir),
        ):
            teacher = Teacher.objects.create(
                full_name="Тестов Медиа",
                slug="testov-media",
                position="Доцент",
                photo=_make_test_png("first.png", size=(2000, 1000)),
            )
            first_name = teacher.photo.name
            self.assertTrue(first_name.endswith(".webp"))
            self.assertTrue(teacher.photo.storage.exists(first_name))

            with teacher.photo.storage.open(first_name, "rb") as saved_file:
                with Image.open(saved_file) as saved_img:
                    self.assertEqual(saved_img.format, "WEBP")
                    self.assertEqual(saved_img.mode, "RGBA")
                    self.assertEqual(saved_img.size, (1600, 800))

            teacher.position = "Профессор"
            teacher.save(update_fields=["position"])
            teacher.refresh_from_db()
            self.assertEqual(teacher.photo.name, first_name)
            self.assertTrue(teacher.photo.storage.exists(first_name))

            with self.captureOnCommitCallbacks(execute=True):
                teacher.photo = _make_test_png("second.png")
                teacher.save()

            second_name = teacher.photo.name
            self.assertNotEqual(first_name, second_name)
            self.assertTrue(second_name.endswith(".webp"))
            self.assertFalse(teacher.photo.storage.exists(first_name))
            self.assertTrue(teacher.photo.storage.exists(second_name))

            with self.captureOnCommitCallbacks(execute=True):
                teacher.delete()

            self.assertFalse(teacher.photo.storage.exists(second_name))

    def test_admin_photo_helpers(self):
        admin_instance = TeacherAdmin(Teacher, admin.site)
        self.assertIn("image_thumb", admin_instance.list_display)
        self.assertIn("image_preview", admin_instance.readonly_fields)
        self.assertEqual(admin_instance.list_display_links, ("full_name",))

        without_photo = Teacher.objects.create(
            full_name="Без Фото",
            slug="bez-foto",
            position="Ассистент",
        )
        self.assertEqual(admin_instance.image_thumb(without_photo), "—")
        self.assertEqual(admin_instance.image_preview(without_photo), "—")

        with (
            tempfile.TemporaryDirectory() as media_dir,
            override_settings(MEDIA_ROOT=media_dir),
        ):
            with_photo = Teacher.objects.create(
                full_name="С Фото",
                slug="s-foto",
                position="Доцент",
                photo=_make_test_png("avatar.png"),
            )
            self.assertIn("<img ", admin_instance.image_thumb(with_photo))
            self.assertIn(with_photo.photo.url, admin_instance.image_preview(with_photo))


class DepartmentSeedTests(TestCase):
    def test_seed_department_is_idempotent(self):
        with (
            tempfile.TemporaryDirectory() as media_dir,
            override_settings(MEDIA_ROOT=media_dir),
        ):
            seed_education()
            seed_department()
            seed_department()

        self.assertEqual(Teacher.objects.count(), 5)
        heads = Teacher.objects.filter(is_head=True)
        self.assertEqual(heads.count(), 1)
        head = heads.first()
        self.assertEqual(head.slug, "skiter-natalia")
        self.assertEqual(head.full_name, "Скитер Наталья Николаевна")
        self.assertEqual(head.position, "Заведующая кафедрой")
        self.assertEqual(head.academic_degree, "д.э.н.")
        self.assertEqual(head.academic_title, "профессор")
        self.assertEqual(head.gender, Teacher.Gender.FEMALE)
        self.assertEqual(Teacher.objects.first().slug, "skiter-natalia")
        self.assertTrue(all(teacher.disciplines.exists() for teacher in Teacher.objects.all()))
