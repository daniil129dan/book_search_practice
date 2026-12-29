"""Небольшое упражнение по Python. Запускается без FastAPI и базы."""

import argparse
import json
from abc import ABC, abstractmethod
from pathlib import Path

from .demo_data import BOOKS_PATH, DemoBook, load_demo_books


class BookIndex:
    def __init__(self, books: list[DemoBook]) -> None:
        self._by_id = {book["id"]: book.copy() for book in books}
        self._genres = {book["genre"] for book in books}

    def find(self, book_id: int) -> DemoBook | None:
        book = self._by_id.get(book_id)
        return book.copy() if book is not None else None

    def average_year(self) -> float | None:
        if not self._by_id:
            return None
        return sum(book["year"] for book in self._by_id.values()) / len(self._by_id)

    def genres(self) -> tuple[str, ...]:
        return tuple(sorted(self._genres))


class BookReport(ABC):
    @abstractmethod
    def render(self, book: DemoBook) -> str:
        """Возвращает представление одной книги."""


class TextReport(BookReport):
    def render(self, book: DemoBook) -> str:
        return f'{book["title"]} — {book["author"]} ({book["year"]}), {book["genre"]}'


class JsonReport(BookReport):
    def render(self, book: DemoBook) -> str:
        return json.dumps(book, ensure_ascii=False, indent=2)


def main() -> int:
    parser = argparse.ArgumentParser(description="Найти книгу в исходной подборке")
    parser.add_argument("--file", type=Path, default=BOOKS_PATH)
    parser.add_argument("--id", type=int, default=8, help="ID книги (по умолчанию 8)")
    parser.add_argument("--json", action="store_true", help="Вывести карточку в JSON")
    parser.add_argument("--stats", action="store_true", help="Вывести сводку по подборке")
    args = parser.parse_args()

    try:
        index = BookIndex(load_demo_books(args.file))
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(2, f"Не удалось прочитать каталог: {error}\n")

    if args.stats:
        average = index.average_year()
        print(f"Средний год издания: {average:.1f}" if average is not None else "Подборка пуста.")
        print(f"Жанры: {', '.join(index.genres())}")
        return 0

    book = index.find(args.id)
    if book is None:
        parser.exit(1, f"Книга {args.id} не найдена. Жанры: {', '.join(index.genres())}\n")

    report: BookReport = JsonReport() if args.json else TextReport()
    print(report.render(book))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
