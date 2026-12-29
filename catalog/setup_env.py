"""Создаёт локальные настройки. Запуск из корня: python3 -m catalog.setup_env."""

import os
from pathlib import Path
from secrets import token_urlsafe

ENV_PATH = Path(__file__).resolve().parents[1] / ".env"


def main() -> None:
    try:
        # O_EXCL создаёт новый файл, только если его ещё нет.
        fd = os.open(ENV_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        print(".env уже существует.")
        return

    with os.fdopen(fd, "w", encoding="utf-8") as file:
        file.write(
            "POSTGRES_USER=catalog\n"
            "POSTGRES_DB=catalog\n"
            f"POSTGRES_PASSWORD={token_urlsafe(24)}\n"
            f"JWT_SECRET={token_urlsafe(48)}\n"
            f"ADMIN_PASSWORD={token_urlsafe(18)}\n"
            f"READER_PASSWORD={token_urlsafe(18)}\n"
            "API_PORT=8000\n"
            "WEB_PORT=4173\n"
        )
    print(".env создан. Пароли пользователя admin и reader находятся в .env.")


if __name__ == "__main__":
    main()
