import io
import logging
import uuid
from pathlib import Path
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

from django.conf import settings
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import models, transaction
from django.db.models.signals import post_delete, post_save, pre_save
from django.utils.html import format_html
from PIL import Image, ImageOps, UnidentifiedImageError

logger = logging.getLogger(__name__)

ALLOWED_IMAGE_FORMATS = frozenset({"JPEG", "PNG", "WEBP", "GIF"})
BLOCKED_EXTENSIONS = frozenset({".svg", ".svgz"})
SVG_SIGNATURES = (b"<svg", b"<?xml", b"http://www.w3.org/2000/svg")
GZIP_MAGIC = b"\x1f\x8b"

MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 МБ
MAX_IMAGE_PIXELS = 40_000_000  # 40 Мп
DEFAULT_MAX_WIDTH = 1600
DEFAULT_MAX_HEIGHT = 1600
DEFAULT_WEBP_QUALITY = 82


def _safe_seek(file, pos: int = 0) -> None:
    try:
        file.seek(pos)
    except (AttributeError, OSError, ValueError):
        pass


def validate_image_file(file) -> None:
    """Проверяет загружаемое изображение: формат, размер, пиксели, запрет SVG/битых файлов."""
    if not file or getattr(file, "_committed", False):
        return

    filename = getattr(file, "name", "") or ""
    suffix = Path(filename).suffix.lower()
    if suffix in BLOCKED_EXTENSIONS:
        raise ValidationError("Загрузка SVG-файлов запрещена. Используйте JPEG, PNG, WEBP или GIF.")

    content_type = (getattr(file, "content_type", "") or "").lower()
    if "svg" in content_type or "xml" in content_type:
        raise ValidationError("Загрузка SVG/XML-файлов запрещена.")

    size = getattr(file, "size", None)
    if size == 0:
        raise ValidationError("Файл изображения пустой.")
    if size is not None and size > MAX_IMAGE_SIZE_BYTES:
        max_mb = MAX_IMAGE_SIZE_BYTES // (1024 * 1024)
        raise ValidationError(f"Размер изображения не должен превышать {max_mb} МБ.")

    try:
        _safe_seek(file, 0)
        head = file.read(2048)
        if not head:
            raise ValidationError("Файл изображения пустой.")

        head_lower = head.lstrip().lower()
        if head.startswith(GZIP_MAGIC) or any(sig in head_lower for sig in SVG_SIGNATURES):
            raise ValidationError("Файл не является допустимым растровым изображением.")

        _safe_seek(file, 0)
        with Image.open(file) as img:
            img_format = (img.format or "").upper()
            if img_format not in ALLOWED_IMAGE_FORMATS:
                raise ValidationError(
                    "Недопустимый формат изображения. Разрешены: JPEG, PNG, WEBP, GIF."
                )

            width, height = img.size
            if width <= 0 or height <= 0:
                raise ValidationError("Некорректные размеры изображения.")
            if width * height > MAX_IMAGE_PIXELS:
                raise ValidationError("Изображение превышает допустимое разрешение (40 Мп).")

            img.verify()
    except ValidationError:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError, ValueError):
        raise ValidationError(
            "Не удалось прочитать изображение. Файл повреждён или имеет неподдерживаемый формат."
        ) from None
    finally:
        _safe_seek(file, 0)


def optimize_image(
    file,
    *,
    max_width: int = DEFAULT_MAX_WIDTH,
    max_height: int = DEFAULT_MAX_HEIGHT,
    quality: int = DEFAULT_WEBP_QUALITY,
) -> ContentFile:
    """Поворачивает по EXIF, сжимает в WebP с сохранением альфа-канала и очисткой метаданных."""
    _safe_seek(file, 0)
    with Image.open(file) as opened:
        width, height = opened.size
        if width * height > MAX_IMAGE_PIXELS:
            raise ValidationError("Изображение превышает допустимое разрешение (40 Мп).")

        img = ImageOps.exif_transpose(opened)
        has_alpha = img.mode in ("RGBA", "LA", "PA") or (
            img.mode == "P" and "transparency" in img.info
        )
        target_mode = "RGBA" if has_alpha else "RGB"
        if img.mode != target_mode:
            img = img.convert(target_mode)

        img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)

        buffer = io.BytesIO()
        img.save(buffer, format="WEBP", quality=quality, method=4)

    return ContentFile(buffer.getvalue(), name=f"{uuid.uuid4().hex}.webp")


def _delete_file_from_storage(storage, file_name: str) -> None:
    if not file_name:
        return
    try:
        if storage.exists(file_name):
            storage.delete(file_name)
    except OSError:
        logger.exception("Не удалось удалить устаревший медиафайл '%s'", file_name)


