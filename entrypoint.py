import os
import subprocess
import sys


def main() -> None:
    subprocess.run([sys.executable, "manage.py", "collectstatic", "--noinput"], check=True)
    subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], check=True)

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