import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Загружаем локальный .env (на Amvera переменные придут из панели управления)
load_dotenv(BASE_DIR / ".env")

# --- Безопасность ---
SECRET_KEY = os.getenv("SECRET_KEY", "django-insecure-local-dev-key-change-me")
DEBUG = os.getenv("DEBUG", "False").lower() in ("true", "1", "yes")

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if host.strip()
]

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CSRF_TRUSTED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000",
    ).split(",")
    if origin.strip()
]

# Корректная генерация https:// ссылок на /media/ за прокси Amvera
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_HSTS_SECONDS = 86400
    SECURE_HSTS_INCLUDE_SUBDOMAINS = False
    SECURE_HSTS_PRELOAD = False
    SECURE_REFERRER_POLICY = "same-origin"
    SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "False").lower() in ("true", "1", "yes")
    SECURE_REDIRECT_EXEMPT = [r"^api/health/$"]

# Защита админки (нестандартный URL задается в .env / Amvera)
ADMIN_URL = os.getenv("ADMIN_URL", "admin/")

# Адрес фронтенда (для ссылок предпросмотра черновиков по preview_token)
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:8000")

# Ограничение размера загружаемых файлов (10 МБ)
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

# --- Приложения ---
INSTALLED_APPS = [
    "jazzmin",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Сторонние пакеты
    "corsheaders",
    "rest_framework",
    "django_filters",
    "drf_spectacular",
    # Приложения проекта
    "apps.core",
    "apps.department",
    "apps.events",
    "apps.education",
    "apps.science",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# --- База данных ---
DATA_DIR = Path("/data") if os.path.exists("/data") else BASE_DIR

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA_DIR / "db.sqlite3",
        "OPTIONS": {
            "timeout": 20,
            "transaction_mode": "IMMEDIATE",
            "init_command": (
                "PRAGMA journal_mode=WAL;"
                "PRAGMA synchronous=NORMAL;"
                "PRAGMA busy_timeout=20000;"
                "PRAGMA cache_size=-20000;"
            ),
        },
    }
}

# --- Валидация паролей ---
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --- Локализация (для админки и дат) ---
LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "Europe/Moscow"
USE_I18N = True
USE_TZ = True

# --- Статика и медиа ---
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = DATA_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- CORS (связка с Vue.js) ---
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000",
    ).split(",")
    if origin.strip()
]

# --- DRF ---
REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # Чтение доступно всем, изменение — только авторизованным (сотрудникам)
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ],
    # Базовый Rate Limiting от спама
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/min",
        "user": "300/min",
        "feedback": "5/hour",
    },
    # Число доверенных прокси (защита от подмены X-Forwarded-For в throttle)
    "NUM_PROXIES": int(os.getenv("DRF_NUM_PROXIES", "1")),
    # Пагинация с ограничением max_page_size = 100
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.StandardResultsSetPagination",
    "PAGE_SIZE": 20,
    # Фильтры, поиск и сортировка
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
}

if not DEBUG:
    REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"] = ["rest_framework.renderers.JSONRenderer"]