def register_image_field(
    model: type[models.Model],
    field_name: str,
    *,
    max_width: int = DEFAULT_MAX_WIDTH,
    max_height: int = DEFAULT_MAX_HEIGHT,
    quality: int = DEFAULT_WEBP_QUALITY,
) -> None:
    """Подключает автосжатие в WebP и удаление старых файлов к ImageField модели."""
    uid_prefix = f"core_media_{model._meta.label_lower}_{field_name}"

    def _on_pre_save(sender, instance, raw=False, update_fields=None, **kwargs) -> None:
        if raw:
            return
        if update_fields is not None and field_name not in update_fields:
            return

        if instance.pk is not None:
            old_name = (
                sender._default_manager.filter(pk=instance.pk)
                .values_list(field_name, flat=True)
                .first()
            )
            if old_name:
                pending = getattr(instance, "_pending_media_deletes", None)
                if pending is None:
                    pending = {}
                    instance._pending_media_deletes = pending
                pending[field_name] = old_name

        file_field = getattr(instance, field_name, None)
        if (
            file_field
            and getattr(file_field, "name", "")
            and not getattr(file_field, "_committed", True)
        ):
            optimized = optimize_image(
                file_field,
                max_width=max_width,
                max_height=max_height,
                quality=quality,
            )
            setattr(instance, field_name, optimized)

    def _on_post_save(sender, instance, raw=False, **kwargs) -> None:
        if raw:
            return
        pending = getattr(instance, "_pending_media_deletes", None)
        if not pending:
            return

        old_name = pending.pop(field_name, None)
        if not old_name:
            return

        current_file = getattr(instance, field_name, None)
        current_name = getattr(current_file, "name", "") or ""
        if old_name != current_name:
            storage = sender._meta.get_field(field_name).storage
            transaction.on_commit(lambda s=storage, n=old_name: _delete_file_from_storage(s, n))

    def _on_post_delete(sender, instance, **kwargs) -> None:
        file_field = getattr(instance, field_name, None)
        file_name = getattr(file_field, "name", "") or ""
        if file_name:
            storage = sender._meta.get_field(field_name).storage
            transaction.on_commit(lambda s=storage, n=file_name: _delete_file_from_storage(s, n))

    pre_save.connect(_on_pre_save, sender=model, weak=False, dispatch_uid=f"{uid_prefix}_pre_save")
    post_save.connect(
        _on_post_save, sender=model, weak=False, dispatch_uid=f"{uid_prefix}_post_save"
    )
    post_delete.connect(
        _on_post_delete, sender=model, weak=False, dispatch_uid=f"{uid_prefix}_post_delete"
    )


def _is_safe_media_url(url: str) -> bool:
    if not url:
        return False
    if url.startswith("/") and not url.startswith("//") and not url.startswith("/\\"):
        return True
    parsed = urlsplit(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


class ImageThumbnailAdminMixin:
    """Миксин админки: безопасная миниатюра для списка и превью для формы редактирования."""

    image_field_name: str = "photo"
    image_thumb_max_width: int = 100
    image_thumb_max_height: int = 44
    image_preview_max_width: int = 320
    image_preview_max_height: int = 200

    def _render_image(self, obj, max_width: int, max_height: int) -> str:
        file_field = getattr(obj, self.image_field_name, None)
        if not file_field or not getattr(file_field, "name", ""):
            return "—"
        try:
            url = file_field.url
        except (ValueError, OSError):
            return "—"
        if not _is_safe_media_url(url):
            return "—"
        return format_html(
            '<img src="{}" alt="{}" style="max-width: {}px; max-height: {}px; '
            'object-fit: contain; border-radius: 4px;" />',
            url,
            str(obj),
            max_width,
            max_height,
        )

    @admin.display(description="Миниатюра")
    def image_thumb(self, obj) -> str:
        return self._render_image(obj, self.image_thumb_max_width, self.image_thumb_max_height)

    @admin.display(description="Предпросмотр")
    def image_preview(self, obj) -> str:
        return self._render_image(obj, self.image_preview_max_width, self.image_preview_max_height)


class DraftPreviewAdminMixin:
    """Миксин админки: ссылка предпросмотра черновика на фронтенде по preview_token."""

    preview_url_path: str = ""

    @admin.display(description="Предпросмотр на сайте")
    def preview_link(self, obj) -> str:
        base_url = (getattr(settings, "FRONTEND_URL", "") or "").strip().rstrip("/")
        parsed_base = urlsplit(base_url)
        if not base_url or parsed_base.scheme not in ("http", "https") or not parsed_base.netloc:
            return "—"

        slug = getattr(obj, "slug", "") or ""
        token = getattr(obj, "preview_token", None)
        if not obj or not getattr(obj, "pk", None) or not slug or not token:
            return "—"
        if not self.preview_url_path:
            return "—"

        encoded_slug = quote(str(slug), safe="")
        if "{slug}" in self.preview_url_path:
            path = self.preview_url_path.format(slug=encoded_slug)
        else:
            path = f"{self.preview_url_path.rstrip('/')}/{encoded_slug}"

        # Сохраняем подпуть GitHub Pages (/demo-repository) и корректно склеиваем query-параметры
        raw_url = f"{base_url}/{path.lstrip('/')}"
        parts = urlsplit(raw_url)
        query_params = [
            (key, value)
            for key, value in parse_qsl(parts.query, keep_blank_values=True)
            if key != "preview_token"
        ]
        query_params.append(("preview_token", str(token)))
        full_url = urlunsplit(parts._replace(query=urlencode(query_params)))

        return format_html(
            '<a href="{}" target="_blank" rel="noopener noreferrer">Открыть предпросмотр</a>',
            full_url,
        )


class MediaAndPreviewAdminMixin(ImageThumbnailAdminMixin, DraftPreviewAdminMixin):
    """Объединённый миксин для моделей с изображением и предпросмотром по preview_token."""
