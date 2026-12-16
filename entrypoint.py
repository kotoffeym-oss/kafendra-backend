import os
import subprocess
import sys


def ensure_superuser() -> None:
    username = os.environ.get("DJANGO_SUPERUSER_USERNAME")
    email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "")
    password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")

    if not username or not password:
        print("Superuser env vars not set, skipping creation.", flush=True)
        return

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    import django
    from django.contrib.auth import get_user_model
    from django.db import connections

    django.setup()
    User = get_user_model()

    if User.objects.filter(username=username).exists():
        print(f"Superuser '{username}' already exists.", flush=True)
    else:
        User.objects.create_superuser(username=username, email=email, password=password)
        print(f"Superuser '{username}' created.", flush=True)

    connections.close_all()


def main() -> None:
    subprocess.run([sys.executable, "manage.py", "collectstatic", "--noinput"], check=True)
    subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], check=True)
    ensure_superuser()

    os.execv(
        sys.executable,
        [
            sys.executable,
            "-m",
            "gunicorn",
            "config.wsgi:application",
            "--bind",
            "0.0.0.0:8000",
            "--workers",
            "1",
            "--threads",
            "4",
            "--access-logfile",
            "-",
            "--error-logfile",
            "-",
            "--log-level",
            "info",
        ],
    )


if __name__ == "__main__":
    main()
