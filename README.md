# kafendra-backend

Backend-сервис и панель администрирования для официального сайта кафедры «Информационные системы в экономике» (ИСЭ) ВолгГТУ.

## Стек

* **Язык и фреймворки:** Python 3.12, Django 6.1.4, Django REST Framework 3.18
* **API и фильтрация:** `drf-spectacular` (OpenAPI 3 / Swagger UI), `django-filter`, `django-cors-headers`
* **Админ-панель:** `django-jazzmin` 4.4.0 + кастомные стили и скрипты (`apps/core/static/core/admin/`)
* **Медиа и статика:** Pillow (валидация изображений, запрет SVG, очистка EXIF, конвертация в WebP, автоудаление неиспользуемых файлов), WhiteNoise
* **БД и продакшен:** SQLite (режим WAL), Gunicorn, деплой на Amvera
* **Качество кода:** Ruff (`line-length = 100`, `target-version = "py312"`)

## Структура проекта

* `config/` — настройки Django (`settings.py`), маршрутизация (`urls.py`), WSGI/ASGI.
* `entrypoint.py` — стартовый скрипт для продакшена (миграции, `collectstatic`, `setup_roles`, условный `seed_demo`, автосоздание суперпользователя, запуск Gunicorn).
* `apps/core/` — информация о кафедре (`DepartmentInfo`, включая `feedback_email`), партнёры, форма обратной связи с email-уведомлениями и CSV-экспортом, сквозной поиск, медиа-хелпер `media.py`, команды `seed_demo` и `setup_roles`.
* `apps/department/` — преподаватели и руководство кафедры (`is_head`).
* `apps/education/` — образовательные программы, дисциплины, компетенции, материалы для абитуриентов и студентов.
* `apps/events/` — новости (с привязкой к проектам через `related_project`), события (с экспортом `.ics`), конкурсы, медиагалереи.
* `apps/science/` — студенческие проекты и категории проектов.

## Локальный запуск

### Windows (PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env

python manage.py migrate
python manage.py seed_demo
python manage.py setup_roles
python manage.py createsuperuser
python manage.py runserver
```

### Linux / macOS

```bash
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

python manage.py migrate
python manage.py seed_demo
python manage.py setup_roles
python manage.py createsuperuser
python manage.py runserver
```

После запуска локально доступны:
* Админка: `http://127.0.0.1:8000/admin/` (или путь из `ADMIN_URL`)
* Swagger UI: `http://127.0.0.1:8000/api/docs/`
* Healthcheck: `http://127.0.0.1:8000/api/health/`

## Основные URL

| Путь | Назначение |
| :--- | :--- |
| `/<ADMIN_URL>` | Панель управления (`django-jazzmin`) |
| `/api/health/` | Проверка доступности сервиса и БД |
| `/api/schema/` | OpenAPI 3 схема (YAML/JSON) |
| `/api/docs/` | Интерактивная документация Swagger UI |
| `/api/v1/site/` | Информация о кафедре (`info/`), главная (`home/`), поиск (`search/`), обратная связь (`feedback/`) |
| `/api/v1/department/` | Преподаватели и заведующий кафедрой |
| `/api/v1/education/` | Образовательные программы, дисциплины, ресурсы и документы |
| `/api/v1/events/` | Новости, события, конкурсы, категории |
| `/api/v1/science/` | Студенческие проекты и категории проектов |

## Переменные окружения (`.env` / Amvera)

| Переменная | По умолчанию | Описание |
| :--- | :--- | :--- |
| `SECRET_KEY` | локальный dev-ключ | Секретный ключ Django (на проде задаётся обязательно) |
| `DEBUG` | `False` | Режим отладки (`True` локально, `False` на проде) |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Разрешённые хосты через запятую |
| `CSRF_TRUSTED_ORIGINS` | `localhost:5173,8000` | Доверенные источники CSRF с протоколом (`https://...`) |
| `CORS_ALLOWED_ORIGINS` | `localhost:5173,8000` | Разрешённые origin фронтенда для CORS |
| `ADMIN_URL` | `admin/` | Кастомный URL админки со слешем на конце |
| `FRONTEND_URL` | `http://localhost:8000` | Базовый URL фронтенда для кнопок предпросмотра черновиков |
| `EMAIL_HOST` | `""` | SMTP-сервер (если пустой — используется `console.EmailBackend`) |
| `EMAIL_PORT` | `465` | Порт SMTP (`465` для SSL или `587` для TLS) |
| `EMAIL_HOST_USER` | `""` | Логин SMTP-ящика отправителя |
| `EMAIL_HOST_PASSWORD` | `""` | Пароль приложения SMTP (на Amvera хранить как **Секрет**) |
| `EMAIL_USE_SSL` | `True` | Включить SSL-соединение |
| `EMAIL_USE_TLS` | `False` | Включить STARTTLS (взаимоисключающе с `EMAIL_USE_SSL`) |
| `DEFAULT_FROM_EMAIL` | `EMAIL_HOST_USER` | Адрес отправителя (для Яндекс/Mail.ru должен совпадать с `EMAIL_HOST_USER`) |
| `FEEDBACK_RECIPIENT_EMAIL` | `""` | Резервный адрес для заявок с формы обратной связи (приоритет: `DepartmentInfo.feedback_email` в админке → эта переменная → `DepartmentInfo.email`) |
| `DJANGO_SUPERUSER_USERNAME` | — | Логин суперпользователя для автосоздания в `entrypoint.py` |
| `DJANGO_SUPERUSER_EMAIL` | — | Email суперпользователя для автосоздания в `entrypoint.py` |
| `DJANGO_SUPERUSER_PASSWORD` | — | Пароль суперпользователя для автосоздания в `entrypoint.py` |
| `RUN_SEED_DEMO` | `False` | При `True` однократно запускает `seed_demo` при старте контейнера (после прогона вернуть в `False`) |

## Проверки и тесты

```powershell
python manage.py check
python manage.py collectstatic --noinput
ruff check .
ruff format --check .
python manage.py makemigrations --check --dry-run
python manage.py spectacular --validate --fail-on-warn
python manage.py test
```

## Деплой на Amvera

* Конфигурация контейнера описана в `amvera.yml` (Python 3.12, порт `8000`, запуск через `python entrypoint.py`).
* Постоянное хранилище примонтировано в `/data`: база данных хранится в `/data/db.sqlite3`, загруженные медиафайлы — в `/data/media/` (раздаются по `/media/`).
* При каждом запуске `entrypoint.py` применяет миграции, собирает статику (`collectstatic`), синхронизирует права группы «Редакторы кафедры» (`setup_roles`) и запускает Gunicorn.
* Первичное наполнение демо-данными выполняется однократным выставлением `RUN_SEED_DEMO=True` с последующим выключением после успешного старта.
* Роли в админке: суперпользователь управляет пользователями, группами и категориями новостей (`events.NewsCategory`); группа «Редакторы кафедры» управляет всем контентом сайта, включая категории проектов (`science.ProjectCategory`).