SPECTACULAR_SETTINGS = {
    "TITLE": "API сайта кафедры",
    "DESCRIPTION": "Документация бэкенда кафедры",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# --- Админка (django-jazzmin 4.x / AdminLTE 4) ---
JAZZMIN_SETTINGS = {
    "site_title": "Админка кафедры ИСЭ",
    "site_header": "Кафедра ИСЭ ВолгГТУ",
    "site_brand": "Кафедра ИСЭ",
    "welcome_sign": "Панель управления сайтом кафедры ИСЭ ВолгГТУ",
    "copyright": "Кафедра «Информационные системы в экономике» ВолгГТУ",
    "search_model": [
        "events.NewsItem",
        "department.Teacher",
    ],
    "topmenu_links": [
        {"name": "Главная", "url": "admin:index"},
        {"name": "Swagger API", "url": "/api/docs/", "new_window": True},
        {"name": "Статус", "url": "/api/health/", "new_window": True},
    ],
    "show_sidebar": True,
    "navigation_expanded": True,
    "order_with_respect_to": [
        "core",
        "core.DepartmentInfo",
        "core.FeedbackMessage",
        "core.Partner",
        "events",
        "events.NewsItem",
        "events.Event",
        "events.Contest",
        "events.NewsCategory",
        "education",
        "education.EducationalProgram",
        "education.Discipline",
        "education.Competence",
        "education.AdmissionResource",
        "education.StudentAnnouncement",
        "education.StudentDocument",
        "education.StudentResource",
        "department",
        "department.Teacher",
        "science",
        "science.StudentProject",
        "science.ProjectCategory",
        "auth",
    ],
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "auth.group": "fas fa-users",
        "core": "fas fa-university",
        "core.departmentinfo": "fas fa-info-circle",
        "core.partner": "fas fa-handshake",
        "core.feedbackmessage": "fas fa-envelope",
        "department": "fas fa-chalkboard-teacher",
        "department.teacher": "fas fa-user-tie",
        "education": "fas fa-graduation-cap",
        "education.educationalprogram": "fas fa-book-open",
        "education.discipline": "fas fa-book",
        "education.competence": "fas fa-award",
        "education.admissionresource": "fas fa-link",
        "education.studentdocument": "fas fa-file-pdf",
        "education.studentannouncement": "fas fa-bullhorn",
        "education.studentresource": "fas fa-laptop-code",
        "events": "fas fa-calendar-alt",
        "events.newsitem": "fas fa-newspaper",
        "events.event": "fas fa-calendar-check",
        "events.contest": "fas fa-trophy",
        "events.newscategory": "fas fa-tags",
        "science": "fas fa-flask",
        "science.studentproject": "fas fa-rocket",
        "science.projectcategory": "fas fa-folder-open",
    },
    "default_icon_parents": "fas fa-folder",
    "default_icon_children": "fas fa-circle",
    "dashboard_counts": [
        "core.feedbackmessage",
        "events.newsitem",
        "events.event",
        "science.studentproject",
        "department.teacher",
        "education.educationalprogram",
    ],
    "custom_css": "core/admin/custom.css",
    "custom_js": "core/admin/custom.js",
    "changeform_format": "horizontal_tabs",
    "show_theme_chooser": True,
    "show_ui_builder": False,
}

JAZZMIN_UI_TWEAKS = {
    "primary": "navy",
    "navbar": "text-bg-navy",
    "navbar_theme": "auto",
    "sidebar": "bg-body-secondary",
    "sidebar_theme": "dark",
    "footer": "bg-body-tertiary",
    "footer_theme": "auto",
    "navbar_fixed": True,
    "sidebar_nav_child_indent": True,
    "actions_sticky_top": True,
    "message_toasts": True,
    "message_toasts_position": "bottom-end",
    "default_theme_mode": "light",
    "border_radius": "small",
    "button_classes": {
        "primary": "btn-primary",
        "secondary": "btn-secondary",
        "info": "btn-outline-primary",
        "warning": "btn-warning",
        "danger": "btn-danger",
        "success": "btn-success",
    },
}
# --- Почта (уведомления формы обратной связи) ---
EMAIL_HOST = os.getenv("EMAIL_HOST", "")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "465"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_SSL = os.getenv("EMAIL_USE_SSL", "True").lower() in ("true", "1", "yes")
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "False").lower() in ("true", "1", "yes")
EMAIL_TIMEOUT = 10

EMAIL_BACKEND = (
    "django.core.mail.backends.smtp.EmailBackend"
    if EMAIL_HOST
    else "django.core.mail.backends.console.EmailBackend"
)
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", EMAIL_HOST_USER or "noreply@kafedra.local")
FEEDBACK_RECIPIENT_EMAIL = os.getenv("FEEDBACK_RECIPIENT_EMAIL", "")
